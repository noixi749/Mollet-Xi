/*
  Mollet Xi  SHIRATAKI 4スト（L500V の点火をマップで決める）   MolletXi_Shirataki4S  1.4
  ----------------------------------------------------------------------
  役目：デスビのピックアップを読んで、回転×負圧のマップ（12×8）の進角で火を飛ばす。
        スマホ（アプリ「SHIRATAKI 4スト」・Bluetooth）で、今どのマスを走っているかを見ながら
        マップの数字を書きかえられる（1 マスずつ・まとめて・マップ全体の上げ下げ）。
        書きかえはすぐ効く。エンジンが止まった時に自動で覚える。
        水温（純正の水温センサー）もアプリに出す。温度はお湯と温度計で校正する。
        車内のタコ（1.3インチ OLED・SH1106）をつなげば、回転のバーと大きい数字を出す（無くても動く）。

  先にやること（車の方）
    ・デスビの遠心進角を止める（おもりが動かないように固定）。負圧進角のホースは外してふさぐ
    ・純正に戻せる 3 極のスイッチ（ピックアップ 2 本・コイルの −）を付ける
    ・最初は「固定」モード 10° にして、タイミングライトで合わせる（アプリの「位置合わせ」）

  安全のための決まり
    ・パルスが 0.5 秒来なければコイルを切る（キー ON で止まっている時にコイルを焼かない）
    ・コイルに流すのは最大 10ms。それ以上は必ず切る
    ・回転が低い間（クランキング）は先回りしない。パルスのあとで飛ばす（ケッチンしにくい）
    ・リミッター（初めは 7200rpm）を超えたら火を飛ばさない
    ・マップの数字は 0〜45°。負圧センサーが無い時は「全開（100kPa）」の列を使う
    ・保存（フラッシュに書く）はエンジンが止まっている時だけ

  配線（ESP32 DevKit 30ピン ESP32-WROOM-32。SHIRATAKI 基板は J1・D5・C4・J6（MP1584 を 5.0V）・ESP32 のヘッダだけ載せる）
    D27 (GPIO27) … ピックアップ（LM393 で波を整えた物）。LM393 の 1番 → D27、4.7kΩ で 3V3 へ
    D25 (GPIO25) … コイル。2SC1815 → 2SA1015 → ISL9V3040 のゲート（D25 が HIGH でコイルに電気が流れる）
    D34 (GPIO34) … 負圧。センサーの出力 → 2.2kΩ → D34、D34 → 4.7kΩ → GND
                   MPX4250AP（1番 出力・2番 GND・3番 5V）、トヨタ型の 3 ピン（PIM 出力・E2 GND・VC 5V）、
                   スズキ型の 3 ピン（出力・GND・5V）のどれか。アプリの設定（MST）で選ぶ
    D35 (GPIO35) … 電池の電圧。IG 12V → 100kΩ → D35 → 22kΩ → GND（D35 と GND の間に 0.1µF）
    D32 (GPIO32) … 水温。3V3 → 100Ω（1/4W）→ 水温センサーの線、センサーの線 → 10kΩ → D32、D32 → 0.1µF → GND
                   （センサーが数kΩの物なら 100Ω の代わりに 1kΩ。アプリの「引き上げ抵抗」も合わせる）
    D21 (GPIO21) … タコの OLED の SDA   D22 (GPIO22) … タコの OLED の SCK（VDD → 3V3、GND → GND。Tacho.h の先頭）
    D2  (GPIO2)  … 基板の青い LED（点きっぱなし＝回っている、ゆっくり点滅＝待ち、速い点滅＝リミッター）
    VIN / GND    … SHIRATAKI 基板の MP1584（5.0V）

  Arduino IDE の設定（ツール）
    ボード：esp32 → ESP32 Dev Module
    Partition Scheme：Huge APP (3MB No OTA/1MB SPIFFS)（BLE が大きいので）
    ライブラリ：いらない
  シリアルモニタ：115200bps、改行は「LF」。help で一覧。机の上では test 3000 で 3000rpm のつもりのパルスを出せる
*/
#include <Arduino.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include "soc/gpio_reg.h"

// 点火の決まりは割り込み（IRAM）の中に埋め込む（別の場所に置くとリンクでこける）
#define IGN_IRAM inline __attribute__((always_inline))
#include "IgnCore.h"
#include "WaterTemp.h"
#include "Tacho.h"

#define FW_VER "1.4.0"
#define BLE_NAME "SHIRATAKI-4S"
#define SVC_UUID "5a1e0001-7c4b-4d2a-9e51-736869726174"
#define CMD_UUID "5a1e0002-7c4b-4d2a-9e51-736869726174"
#define STA_UUID "5a1e0003-7c4b-4d2a-9e51-736869726174"

