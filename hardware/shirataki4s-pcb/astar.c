// 2 層の格子で A*（8 方向・曲がりに罰・層替えはビア）
// state = ((layer*ny + y)*nx + x)*8 + dir   dir = 0..7（来た向き）
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};

typedef struct { int32_t f; int32_t s; } Item;
static Item *heap; static int hn, hcap;
static void push(int32_t f, int32_t s) {
  if (hn == hcap) { hcap = hcap ? hcap * 2 : 1 << 16; heap = realloc(heap, sizeof(Item) * hcap); }
  int i = hn++;
  while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= f) break; heap[i] = heap[p]; i = p; }
  heap[i].f = f; heap[i].s = s;
}
static Item pop(void) {
  Item top = heap[0], last = heap[--hn];
  int i = 0;
  for (;;) {
    int c = 2 * i + 1; if (c >= hn) break;
    if (c + 1 < hn && heap[c + 1].f < heap[c].f) c++;
    if (heap[c].f >= last.f) break;
    heap[i] = heap[c]; i = c;
  }
  heap[i] = last; return top;
}

// free_: [2][ny][nx] 線の中心が通ってよい
// viaok: [ny][nx] ビアを置いてよい
// src, dst: [2][ny][nx]
// cost: 直進 10・斜め 14、layer_mul[2]（%）、via_cost、turn_cost（45° ごと）
// 戻り値：経路の長さ（out に layer,x,y を 3 つずつ、dst 側から）。見つからなければ -1
int astar(int nx, int ny, const uint8_t *free_, const uint8_t *viaok, const uint8_t *src, const uint8_t *dst,
          int bx0, int by0, int bx1, int by1, const int *layer_mul, int via_cost, int turn_cost, int max_expand,
          int32_t *out, int out_max) {
  long N = (long)2 * nx * ny * 8;
  int32_t *g = malloc(sizeof(int32_t) * N);
  int32_t *par = malloc(sizeof(int32_t) * N);
  if (!g || !par) return -2;
  for (long i = 0; i < N; i++) g[i] = 0x7fffffff;
  hn = 0;
#define H(x, y) ({ int ddx = (x) < bx0 ? bx0 - (x) : ((x) > bx1 ? (x) - bx1 : 0); \
                   int ddy = (y) < by0 ? by0 - (y) : ((y) > by1 ? (y) - by1 : 0); \
                   int mn = ddx < ddy ? ddx : ddy, mx = ddx < ddy ? ddy : ddx; 10 * (mx - mn) + 14 * mn; })
  for (int l = 0; l < 2; l++)
    for (int y = 0; y < ny; y++)
      for (int x = 0; x < nx; x++) {
        long c = ((long)l * ny + y) * nx + x;
        if (!src[c]) continue;
        for (int d = 0; d < 8; d++) {
          long s = c * 8 + d; g[s] = 0; par[s] = -1; push(H(x, y), (int32_t)s);
        }
      }
  int found = -1, expand = 0;
  while (hn > 0) {
    Item it = pop();
    int32_t s = it.s;
    int d = s % 8; long c = s / 8;
    int x = c % nx, y = (c / nx) % ny, l = c / ((long)nx * ny);
    int32_t gs = g[s];
    if (it.f - H(x, y) > gs) continue;  // 古い
    if (dst[c]) { found = s; break; }
    if (++expand > max_expand) break;
    // 8 方向
    for (int nd = 0; nd < 8; nd++) {
      int x2 = x + DX[nd], y2 = y + DY[nd];
      if (x2 < 0 || y2 < 0 || x2 >= nx || y2 >= ny) continue;
      long c2 = ((long)l * ny + y2) * nx + x2;
      if (!free_[c2]) continue;
      if (nd & 1) {  // 斜めは角を切らない
        if (!free_[((long)l * ny + y) * nx + x2] || !free_[((long)l * ny + y2) * nx + x]) continue;
      }
      int step = (nd & 1) ? 14 : 10;
      step = step * layer_mul[l] / 100;
      int turn = (nd - d + 8) % 8; if (turn > 4) turn = 8 - turn;
      if (par[s] == -1) turn = 0;
      if (turn > 2) continue;  // 90° より急には曲がらない
      int32_t ng = gs + step + turn * turn_cost;
      long s2 = c2 * 8 + nd;
      if (ng < g[s2]) { g[s2] = ng; par[s2] = s; push(ng + H(x2, y2), (int32_t)s2); }
    }
    // ビア
    if (viaok[(long)y * nx + x]) {
      long c2 = ((long)(1 - l) * ny + y) * nx + x;
      if (free_[c2]) {
        long s2 = c2 * 8 + d;
        int32_t ng = gs + via_cost;
        if (ng < g[s2]) { g[s2] = ng; par[s2] = s; push(ng + H(x, y), (int32_t)s2); }
      }
    }
  }
  int n = -1;
  if (found >= 0) {
    n = 0;
    for (int32_t s = found; s != -1; s = par[s]) {
      if (n >= out_max) { n = -3; break; }
      long c = s / 8;
      out[3 * n] = c / ((long)nx * ny); out[3 * n + 1] = c % nx; out[3 * n + 2] = (c / nx) % ny; n++;
    }
  }
  free(g); free(par);
  return n;
}
