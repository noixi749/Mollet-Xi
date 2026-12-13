/*
  Mollet Xi  マップ見る君（L500V・5×7 の穴あき基板 1 枚）   MolletXi_MapMon  1.1
  ----------------------------------------------------------------------
  役目：点火はさわらない「見るだけ」の箱。
        回転（コイルの −）と負圧を読んで、SHIRATAKI 4スト版の
        回転×負圧のマップ（12×8・仮の値）の上で、今どこを走っているかをスマホに出す。
        どのマスに何秒いたか（滞在）も数えて、マップを詰める時の参考にする。
        純正の水温センサーも読んで、水温を出す（1.1 から）。

    ・スマホ：アプリ MapMiru か、Wi-Fi「MapMiru-L500V」（パスワード molletxi）につないで、
              ブラウザで http://192.168.4.1 。アプリは要らない
    ・回転：コイルの − が切れた瞬間（火花）を数える。3気筒 4スト＝1 回転 1.5 発
    ・負圧：5V のセンサー。2.2kΩ と 4.7kΩ で 0.68 倍にして D34 へ。
            種類（MPX4250AP・トヨタ型・スズキ 18590-82C00）はアプリの設定で選ぶ（1.1 から。初めはスズキ）
    ・水温：純正の水温センサー（メーター用）。抵抗から温度を出す。お湯で校正できる（1.1 から）
    ・マップの書きかえはしない（見るだけ）。点火は純正のまま
    ・滞在は 1 分ごとと、エンジンが止まった時に覚える（キーを切っても消えない）
    ・ファームの更新は、ページの「設定」→「ファームを更新」で .bin を選ぶ

  配線（ESP32 DevKit 30ピン ESP32-WROOM-32）
    VIN / GND    … MP1584（5.0V）
    D27 (GPIO27) … 回転。PC817 の 4番（4.7kΩ で 3V3 へ引き上げ）
                   IG 12V → 2.2kΩ → PC817 1番、2番 → 1N4007（帯がコイル側）→ コイルの −
                   PC817 3番 → GND
    D34 (GPIO34) … 負圧。センサーの出力 → 2.2kΩ → D34、D34 → 4.7kΩ → GND
                   センサーの GND → GND、5V → 5V（MP1584 の出口）
                   スズキ 18590-82C00：大気で出力が約 2.6V（ピンの並びは本体の刻印か、テスターで確かめる）
    D32 (GPIO32) … 水温。3V3 → 100Ω → 水温センサーの線、センサーの線 → 10kΩ → D32、D32 → 0.1µF → GND
                   （センサーはエンジンでアース。メーターにつないでいた線は外して、箱だけにつなぐ）
    D2  (GPIO2)  … 基板の青い LED（回転が来ている間は点灯、来ていない時はゆっくり点滅）

  ライブラリ：いらない（WiFi・WebServer・Preferences・Update は最初から入っている）
  ボード：ESP32 Dev Module、Partition Scheme：Minimal SPIFFS
*/
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <Update.h>
#include "page.h"
#include "WaterTemp.h"

#define FW_VER "1.2.0"
#define AP_SSID "MapMiru-L500V"
#define AP_PASS "molletxi"

static const int PIN_RPM = 27;
static const int PIN_MAP = 34;
static const int PIN_WT = 32;
static const int PIN_LED = 2;

// 3気筒 4スト：クランク 1 回転で 1.5 発 → rpm = 60e6 / (周期us × 1.5) = 40e6 / 周期us
static const float PULSE_PER_REV = 1.5f;
// 火花のあとの揺れを数えないための待ち（7500rpm で 5333us なので十分あいだがある）
static const uint32_t LOCK_US = 1800;
// これだけパルスが来なければ止まっている
static const uint32_t STOP_US = 500000;

// 負圧：D34 は 2.2kΩ と 4.7kΩ で 0.681 倍
static const float DIV = 4.7f / (2.2f + 4.7f);   // 0.681
static const float VS_MV = 5000.0f;

// ---- マップ（SHIRATAKI 4スト版 4S-1.x の最初のマップと同じ式・仮の値） ----
static const uint16_t RAX[12] = {600, 800, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7500};
static const uint8_t  KAX[8]  = {25, 35, 45, 55, 65, 75, 85, 100};
static float MAPD[12][8];