static const int PIN_PICK = 27;
static const int PIN_COIL = 25;
static const int PIN_MAP = 34;
static const int PIN_BATT = 35;
static const int PIN_LED = 2;
static const int PIN_WT = 32;

static const uint32_t STALL_US = 500000;  // これだけパルスが来なければ止まっている

// ---- マップ（回転 12 × 負圧 8）。値は 0.5° 単位（0〜90 ＝ 0〜45°） ----
static const uint16_t RAX[12] = {600, 800, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7500};
static const uint8_t KAX[8] = {25, 35, 45, 55, 65, 75, 85, 100};
static uint8_t MAPH[12][8];

static void defaultMap() {
  static const float wot[12] = {10, 10, 10, 14, 18, 21, 24, 26, 27, 28, 28, 28};
  static const float vac[8] = {15, 15, 15, 12, 8, 4, 0, 0};
  for (int r = 0; r < 12; r++) {
    float f = RAX[r] <= 1000 ? 0.0f : (RAX[r] < 2000 ? 0.5f : 1.0f);
    for (int l = 0; l < 8; l++) {
      float d = wot[r] + vac[l] * f;
      if (d > 42) d = 42;
      MAPH[r][l] = (uint8_t)lroundf(d * 2.0f);
    }
  }
}

// ---- 設定 ----
struct Cfg {
  int16_t trig = 100;   // パルスの角度（上死点前 0.1°）
  uint16_t dw = 2500;   // 14V の時のドエル（µs）
  uint16_t lim = 7200;  // リミッター（rpm）
  uint8_t mode = 1;     // 0 マップ 1 固定（初めは位置合わせ用に固定） 2 パルスの所
  int16_t fix = 100;    // 固定の進角（0.1°）
  uint16_t cr = 500;    // これより下はクランキング扱い
  uint8_t edge = 0;     // 0 立ち下がり 1 立ち上がり
  int16_t ofs = 0;      // 負圧の補正（0.1kPa）
  int16_t trim = 0;     // マップ全体の上げ下げ（0.1°、±10°）。マップの時だけ効く
} cfg;

static OledCfg oled;  // 車内のタコの設定

static Preferences prefs;
static bool dirty = false;
static IgnCore ign;
static hw_timer_t *tmr = nullptr;

// ---- 割り込み ----
static inline __attribute__((always_inline)) void setCoil(bool on) {
  if (on) REG_WRITE(GPIO_OUT_W1TS_REG, (1UL << PIN_COIL));
  else REG_WRITE(GPIO_OUT_W1TC_REG, (1UL << PIN_COIL));
}
static inline __attribute__((always_inline)) void armAlarm() {
  uint64_t a = ign.nextAlarm();
  if (a) timerAlarm(tmr, a, false, 0);
}
static void IRAM_ATTR onPick() {
  uint64_t now = timerRead(tmr);
  ign.onPulse(now);
  setCoil(ign.coil);
  armAlarm();
}
static void IRAM_ATTR onTimerIsr() {
  uint64_t now = timerRead(tmr);
  ign.process(now);
  setCoil(ign.coil);
  armAlarm();
}
static void attachPick() {
  detachInterrupt(digitalPinToInterrupt(PIN_PICK));
  attachInterrupt(digitalPinToInterrupt(PIN_PICK), onPick, cfg.edge ? RISING : FALLING);
}

// ---- 今の値 ----
static uint32_t rpmNow = 0, rpmMax = 0;
static float mvMap = 0, mvBatt = 0;
static bool mapOk = false;
static float kpaNow = 100;
static int32_t advNow = 100;  // 0.1°
static uint32_t dwNow = 2500;
static bool cutNow = false;
static uint32_t stopSince = 0;
static uint32_t testRpm = 0;   // 机の上の試し（シリアルの test）
static uint64_t testNext = 0;

// ---- 水温 ----
static WtCal wt;
static float mvWt = 3300, rawWt = 4095;
static bool wtOk = false;
static float wtR = -1, wtC = 0;
static void wtUpdate() {
  wtR = rawWt > 4060 ? -1.0f : wtemp::ohms(mvWt, wt.pu);  // 振り切れ＝線が切れている
  wtOk = wtR > 0;
  if (wtOk) wtC = wtemp::temp(wt, wtR);
}

