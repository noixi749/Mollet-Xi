// SHIRATAKI 4スト（L500V）の点火の決まり。時間は全部 µs（1MHz のタイマーの数）。
// ESP32 では割り込みの中から呼ぶ。PC でも同じ物を動かして確かめられるように、ここには
// Arduino の物を使わない。
//
// 考え方
//   ・デスビのピックアップは 3 気筒 4 スト＝クランク 240° に 1 回。進角の仕組み（遠心・負圧）は止めておく
//   ・パルスは「上死点前 trig 度」で来る（trig はタイミングライトで合わせる）
//   ・火を飛ばすのは「上死点前 adv 度」。adv が trig より小さい時は、そのパルスから待って飛ばす
//     adv が trig より大きい時は、ひとつ前のパルスと間隔から先回りして飛ばす
//   ・コイルに電気をためる時間（ドエル）は、火を飛ばす時から逆算して入れる
//   ・回転が低い間（クランキング）は、パルスの所でそのまま飛ばす
//   ・パルスが来なくなったら（エンスト）、コイルは切っておく
#pragma once
#include <stdint.h>

#ifndef IGN_TREND_PCT
#define IGN_TREND_PCT 100  // 回転の上がり下がりをどれだけ見込むか（％）
#endif

#ifndef IGN_IRAM
#define IGN_IRAM
#endif

struct IgnSlot {
  uint8_t st;        // 0 なし 1 ためる前 2 ためている 3 飛んだ
  bool wait;         // 火はパルスが来てから決める（進角が trig 以下の時。先回りで早く飛ばさない）
  uint64_t dwellAt;  // ためはじめ
  uint64_t sparkAt;  // 火を飛ばす（wait の時は「ためすぎない」ための上限）
};

struct IgnCore {
  // ---- loop から入れる（割り込みはこれを読むだけ） ----
  volatile int32_t advX10 = 100;     // 飛ばしたい進角（0.1°）
  volatile int32_t trigX10 = 100;    // パルスの来る角度（上死点前 0.1°）
  volatile uint32_t dwellUs = 2500;  // ためる時間
  volatile uint32_t crankRpm = 500;  // これより下はパルスの所で飛ばす
  volatile bool cut = false;         // 回転リミッター（火を飛ばさない）
  volatile bool enabled = true;      // false＝コイルを使わない

  // ---- 決まった数 ----
  static const uint32_t MAX_DWELL_US = 10000;  // これ以上はためない（必ず飛ばす）
  static const uint32_t LATE_DWELL_US = 1200;  // 間に合わなかった時の短いため
  static const uint32_t MIN_GAP_US = 1500;     // これより短いパルスの間隔は揺れ（13333rpm 以上）
  static const uint32_t RESTART_US = 600000;   // これだけ空いたら止まっていた扱い（100rpm 以下）

  // ---- 中の状態 ----
  bool coil = false;          // コイルに電気を流しているか（ピンにそのまま出す）
  uint64_t coilOnAt = 0;
  uint64_t tLast = 0;
  uint32_t period = 0;        // パルスの間隔（µs）
  uint32_t prevPeriod = 0;    // その前の間隔
  uint32_t predPeriod = 0;    // 次の間隔の見込み（回転の上がり下がりを足した物）
  uint32_t pulses = 0;        // 続けて来たパルス
  uint32_t sparks = 0, rejects = 0, lateFires = 0, capFires = 0;
  IgnSlot cur{0, false, 0, 0};  // 今のパルスの気筒
  IgnSlot nxt{0, false, 0, 0};  // 次の気筒

  IGN_IRAM static uint64_t degT(int32_t dX10, uint32_t per) {  // 0.1° を時間に（1 パルス＝240°＝2400）
    if (dX10 <= 0) return 0;
    // 割り込みの中なので 64bit の割り算は使わない（dX10 は 3000 まで、per は 60 万まで＝32bit に入る）
    if (dX10 > 3000) dX10 = 3000;
    if (per > 600000) per = 600000;
    return ((uint32_t)dX10 * per + 1200u) / 2400u;
  }

  IGN_IRAM void stop() {
    coil = false;
    cur.st = 0;
    nxt.st = 0;
    pulses = 0;
    period = 0;
    prevPeriod = 0;
    predPeriod = 0;
  }

  IGN_IRAM uint32_t rpm() const { return period ? (uint32_t)(40000000UL / period) : 0; }