static void buildMap() {
  static const float wot[12] = {10, 10, 10, 14, 18, 21, 24, 26, 27, 28, 28, 28};
  static const float vac[8]  = {15, 15, 15, 12, 8, 4, 0, 0};
  for (int r = 0; r < 12; r++) {
    float f = RAX[r] <= 1000 ? 0.0f : (RAX[r] < 2000 ? 0.5f : 1.0f);
    for (int l = 0; l < 8; l++) {
      float d = wot[r] + vac[l] * f;
      if (d > 42) d = 42;
      MAPD[r][l] = roundf(d * 2.0f) / 2.0f;
    }
  }
}

// ---- 回転 ----
static volatile uint32_t lastEdge = 0;
static volatile uint32_t per[4] = {0, 0, 0, 0};
static volatile uint8_t perIdx = 0;
static volatile uint32_t pulses = 0;

static void IRAM_ATTR onSpark() {
  uint32_t t = micros();
  uint32_t d = t - lastEdge;
  if (d < LOCK_US) return;           // 揺れ
  lastEdge = t;
  per[perIdx & 3] = d;
  perIdx++;
  pulses++;
}

static float rpmNow = 0;
static uint32_t rpmMax = 0;

static void calcRpm() {
  uint32_t le, p0, p1, p2, n;
  uint8_t i;
  noInterrupts();
  le = lastEdge; i = perIdx; n = pulses;
  p0 = per[(i - 1) & 3]; p1 = per[(i - 2) & 3]; p2 = per[(i - 3) & 3];
  interrupts();
  if (n < 4 || (uint32_t)(micros() - le) > STOP_US) { rpmNow = 0; return; }
  // 3 つの真ん中（1 発だけの乱れに強い）
  uint32_t a = p0, b = p1, c = p2, m;
  if ((a <= b && b <= c) || (c <= b && b <= a)) m = b;
  else if ((b <= a && a <= c) || (c <= a && a <= b)) m = a;
  else m = c;
  if (m == 0 || m > 400000) { rpmNow = 0; return; }   // 100rpm より遅い＝止まっている扱い
  float r = 60.0e6f / ((float)m * PULSE_PER_REV);
  if (r > 12000) return;                               // ありえない値は捨てる（前の値のまま）
  rpmNow = r;
  if (r > rpmMax) rpmMax = (uint32_t)r;
}

// ---- 負圧 ----
static float mvF = 0;        // D34 の電圧（なめらかにした物）
static float kpaOfs = 0;     // 大気で合わせた分
static bool mapOk = false;

// 負圧センサーの種類 0 MPX4250AP、1 トヨタ型（89420 の 1 気圧用）、2 スズキ 18590-82C00（ジムニー JA11 F6A ターボ・デンソー）
// 何も選んでいない時はスズキ（L500V に付けるのはこれ）
static uint8_t mst = 2;
static const char* mstName() { return mst == 1 ? "トヨタ型" : mst == 2 ? "スズキ 18590-82C00" : "MPX4250AP"; }
static float rawKpa(float mv) {
  float vout = mv / DIV;
  if (mst == 1) return (vout - 600.0f) / 30.0f;  // トヨタ型：Vout = 0.6V + 0.03V × kPa（20kPa 1.2V・100kPa 3.6V）
  if (mst == 2) return (vout - 700.0f) / 18.75f; // スズキ F6A ターボ用：0.0025V/mmHg（＝18.75mV/kPa）、大気（101.3kPa）で約 2.6V
  return (vout / VS_MV + 0.04f) / 0.004f;        // MPX4250AP：Vout = 5V × (0.004 × kPa − 0.04)
}
static float kpaNow() { return rawKpa(mvF) + kpaOfs; }

// ---- 水温 ----
static WtCal wt;
static float mvWt = 3300, rawWt = 4095;
static bool wtOk = false;
static float wtR = -1, wtC = 0;
// 水温の所を「電圧」にもできる（wm=1）。基板は R5（100Ω）を付けず、D32〜GND に 2.2kΩ、⑧ を IG 12V へ
// ⑧ → R6 10kΩ → D32 → 2.2kΩ → GND。15V で D32 が約 2.7V
static uint8_t wm = 1;            // 0 水温 1 電圧
static float vk = 1.0f;           // 電圧の校正（テスターに合わせる）
static const float VDIV = (10.0f + 2.2f) / 2.2f;
static float battV() { return mvWt / 1000.0f * VDIV * vk; }
static void wtUpdate() {
  wtR = rawWt > 4060 ? -1.0f : wtemp::ohms(mvWt, wt.pu);  // 振り切れ＝線が切れている
  wtOk = wtR > 0;
  if (wtOk) wtC = wtemp::temp(wt, wtR);
}