// 負圧センサーの種類（設定とは別に覚える）0 MPX4250AP、1 トヨタ型（89420 の 1 気圧用）、2 スズキ型
static uint8_t mst = 0;
static float rawKpa(float mv) {  // D34 は 0.681 倍
  float vout = mv / (4.7f / (2.2f + 4.7f));
  if (mst == 1) return (vout - 600.0f) / 30.0f;  // トヨタ型：Vout = 0.6V + 0.03V × kPa（20kPa 1.2V・100kPa 3.6V）
  if (mst == 2) return vout / 39.5f;             // スズキ型：Vout = 0.0395V × kPa（大気 4.0V・負圧 80kPa で 0.84V）
  return (vout / 5000.0f + 0.04f) / 0.004f;      // MPX4250AP：Vout = 5V × (0.004 × kPa − 0.04)
}

static void seg(const float *ax, int n, float v, int &i, float &f) {
  if (v <= ax[0]) { i = 0; f = 0; return; }
  if (v >= ax[n - 1]) { i = n - 2; f = 1; return; }
  i = 0;
  while (i < n - 2 && v > ax[i + 1]) i++;
  f = (v - ax[i]) / (ax[i + 1] - ax[i]);
}
static float RAXF[12], KAXF[8];
static float mapAdv(float rpm, float kpa) {  // マップの間をなめらかにつなぐ（°）
  int i, j;
  float fr, fl;
  seg(RAXF, 12, rpm, i, fr);
  seg(KAXF, 8, kpa, j, fl);
  float a = MAPH[i][j] * (1 - fl) + MAPH[i][j + 1] * fl;
  float b = MAPH[i + 1][j] * (1 - fl) + MAPH[i + 1][j + 1] * fl;
  return (a * (1 - fr) + b * fr) * 0.5f;
}

static void update() {
  uint64_t now = timerRead(tmr);
  // 止まっていたらコイルを切る
  noInterrupts();
  if (ign.pulses > 0 && now - ign.tLast > STALL_US) { ign.stop(); setCoil(false); }
  if (ign.coil && now - ign.coilOnAt > IgnCore::MAX_DWELL_US + 2000) { ign.stop(); setCoil(false); }  // 念のため
  uint32_t per = ign.period;
  uint32_t pul = ign.pulses;
  interrupts();
  rpmNow = (per && pul >= 2) ? 40000000UL / per : 0;
  if (rpmNow > rpmMax) rpmMax = rpmNow;

  float k = mapOk ? rawKpa(mvMap) + cfg.ofs / 10.0f : 100.0f;
  if (k < 10) k = 10;
  if (k > 110) k = 110;
  kpaNow = k;

  float a;
  if (cfg.mode == 0) a = mapAdv(rpmNow, mapOk ? kpaNow : 100.0f) + cfg.trim / 10.0f;
  else if (cfg.mode == 1) a = cfg.fix / 10.0f;
  else a = cfg.trig / 10.0f;
  if (a < 0) a = 0;
  if (a > 45) a = 45;
  advNow = lroundf(a * 10);

  // ドエル：電圧が低いほど長く（14V で設定どおり）
  float v = mvBatt * (122.0f / 22.0f) / 1000.0f;
  float sc = (v > 6.0f) ? 14.0f / v : 1.17f;
  if (sc < 0.8f) sc = 0.8f;
  if (sc > 2.0f) sc = 2.0f;
  uint32_t dw = (uint32_t)(cfg.dw * sc);
  if (per && dw > per * 6 / 10) dw = per * 6 / 10;  // 高回転：間隔の 6 割まで
  if (dw < 800) dw = 800;
  dwNow = dw;

  if (!cutNow && rpmNow > cfg.lim) cutNow = true;
  else if (cutNow && rpmNow < (uint32_t)cfg.lim - 150) cutNow = false;

  ign.advX10 = advNow;
  ign.trigX10 = cfg.trig;
  ign.dwellUs = dwNow;
  ign.crankRpm = cfg.cr;
  ign.cut = cutNow;

  tacho::rpm = rpmNow;  // 車内のタコへ（画面は別のタスクで描く）
  tacho::lim = cfg.lim;
  tacho::cut = cutNow;
}

