/*
  Mollet Xi  エンジンかける君（L500V をスマホでかける）   MolletXi_Start  1.0
  ----------------------------------------------------------------------
  役目：キーシリンダーの代わりに、スマホ（Bluetooth）から ACC・IG・セルのリレーを入れる。
        元のキーはそのまま使える（リレーはキースイッチの接点と並べてつなぐだけ）。

  安全のための決まり（StartLogic.h）
    ・セルは最大 3 秒（設定 0.8〜5 秒）。充電ランプの線で「かかった」と分かったらすぐ止める
    ・もう回っている時はセルを回さない。失敗したら 5 秒休み、3 回続けて失敗したら 1 分休み
    ・スマホでかけた時は暖機タイマー（10 分）で止まる。ブレーキを踏んだら「人が乗った」としてタイマーは消える
    ・人が乗っている時（ブレーキを踏んだあと）は、ブレーキを踏みながらでないとスマホから止められない
    ・Bluetooth が切れても、エンジンはそのまま（勝手に止めない）
    ・合言葉（アプリで決める）を知らないスマホの命令は聞かない（毎回変わる数字＋HMAC）
    ・止まって固まったら 5 秒で自動で再起動（その間リレーは切れる）

  配線（ESP32 DevKit 30ピン ESP32-WROOM-32）
    D25 (GPIO25) … ACC リレー  ┐ ULN2003A の 1・2・3 番へ（16・15・14 番 → 各リレーのコイルの − 側）
    D26 (GPIO26) … IG リレー   │ ULN2003A の 8 番 → GND、9 番 → 12V（隠しスイッチの後）
    D27 (GPIO27) … セル リレー ┘ 3 本とも 10kΩ で GND へ（起動中にリレーが入らないように）
                   ※ ON で 12V になる線が 2 本ある車は、IG リレーを 2 個にして同じ D26 でまとめて動かす
    D32 (GPIO32) … 充電ランプの線（オルタの L）。12V → 2.2kΩ → PC817 の 1番、2番は GND。
                   PC817 の 4番 → D32（10kΩ で 3V3 へ引き上げ）、3番 → GND。12V で LOW ＝ 発電中
    D33 (GPIO33) … ブレーキランプの線（踏むと 12V）。同じ形の PC817。寝ている時はこれで起きる
    VP  (GPIO36) … 電池の電圧。12V → 100kΩ → VP → 22kΩ → GND（VP と GND の間に 0.1µF）
    D2  (GPIO2)  … 基板の青い LED（ゆっくり点滅＝待ち、点きっぱなし＝エンジン回ってる、速い点滅＝セル）
    D0  (BOOT)   … 5 秒押し続けると合言葉を消して、3 分間「最初の登録」を受け付ける
    VIN          … 降圧 5V（MP1584）。降圧の入口 ← 隠しスイッチ ← 2A ヒューズ ← 常時 12V

  Arduino IDE の設定（ツール）
    ボード：esp32 → ESP32 Dev Module
    Partition Scheme：Huge APP (3MB No OTA/1MB SPIFFS)（BLE が大きいので）
    ライブラリ：いらない（BLE と Preferences は最初から入っている）
  シリアルモニタ：115200bps、改行は「LF」。help で一覧（机の上の試し用。合言葉なしで動く）
*/

#include <Arduino.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <esp_sleep.h>
#include <esp_random.h>
#include <driver/rtc_io.h>
#include "StartLogic.h"
#include "KsHmac.h"

#define FW_VER "1.0.0"
#define BLE_NAME "KakeruKun"

static const int PIN_ACC = 25;
static const int PIN_IG = 26;
static const int PIN_ST = 27;
static const int PIN_RUN = 32;
static const int PIN_BRK = 33;
static const int PIN_BATT = 36;
static const int PIN_LED = 2;
static const int PIN_BOOT = 0;

static const float BATT_DIV = (100.0f + 22.0f) / 22.0f;  // 分圧の逆数
static const uint32_t SETUP_WINDOW_MS = 180000;          // 合言葉の最初の登録を受け付ける時間

#define SVC_UUID "e3a10001-5a1e-4c2b-9d3a-6b616b657275"
#define CMD_UUID "e3a10002-5a1e-4c2b-9d3a-6b616b657275"
#define STA_UUID "e3a10003-5a1e-4c2b-9d3a-6b616b657275"

ks::Logic logic;
Preferences prefs;
BLEServer *server = nullptr;
BLECharacteristic *chCmd = nullptr;
BLECharacteristic *chSta = nullptr;

char key[40] = "";
char nonce[17] = "";
bool setupOpen = false;
uint32_t setupUntil = 0;
uint8_t badAuth = 0;
uint32_t authLockUntil = 0;
bool authLocked = false;
uint16_t seq = 0;          // 命令を受けた数（アプリが結果を知るため）
uint8_t lastRc = 0;        // 0 OK、1〜7 は ks::Res、20 合言葉ちがい、21 登録できない、22 合言葉休み
volatile bool connected = false;
volatile bool newConn = false;