// ---- 滞在（どのマスに何秒いたか） ----
static float hist[12][8];
static float histTotal = 0;
static bool histDirty = false;
static Preferences prefs;

static int nearIdx(const float* ax, int n, float v) {
  int best = 0; float bd = 1e9;
  for (int i = 0; i < n; i++) { float d = fabsf(ax[i] - v); if (d < bd) { bd = d; best = i; } }
  return best;
}
static float RAXF[12], KAXF[8];

static void saveHist() {
  prefs.putBytes("h", hist, sizeof(hist));
  prefs.putFloat("ht", histTotal);
  histDirty = false;
}

// ---- Web ----
static WebServer server(80);

static void sendJson(const String& s) {
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", s);
}

static void hData() {
  float k = kpaNow();
  String s; s.reserve(160);
  s += "{\"r\":"; s += String((int)(rpmNow + 0.5f));
  s += ",\"k\":"; s += String(k, 1);
  s += ",\"mv\":"; s += String((int)mvF);
  s += ",\"s\":"; s += mapOk ? "1" : "0";
  s += ",\"mr\":"; s += String(rpmMax);
  s += ",\"n\":"; s += String(pulses);
  s += ",\"up\":"; s += String(millis() / 1000);
  s += ",\"wo\":"; s += wtOk ? "1" : "0";
  s += ",\"w\":"; s += String(wtOk ? (int)lroundf(wtC * 10) : 0);
  s += ",\"wr\":"; s += String(wtOk ? (int)lroundf(wtR) : 0);
  s += ",\"wn\":"; s += String(wt.n);
  s += ",\"wm\":"; s += String(wm);
  s += ",\"bv\":"; s += String((int)lroundf(battV() * 100));
  s += ",\"vk\":"; s += String((int)lroundf(vk * 1000));
  s += ",\"mst\":"; s += String(mst);
  s += "}";
  sendJson(s);
}

static void hMap() {
  String s; s.reserve(900);
  s += "{\"v\":\"" FW_VER "\",\"ra\":[";
  for (int r = 0; r < 12; r++) { if (r) s += ","; s += String(RAX[r]); }
  s += "],\"ka\":[";
  for (int l = 0; l < 8; l++) { if (l) s += ","; s += String(KAX[l]); }
  s += "],\"m\":[";
  for (int r = 0; r < 12; r++) {
    if (r) s += ",";
    s += "[";
    for (int l = 0; l < 8; l++) { if (l) s += ","; s += String(MAPD[r][l], 1); }
    s += "]";
  }
  s += "],\"ofs\":"; s += String(kpaOfs, 1);
  s += "}";
  sendJson(s);
}

static void hHist() {
  String s; s.reserve(1100);
  s += "{\"t\":"; s += String(histTotal, 1);
  s += ",\"h\":[";
  for (int r = 0; r < 12; r++) {
    if (r) s += ",";
    s += "[";
    for (int l = 0; l < 8; l++) { if (l) s += ","; s += String(hist[r][l], 1); }
    s += "]";
  }
  s += "]}";
  sendJson(s);
}

static void hHistReset() {
  memset(hist, 0, sizeof(hist)); histTotal = 0; rpmMax = 0; saveHist();
  sendJson("{\"ok\":1}");
}

// 大気で合わせる：エンジンが止まっている時だけ。?k=100 の値にする（無ければ 100）
static void hCal() {
  if (rpmNow > 0) { sendJson("{\"ok\":0,\"e\":\"エンジンが回っている間は合わせられません\"}"); return; }
  if (!mapOk) { sendJson("{\"ok\":0,\"e\":\"負圧センサーがつながっていません\"}"); return; }
  float want = server.hasArg("k") ? server.arg("k").toFloat() : 100.0f;
  if (want < 80 || want > 110) want = 100;
  kpaOfs = want - rawKpa(mvF);
  if (kpaOfs > 15) kpaOfs = 15;
  if (kpaOfs < -15) kpaOfs = -15;
  prefs.putFloat("ofs", kpaOfs);
  sendJson(String("{\"ok\":1,\"ofs\":") + String(kpaOfs, 1) + "}");
}
static void hCalReset() {
  kpaOfs = 0; prefs.putFloat("ofs", 0);
  sendJson("{\"ok\":1,\"ofs\":0}");
}