// ---- 保存 ----
static void loadAll() {
  prefs.begin("s4s", false);
  if (prefs.getBytesLength("map") == sizeof(MAPH)) prefs.getBytes("map", MAPH, sizeof(MAPH));
  else defaultMap();
  if (prefs.getBytesLength("cfg") == sizeof(Cfg)) prefs.getBytes("cfg", &cfg, sizeof(Cfg));
  for (int r = 0; r < 12; r++)
    for (int l = 0; l < 8; l++)
      if (MAPH[r][l] > 90) MAPH[r][l] = 90;
  if (cfg.mode > 2) cfg.mode = 1;
  if (cfg.trim < -100 || cfg.trim > 100) cfg.trim = 0;
  mst = prefs.getUChar("mst", 0);
  if (mst > 2) mst = 0;
  // 水温の校正は別に覚える（設定の形が変わっても消えないように）
  if (prefs.getBytesLength("wt") == sizeof(WtCal)) prefs.getBytes("wt", &wt, sizeof(WtCal));
  if (wt.pu < 10 || wt.pu > 20000) wt.pu = 100;
  if (wt.n > wtemp::MAXP) wt.n = 0;
  if (prefs.getBytesLength("oled") == sizeof(OledCfg)) prefs.getBytes("oled", &oled, sizeof(OledCfg));
  if (oled.flip > 1) oled.flip = 0;
  if (oled.chip > 1) oled.chip = 0;
  if (oled.shift && (oled.shift < 2000 || oled.shift > 9900)) oled.shift = 0;
  for (int i = 0; i < wt.n; i++)
    if (!(wt.r[i] > 0.5f && wt.r[i] < 1e6f) || wt.t[i] < -400 || wt.t[i] > 1500) { wt.n = 0; break; }
}
static void saveAll() {
  prefs.putBytes("map", MAPH, sizeof(MAPH));
  prefs.putBytes("cfg", &cfg, sizeof(Cfg));
  prefs.putBytes("wt", &wt, sizeof(WtCal));
  prefs.putUChar("mst", mst);
  prefs.putBytes("oled", &oled, sizeof(OledCfg));
  dirty = false;
}

// ---- BLE ----
static BLEServer *server = nullptr;
static BLECharacteristic *chCmd = nullptr, *chSta = nullptr;
static volatile bool connected = false, newConn = false;
static portMUX_TYPE qMux = portMUX_INITIALIZER_UNLOCKED;
static char qBuf[8][200];
static volatile uint8_t qHead = 0, qTail = 0;
static uint16_t rowsToSend = 0;  // 送るマップの行（ビット）
static bool sendMapEnd = false;
static bool wtToSend = false;    // 水温の校正を送る

static void notifyStr(const String &s) {
  if (!connected || !chSta) return;
  chSta->setValue(s);
  chSta->notify();
}
static String cfgJson() {
  String s = "{\"t\":\"cfg\",\"ver\":\"" FW_VER "\"";
  s += ",\"trig\":" + String(cfg.trig) + ",\"dw\":" + String(cfg.dw) + ",\"lim\":" + String(cfg.lim);
  s += ",\"mode\":" + String(cfg.mode) + ",\"fix\":" + String(cfg.fix) + ",\"cr\":" + String(cfg.cr);
  s += ",\"edge\":" + String(cfg.edge) + ",\"ofs\":" + String(cfg.ofs) + ",\"trim\":" + String(cfg.trim);
  s += ",\"wpu\":" + String(wt.pu) + ",\"wn\":" + String(wt.n) + ",\"mst\":" + String(mst);
  s += ",\"dirty\":" + String(dirty ? 1 : 0) + "}";
  return s;
}
static String rowJson(int r) {
  String s = "{\"t\":\"row\",\"i\":" + String(r) + ",\"v\":[";
  for (int l = 0; l < 8; l++) { if (l) s += ","; s += String(MAPH[r][l]); }
  return s + "]}";
}
static String wtJson() {  // 水温の校正：引き上げ抵抗と点 [抵抗Ω, 0.1℃]
  String s = "{\"t\":\"wt\",\"pu\":" + String(wt.pu) + ",\"p\":[";
  for (int i = 0; i < wt.n; i++) {
    if (i) s += ",";
    s += "[" + String(wt.r[i], 1) + "," + String(wt.t[i]) + "]";
  }
  return s + "]}";
}
static String statusJson() {
  String s = "{\"t\":\"s\",\"r\":" + String(rpmNow) + ",\"k\":" + String(lroundf(kpaNow * 10));
  s += ",\"a\":" + String(advNow) + ",\"v\":" + String(lroundf(mvBatt * (122.0f / 22.0f)));
  s += ",\"m\":" + String(cfg.mode) + ",\"c\":" + String(cutNow ? 1 : 0) + ",\"ms\":" + String(mapOk ? 1 : 0);
  s += ",\"dw\":" + String(dwNow) + ",\"mx\":" + String(rpmMax) + ",\"sp\":" + String(ign.sparks);
  s += ",\"lt\":" + String(ign.lateFires) + ",\"rj\":" + String(ign.rejects) + ",\"d\":" + String(dirty ? 1 : 0);
  s += ",\"wo\":" + String(wtOk ? 1 : 0) + ",\"w\":" + String(wtOk ? lroundf(wtC * 10) : 0) + ",\"wr\":" + String(wtOk ? lroundf(wtR) : 0) + "}";
  return s;
}
static String oledJson() {
  String s = String("{\"t\":\"msg\",\"m\":\"タコ ") + (oled.chip ? "SSD1306" : "SH1106");
  s += tacho::addr ? String(" 0x") + String(tacho::addr, HEX) + " つながっている" : String(" 見つからない（D21・D22 を見て）");
  s += "、向き " + String(oled.flip ? "さかさ" : "ふつう") + "、明るさ " + String(oled.bri);
  s += "、点滅 " + String(oled.shift ? oled.shift : cfg.lim - 300) + "rpm" + (oled.shift ? "" : "（リミッターの300手前）") + "\"}";
  return s;
}
static void msg(const char *m) { notifyStr(String("{\"t\":\"msg\",\"m\":\"") + m + "\"}"); }

