// 水温：センサーの抵抗 → 温度（℃）。Arduino に頼らない作り（パソコンでも試せる）
//
// 読み方：3V3 → 引き上げ抵抗（pu）→ センサーの線（センサーはエンジンでアース）
//         センサーの線 → 10kΩ → D32、D32 → 0.1µF → GND
//         抵抗 R = pu × V ÷ (3.3V − V)
//
// 温度の決め方：水温センサー（サーミスタ）は「ln(抵抗)」と「1 ÷ 絶対温度」がほぼまっすぐの関係。
//   校正の点（お湯に入れて温度計と見くらべた点）が 2 つ以上 … 点と点の間をその関係でつなぐ（外は端の 2 点の傾きでのばす）
//   1 つ … その点を通る、ふつうの傾き（B 定数）でのばす
//   0 … 仮の曲線（メーター用センサーかコンピュータ用センサーかを引き上げ抵抗の大きさで決める）。あくまで目安
#pragma once
#include <math.h>
#include <stdint.h>

struct WtCal {
  uint16_t pu = 100;   // 3V3 からセンサーへの引き上げ抵抗（Ω）
  uint8_t n = 0;       // 校正の点の数
  float r[6] = {0};    // 抵抗（Ω）
  int16_t t[6] = {0};  // 温度（0.1℃）
};

namespace wtemp {
static const float VCC_MV = 3300.0f;
static const int MAXP = 6;

// ADC の mV → 抵抗（Ω）。アースに落ちている時・3.3V に張りついている時は −1
// （線が切れているかどうかは、ADC の生の値が振り切れているかでも見る：ファームの方）
inline float ohms(float mv, float pu) {
  if (mv < 40.0f || mv > 3250.0f) return -1.0f;
  return pu * mv / (VCC_MV - mv);
}

inline float invT(float c) { return 1.0f / (c + 273.15f); }

// 点を ln(抵抗) の小さい順に並べる（x = ln R、y = 1/T）
inline int sorted(const WtCal &w, float *x, float *y) {
  int n = w.n > MAXP ? MAXP : w.n;
  for (int i = 0; i < n; i++) {
    x[i] = logf(w.r[i]);
    y[i] = invT(w.t[i] / 10.0f);
  }
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0 && x[j] < x[j - 1]; j--) {
      float a = x[j]; x[j] = x[j - 1]; x[j - 1] = a;
      float b = y[j]; y[j] = y[j - 1]; y[j - 1] = b;
    }
  return n;
}

// 抵抗 → 温度（℃）
inline float temp(const WtCal &w, float r) {
  if (r < 0.5f) r = 0.5f;
  float lr = logf(r), y;
  float x[MAXP], yy[MAXP];
  int n = sorted(w, x, yy);
  if (n >= 2) {
    int i = 0;
    while (i < n - 2 && lr > x[i + 1]) i++;
    float dx = x[i + 1] - x[i];
    y = dx != 0 ? yy[i] + (yy[i + 1] - yy[i]) * (lr - x[i]) / dx : yy[i];
  } else {
    bool gauge = w.pu < 500;  // 引き上げが小さい＝メーター用（数十〜数百Ω）のセンサー
    float B = gauge ? 4500.0f : 3500.0f;
    float r0, t0;
    if (n == 1) { r0 = w.r[0]; t0 = w.t[0] / 10.0f; }
    else if (gauge) { r0 = 200.0f; t0 = 50.0f; }
    else { r0 = 2450.0f; t0 = 20.0f; }
    y = invT(t0) + (lr - logf(r0)) / B;
  }
  if (y < 1.0f / 600.0f) y = 1.0f / 600.0f;
  float c = 1.0f / y - 273.15f;
  if (c < -40.0f) c = -40.0f;
  if (c > 200.0f) c = 200.0f;
  return c;
}

// 校正の点を足す（同じくらいの温度 ±2℃ の点は置きかえ。6 つあふれたら一番近い温度の点と置きかえ）
// 0 OK、1 前の点と抵抗がほとんど同じ、2 温度と抵抗の並びがおかしい
inline int add(WtCal &w, float r, int16_t tx10) {
  WtCal b = w;
  int k = -1;
  for (int i = 0; i < b.n; i++) {
    int d = b.t[i] - tx10;
    if (d < 0) d = -d;
    if (d <= 20) { k = i; break; }
  }
  if (k < 0) {
    if (b.n < MAXP) k = b.n++;
    else {
      int best = 0, bd = 1 << 30;
      for (int i = 0; i < b.n; i++) {
        int d = b.t[i] - tx10;
        if (d < 0) d = -d;
        if (d < bd) { bd = d; best = i; }
      }
      k = best;
    }
  }
  b.r[k] = r;
  b.t[k] = tx10;
  for (int i = 0; i < b.n; i++)
    for (int j = i + 1; j < b.n; j++)
      if (fabsf(logf(b.r[i]) - logf(b.r[j])) < 0.02f) return 1;
  float x[MAXP], y[MAXP];
  int n = sorted(b, x, y), sg = 0;
  for (int i = 1; i < n; i++) {
    float d = y[i] - y[i - 1];
    int s = d > 0 ? 1 : (d < 0 ? -1 : 0);
    if (s == 0) return 2;
    if (!sg) sg = s;
    else if (s != sg) return 2;
  }
  w = b;
  return 0;
}
}  // namespace wtemp