// 負圧センサーの種類：?t=0 MPX4250AP、1 トヨタ型、2 スズキ型。変えたら大気の合わせは消す
static void hMst() {
  int v = server.hasArg("t") ? server.arg("t").toInt() : -1;
  if (v < 0 || v > 2) { sendJson("{\"ok\":0,\"e\":\"種類は 0〜2\"}"); return; }
  if (v != mst) { mst = v; kpaOfs = 0; prefs.putUChar("mst", mst); prefs.putFloat("ofs", 0); }
  sendJson(String("{\"ok\":1,\"mst\":") + mst + "}");
}

// 水温の校正：?t=80 … 今のセンサーの抵抗をこの温度として覚える（お湯と温度計で）
static void hWcal() {
  if (wm == 1) { sendJson("{\"ok\":0,\"e\":\"今は水温の所に電圧を出す設定です\"}"); return; }
  if (!wtOk) { sendJson("{\"ok\":0,\"e\":\"水温センサーがつながっていません\"}"); return; }
  if (!server.hasArg("t")) { sendJson("{\"ok\":0,\"e\":\"温度を入れてください\"}"); return; }
  float tc = server.arg("t").toFloat();
  if (tc < -20 || tc > 130) { sendJson("{\"ok\":0,\"e\":\"温度は −20〜130℃ で\"}"); return; }
  int e = wtemp::add(wt, wtR, (int16_t)lroundf(tc * 10));
  if (e == 1) { sendJson("{\"ok\":0,\"e\":\"前の点と抵抗がほとんど同じ。お湯の温度を変えてから\"}"); return; }
  if (e == 2) { sendJson("{\"ok\":0,\"e\":\"温度と抵抗の並びがおかしい。測り直してください\"}"); return; }
  prefs.putBytes("wt", &wt, sizeof(WtCal));
  wtUpdate();
  sendJson(String("{\"ok\":1,\"wn\":") + wt.n + "}");
}
// 水温の所に出す物：?m=0 水温、?m=1 電圧
static void hWm() {
  int v = server.hasArg("m") ? server.arg("m").toInt() : -1;
  if (v < 0 || v > 1) { sendJson("{\"ok\":0,\"e\":\"0 か 1\"}"); return; }
  wm = v; prefs.putUChar("wm", wm);
  sendJson(String("{\"ok\":1,\"wm\":") + wm + "}");
}
// 電圧の校正：?v=12.60 … テスターで測った電圧に合わせる。?v=0 で元に戻す
static void hVcal() {
  float v = server.hasArg("v") ? server.arg("v").toFloat() : -1;
  if (v == 0) { vk = 1.0f; prefs.putFloat("vk", vk); sendJson("{\"ok\":1,\"vk\":1000}"); return; }
  if (v < 6 || v > 18) { sendJson("{\"ok\":0,\"e\":\"電圧は 6〜18V で\"}"); return; }
  float raw = mvWt / 1000.0f * VDIV;
  if (raw < 3.0f) { sendJson("{\"ok\":0,\"e\":\"電圧が来ていません（⑧ の線と 2.2kΩ を確かめて）\"}"); return; }
  float k = v / raw;
  if (k < 0.8f || k > 1.25f) { sendJson("{\"ok\":0,\"e\":\"ずれが大きすぎる。基板の抵抗を確かめて\"}"); return; }
  vk = k; prefs.putFloat("vk", vk);
  sendJson(String("{\"ok\":1,\"vk\":") + (int)lroundf(vk * 1000) + "}");
}
static void hWclr() {
  wt.n = 0; prefs.putBytes("wt", &wt, sizeof(WtCal)); wtUpdate();
  sendJson("{\"ok\":1,\"wn\":0}");
}