class SrvCb : public BLEServerCallbacks {
  void onConnect(BLEServer *) override { connected = true; newConn = true; }
  void onDisconnect(BLEServer *) override { connected = false; }
};
class CmdCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = c->getValue();
    portENTER_CRITICAL(&qMux);
    uint8_t nh = (qHead + 1) & 7;
    if (nh != qTail) {
      size_t n = v.length();
      if (n > sizeof(qBuf[0]) - 1) n = sizeof(qBuf[0]) - 1;
      memcpy(qBuf[qHead], v.c_str(), n);
      qBuf[qHead][n] = 0;
      qHead = nh;
    }
    portEXIT_CRITICAL(&qMux);
  }
};
static void bleBegin() {
  BLEDevice::init(BLE_NAME);
  BLEDevice::setMTU(247);
  server = BLEDevice::createServer();
  server->setCallbacks(new SrvCb());
  server->advertiseOnDisconnect(true);
  BLEService *svc = server->createService(SVC_UUID);
  chCmd = svc->createCharacteristic(CMD_UUID, BLECharacteristic::PROPERTY_WRITE);
  chCmd->setCallbacks(new CmdCb());
  chSta = svc->createCharacteristic(STA_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  chSta->addDescriptor(new BLE2902());
  chSta->setValue(String("{}"));
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SVC_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
}

// 命令（アプリからもシリアルからも同じ）
static String runCmd(String s) {
  s.trim();
  int sp = s.indexOf(' ');
  String c = sp < 0 ? s : s.substring(0, sp);
  String a = sp < 0 ? "" : s.substring(sp + 1);
  c.toUpperCase();
  bool stopped = rpmNow == 0;
  if (c == "CFG?") return cfgJson();
  if (c == "MAP?") { rowsToSend = 0xFFF; sendMapEnd = true; return ""; }
  if (c == "SET") {  // SET 行 列 値(0.5°)
    int r, l, v;
    if (sscanf(a.c_str(), "%d %d %d", &r, &l, &v) != 3 || r < 0 || r > 11 || l < 0 || l > 7) return "{\"t\":\"msg\",\"m\":\"SET の形がちがう\"}";
    if (v < 0) v = 0;
    if (v > 90) v = 90;
    MAPH[r][l] = v;
    dirty = true;
    return String("{\"t\":\"cell\",\"i\":") + r + ",\"j\":" + l + ",\"v\":" + v + "}";
  }
  if (c == "ROW") {  // ROW 行 v0,v1,...,v7
    int r = a.toInt();
    int p = a.indexOf(' ');
    if (r < 0 || r > 11 || p < 0) return "{\"t\":\"msg\",\"m\":\"ROW の形がちがう\"}";
    String rest = a.substring(p + 1);
    for (int l = 0; l < 8; l++) {
      int q = rest.indexOf(',');
      int v = (q < 0 ? rest : rest.substring(0, q)).toInt();
      if (v < 0) v = 0;
      if (v > 90) v = 90;
      MAPH[r][l] = v;
      if (q < 0) break;
      rest = rest.substring(q + 1);
    }
    dirty = true;
    return rowJson(r);
  }
  if (c == "BAKE") {  // 全体の上げ下げをマップの数字に入れて、全体を 0 に戻す（点火は変わらない）
    int d = (cfg.trim >= 0 ? cfg.trim + 2 : cfg.trim - 2) / 5;  // 0.1° → 0.5° 単位
    for (int r = 0; r < 12; r++)
      for (int l = 0; l < 8; l++) MAPH[r][l] = constrain((int)MAPH[r][l] + d, 0, 90);
    cfg.trim = 0;
    dirty = true;
    rowsToSend = 0xFFF;
    sendMapEnd = true;
    return cfgJson();
  }
  if (c == "DEF") { defaultMap(); dirty = true; rowsToSend = 0xFFF; sendMapEnd = true; return ""; }
  if (c == "CFG") {
    int p = a.indexOf(' ');
    if (p < 0) return "{\"t\":\"msg\",\"m\":\"CFG の形がちがう\"}";
    String k = a.substring(0, p);
    int v = a.substring(p + 1).toInt();
    if (k == "trig") cfg.trig = constrain(v, -100, 600);
    else if (k == "dw") cfg.dw = constrain(v, 1000, 6000);
    else if (k == "lim") cfg.lim = constrain(v, 2000, 9000);
    else if (k == "mode") cfg.mode = constrain(v, 0, 2);
    else if (k == "fix") cfg.fix = constrain(v, 0, 450);
    else if (k == "cr") cfg.cr = constrain(v, 200, 1200);
    else if (k == "edge") { cfg.edge = v ? 1 : 0; attachPick(); }
    else if (k == "trim") cfg.trim = constrain(v, -100, 100);
    else return "{\"t\":\"msg\",\"m\":\"知らない設定\"}";
    dirty = true;
    return cfgJson();
  }
  if (c == "SAVE") {
    if (!stopped) return "{\"t\":\"msg\",\"m\":\"エンジンが止まったら自動で覚えます\"}";
    saveAll();
    return "{\"t\":\"saved\"}";
  }
  if (c == "CAL") {  // 大気で合わせる（止まっている時）
    if (!stopped) return "{\"t\":\"msg\",\"m\":\"エンジンを止めてから\"}";
    if (!mapOk) return "{\"t\":\"msg\",\"m\":\"負圧センサーがつながっていません\"}";
    float want = a.length() ? a.toFloat() : 100.0f;
    if (want < 80 || want > 110) want = 100;
    float o = want - rawKpa(mvMap);
    if (o > 15) o = 15;
    if (o < -15) o = -15;
    cfg.ofs = lroundf(o * 10);
    dirty = true;
    return cfgJson();
  }
  if (c == "MST") {  // 負圧センサーの種類 0 MPX4250AP 1 トヨタ型 2 スズキ型。変えたら大気の合わせはやり直し
    int v = a.toInt();
    if (v < 0 || v > 2) return "{\"t\":\"msg\",\"m\":\"0（MPX4250AP）・1（トヨタ型）・2（スズキ型）\"}";
    if (v != mst) { mst = v; cfg.ofs = 0; dirty = true; }
    return cfgJson();
  }
  if (c == "WT?") return wtJson();
  if (c == "WCAL") {  // WCAL 温度（℃）… 今のセンサーの抵抗をこの温度として覚える
    if (!wtOk) return "{\"t\":\"msg\",\"m\":\"水温センサーがつながっていません\"}";
    if (!a.length()) return "{\"t\":\"msg\",\"m\":\"温度を入れて\"}";
    float tc = a.toFloat();
    if (tc < -20 || tc > 130) return "{\"t\":\"msg\",\"m\":\"温度は −20〜130℃ で\"}";
    int e = wtemp::add(wt, wtR, (int16_t)lroundf(tc * 10));
    if (e == 1) return "{\"t\":\"msg\",\"m\":\"前の点と抵抗がほとんど同じ。お湯の温度を変えてから\"}";
    if (e == 2) return "{\"t\":\"msg\",\"m\":\"温度と抵抗の並びがおかしい。測り直して\"}";
    wtUpdate();
    dirty = true;
    return wtJson();
  }
  if (c == "WCLR") { wt.n = 0; wtUpdate(); dirty = true; return wtJson(); }
  if (c == "WPU") {  // 引き上げ抵抗（Ω）
    int v = a.toInt();
    if (v < 10 || v > 20000) return "{\"t\":\"msg\",\"m\":\"引き上げ抵抗は 10〜20000Ω で\"}";
    wt.pu = v;
    wtUpdate();
    dirty = true;
    return wtJson();
  }
  if (c == "OLED") {  // OLED（今の様子）/ OLED FLIP 1 / OLED CHIP 1306 / OLED BRI 100 / OLED SHIFT 6800（0＝自動）
    int p = a.indexOf(' ');
    if (!a.length()) return oledJson();
    String k = p < 0 ? a : a.substring(0, p);
    int v = p < 0 ? -1 : a.substring(p + 1).toInt();
    k.toUpperCase();
    if (k == "FLIP" && (v == 0 || v == 1)) oled.flip = v;
    else if (k == "CHIP" && (v == 1106 || v == 1306)) oled.chip = v == 1306 ? 1 : 0;
    else if (k == "BRI" && v >= 1 && v <= 255) oled.bri = v;
    else if (k == "SHIFT" && (v == 0 || (v >= 2000 && v <= 9900))) oled.shift = v;
    else return "{\"t\":\"msg\",\"m\":\"OLED FLIP 0か1 / OLED CHIP 1106か1306 / OLED BRI 1〜255 / OLED SHIFT 回転（0＝自動）\"}";
    tacho::apply(oled);
    dirty = true;  // エンジンが止まったら覚える
    return oledJson();
  }
  if (c == "MAXR") { rpmMax = 0; return "{\"t\":\"msg\",\"m\":\"最高回転を消しました\"}"; }
  return "{\"t\":\"msg\",\"m\":\"知らない命令\"}";
}

static void bleLoop() {
  static uint32_t tSta = 0, tRow = 0;
  uint32_t ms = millis();
  while (qTail != qHead) {
    char b[200];
    portENTER_CRITICAL(&qMux);
    memcpy(b, qBuf[qTail], sizeof(b));
    qTail = (qTail + 1) & 7;
    portEXIT_CRITICAL(&qMux);
    String r = runCmd(String(b));
    if (r.length()) notifyStr(r);
  }
  if (newConn) {
    newConn = false;
    delay(150);
    notifyStr(cfgJson());
    rowsToSend = 0xFFF;
    sendMapEnd = true;
    wtToSend = true;
  }
  if (rowsToSend && ms - tRow >= 25) {  // マップは 1 行ずつ
    tRow = ms;
    for (int r = 0; r < 12; r++)
      if (rowsToSend & (1 << r)) { notifyStr(rowJson(r)); rowsToSend &= ~(1 << r); break; }
    if (!rowsToSend && sendMapEnd) { sendMapEnd = false; tRow = ms; }
    return;
  }
  if (wtToSend && !rowsToSend && !sendMapEnd && ms - tRow >= 25) {
    wtToSend = false;
    tRow = ms;
    notifyStr(wtJson());
    return;
  }
  if (!rowsToSend && !sendMapEnd && ms - tSta >= 100) {  // 1 秒に 10 回
    tSta = ms;
    notifyStr(statusJson());
  }
}

// ---- シリアル（机で確かめる用） ----
static void serialLoop() {
  static String line;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (line.length() < 120) line += ch; continue; }
    line.trim();
    String l = line;
    line = "";
    if (!l.length()) continue;
    if (l == "help" || l == "?") {
      Serial.println("st … 今の値 / test 3000 … 3000rpm のつもりのパルスを出す（test 0 で止める）");
      Serial.println("CFG? MAP? SET r c v ROW r v,... CFG trig 100 CFG mode 0 CFG trim 10 BAKE SAVE DEF CAL 100");
      Serial.println("WT? WCAL 80（今の抵抗を 80℃ として覚える） WCLR（校正を消す） WPU 100（引き上げ抵抗Ω）");
      Serial.println("MST 0（負圧センサー MPX4250AP） MST 1（トヨタ型） MST 2（スズキ型）");
      Serial.println("OLED（タコの様子） OLED FLIP 1（上下さかさ） OLED CHIP 1306（SSD1306 の画面） OLED BRI 100（明るさ） OLED SHIFT 6800（点滅の回転、0＝自動）");
      continue;
    }
    if (l == "st") {
      Serial.printf("SHIRATAKI 4スト %s  回転 %u  負圧 %.1fkPa(%s)  進角 %.1f°  ドエル %uus  電池 %.2fV  モード %u  火花 %u 遅れ %u 雑音 %u%s\n",
                    FW_VER, (unsigned)rpmNow, kpaNow, mapOk ? "OK" : "なし", advNow / 10.0f, (unsigned)dwNow, mvBatt * (122.0f / 22.0f) / 1000.0f,
                    (unsigned)cfg.mode, (unsigned)ign.sparks, (unsigned)ign.lateFires, (unsigned)ign.rejects, cutNow ? "  リミッター" : "");
      Serial.printf("負圧センサー %s（D34 %.0fmV、補正 %.1fkPa）\n", mst == 2 ? "スズキ型" : mst == 1 ? "トヨタ型" : "MPX4250AP", mvMap, cfg.ofs / 10.0f);
      if (wtOk) Serial.printf("水温 %.1f℃（%.1fΩ、%.0fmV、校正 %u 点、引き上げ %uΩ）\n", wtC, wtR, mvWt, (unsigned)wt.n, (unsigned)wt.pu);
      else Serial.printf("水温 センサーなし（%.0fmV）\n", mvWt);
      Serial.println(oledJson());
      continue;
    }
    if (l.startsWith("test")) {
      testRpm = l.substring(4).toInt();
      testNext = 0;
      Serial.printf("試しのパルス %u rpm\n", (unsigned)testRpm);
      continue;
    }
    String r = runCmd(l);
    if (r.length()) Serial.println(r);
  }
}