// BLE から来た命令は 1 つずつ loop で処理する
portMUX_TYPE qMux = portMUX_INITIALIZER_UNLOCKED;
char qBuf[160];
volatile bool qHas = false;

static const char *stName(ks::State s) {
  switch (s) {
    case ks::S_OFF: return "OFF";
    case ks::S_ACC: return "ACC";
    case ks::S_ON: return "ON";
    case ks::S_PRE: return "PRE";
    case ks::S_CRANK: return "CRANK";
    case ks::S_CHECK: return "CHECK";
    case ks::S_RUN: return "RUN";
  }
  return "?";
}

static void newNonce() {
  uint32_t a = esp_random(), b = esp_random();
  snprintf(nonce, sizeof(nonce), "%08lx%08lx", (unsigned long)a, (unsigned long)b);
}

static void loadAll() {
  prefs.begin("kakeru", true);
  String k = prefs.getString("key", "");
  strncpy(key, k.c_str(), sizeof(key) - 1);
  key[sizeof(key) - 1] = 0;
  logic.cfg.crankMs = prefs.getUShort("crank", 3000);
  logic.cfg.warmMin = prefs.getUChar("warm", 10);
  logic.cfg.idleMin = prefs.getUChar("idle", 30);
  logic.cfg.useRun = prefs.getBool("r", true);
  logic.cfg.useBrake = prefs.getBool("b", true);
  logic.cfg.useBatt = prefs.getBool("v", true);
  prefs.end();
}

static void saveCfg() {
  prefs.begin("kakeru", false);
  prefs.putUShort("crank", logic.cfg.crankMs);
  prefs.putUChar("warm", logic.cfg.warmMin);
  prefs.putUChar("idle", logic.cfg.idleMin);
  prefs.putBool("r", logic.cfg.useRun);
  prefs.putBool("b", logic.cfg.useBrake);
  prefs.putBool("v", logic.cfg.useBatt);
  prefs.end();
}

static void saveKey(const char *k) {
  strncpy(key, k, sizeof(key) - 1);
  key[sizeof(key) - 1] = 0;
  prefs.begin("kakeru", false);
  prefs.putString("key", key);
  prefs.end();
}

// JSON に入れる文字（" と \ だけ気をつける。日本語はそのまま UTF-8）
static void jsonStr(String &o, const char *s) {
  o += '"';
  for (; *s; s++) {
    if (*s == '"' || *s == '\\') o += '\\';
    o += *s;
  }
  o += '"';
}

static String statusJson() {
  uint32_t now = millis();
  String o;
  o.reserve(240);
  o += "{\"t\":\"s\",\"s\":\""; o += stName(logic.st);
  o += "\",\"a\":"; o += logic.acc ? 1 : 0;
  o += ",\"g\":"; o += logic.ig ? 1 : 0;
  o += ",\"c\":"; o += logic.cr ? 1 : 0;
  o += ",\"r\":"; o += logic.runF ? 1 : 0;
  o += ",\"b\":"; o += logic.brk ? 1 : 0;
  o += ",\"d\":"; o += logic.drv ? 1 : 0;
  o += ",\"w\":"; o += logic.warmLeftS(now);
  o += ",\"l\":"; o += logic.lockLeftS(now);
  o += ",\"bt\":"; o += logic.battMv;
  o += ",\"n\":\""; o += nonce;
  o += "\",\"k\":"; o += key[0] ? 1 : 0;
  o += ",\"su\":"; o += setupOpen ? 1 : 0;
  o += ",\"q\":"; o += seq;
  o += ",\"rc\":"; o += lastRc;
  o += ",\"m\":"; jsonStr(o, logic.msg);
  o += '}';
  return o;
}

static String cfgJson() {
  String o = "{\"t\":\"c\",\"v\":\"" FW_VER "\",\"crank\":";
  o += logic.cfg.crankMs;
  o += ",\"warm\":"; o += logic.cfg.warmMin;
  o += ",\"idle\":"; o += logic.cfg.idleMin;
  o += ",\"r\":"; o += logic.cfg.useRun ? 1 : 0;
  o += ",\"b\":"; o += logic.cfg.useBrake ? 1 : 0;
  o += ",\"bv\":"; o += logic.cfg.useBatt ? 1 : 0;
  o += '}';
  return o;
}

static void notifyStr(const String &s) {
  if (!chSta || !connected) return;
  chSta->setValue(s);
  chSta->notify();
}

static void sendStatus() { notifyStr(statusJson()); }

