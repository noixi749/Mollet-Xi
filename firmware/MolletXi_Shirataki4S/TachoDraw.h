// 車内のタコ（1.3インチ OLED・128×64・白黒）の絵を作る。Arduino に頼らない作り（パソコンでも試せる）
//
// 画面（上から）
//   ・回転のバー（0〜full rpm）：32 コマ。右へ行くほど背が高い。光らせる回転（shift）から上は、
//     消えている時も枠だけ出す（そこがレッドゾーン）
//   ・バーの下に 1000rpm ごとの数字（1・2・3…）
//   ・大きい数字（7 セグ）：今の回転。50rpm ごとに丸める
//   光らせる回転を超えたら画面ごと白黒が入れかわって点滅する（これは送る方でやる。ここでは描かない）
#pragma once
#include <stdint.h>
#include <string.h>

namespace tdraw {

static const int W = 128, H = 64, PAGES = 8;
typedef uint8_t Frame[PAGES][W];  // 1 バイト＝縦 8 点（下の点が上のビット）。SH1106 にそのまま送れる形

inline void px(Frame &f, int x, int y) {
  if (x < 0 || x >= W || y < 0 || y >= H) return;
  f[y >> 3][x] |= (uint8_t)(1 << (y & 7));
}
inline void rect(Frame &f, int x, int y, int w, int h) {  // 塗る
  for (int j = y; j < y + h; j++)
    for (int i = x; i < x + w; i++) px(f, i, j);
}
inline void box(Frame &f, int x, int y, int w, int h) {  // 枠だけ
  for (int i = x; i < x + w; i++) { px(f, i, y); px(f, i, y + h - 1); }
  for (int j = y; j < y + h; j++) { px(f, x, j); px(f, x + w - 1, j); }
}

// 小さい数字（3×5）
static const uint8_t SMALL[10][5] = {
    {7, 5, 5, 5, 7}, {2, 6, 2, 2, 7}, {7, 1, 7, 4, 7}, {7, 1, 7, 1, 7}, {5, 5, 7, 1, 1},
    {7, 4, 7, 1, 7}, {7, 4, 7, 5, 7}, {7, 1, 1, 1, 1}, {7, 5, 7, 5, 7}, {7, 5, 7, 1, 7},
};
inline void small(Frame &f, int x, int y, int d) {
  for (int r = 0; r < 5; r++)
    for (int c = 0; c < 3; c++)
      if (SMALL[d][r] & (4 >> c)) px(f, x + c, y + r);
}

// 大きい数字（7 セグ）。w×h の箱に、太さ t で描く。棒の両端はとがらせる（電卓の数字の形）
//   a
//  f b
//   g
//  e c
//   d
static const uint8_t SEG[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};  // bit0=a … bit6=g
inline int tip(int k, int t) { int d = 2 * k - (t - 1); return (d < 0 ? -d : d) / 2; }
inline void hseg(Frame &f, int x, int cy, int len, int t) {  // 横の棒（x から len 点、cy が太さの真ん中）
  for (int k = 0; k < t; k++) { int d = tip(k, t); rect(f, x + d, cy - t / 2 + k, len - 2 * d, 1); }
}
inline void vseg(Frame &f, int cx, int y, int len, int t) {  // 縦の棒
  for (int k = 0; k < t; k++) { int d = tip(k, t); rect(f, cx - t / 2 + k, y + d, 1, len - 2 * d); }
}
inline void big(Frame &f, int x, int y, int w, int h, int t, int d) {
  uint8_t s = SEG[d];
  int xl = x + t / 2, xr = x + w - t / 2;          // 縦の棒の真ん中
  int yt = y + t / 2, ym = y + h / 2, yb = y + h - t / 2;  // 横の棒の真ん中
  int hl = xr - xl - 2, v1 = ym - yt - 2, v2 = yb - ym - 2;  // つなぎ目に 1 点のすき間
  if (s & 0x01) hseg(f, xl + 1, yt, hl, t);  // a
  if (s & 0x40) hseg(f, xl + 1, ym, hl, t);  // g
  if (s & 0x08) hseg(f, xl + 1, yb, hl, t);  // d
  if (s & 0x20) vseg(f, xl, yt + 1, v1, t);  // f
  if (s & 0x02) vseg(f, xr, yt + 1, v1, t);  // b
  if (s & 0x10) vseg(f, xl, ym + 1, v2, t);  // e
  if (s & 0x04) vseg(f, xr, ym + 1, v2, t);  // c
}

// バーの目いっぱい：リミッターより少し上の、きりのいい 1000rpm（6000〜10000）
inline int fullScale(int lim) {
  int f = ((lim + 500 + 999) / 1000) * 1000;
  if (f < 6000) f = 6000;
  if (f > 10000) f = 10000;
  return f;
}

static const int SEGS = 32;   // バーのコマの数
static const int BAR_H = 12;  // いちばん高いコマ
static const int DIG_Y = 22, DIG_W = 26, DIG_H = 42, DIG_T = 6, DIG_GAP = 6;

// 1 枚描く。rpm＝バーに使う回転、shown＝数字に出す回転（丸めたもの）、shift＝光らせる回転
inline void render(Frame &f, int rpm, int shown, int shift, int full) {
  memset(f, 0, sizeof(Frame));
  // バー
  int cw = W / SEGS;  // 4 点（3 点のコマ＋1 点のすき間）
  for (int i = 0; i < SEGS; i++) {
    int from = (long)full * i / SEGS;                // このコマの始まりの回転
    int h = 5 + (BAR_H - 5) * i / (SEGS - 1);        // 右へ行くほど背が高い
    int x = i * cw, y = BAR_H - h;
    bool on = rpm > from + full / SEGS / 2;          // コマの半分を超えたら点ける
    bool red = from + full / SEGS > shift;           // レッドゾーンのコマ
    if (on) rect(f, x, y, cw - 1, h);
    else if (red) box(f, x, y, cw - 1, h);
    else rect(f, x, BAR_H - 1, cw - 1, 1);           // 消えているコマは下の線だけ
  }
  // 1000rpm ごとの数字
  for (int k = 1; k * 1000 < full; k++) {
    int x = (long)W * k * 1000 / full;
    if (k >= 10) continue;
    small(f, x - 1, BAR_H + 2, k);
  }
  // 大きい数字（右詰め、頭の 0 は出さない）
  if (shown < 0) shown = 0;
  if (shown > 9999) shown = 9999;
  int total = 4 * DIG_W + 3 * DIG_GAP;
  int x0 = (W - total) / 2;
  int dg[4] = {shown / 1000, shown / 100 % 10, shown / 10 % 10, shown % 10};
  bool lead = true;
  for (int i = 0; i < 4; i++) {
    if (lead && dg[i] == 0 && i < 3) continue;
    lead = false;
    big(f, x0 + i * (DIG_W + DIG_GAP), DIG_Y, DIG_W, DIG_H, DIG_T, dg[i]);
  }
}

// 数字に出す回転：なめらかにしてから 50rpm ごとに丸める（下の桁がちらつかないように）
struct Smooth {
  float v = 0;
  int shown = 0;
  int step(int rpm) {
    if (rpm <= 0) { v = 0; shown = 0; return 0; }
    if (v <= 0) v = rpm;
    v += (rpm - v) * 0.5f;
    if (v > shown + 35 || v < shown - 35) shown = ((int)(v + 25) / 50) * 50;  // 50 の境目でばたつかないように
    return shown;
  }
};

}  // namespace tdraw