void setup() {
  pinMode(PIN_COIL, OUTPUT);
  digitalWrite(PIN_COIL, LOW);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_PICK, INPUT);  // 4.7kΩ で 3V3 へ引き上げてある
  pinMode(PIN_MAP, INPUT);
  pinMode(PIN_BATT, INPUT);
  pinMode(PIN_WT, INPUT);
  analogSetPinAttenuation(PIN_MAP, ADC_11db);
  analogSetPinAttenuation(PIN_BATT, ADC_11db);
  analogSetPinAttenuation(PIN_WT, ADC_11db);
  Serial.begin(115200);
  for (int r = 0; r < 12; r++) RAXF[r] = RAX[r];
  for (int l = 0; l < 8; l++) KAXF[l] = KAX[l];
  loadAll();
  mvMap = analogReadMilliVolts(PIN_MAP);
  mvBatt = analogReadMilliVolts(PIN_BATT);
  mapOk = mvMap > 60.0f && mvMap < 3200.0f;
  rawWt = analogRead(PIN_WT);
  mvWt = analogReadMilliVolts(PIN_WT);
  wtUpdate();
  update();

  tmr = timerBegin(1000000);  // 1MHz（1 つ＝1µs）
  timerAttachInterrupt(tmr, &onTimerIsr);
  attachPick();
  tacho::begin(oled);  // 車内のタコ（コア 0 の別タスク。つないでいなくてもいい）
  bleBegin();
  enableLoopWDT();
  Serial.printf("\nSHIRATAKI 4スト %s  Bluetooth %s  モード %u（0 マップ 1 固定 2 パルス）\n", FW_VER, BLE_NAME, (unsigned)cfg.mode);
}