  // ピックアップのパルスが来た
  IGN_IRAM void onPulse(uint64_t now) {
    if (pulses > 0) {
      uint64_t dt64 = now - tLast;
      if (dt64 < MIN_GAP_US || (period && dt64 * 10 < (uint64_t)period * 3)) {  // 揺れ・雑音
        rejects++;
        return;
      }
      if (dt64 > RESTART_US) {  // しばらく止まっていた
        stop();
      } else {
        prevPeriod = period;
        period = (uint32_t)dt64;
      }
    }
    tLast = now;
    pulses++;

    // 前の気筒がまだためたまま（ふつうは無い）なら、ここで飛ばして片付ける
    if (cur.st == 2) fire(now, cur);
    cur = nxt;  // 前のパルスで決めた分が、この気筒
    nxt.st = 0;

    if (!enabled) { stopCoil(); cur.st = 0; return; }
    // クランキング（間隔がまだ分からない・回転が低い）：パルスが来てからためて、dwell 後に飛ばす。
    // 先回りしないので早く飛ぶことがない（trig より dwell の分だけ少し遅れる＝ケッチンしにくい）
    if (pulses < 3 || period == 0 || rpm() < crankRpm) {
      if (cur.st == 2) fire(now, cur);
      cur.st = cut ? 0 : 1;
      cur.wait = false;
      cur.dwellAt = now;
      cur.sparkAt = now + dwellUs;
      process(now);
      return;
    }

    // 次の 240° にかかる時間の見込み：今の間隔＋（今の間隔－前の間隔）。上がり下がりに付いていく
    predPeriod = period;
    if (prevPeriod) {
      int64_t e = (int64_t)period + ((int64_t)period - (int64_t)prevPeriod) * IGN_TREND_PCT / 100;
      int64_t lo = (int64_t)period * 8 / 10, hi = (int64_t)period * 125 / 100;
      if (e < lo) e = lo;
      if (e > hi) e = hi;
      predPeriod = (uint32_t)e;
    }
    uint32_t pp = predPeriod;
    int32_t a = advX10;
    int32_t d0 = trigX10 - a;  // この気筒は、今からあと何度で飛ばすか（マイナス＝もう過ぎている）

    // 1) この気筒の時間を、今来たパルスで合わせ直す
    if (cur.st == 2) {
      cur.sparkAt = d0 >= 0 ? now + degT(d0, pp) : now;
      if (cur.sparkAt > coilOnAt + MAX_DWELL_US) cur.sparkAt = coilOnAt + MAX_DWELL_US;
      cur.wait = false;
    } else if (cur.st == 1) {
      cur.wait = false;
      uint64_t s = now + (d0 > 0 ? degT(d0, pp) : 0);
      if (s >= now + LATE_DWELL_US) {
        cur.sparkAt = s;
        cur.dwellAt = s > now + dwellUs ? s - dwellUs : now;
      } else {  // ためる時間が足りない（パルスが早く来た）。少しためて遅れて飛ばす（遅角側なので安全）
        cur.dwellAt = now;
        cur.sparkAt = now + LATE_DWELL_US;
        lateFires++;
      }
    }
    else if (cur.st == 0 && !cut) {  // 決めていなかった（クランキングから上がった直後・リミッターの後）
      cur.wait = false;
      uint64_t s = now + (d0 > 0 ? degT(d0, pp) : 0);
      if (s >= now + LATE_DWELL_US) {
        cur.st = 1;
        cur.sparkAt = s;
        cur.dwellAt = s > now + dwellUs ? s - dwellUs : now;
      } else {
        cur.st = 1;
        cur.dwellAt = now;
        cur.sparkAt = now + LATE_DWELL_US;
        lateFires++;
      }
    }
    if (cut && cur.st == 1) cur.st = 0;

    // 2) 次の気筒を、このパルスから先回りして決める
    if (!cut) {
      int32_t dn = 2400 + trigX10 - a;
      uint64_t s = now + degT(dn, pp);
      bool w = d0 >= 0;  // 進角が trig 以下：火は次のパルスで決める
      uint64_t d = s > now + dwellUs ? s - dwellUs : now;
      if (cur.st == 1 || cur.st == 2) {  // この気筒の火がまだなら、その後からためる
        if (d < cur.sparkAt + 50) d = cur.sparkAt + 50;
      }
      if (d >= s) d = s > 300 ? s - 300 : s;  // せめて少しはためる
      nxt.st = 1;
      nxt.wait = w;
      nxt.dwellAt = d;
      nxt.sparkAt = w ? d + MAX_DWELL_US : s;
    }
    process(now);
  }

  // タイマーの時間が来た（いつ呼んでもいい）
  IGN_IRAM void process(uint64_t now) {
    for (int guard = 0; guard < 4; guard++) {
      bool did = false;
      if (cur.st == 2 && now >= cur.sparkAt) { fireCap(now, cur); did = true; }
      if (cur.st == 1 && now >= cur.dwellAt) {
        charge(now, cur);
        did = true;
      }
      if (nxt.st == 2 && now >= nxt.sparkAt) { fireCap(now, nxt); did = true; }
      if (nxt.st == 1 && now >= nxt.dwellAt) {
        if (cur.st == 2) fire(now, cur);  // ふつうは無い
        charge(now, nxt);
        did = true;
      }
      if (!did) break;
    }
  }

  // 次にタイマーを鳴らす時（0＝いらない）
  IGN_IRAM uint64_t nextAlarm() const {
    uint64_t t = 0;
    const IgnSlot *ss[2] = {&cur, &nxt};
    for (int i = 0; i < 2; i++) {
      const IgnSlot &s = *ss[i];
      uint64_t v = s.st == 1 ? s.dwellAt : (s.st == 2 ? s.sparkAt : 0);
      if (v && (t == 0 || v < t)) t = v;
    }
    return t;
  }

 private:
  IGN_IRAM void charge(uint64_t now, IgnSlot &s) {
    coil = true;
    coilOnAt = now;
    s.st = 2;
    if (s.sparkAt > now + MAX_DWELL_US || s.wait) s.sparkAt = now + MAX_DWELL_US;
  }
  IGN_IRAM void fireCap(uint64_t now, IgnSlot &s) {
    if (s.st == 2 && now >= coilOnAt + MAX_DWELL_US) capFires++;
    fire(now, s);
  }
  IGN_IRAM void fire(uint64_t, IgnSlot &s) {
    if (coil) sparks++;
    coil = false;
    s.st = 3;
  }
  IGN_IRAM void stopCoil() { coil = false; }
};