// "c=3000,w=10,i=30,r=1,b=1,v=1"
static void applyCfg(const char *p) {
  while (*p) {
    char k = *p;
    if (p[1] != '=') break;
    long v = strtol(p + 2, nullptr, 10);
    switch (k) {
      case 'c': logic.cfg.crankMs = (uint16_t)constrain(v, 800, 5000); break;
      case 'w': logic.cfg.warmMin = (uint8_t)constrain(v, 0, 30); break;
      case 'i': logic.cfg.idleMin = (uint8_t)constrain(v, 0, 120); break;
      case 'r': logic.cfg.useRun = v != 0; break;
      case 'b': logic.cfg.useBrake = v != 0; break;
      case 'v': logic.cfg.useBatt = v != 0; break;
    }
    const char *c = strchr(p, ',');
    if (!c) break;
    p = c + 1;
  }
  saveCfg();
}

static bool keyOk(const char *k) {
  size_t n = strlen(k);
  if (n < 4 || n > 32) return false;
  for (size_t i = 0; i < n; i++)
    if (k[i] < 0x21 || k[i] > 0x7e || k[i] == '|') return false;
  return true;
}

// 合言葉が確かめられた命令
static uint8_t runCommand(const char *cmd) {
  uint32_t now = millis();
  if (strncmp(cmd, "CFG:", 4) == 0) {
    applyCfg(cmd + 4);
    notifyStr(cfgJson());
    return 0;
  }
  return (uint8_t)logic.command(cmd, now);
}

static void handleBle(char *s) {
  uint32_t now = millis();
  // 合言葉がいらないもの
  if (strcmp(s, "CFG?") == 0) {
    notifyStr(cfgJson());
    return;
  }
  if (strncmp(s, "SETUP|", 6) == 0) {
    const char *k = s + 6;
    seq++;
    if (!key[0] && setupOpen && keyOk(k)) {
      saveKey(k);
      setupOpen = false;
      logic.msg = "合言葉を登録した";
      lastRc = 0;
    } else {
      lastRc = 21;
    }
    newNonce();
    sendStatus();
    return;
  }
  // 命令|数字|印
  char *p1 = strchr(s, '|');
  char *p2 = p1 ? strchr(p1 + 1, '|') : nullptr;
  seq++;
  if (!key[0] || !p1 || !p2) {
    lastRc = 20;
    newNonce();
    sendStatus();
    return;
  }
  if (authLocked && !ks::after(now, authLockUntil)) {
    lastRc = 22;
    newNonce();
    sendStatus();
    return;
  }
  authLocked = false;
  *p2 = 0;  // s ＝ "命令|数字"
  const char *mac = p2 + 1;
  char want[33];
  kshmac::hmacHex32(key, s, want);
  bool ok = kshmac::eqConst(p1 + 1, nonce) && kshmac::eqConst(mac, want);
  newNonce();  // 当たっても外れても次は別の数字
  if (!ok) {
    if (++badAuth >= 5) {
      badAuth = 0;
      authLocked = true;
      authLockUntil = now + 30000;
    }
    lastRc = 20;
    sendStatus();
    return;
  }
  badAuth = 0;
  *p1 = 0;  // s ＝ "命令"
  lastRc = runCommand(s);
  sendStatus();
}

class SrvCb : public BLEServerCallbacks {
  void onConnect(BLEServer *) override {
    connected = true;
    newConn = true;
  }
  void onDisconnect(BLEServer *) override { connected = false; }
};

class CmdCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = c->getValue();
    portENTER_CRITICAL(&qMux);
    if (!qHas) {
      size_t n = v.length();
      if (n > sizeof(qBuf) - 1) n = sizeof(qBuf) - 1;
      memcpy(qBuf, v.c_str(), n);
      qBuf[n] = 0;
      qHas = true;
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

static void outputs() {
  digitalWrite(PIN_ACC, logic.acc ? HIGH : LOW);
  digitalWrite(PIN_IG, logic.ig ? HIGH : LOW);
  digitalWrite(PIN_ST, logic.cr ? HIGH : LOW);
}

static uint16_t readBatt() {
  uint32_t mv = analogReadMilliVolts(PIN_BATT);
  float v = mv * BATT_DIV;
  if (v < 3000) return 0;  // つないでいない
  return (uint16_t)v;
}

static void goSleep() {
  logic.abortAll("寝る");
  outputs();
  Serial.println("電池が弱いので寝る（ブレーキを踏むと起きる）");
  Serial.flush();
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_BRK, 0);
  rtc_gpio_pullup_en((gpio_num_t)PIN_BRK);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BRK);
  esp_deep_sleep_start();
}