void loop() {
  static uint32_t tAdc = 0, tUpd = 0, tBat = 0, tLed = 0, tWt = 0;
  uint32_t ms = millis();
  if (ms - tAdc >= 2) {
    tAdc = ms;
    float mv = analogReadMilliVolts(PIN_MAP);
    mvMap += (mv - mvMap) * 0.12f;
    mapOk = mvMap > 60.0f && mvMap < 3200.0f;  // 無い時は 4.7kΩ で 0V
  }
  if (ms - tBat >= 20) {
    tBat = ms;
    float mv = analogReadMilliVolts(PIN_BATT);
    mvBatt += (mv - mvBatt) * 0.1f;
  }
  if (ms - tWt >= 50) {  // 水温（ゆっくりでいい）
    tWt = ms;
    float raw = analogRead(PIN_WT);
    float mv = analogReadMilliVolts(PIN_WT);
    rawWt += (raw - rawWt) * 0.15f;
    mvWt += (mv - mvWt) * 0.15f;
    wtUpdate();
  }
  if (ms - tUpd >= 4) { tUpd = ms; update(); }

  // 机の上の試し：パルスを作って同じ所に入れる
  if (testRpm) {
    uint64_t now = timerRead(tmr);
    if (testNext == 0) testNext = now;
    if (now >= testNext) {
      noInterrupts();
      ign.onPulse(now);
      setCoil(ign.coil);
      armAlarm();
      interrupts();
      testNext += 40000000ULL / (testRpm < 100 ? 100 : testRpm);
    }
  }

  // 止まっていて、書きかえた物があれば覚える（1 秒止まってから）
  if (rpmNow == 0) {
    if (!stopSince) stopSince = ms ? ms : 1;
    if (dirty && ms - stopSince > 1000) { saveAll(); notifyStr("{\"t\":\"saved\"}"); }
  } else {
    stopSince = 0;
  }

  // LED
  if (cutNow) digitalWrite(PIN_LED, (ms / 60) & 1);
  else if (rpmNow > 0) digitalWrite(PIN_LED, HIGH);
  else if (ms - tLed >= 500) { tLed = ms; digitalWrite(PIN_LED, !digitalRead(PIN_LED)); }

  bleLoop();
  serialLoop();
}