static const char UPD_PAGE[] = R"HTML(<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ファームを更新</title><style>body{font-family:sans-serif;background:#111;color:#eee;padding:16px}button,input{font-size:18px;margin:8px 0}a{color:#8cf}</style></head><body>
<h2>マップ見る君のファームを更新</h2>
<p>先にネットのつながる所で、書き込みページから <b>MolletXi_MapMon.bin</b> をスマホに落としておく。そのあと、この Wi-Fi に戻ってここで選ぶ。</p>
<form method="POST" action="/update" enctype="multipart/form-data"><input type="file" name="f" accept=".bin"><br><button>書き込む</button></form>
<p>書き終わると自動で再起動する（30 秒くらい）。<a href="/">戻る</a></p></body></html>)HTML";

static void setupWeb() {
  server.on("/", HTTP_GET, []() { server.send(200, "text/html; charset=utf-8", PAGE); });
  server.on("/d", HTTP_GET, hData);
  server.on("/m", HTTP_GET, hMap);
  server.on("/h", HTTP_GET, hHist);
  server.on("/hr", HTTP_POST, hHistReset);
  server.on("/cal", HTTP_POST, hCal);
  server.on("/calr", HTTP_POST, hCalReset);
  server.on("/mst", HTTP_POST, hMst);
  server.on("/wcal", HTTP_POST, hWcal);
  server.on("/wclr", HTTP_POST, hWclr);
  server.on("/wm", HTTP_POST, hWm);
  server.on("/vcal", HTTP_POST, hVcal);
  server.on("/update", HTTP_GET, []() { server.send(200, "text/html; charset=utf-8", UPD_PAGE); });
  server.on("/update", HTTP_POST,
    []() {
      bool ok = !Update.hasError();
      server.sendHeader("Connection", "close");
      server.send(200, "text/html; charset=utf-8",
        ok ? "<meta charset=utf-8><body style='background:#111;color:#eee;font-family:sans-serif'><h2>書けました。再起動します</h2><p>30 秒ほどしたら <a href='/' style='color:#8cf'>戻る</a></p>"
           : "<meta charset=utf-8><body style='background:#111;color:#eee;font-family:sans-serif'><h2>書けませんでした</h2><p>.bin をもう一度選んでください。<a href='/update' style='color:#8cf'>戻る</a></p>");
      if (ok) { saveHist(); delay(500); ESP.restart(); }
    },
    []() {
      HTTPUpload& u = server.upload();
      if (u.status == UPLOAD_FILE_START) {
        Serial.printf("更新：%s\n", u.filename.c_str());
        if (!Update.begin(UPDATE_SIZE_UNKNOWN)) Update.printError(Serial);
      } else if (u.status == UPLOAD_FILE_WRITE) {
        if (Update.write(u.buf, u.currentSize) != u.currentSize) Update.printError(Serial);
      } else if (u.status == UPLOAD_FILE_END) {
        if (!Update.end(true)) Update.printError(Serial);
        else Serial.printf("更新 OK %u バイト\n", (unsigned)u.totalSize);
      } else if (u.status == UPLOAD_FILE_ABORTED) {
        Update.abort();
      }
    });
  server.onNotFound([]() { server.sendHeader("Location", "/"); server.send(302, "text/plain", ""); });
  server.begin();
}