static void led(uint32_t now) {
  bool on;
  if (logic.cr) on = (now / 80) % 2;
  else if (logic.st == ks::S_RUN) on = true;
  else if (setupOpen) on = (now / 250) % 2;
  else if (connected) on = (now % 1000) < 100 || ((now % 1000) > 200 && (now % 1000) < 300);
  else on = (now % 2000) < 60;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

static void printStatus() {
  Serial.print(statusJson());
  Serial.print(' ');
  Serial.println(cfgJson());
}

static void serialCmd(String s) {
  s.trim();
  String l = s;
  l.toLowerCase();
  uint32_t now = millis();
  if (l == "help") {
    Serial.println("st / start / stop / acc / on / cfg c=3000,w=10,i=30,r=1,b=1,v=1 / key（合言葉を消して登録を3分受付）");
  } else if (l == "st") {
    printStatus();
  } else if (l == "start" || l == "stop" || l == "acc" || l == "on") {
    s.toUpperCase();
    ks::Res r = logic.command(s.c_str(), now);
    Serial.printf("結果 %d\n", (int)r);
  } else if (l.startsWith("cfg ")) {
    applyCfg(s.c_str() + 4);
    Serial.println(cfgJson());
  } else if (l == "key") {
    saveKey("");
    setupOpen = true;
    setupUntil = now + SETUP_WINDOW_MS;
    Serial.println("合言葉を消した。3 分以内にアプリで登録して");
  } else if (l.length()) {
    Serial.println("? help で一覧");
  }
}

void setup() {
  // 何よりも先にリレーを切る
  pinMode(PIN_ACC, OUTPUT); digitalWrite(PIN_ACC, LOW);
  pinMode(PIN_IG, OUTPUT); digitalWrite(PIN_IG, LOW);
  pinMode(PIN_ST, OUTPUT); digitalWrite(PIN_ST, LOW);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_RUN, INPUT_PULLUP);
  pinMode(PIN_BRK, INPUT_PULLUP);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  rtc_gpio_deinit((gpio_num_t)PIN_BRK);  // 寝る前の設定を戻す
  pinMode(PIN_BRK, INPUT_PULLUP);
  analogSetPinAttenuation(PIN_BATT, ADC_11db);

  setCpuFrequencyMhz(80);  // 電気を食わないように（BLE は 80MHz で動く）
  Serial.begin(115200);
  loadAll();
  uint32_t now = millis();
  logic.begin(now);
  if (!key[0]) {
    setupOpen = true;
    setupUntil = now + SETUP_WINDOW_MS;
  }
  newNonce();
  bleBegin();
  enableLoopWDT();  // 5 秒止まったら再起動（リレーは切れる）
  Serial.printf("\nエンジンかける君 %s  合言葉%s\n", FW_VER, key[0] ? "あり" : "なし（3分以内にアプリで登録）");
}

void loop() {
  uint32_t now = millis();

  // BLE の命令
  char buf[160];
  bool has = false;
  portENTER_CRITICAL(&qMux);
  if (qHas) {
    memcpy(buf, qBuf, sizeof(buf));
    qHas = false;
    has = true;
  }
  portEXIT_CRITICAL(&qMux);
  if (has) handleBle(buf);

  if (newConn) {
    newConn = false;
    newNonce();
    delay(300);  // 相手が知らせを受ける準備をするまで少し待つ
    notifyStr(cfgJson());
    sendStatus();
  }

  // 入力
  ks::In in;
  in.run = digitalRead(PIN_RUN) == LOW;
  in.brake = digitalRead(PIN_BRK) == LOW;
  static uint32_t battAcc = 0, battN = 0, battT = 0;
  static uint16_t battMv = 0;
  battAcc += readBatt();
  battN++;
  if (now - battT >= 500) {
    battMv = battN ? battAcc / battN : 0;
    battAcc = battN = 0;
    battT = now;
  }
  in.battMv = battMv;

  ks::State before = logic.st;
  bool crBefore = logic.cr;
  logic.tick(now, in);
  outputs();

  // 合言葉の受付時間
  if (setupOpen && ks::after(now, setupUntil)) setupOpen = false;

  // BOOT ボタン 5 秒
  static uint32_t bootSince = 0;
  if (digitalRead(PIN_BOOT) == LOW) {
    if (!bootSince) bootSince = now ? now : 1;
    else if (now - bootSince >= 5000 && !setupOpen) {
      saveKey("");
      setupOpen = true;
      setupUntil = now + SETUP_WINDOW_MS;
      logic.msg = "合言葉を消した。3分以内に登録して";
      Serial.println(logic.msg);
    }
  } else {
    bootSince = 0;
  }

  // 知らせ：変わった時と 0.5 秒ごと
  static uint32_t lastTx = 0;
  if (connected && (logic.st != before || logic.cr != crBefore || now - lastTx >= 500)) {
    lastTx = now;
    sendStatus();
  }

  if (Serial.available()) serialCmd(Serial.readStringUntil('\n'));

  if (logic.wantSleep && logic.cfg.useBrake && !connected) goSleep();

  led(now);
  delay(10);
}
