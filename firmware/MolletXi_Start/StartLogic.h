// エンジンかける君：始動の決まりごと（リレーをいつ入れるか）。Arduino に頼らない素の C++。
// パソコンでも試せるように、時刻（ミリ秒）と入力を外から渡す形にしてある。
#pragma once
#include <stdint.h>

namespace ks {

enum State : uint8_t {
  S_OFF = 0,   // 全部切
  S_ACC,       // ACC だけ
  S_ON,        // ACC＋IG（エンジンは止まっている）
  S_PRE,       // セルの前の待ち（IG を入れてすぐ回さない）
  S_CRANK,     // セルを回している
  S_CHECK,     // セルを止めて、かかったか見ている
  S_RUN        // エンジンが回っている
};

enum Res : uint8_t {
  R_OK = 0,
  R_RUNNING,   // もうかかってる／止めないと出来ない
  R_LOCK,      // 3 回失敗したので 1 分休み
  R_COOL,      // 続けて回さない（5 秒待つ）
  R_BATT,      // 電池が弱い
  R_BUSY,      // セルの途中
  R_BRAKE,     // 運転中はブレーキを踏みながらでないと止めない
  R_BAD        // 知らない命令
};

struct Config {
  uint16_t crankMs = 3000;  // セルを回す最大（800〜5000）
  uint8_t warmMin = 10;     // スマホでかけた時の暖機タイマー（分、0＝止めない）
  uint8_t idleMin = 30;     // エンジンを止めたまま ACC/ON で放っておいたら切る（分、0＝切らない）
  bool useRun = true;       // 充電ランプの線（L）をつないだ
  bool useBrake = true;     // ブレーキランプの線をつないだ
  bool useBatt = true;      // 電圧の線をつないだ
};

struct In {
  bool run;         // 充電ランプの線が 12V（＝発電している＝エンジンが回っている）
  bool brake;       // ブレーキを踏んでいる
  uint16_t battMv;  // 電池の電圧 mV（0＝分からない）
};

// 時間の決まり
static const uint32_t RUN_ON_MS = 250;      // これだけ続けて発電していたら「かかった」
static const uint32_t RUN_OFF_MS = 1500;    // これだけ続けて発電していなかったら「止まった」
static const uint32_t PRE_COLD_MS = 1500;   // IG を入れてからセルまで
static const uint32_t PRE_WARM_MS = 300;    // もう IG が入っていた時
static const uint32_t CRANK_MIN_MS = 300;   // セルはこれより短くは止めない
static const uint32_t CHECK_MS = 2000;      // セルを止めてから、かかったか待つ時間
static const uint32_t COOL_MS = 5000;       // 失敗のあと次に回せるまで
static const uint32_t LOCK_MS = 60000;      // 3 回失敗したら
static const uint16_t START_MIN_MV = 11000; // これより低いとセルを回さない
static const uint16_t LOWV_MV = 11500;      // ACC/ON のまま、これより低いのが続いたら切る
static const uint32_t LOWV_MS = 30000;
static const uint16_t SLEEP_MV = 11800;     // 全部切で、これより低いのが続いたら寝る（電池を守る）
static const uint32_t SLEEP_MS = 60000;

inline bool after(uint32_t now, uint32_t t) { return (int32_t)(now - t) >= 0; }

class Logic {
 public:
  Config cfg;
  State st = S_OFF;
  bool acc = false, ig = false, cr = false;  // リレーの出力
  bool runF = false;                        // 回っている（ばたつき取り済み）
  bool brk = false;
  bool drv = false;       // 人が乗っている（エンジンがかかってからブレーキを踏んだ）
  bool warmOn = false;
  uint32_t warmEnd = 0;
  uint8_t fails = 0;
  uint32_t coolUntil = 0, lockUntil = 0;
  bool coolSet = false, lockSet = false;
  const char *msg = "";
  uint16_t battMv = 0;
  bool wantSleep = false;

  void begin(uint32_t now) {
    t0 = now;
    rawRun = false;
    rawSince = now;
    lowvSince = now;
    lowv = false;
    allOff("");
  }

  // 残りの暖機（秒）。動いていなければ 0
  uint32_t warmLeftS(uint32_t now) const {
    if (!warmOn || after(now, warmEnd)) return 0;
    return (warmEnd - now + 999) / 1000;
  }
  uint32_t lockLeftS(uint32_t now) const {
    if (lockSet && !after(now, lockUntil)) return (lockUntil - now + 999) / 1000;
    if (coolSet && !after(now, coolUntil)) return (coolUntil - now + 999) / 1000;
    return 0;
  }

  Res command(const char *c, uint32_t now) {
    if (eq(c, "START")) return doStart(now);
    if (eq(c, "STOP") || eq(c, "OFF")) return doStop(now);
    if (eq(c, "ACC")) {
      if (st == S_PRE || st == S_CRANK || st == S_CHECK) return R_BUSY;
      if (st == S_RUN || runF) return R_RUNNING;
      set(S_ACC, now);
      acc = true; ig = false; cr = false;
      idleT0 = now;
      msg = "ACC";
      return R_OK;
    }
    if (eq(c, "ON")) {
      if (st == S_PRE || st == S_CRANK || st == S_CHECK) return R_BUSY;
      if (st == S_RUN) return R_OK;
      set(S_ON, now);
      acc = true; ig = true; cr = false;
      idleT0 = now;
      msg = "ON";
      return R_OK;
    }
    return R_BAD;
  }

