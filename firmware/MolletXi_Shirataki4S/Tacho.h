// 車内のタコ（1.3インチ OLED・SH1106・128×64・I2C）。つないでいなくても点火は今までどおり動く
//
// つなぎ方（OLED の足 → ESP32）
//   OLED の足の並びは左から「VDD・GND・SCK・SDA」。0.96インチのよくある物（GND・VCC）と VDD と GND が逆なので注意
//   VDD → 3V3（5V にしない）   GND → GND   SCK → D22   SDA → D21
//   線は 50cm くらいまで。長くすると字が化けたり、止まったりする
//
// 点火（割り込み）と loop には手を出さない：画面は別のタスク（コア 0）で描いて送る。
// 画面が外れても、線が抜けても、2 秒ごとに探し直すだけ。
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include "TachoDraw.h"

struct OledCfg {
  uint8_t flip = 0;    // 1＝上下さかさ（足が下に来る付け方）
  uint8_t chip = 0;    // 0＝SH1106（1.3インチ）、1＝SSD1306（0.96インチなど）
  uint8_t bri = 207;   // 明るさ 1〜255
  uint8_t pad = 0;
  uint16_t shift = 0;  // 点滅させる回転。0＝リミッターの 300rpm 手前
};

namespace tacho {
static const int PIN_SDA = 21, PIN_SCL = 22;
static volatile uint32_t rpm = 0;    // loop の update() から入れる
static volatile uint16_t lim = 7200;
static volatile bool cut = false;
static volatile bool reinit = false;  // 設定を変えた時、画面を起こし直す
static volatile uint8_t addr = 0;     // 見つかった I2C の番地（0＝見つかっていない）
static OledCfg ocfg;

static tdraw::Frame fb, sent;
static bool sentOk[tdraw::PAGES];

static bool cmds(const uint8_t *c, size_t n) {
  Wire.beginTransmission(addr);
  Wire.write((uint8_t)0x00);  // 0x00＝命令が続く
  Wire.write(c, n);
  return Wire.endTransmission() == 0;
}
static bool cmd1(uint8_t c) { return cmds(&c, 1); }

static bool initPanel() {
  uint8_t seg = ocfg.flip ? 0xA0 : 0xA1, com = ocfg.flip ? 0xC0 : 0xC8;
  uint8_t bri = ocfg.bri ? ocfg.bri : 1;
  bool ok;
  if (ocfg.chip == 1) {  // SSD1306
    const uint8_t s[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x02, seg, com,
                         0xDA, 0x12, 0x81, bri, 0xD9, 0xF1, 0xDB, 0x40, 0x2E, 0xA4, 0xA6};
    ok = cmds(s, sizeof(s));
  } else {  // SH1106
    const uint8_t s[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0xAD, 0x8B, seg, com,
                         0xDA, 0x12, 0x81, bri, 0xD9, 0x22, 0xDB, 0x35, 0x32, 0xA4, 0xA6};
    ok = cmds(s, sizeof(s));
  }
  memset(sentOk, 0, sizeof(sentOk));
  return ok;
}
static bool sendPage(int p) {
  uint8_t col = ocfg.chip == 1 ? 0 : 2;  // SH1106 は 132 列のうち 2〜129 列目が見えている
  uint8_t c[3] = {(uint8_t)(0xB0 | p), (uint8_t)(0x10 | (col >> 4)), (uint8_t)(col & 0x0F)};
  if (!cmds(c, 3)) return false;
  for (int i = 0; i < tdraw::W; i += 32) {  // Wire の入れ物（128 バイト）に収まるように分けて送る
    Wire.beginTransmission(addr);
    Wire.write((uint8_t)0x40);  // 0x40＝絵が続く
    Wire.write(&fb[p][i], 32);
    if (Wire.endTransmission() != 0) return false;
  }
  memcpy(sent[p], fb[p], tdraw::W);
  sentOk[p] = true;
  return true;
}
static bool sendFrame() {  // 変わったページ（縦 8 点の帯）だけ送る
  for (int p = 0; p < tdraw::PAGES; p++)
    if (!sentOk[p] || memcmp(sent[p], fb[p], tdraw::W))
      if (!sendPage(p)) return false;
  return true;
}
static uint8_t probe() {
  static const uint8_t cand[2] = {0x3C, 0x3D};
  for (int i = 0; i < 2; i++) {
    Wire.beginTransmission(cand[i]);
    if (Wire.endTransmission() == 0) return cand[i];
  }
  return 0;
}
static int shiftRpm() { return ocfg.shift ? ocfg.shift : (int)lim - 300; }

static void task(void *) {
  tdraw::Smooth sm;
  bool inv = false;
  for (;;) {
    if (!addr || reinit) {
      reinit = false;
      addr = probe();
      if (!addr || !initPanel()) { addr = 0; vTaskDelay(pdMS_TO_TICKS(2000)); continue; }
      inv = false;
      // 起きた合図：バーを端まで振って戻す（約 0.5 秒）
      int full = tdraw::fullScale(lim);
      bool ok = true;
      for (int i = 0; i <= 20 && ok; i++) {
        int r = full * (i <= 10 ? i : 20 - i) / 10;
        tdraw::render(fb, r, 0, shiftRpm(), full);
        ok = sendFrame();
        if (ok && i == 0) ok = cmd1(0xAF);  // 最初の絵を送ってから表示 ON
        vTaskDelay(pdMS_TO_TICKS(15));
      }
      if (!ok) { addr = 0; continue; }
    }
    int r = (int)rpm;
    int full = tdraw::fullScale(lim);
    int shift = shiftRpm();
    int shown = sm.step(r);
    tdraw::render(fb, (int)sm.v, shown, shift, full);
    bool ok = sendFrame();
    bool want = (r >= shift || cut) && ((millis() / 90) & 1);  // 点滅させる回転を超えたら、白黒を入れかえて点滅
    if (ok && want != inv) { ok = cmd1(want ? 0xA7 : 0xA6); inv = want; }
    if (!ok) { addr = 0; continue; }
    vTaskDelay(pdMS_TO_TICKS(30));
  }
}

static void begin(const OledCfg &c) {
  ocfg = c;
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.setTimeOut(20);
  xTaskCreatePinnedToCore(task, "tacho", 4096, nullptr, 1, nullptr, 0);
}
static void apply(const OledCfg &c) {
  ocfg = c;
  reinit = true;
}
}  // namespace tacho