// ---- USB のシリアル（机で確かめる用）：st と打つと今の値 ----
static void serialCmd() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (line.length() < 40) line += c; continue; }
    line.trim();
    if (line == "st" || line == "?") {
      Serial.printf("マップ見る君 %s  回転 %d rpm  負圧 %.1f kPa  D34 %d mV  センサー %s（%s）  パルス %u  補正 %.1f\n",
        FW_VER, (int)rpmNow, kpaNow(), (int)mvF, mapOk ? "OK" : "なし", mstName(), (unsigned)pulses, kpaOfs);
      if (wm == 1) Serial.printf("電圧 %.2fV（D32 %.0fmV、校正 %.3f）\n", battV(), mvWt, vk);
      else if (wtOk) Serial.printf("水温 %.1f℃（%.1fΩ、D32 %.0fmV、校正 %u 点）\n", wtC, wtR, mvWt, (unsigned)wt.n);
      else Serial.printf("水温 センサーなし（D32 %.0fmV）\n", mvWt);
    } else if (line.length()) {
      Serial.println("st と打つと今の値が出ます");
    }
    line = "";
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_RPM, INPUT);          // 4.7kΩ で 3V3 へ引き上げてある
  pinMode(PIN_MAP, INPUT);
  pinMode(PIN_WT, INPUT);
  analogSetPinAttenuation(PIN_MAP, ADC_11db);
  analogSetPinAttenuation(PIN_WT, ADC_11db);
  buildMap();
  for (int r = 0; r < 12; r++) RAXF[r] = RAX[r];
  for (int l = 0; l < 8; l++) KAXF[l] = KAX[l];

  prefs.begin("mapmon", false);
  kpaOfs = prefs.getFloat("ofs", 0);
  mst = prefs.getUChar("mst", 2);
  if (mst > 2) mst = 2;
  if (prefs.getBytesLength("wt") == sizeof(WtCal)) prefs.getBytes("wt", &wt, sizeof(WtCal));
  if (wt.pu < 10 || wt.pu > 20000) wt.pu = 100;
  wm = prefs.getUChar("wm", 1) ? 1 : 0;
  vk = prefs.getFloat("vk", 1.0f);
  if (!(vk > 0.8f && vk < 1.25f)) vk = 1.0f;
  if (wt.n > wtemp::MAXP) wt.n = 0;
  for (int i = 0; i < wt.n; i++)
    if (!(wt.r[i] > 0.5f && wt.r[i] < 1e6f) || wt.t[i] < -400 || wt.t[i] > 1500) { wt.n = 0; break; }
  if (prefs.getBytesLength("h") == sizeof(hist)) prefs.getBytes("h", hist, sizeof(hist));
  else memset(hist, 0, sizeof(hist));
  histTotal = prefs.getFloat("ht", 0);

  mvF = analogReadMilliVolts(PIN_MAP);
  rawWt = analogRead(PIN_WT);
  mvWt = analogReadMilliVolts(PIN_WT);
  wtUpdate();
  attachInterrupt(digitalPinToInterrupt(PIN_RPM), onSpark, RISING);   // 火花＝PC817 が切れる＝LOW→HIGH

  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  WiFi.setSleep(false);
  setupWeb();
  Serial.printf("\nマップ見る君 %s  Wi-Fi %s / %s  http://%s\n", FW_VER, AP_SSID, AP_PASS,
                WiFi.softAPIP().toString().c_str());
}

void loop() {
  static uint32_t tAdc = 0, tCalc = 0, tHist = 0, tSave = 0, tLed = 0, tWt = 0;
  uint32_t now = millis();

  if (now - tAdc >= 4) {            // 負圧：4ms ごと、なめらかに（約 25ms）
    tAdc = now;
    float mv = analogReadMilliVolts(PIN_MAP);
    mvF += (mv - mvF) * 0.15f;
    // センサーが無い時は 4.7kΩ で 0V になる。大気で MPX4250AP 約 1.2V・スズキ 約 1.8V・トヨタ型 約 2.5V（D34）
    mapOk = mvF > 60.0f && mvF < 3200.0f;
  }
  if (now - tWt >= 50) {            // 水温（ゆっくりでいい）
    tWt = now;
    float raw = analogRead(PIN_WT);
    float mv = analogReadMilliVolts(PIN_WT);
    rawWt += (raw - rawWt) * 0.15f;
    mvWt += (mv - mvWt) * 0.15f;
    wtUpdate();
  }
  if (now - tCalc >= 20) { tCalc = now; calcRpm(); }

  if (now - tHist >= 100) {         // 滞在：0.1 秒ごとに今のマスへ足す
    float dt = (now - tHist) / 1000.0f;
    tHist = now;
    if (rpmNow > 0 && dt < 1.0f) {
      float k = mapOk ? kpaNow() : 100.0f;
      int r = nearIdx(RAXF, 12, rpmNow), l = nearIdx(KAXF, 8, k);
      hist[r][l] += dt; histTotal += dt; histDirty = true;
    }
  }
  // 滞在を覚える：1 分ごと と、エンジンが止まった時（キー OFF で消えるのは最後の 1 分まで）
  static bool wasRun = false;
  bool run = rpmNow > 0;
  if (histDirty && ((now - tSave >= 60000) || (wasRun && !run))) { tSave = now; saveHist(); }
  wasRun = run;

  // LED：回転が来ていれば点灯、来ていなければ 1 秒に 1 回点滅
  if (rpmNow > 0) digitalWrite(PIN_LED, HIGH);
  else if (now - tLed >= 500) { static bool on = false; tLed = now; on = !on; digitalWrite(PIN_LED, on ? HIGH : LOW); }

  server.handleClient();
  serialCmd();
}