  void tick(uint32_t now, const In &in) {
    battMv = cfg.useBatt ? in.battMv : 0;

    // 回っているか（充電ランプの線）
    if (cfg.useRun) {
      if (in.run != rawRun) { rawRun = in.run; rawSince = now; }
      if (rawRun && !runF && now - rawSince >= RUN_ON_MS) runF = true;
      if (!rawRun && runF && now - rawSince >= RUN_OFF_MS) runF = false;
    }
    // ブレーキ
    brk = cfg.useBrake && in.brake;
    if (brk && st == S_RUN) {
      drv = true;
      warmOn = false;
    }

    switch (st) {
      case S_PRE:
        if (now - t0 >= preMs) {
          set(S_CRANK, now);
          acc = false; ig = true; cr = true;  // キーの START と同じで ACC は切る
        }
        break;

      case S_CRANK: {
        uint32_t el = now - t0;
        if (cfg.useRun && runF && el >= CRANK_MIN_MS) {
          started(now);
        } else if (el >= cfg.crankMs) {
          cr = false;
          if (!cfg.useRun) {
            runF = true;  // 線が無い時は「かかった」ことにする（エンストは分からない）
            started(now);
          } else {
            set(S_CHECK, now);
          }
        }
        break;
      }

      case S_CHECK:
        if (runF) started(now);
        else if (now - t0 >= CHECK_MS) failed(now);
        break;

      case S_RUN:
        if (cfg.useRun && !runF) {
          // エンスト
          if (drv) {
            set(S_ON, now);
            acc = true; ig = true; cr = false;
            idleT0 = now;
            warmOn = false;
            msg = "エンストした（IG は入れたまま）";
          } else {
            allOff("エンストしたので切った");
          }
          break;
        }
        if (warmOn && !drv && after(now, warmEnd)) {
          allOff("暖機タイマーで止めた");
        }
        break;

      case S_ACC:
      case S_ON:
        if (st == S_ON && runF) {
          // IG を入れている間にエンジンが回り出した（押しがけ・キーなど）。運転中とみなす
          set(S_RUN, now);
          drv = true;
          warmOn = false;
          msg = "エンジンが回ってる";
          break;
        }
        if (cfg.idleMin > 0 && now - idleT0 >= (uint32_t)cfg.idleMin * 60000UL) {
          allOff("放っておいたので切った");
          break;
        }
        if (battMv > 0 && battMv < LOWV_MV) {
          if (!lowv) { lowv = true; lowvSince = now; }
          if (now - lowvSince >= LOWV_MS) { allOff("電池が減ったので切った"); break; }
        } else {
          lowv = false;
        }
        break;

      case S_OFF:
        break;
    }

    // 全部切で電池が弱いのが続いたら、寝る（ブレーキで起きる）
    if (st == S_OFF && !runF && battMv > 0 && battMv < SLEEP_MV) {
      if (!sleepLow) { sleepLow = true; sleepSince = now; }
      wantSleep = now - sleepSince >= SLEEP_MS;
    } else {
      sleepLow = false;
      wantSleep = false;
    }
    // セルは何があっても上限 +1 秒で切る（念のため）
    if (cr && st != S_CRANK) cr = false;
    if (cr && now - t0 > (uint32_t)cfg.crankMs + 1000) {
      cr = false;
      failed(now);
    }
  }

  void abortAll(const char *why) { allOff(why); }

 private:
  uint32_t t0 = 0, preMs = 0, idleT0 = 0;
  bool rawRun = false;
  uint32_t rawSince = 0;
  bool lowv = false;
  uint32_t lowvSince = 0;
  bool sleepLow = false;
  uint32_t sleepSince = 0;

  static bool eq(const char *a, const char *b) {
    while (*a && *a == *b) { a++; b++; }
    return *a == 0 && *b == 0;
  }

  void set(State s, uint32_t now) {
    st = s;
    t0 = now;
  }

  void allOff(const char *why) {
    st = S_OFF;
    acc = ig = cr = false;
    drv = false;
    warmOn = false;
    if (!cfg.useRun) runF = false;
    msg = why;
  }

  Res doStart(uint32_t now) {
    if (st == S_PRE || st == S_CRANK || st == S_CHECK) return R_BUSY;
    if (st == S_RUN || runF) return R_RUNNING;
    if (lockSet && !after(now, lockUntil)) return R_LOCK;
    lockSet = false;
    if (coolSet && !after(now, coolUntil)) return R_COOL;
    coolSet = false;
    if (battMv > 0 && battMv < START_MIN_MV) return R_BATT;
    preMs = ig ? PRE_WARM_MS : PRE_COLD_MS;
    set(S_PRE, now);
    acc = true; ig = true; cr = false;
    msg = "セルを回す";
    return R_OK;
  }

  Res doStop(uint32_t now) {
    (void)now;
    if (st == S_RUN && drv && cfg.useBrake && !brk) return R_BRAKE;
    allOff("止めた");
    return R_OK;
  }

  void started(uint32_t now) {
    set(S_RUN, now);
    acc = true; ig = true; cr = false;
    fails = 0;
    // 暖機タイマーはブレーキの線がある時だけ（乗ったら踏む＝タイマーを止められる）
    warmOn = !drv && cfg.useBrake && cfg.warmMin > 0;
    warmEnd = now + (uint32_t)cfg.warmMin * 60000UL;
    msg = "かかった";
  }

  void failed(uint32_t now) {
    set(S_ON, now);
    acc = true; ig = true; cr = false;
    idleT0 = now;
    fails++;
    if (fails >= 3) {
      fails = 0;
      lockSet = true;
      lockUntil = now + LOCK_MS;
      msg = "3回かからんかった。1分休み";
    } else {
      coolSet = true;
      coolUntil = now + COOL_MS;
      msg = "かからんかった";
    }
  }
};

}  // namespace ks
