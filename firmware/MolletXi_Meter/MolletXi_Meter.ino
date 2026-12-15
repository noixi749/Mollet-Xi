/*
  Mollet Xi  メーター変換器（7×9cm の基板 1 枚）   MolletXi_Meter  2.5
  ----------------------------------------------------------------------
  役目：L500V にミライース（LA300S）のメーターを付けるため、
        LA300S の車のコンピュータ（エンジン・CVT・ABS など）の代わりに CAN を流す。

    ・車速    L500V の車速センサーのパルス → 0x080・0x021・0x052・0x055 の 4 か所
              （2.5.4）目が疲れないように：1 回転の倍数で平均して、smooth 秒（最初 0.5）でなめらかにし、
              0.4 km/h より小さい揺れはメーターに出さない。止まったらすぐ 0
    ・距離計（2.5.5）メーターの距離計は車速ではなく「距離の数」で進む：0x028 D1 と 0x05A D6 の 6 ビットの回る数。
              LA300S の走行の記録で 1km あたり約 5100。送っている速さから作って流す（odoadd もこれで進む）
    ・ほか    LA300S の実車で記録した「止まってアイドリング中・異常なし」の中身を、
              記録と同じ間隔で 36 種類流し続ける。メーターは全部のコンピュータが
              つながっていると思うので、警告灯を点けない
    ・スモール（2.5.1）線は読まない。tail on でメーターを夜の明るさ（0x080 と 0x04A のスモールの印を立てる）、
              tail off で昼の明るさ（最初は off）。どちらも覚えておく
    ・シフト  0x05A（メーターのシフト表示）。最初は速度で（2.5.2）：電源を入れたら P、走り出したら（2 km/h 以上）D、
              止まったら（0 km/h が 1 秒）N。バックランプの線（D32・2.5.3）が 12V の間は R。
              P・R・N・D の線を全部つなぐ時は shift auto
    ・メーター自身が出している ID は、聞こえたら自動で送るのをやめる（覚えておく）
    ・タコ（2.1）プラグコードに巻いた線の火花 → 回転数。tachoid で選んだ車速の ID だけに
              「回転 ÷ 100」を入れると、メーターのでかい数字が回転になる（68 ＝ 6800 回転）。
              ほかの ID には本当の車速を入れたままなので、距離計は狂わない（idtest で確かめてから）
    ・液晶の「IDLE STOP」の時間（2.2）この数字がどの ID から来ているかを lcdscan で探す。
              見つかったら、そこに回転を出せるか試す
    ・距離計を進める（2.3）付け替えたメーターの距離を、車の本当の距離に合わせる。机の上で
              速い車速を流して、決めた km だけ進めたら自動で止まる（odoadd）。電源が切れても続きから。
              車速センサーにパルスが来たら（車が動いたら）すぐやめる。進めるだけで、戻すことはできない
    ・Bluetooth（2.5）スマホから「MolletXi-Meter」に Bluetooth（SPP）でつなぐと、USB と同じコマンドが使える。
    ・車速を流す（2.5.6）Bluetooth から kmhon が来たら、0.1 秒ごとに「@K 45.3」（km/h）を Bluetooth にだけ流す。
              マップ見る君のアプリが車速をもらうのに使う。kmhoff か、スマホが切れたら止める。kmhon・kmhoff は画面に出さない
              （2.5.7）「@K 速さ パルスの数 最後のパルスの時刻us 今の時刻us 1kmのパルス数」にした。アプリが加速度と馬力を出すのに使う
              書き込む君の「Bluetooth で書き込む」で、USB を挿さずにファームを入れ替えられる（ota）。
              2.4 以前からの最初の 1 回だけは USB で書く

  元にした記録：2026-12-05 LA300S 実車（500kbps・11bit・36 種類・約 1,230 件/秒）
    車速   0x080 D0-1（上位が先）× 0.01 km/h、20ms ごと。021 D1-2・052 D4-5 も同じ値
    車輪速 0x055 13 ビット × 4 輪（1 ＝ 約 0.041 km/h）
    回転   0x040 D0-1 × 0.78125 rpm（ここでは記録の 800 回転くらいのまま）
    シフト 0x05A D0  P=80 R=40 N=20 D=10（切り替え中は 00）
    スモール 0x080 D2 の 0x40、0x04A D0 の 0x01
    ベルト 0x180 D0 の 0x01 ＝ 外している（ここではいつも「付けている」）
    最後の 1 バイト ＝ チェックサム：ID の上位＋下位＋長さ＋データを全部足した下 8 ビット
                      （020・028・4xx・63B 以外の全部）

  配線（ESP32 DevKit 30ピン ESP32-WROOM-32）
    D25 (GPIO25) … SN65HVD230 の CTX（TX と書いてある足）
    D26 (GPIO26) … SN65HVD230 の CRX（RX と書いてある足）
    3V3 / GND    … SN65HVD230 の 3V3 / GND
    D27 (GPIO27) … 車速センサー入力（PC817 の 4番。4.7kΩ で 3V3 へ引き上げ）
    D33 (GPIO33) … メーター 10番 SPDO の読み返し（1N5817 を通す。帯はメーター側。10kΩ で 3V3 へ引き上げ）
    D2  (GPIO2)  … 基板の青い LED（状態表示）
    VIN          … 降圧 5V（基板の MP1584）
    SN65HVD230 の CANH → メーター 9番（P 線）、CANL → メーター 8番（W 線）。2本はよる。
   〔2.0 で増えた入力・どれも無くても動く。1 枚基板ではシフトは付けていない〕
    D32 (GPIO32) … バックランプの線（2.5.3。前のスモールの入口をそのまま使う：12V の線 → 2.2kΩ → PC817 の 1番、
                    2番は GND。4番 → D32、3番 → GND）。スモールの線はもうつながない（つなぐとライトで R になる）
    D18 (GPIO18) … シフト P（同じ形の PC817。そのレンジの時だけ 12V になる線）
    D19 (GPIO19) … シフト R
    D21 (GPIO21) … シフト N
    D22 (GPIO22) … シフト D
   〔2.1 で増えた入力〕
    D14 (GPIO14) … 回転（プラグコードに 3〜5 回巻いた線 → 10kΩ → 2N3904 のベース。コレクタ → D14、
                    10kΩ で 3V3 へ引き上げ。火花で LOW）。1 回転に何回火花が来るかは rpmppr で決める
    ※ 足を変える時は下の PIN_ の数字を変える。入力はどれも「GND に落ちたら入」（中で 3V3 に引き上げ）

  Arduino IDE の設定（ツール）
    ボード：esp32 → ESP32 Dev Module
    Partition Scheme：Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS)（2.5 から。Bluetooth で大きいので）
    ライブラリ：いらない（TWAI・Preferences・BluetoothSerial・Update は最初から入っている）
  シリアルモニタ：115200bps、改行は「LF」か「CRおよびLF」。help で一覧が出る。
*/

#include <Arduino.h>
#include <Preferences.h>
#include <Update.h>
#include "BluetoothSerial.h"
#include "driver/twai.h"

#define FW_VER "2.5.7"
#define BT_NAME "MolletXi-Meter"

// ---------------------------------------------------------------- ピン
static const gpio_num_t PIN_CAN_TX = GPIO_NUM_25;
static const gpio_num_t PIN_CAN_RX = GPIO_NUM_26;
static const int PIN_SPEED = 27;
static const int PIN_SPDO  = 33;
static const int PIN_LED   = 2;
static const int PIN_REV   = 32;                     // バックランプの線（2.5.3）
static const int PIN_RPM   = 14;
static const int PIN_SFT[4] = {18, 19, 21, 22};          // P R N D
static const uint8_t SFT_CODE[4] = {0x80, 0x40, 0x20, 0x10};
static const char* SFT_NAME[4] = {"P", "R", "N", "D"};

// ---------------------------------------------------------------- 流す中身（LA300S の記録・500 秒の所）
// ID, 長さ, 間隔 ms, チェックサムあり, データ（チェックサムのバイトは送る時に計算し直す）
struct Msg {
  uint16_t id;
  uint8_t  dlc;
  uint16_t per;
  uint8_t  cs;
  uint8_t  d[8];
};
static const Msg TABLE[] = {
  {0x020, 3,   12, 0, {0x00, 0x00, 0x00}},
  {0x021, 8,   12, 1, {0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x69}},  // D1-2 車速、D0 0x20 ブレーキ
  {0x028, 3,   18, 0, {0x00, 0x00, 0x00}},                                // D0 上 3 ビット：IG ON の球切れ確認、D1 距離の数
  {0x040, 8,   16, 1, {0x04, 0x0A, 0x02, 0x12, 0xFF, 0x00, 0xA1, 0x0A}},  // D0-1 回転 × 0.78125
  {0x042, 8,   16, 1, {0x00, 0x00, 0x00, 0x54, 0x46, 0x04, 0x00, 0xE8}},
  {0x044, 8,   16, 1, {0x01, 0x24, 0xED, 0x00, 0x00, 0x40, 0x02, 0xA0}},
  {0x045, 8,   16, 1, {0x01, 0x50, 0x00, 0x16, 0x00, 0x5D, 0x04, 0x15}},  // エンジンの状態（D6 0x04 が消えた時にチェックランプ）
  {0x046, 8,   16, 1, {0x00, 0xF2, 0x00, 0x64, 0x00, 0x64, 0x00, 0x08}},
  {0x04A, 8,   16, 1, {0x84, 0x00, 0x02, 0x14, 0x01, 0x6E, 0x2B, 0x86}},  // D0 0x01 スモール
  {0x04C, 8,   16, 1, {0x24, 0x00, 0x00, 0x00, 0x00, 0x06, 0x80, 0xFE}},
  {0x04D, 8,   16, 1, {0x00, 0x00, 0x03, 0xE8, 0x00, 0x00, 0x00, 0x40}},
  {0x04E, 8,   16, 1, {0x8F, 0x14, 0x00, 0x00, 0x00, 0x00, 0x32, 0x2B}},
  {0x04F, 8,   16, 1, {0x32, 0x00, 0x00, 0x00, 0x00, 0x3F, 0xFF, 0xC7}},
  {0x052, 8,   16, 1, {0x00, 0x00, 0x00, 0x40, 0x00, 0x00, 0x00, 0x9A}},  // D4-5 車速、D3 0x80 動いている
  {0x055, 8,   18, 1, {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x5D}},  // 車輪速 13 ビット × 4
  {0x05A, 8,   33, 1, {0x80, 0x00, 0xF0, 0x1F, 0xFB, 0x00, 0x00, 0xEC}},  // D0 シフト、D6 距離の数
  {0x060, 8,   16, 1, {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1E, 0x86}},
  {0x062, 8,   66, 1, {0x82, 0x00, 0x20, 0x02, 0xAA, 0x8A, 0xAB, 0xED}},
  {0x06B, 4,   24, 1, {0x00, 0x00, 0x00, 0x6F}},
  {0x080, 4,   20, 1, {0x00, 0x00, 0x04, 0x88}},                          // D0-1 車速、D2 0x40 スモール
  {0x0BA, 4,   24, 1, {0x06, 0x10, 0x00, 0xD4}},
  {0x180, 4,  100, 1, {0x01, 0x80, 0x01, 0x07}},                          // D0 0x01 ベルトを外している
  {0x250, 8, 5000, 1, {0x42, 0x32, 0x30, 0x37, 0x33, 0x30, 0x30, 0xC8}},  // 部品番号（文字）
  {0x251, 8, 5000, 1, {0x08, 0x16, 0x8D, 0xA0, 0x00, 0x00, 0x00, 0xA6}},
  {0x322, 8,   48, 1, {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80, 0xAD}},
  {0x3D1, 5,  205, 1, {0x89, 0x57, 0x30, 0x1D, 0x06}},
  {0x48A, 8, 4200, 0, {0x33, 0x37, 0x45, 0x41, 0x31, 0x41, 0x30, 0x30}},  // 部品番号（文字）
  {0x48B, 8, 4200, 0, {0x12, 0x46, 0x71, 0xC8, 0x00, 0x00, 0x00, 0x00}},
  {0x48C, 8, 4200, 0, {0x42, 0x32, 0x30, 0x35, 0x30, 0x20, 0x20, 0x20}},  // 部品番号（文字）
  {0x4C1, 8, 1000, 0, {0x01, 0x00, 0x01, 0x11, 0x00, 0x00, 0x00, 0x00}},  // 4Cx・4Dx：各コンピュータの「いるよ」
  {0x4C2, 8, 1000, 0, {0x02, 0x00, 0x11, 0x00, 0x00, 0x00, 0x00, 0x00}},
  {0x4C3, 8, 1000, 0, {0x04, 0x00, 0xB1, 0x00, 0x00, 0x00, 0x00, 0x00}},
  {0x4C8, 8, 1000, 0, {0x09, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}},
  {0x4D1, 8, 1000, 0, {0x1B, 0x00, 0x11, 0x01, 0x00, 0x00, 0x00, 0x00}},
  {0x4DF, 8, 1000, 0, {0x1F, 0x00, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00}},
  {0x63B, 8, 1000, 0, {0x00, 0x00, 0x44, 0x75, 0x00, 0x00, 0x1E, 0x78}},  // D2-3 IG ON の回数、D6-7 IG ON からの時間（0.1 秒）
};
static const int NMSG = sizeof(TABLE) / sizeof(TABLE[0]);

// 0x055 の 4 輪：1 あたりの km/h（記録から。前と後ろで少し違う）
static const float WHEEL_K[4] = {0.041023f, 0.041058f, 0.041304f, 0.041283f};

uint32_t nextAt[NMSG];
uint32_t sentN[NMSG];
bool     isOwn[NMSG];       // メーター自身が出している（送らない）
bool     isSkip[NMSG];      // 手で止めた
bool     hasOvr[NMSG];      // set で一時的に中身を変えている
uint8_t  ovr[NMSG][8];

// 関数の引数に使う型はここ（最初の関数より前）に置く。Arduino は関数の宣言をこの下に自動で足すので、
// 型が後ろにあると「Debounce was not declared」などでコンパイルできない
struct Debounce {
  int pin;
  bool state;        // true＝入（GND に落ちている）
  bool raw;
  uint32_t since;
};
enum Mode { M_IDLE, M_RUN, M_SEND };
// 距離計を進める仕事（電源が切れても続けられるよう保存する）
struct OdoJob {
  uint32_t magic;
  double remainKm;
  double doneKm;
  float kmh;
};
static const uint32_t ODO_MAGIC = 0x4F444F31;
OdoJob odo = {0, 0, 0, 0};
bool odoActive = false;
uint32_t odoLastMs = 0, odoSaveMs = 0, odoSpd0 = 0;
void odoTick();

// ---------------------------------------------------------------- Bluetooth（2.5）
// スマホから Bluetooth（SPP）で「MolletXi-Meter」につなぐと、USB のモニタと同じコマンドが使える。
// 表示は USB と Bluetooth の両方に出る。書き込む君の「Bluetooth で書き込む」は ota で新しいファームを受け取る
BluetoothSerial SerialBT;
volatile bool btReady = false;      // Bluetooth が動いている
volatile bool btStarting = false;   // 動かし始めている途中
bool btOff = false;                 // bt off で止めた（保存。次に電源を入れても止めたまま）
bool cmdFromBt = false;             // 今のコマンドは Bluetooth から来た
uint32_t btMuteUntil = 0;           // スマホが受け取っていない時、しばらく Bluetooth に出さない

// Bluetooth で来た字：Bluetooth の仕事（core 0）が入れて、loop（core 1）が取り出す
static const uint32_t BTQ = 16384;
uint8_t btq[BTQ];
volatile uint32_t btqHead = 0, btqTail = 0, btqLost = 0;
portMUX_TYPE btqMux = portMUX_INITIALIZER_UNLOCKED;

void btOnData(const uint8_t* b, size_t n) {
  portENTER_CRITICAL(&btqMux);
  for (size_t i = 0; i < n; i++) {
    uint32_t nh = (btqHead + 1) % BTQ;
    if (nh == btqTail) { btqLost += n - i; break; }
    btq[btqHead] = b[i];
    btqHead = nh;
  }
  portEXIT_CRITICAL(&btqMux);
}

size_t btReadBytes(uint8_t* dst, size_t max) {
  size_t k = 0;
  portENTER_CRITICAL(&btqMux);
  while (k < max && btqTail != btqHead) {
    dst[k++] = btq[btqTail];
    btqTail = (btqTail + 1) % BTQ;
  }
  portEXIT_CRITICAL(&btqMux);
  return k;
}

bool btHasClient() { return btReady && SerialBT.hasClient(); }

const char* btStateText() {
  if (btOff) return "止めている（bt on で動かす）";
  if (!btReady) return "動き出すところ";
  return SerialBT.hasClient() ? BT_NAME "・スマホとつながっている" : BT_NAME "・待っている（スマホからつなぐ）";
}

// 表示：USB と Bluetooth の両方に出す。Bluetooth には 1 行ずつまとめて送る
class Console : public Print {
 public:
  using Print::write;
  size_t write(uint8_t c) override { return write(&c, 1); }
  size_t write(const uint8_t* b, size_t len) override {
    Serial.write(b, len);
    if (btHasClient()) {
      for (size_t i = 0; i < len; i++) {
        bb[bn++] = b[i];
        if (b[i] == '\n' || bn == sizeof(bb)) flushBt();
      }
    }
    return len;
  }
  void flushBt() {
    if (bn && btHasClient() && (int32_t)(millis() - btMuteUntil) >= 0) {
      uint32_t t0 = millis();
      SerialBT.write(bb, bn);
      if (millis() - t0 > 100) btMuteUntil = millis() + 5000;   // 受け取っていない：5 秒出さない（CAN を止めない）
    }
    bn = 0;
  }
 private:
  uint8_t bb[256];
  size_t bn = 0;
};
Console Con;

void btInitTask(void*) {
  SerialBT.onData(btOnData);
  bool ok = SerialBT.begin(BT_NAME, false, true);    // Classic だけ（BLE は使わない）
  if (ok && btOff) { SerialBT.end(); ok = false; }    // 動き出す間に bt off された
  btReady = ok;
  btStarting = false;
  vTaskDelete(NULL);
}

// Bluetooth は別の仕事（core 0）で動かし始める。loop は待たずに CAN を流し続ける
void btLaunch() {
  if (btReady || btStarting || btOff) return;
  btStarting = true;
  if (xTaskCreatePinnedToCore(btInitTask, "btinit", 6144, NULL, 1, NULL, 0) != pdPASS) btStarting = false;
}

int findMsg(uint16_t id) {
  for (int i = 0; i < NMSG; i++) if (TABLE[i].id == id) return i;
  return -1;
}

// ---------------------------------------------------------------- 設定（電源を切っても残る）
#define CFG_MAGIC 0x4D583230UL   // "MX20"
#define MAX_IDS 24

struct Config {
  uint32_t magic;
  uint16_t kbps;          // CAN の速さ（LA300S は 500）
  uint8_t  ppr;           // 車速センサー 1 回転のパルス数
  uint8_t  autorun;       // 1＝電源を入れたら変換
  uint16_t spdoPpk;       // メーター 10番の 1km あたりのパルス数
  float    adj;           // 車速の補正 %
  uint8_t  tailMode;      // 1 tail on（夜の明るさ）、2 tail off（昼）。線は 2.4 から読まない
  uint8_t  shiftMode;     // 0 速度で（2.5.2 から・最初）、1 線で、2 固定、4 出さない（00）
  uint8_t  shiftFixed;    // 固定の時の値
  uint8_t  shiftOther;    // 線の時、P・R・N・D どれも来ない（2・L）時の値
  uint8_t  nOwn;          // メーター自身が出している ID（自動で覚える）
  uint8_t  nSkip;         // 手で止めた ID
  uint16_t own[MAX_IDS];
  uint16_t skip[MAX_IDS];
  // 2.1 で増えた所（2.0 の設定はそのまま読める）
  uint8_t  rpmPpr10;      // 1 回転の火花の数 × 10（プラグコード 1 本・デスビなら 5）
  uint8_t  tachoMode;     // 0 使わない、1 使う
  uint8_t  tachoMask;     // 回転を入れる車速の ID（1＝080、2＝021、4＝052、8＝055）
};
// 2.0 の設定の形（読み込みの時だけ使う）
struct ConfigV20 {
  uint32_t magic; uint16_t kbps; uint8_t ppr; uint8_t autorun; uint16_t spdoPpk; float adj;
  uint8_t tailMode, shiftMode, shiftFixed, shiftOther, nOwn, nSkip;
  uint16_t own[MAX_IDS]; uint16_t skip[MAX_IDS];
};
Config cfg;
Preferences prefs;

void setDefaults() {
  memset(&cfg, 0, sizeof(cfg));
  cfg.magic = CFG_MAGIC;
  cfg.kbps = 500;
  cfg.ppr = 4;
  cfg.autorun = 1;
  cfg.spdoPpk = 2548;      // JIS の 4 パルス（637 回転 × 4）
  cfg.adj = 100.0f;
  cfg.tailMode = 2;
  cfg.shiftMode = 0;
  cfg.shiftFixed = 0x10;
  cfg.shiftOther = 0x00;
  cfg.rpmPpr10 = 5;
  cfg.tachoMode = 0;
  cfg.tachoMask = 0;
}

void applyLists() {
  for (int i = 0; i < NMSG; i++) {
    isOwn[i] = false;
    isSkip[i] = false;
  }
  for (int k = 0; k < cfg.nOwn && k < MAX_IDS; k++) {
    int i = findMsg(cfg.own[k]);
    if (i >= 0) isOwn[i] = true;
  }
  for (int k = 0; k < cfg.nSkip && k < MAX_IDS; k++) {
    int i = findMsg(cfg.skip[k]);
    if (i >= 0) isSkip[i] = true;
  }
}

void loadCfg() {
  setDefaults();
  if (prefs.begin("mxmeter2", true)) {
    Config c;
    size_t len = prefs.getBytesLength("cfg");
    if (len == sizeof(Config)) {
      prefs.getBytes("cfg", &c, sizeof(Config));
      if (c.magic == CFG_MAGIC) cfg = c;
    } else if (len == sizeof(ConfigV20)) {          // 2.0 の設定：あるだけ使って、増えた所は最初の値
      ConfigV20 o;
      prefs.getBytes("cfg", &o, sizeof(ConfigV20));
      if (o.magic == CFG_MAGIC) {
        cfg.kbps = o.kbps; cfg.ppr = o.ppr; cfg.autorun = o.autorun; cfg.spdoPpk = o.spdoPpk; cfg.adj = o.adj;
        cfg.tailMode = o.tailMode; cfg.shiftMode = o.shiftMode; cfg.shiftFixed = o.shiftFixed; cfg.shiftOther = o.shiftOther;
        cfg.nOwn = o.nOwn; cfg.nSkip = o.nSkip;
        memcpy(cfg.own, o.own, sizeof(cfg.own)); memcpy(cfg.skip, o.skip, sizeof(cfg.skip));
      }
    }
    prefs.end();
  }
  if (cfg.kbps != 125 && cfg.kbps != 250 && cfg.kbps != 1000) cfg.kbps = 500;
  if (cfg.nOwn > MAX_IDS) cfg.nOwn = 0;
  if (cfg.nSkip > MAX_IDS) cfg.nSkip = 0;
  if (cfg.rpmPpr10 < 5 || cfg.rpmPpr10 > 80) cfg.rpmPpr10 = 5;
  if (cfg.tachoMode > 1) cfg.tachoMode = 0;
  cfg.tachoMask &= 0x0F;
  if (cfg.tailMode != 1) cfg.tailMode = 2;   // 2.3 の「線で」（0）は消灯
  applyLists();
}

void saveCfg() {
  if (prefs.begin("mxmeter2", false)) {
    prefs.putBytes("cfg", &cfg, sizeof(Config));
    prefs.end();
  }
}

bool listHas(const uint16_t* l, uint8_t n, uint16_t id) {
  for (int k = 0; k < n; k++) if (l[k] == id) return true;
  return false;
}

bool listAdd(uint16_t* l, uint8_t* n, uint16_t id) {
  if (listHas(l, *n, id) || *n >= MAX_IDS) return false;
  l[(*n)++] = id;
  return true;
}

bool listDel(uint16_t* l, uint8_t* n, uint16_t id) {
  for (int k = 0; k < *n; k++) {
    if (l[k] != id) continue;
    for (int j = k; j + 1 < *n; j++) l[j] = l[j + 1];
    (*n)--;
    return true;
  }
  return false;
}

// ---------------------------------------------------------------- パルスの時刻を覚える（割り込み）
#define RING 64

volatile uint32_t spdRing[RING];
volatile uint8_t  spdHead = 0;
volatile uint32_t spdCount = 0;
volatile uint32_t spdLast = 0;

void IRAM_ATTR isrSpeed() {
  uint32_t now = micros();
  if (now - spdLast < 800) return;          // 1.25kHz より速いのはノイズ
  spdLast = now;
  spdRing[spdHead] = now;
  spdHead = (spdHead + 1) % RING;
  spdCount = spdCount + 1;
}

volatile uint32_t spdoRing[RING];
volatile uint8_t  spdoHead = 0;
volatile uint32_t spdoCount = 0;
volatile uint32_t spdoLast = 0;

void IRAM_ATTR isrSpdo() {
  uint32_t now = micros();
  if (now - spdoLast < 500) return;
  spdoLast = now;
  spdoRing[spdoHead] = now;
  spdoHead = (spdoHead + 1) % RING;
  spdoCount = spdoCount + 1;
}

volatile uint32_t rpmRing[RING];
volatile uint8_t  rpmHead = 0;
volatile uint32_t rpmCount = 0;
volatile uint32_t rpmLast = 0;

void IRAM_ATTR isrRpm() {
  uint32_t now = micros();
  if (now - rpmLast < 1500) return;         // 火花のあとの揺れ（1.5ms 以内）は数えない
  rpmLast = now;
  rpmRing[rpmHead] = now;
  rpmHead = (rpmHead + 1) % RING;
  rpmCount = rpmCount + 1;
}

// 直近のパルスから周波数（Hz）。止まったら 0 に落ちていく
// per：1 回転のパルス数。その倍数で平均すると、磁石の間隔のむらで揺れない（2.5.4）
float ringFreq(const volatile uint32_t* ring, const volatile uint8_t* head, const volatile uint32_t* count, int per) {
  uint32_t t[RING];
  uint8_t h;
  uint32_t c;
  noInterrupts();
  for (int i = 0; i < RING; i++) t[i] = ring[i];
  h = *head;
  c = *count;
  interrupts();
  if (c < 2) return 0;
  uint32_t now = micros();
  uint32_t newest = t[(h + RING - 1) % RING];
  uint32_t age = now - newest;
  if (age > 1500000UL) return 0;                     // 1.5 秒パルスが無い → 止まっている
  int avail = c < RING ? (int)c : RING;
  int k = 1;
  uint32_t oldest = newest;
  for (int i = 2; i <= avail; i++) {
    uint32_t ti = t[(h + RING - i) % RING];
    if (k >= 2 && (newest - ti) > 500000UL) break;   // 0.5 秒ぶんで平均
    oldest = ti;
    k = i;
  }
  if (per > 1 && k - 1 >= per) {                     // 1 回転の倍数に切る
    k = 1 + ((k - 1) / per) * per;
    oldest = t[(h + RING - k) % RING];
  }
  if (k < 2 || newest == oldest) return 0;
  float f = (k - 1) * 1e6f / (float)(newest - oldest);
  float fAge = 1e6f / (float)age;                    // 次のパルスが遅れている時は落としていく
  if (age > (uint32_t)(1.2e6f / f) && fAge < f) f = fAge;
  return f;
}

float sensorKmh() {
  float f = ringFreq(spdRing, &spdHead, &spdCount, cfg.ppr);
  float ppk = 637.0f * cfg.ppr;                      // 1km あたりのパルス
  return f * 3600.0f / ppk * cfg.adj / 100.0f;
}

float spdoKmh() {
  float f = ringFreq(spdoRing, &spdoHead, &spdoCount, 1);
  return f * 3600.0f / cfg.spdoPpk;
}

float engineRpm() {
  float f = ringFreq(rpmRing, &rpmHead, &rpmCount, 1);
  return f * 60.0f * 10.0f / cfg.rpmPpr10;
}

// ---------------------------------------------------------------- シフトの線（ばたつきを消す）
Debounce dbRev = {PIN_REV, false, false, 0};
bool revOff = false;              // rev off（保存）：バックランプの線を見ない
Debounce dbSft[4] = {{PIN_SFT[0], false, false, 0}, {PIN_SFT[1], false, false, 0}, {PIN_SFT[2], false, false, 0}, {PIN_SFT[3], false, false, 0}};
uint8_t lastShift = 0x00;

void dbUpdate(Debounce& d, uint32_t ms, uint32_t stableMs) {
  bool r = digitalRead(d.pin) == LOW;
  if (r != d.raw) {
    d.raw = r;
    d.since = ms;
  } else if (r != d.state && ms - d.since >= stableMs) {
    d.state = r;
  }
}

void readInputs() {
  uint32_t ms = millis();
  dbUpdate(dbRev, ms, 100);
  for (int i = 0; i < 4; i++) dbUpdate(dbSft[i], ms, 50);
}

// バックランプの線が 12V（D32 が GND に落ちている）
bool revOn() { return !revOff && dbRev.state; }

// スモールの印：tail on の時だけ立てる（メーターが夜の明るさになる）
bool tailOn() { return cfg.tailMode == 1; }

int shiftTest = -1;    // shifttest の間だけ使う値
// 速度でシフト表示（2.5.2）：電源を入れたら P、走り出したら D、止まったら N（下の kmhShiftTick）
uint8_t kmhShift = 0x80;
uint32_t kmhZeroSince = 0;

uint8_t shiftCode() {
  if (shiftTest >= 0) return (uint8_t)shiftTest;
  if (cfg.shiftMode == 4) return 0x00;
  if (cfg.shiftMode == 2) return cfg.shiftFixed;
  if (cfg.shiftMode != 1) return revOn() ? 0x40 : kmhShift;   // 0：速度で（バックランプが点いていれば R）
  int on = -1, cnt = 0;
  for (int i = 0; i < 4; i++) if (dbSft[i].state) { on = i; cnt++; }
  if (cnt == 1) lastShift = SFT_CODE[on];
  else if (cnt == 0) lastShift = cfg.shiftOther;
  // 2 本以上が同時に入っている時は、前の値のまま
  return lastShift;
}

// ---------------------------------------------------------------- LED
enum Led { LED_IDLE, LED_RUN, LED_BUSY };
Led ledMode = LED_IDLE;
uint32_t txFailRecent = 0;

void ledTick() {
  uint32_t ms = millis();
  bool on;
  if (ledMode == LED_BUSY) on = (ms / 100) % 2;
  else if (ledMode == LED_RUN) on = txFailRecent > 20 ? (ms / 100) % 2 : true;
  else on = (ms % 1000) < 150;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

// ---------------------------------------------------------------- CAN
static const twai_timing_config_t T125 = TWAI_TIMING_CONFIG_125KBITS();
static const twai_timing_config_t T250 = TWAI_TIMING_CONFIG_250KBITS();
static const twai_timing_config_t T500 = TWAI_TIMING_CONFIG_500KBITS();
static const twai_timing_config_t T1M  = TWAI_TIMING_CONFIG_1MBITS();

bool canOn = false;
uint32_t txOk = 0, txFail = 0, rxCount = 0;

void canEnd() {
  if (!canOn) return;
  twai_stop();
  twai_driver_uninstall();
  canOn = false;
}

bool canBegin(uint16_t kbps) {
  canEnd();
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(PIN_CAN_TX, PIN_CAN_RX, TWAI_MODE_NORMAL);
  g.tx_queue_len = 48;
  g.rx_queue_len = 64;
  g.alerts_enabled = TWAI_ALERT_BUS_OFF | TWAI_ALERT_BUS_RECOVERED;
  const twai_timing_config_t* t = &T500;
  if (kbps == 125) t = &T125;
  else if (kbps == 250) t = &T250;
  else if (kbps == 1000) t = &T1M;
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  if (twai_driver_install(&g, t, &f) != ESP_OK) {
    Con.println("!! CAN の準備に失敗（ピンの設定を確認）");
    return false;
  }
  if (twai_start() != ESP_OK) {
    twai_driver_uninstall();
    Con.println("!! CAN を始められない");
    return false;
  }
  canOn = true;
  return true;
}

void canService() {
  if (!canOn) return;
  uint32_t al = 0;
  if (twai_read_alerts(&al, 0) == ESP_OK) {
    if (al & TWAI_ALERT_BUS_OFF) twai_initiate_recovery();
    if (al & TWAI_ALERT_BUS_RECOVERED) twai_start();
  }
}

bool canSend(uint16_t id, const uint8_t* d, uint8_t dlc) {
  if (!canOn) return false;
  twai_message_t m = {};
  m.identifier = id;
  m.data_length_code = dlc > 8 ? 8 : dlc;
  memcpy(m.data, d, m.data_length_code);
  if (twai_transmit(&m, 0) == ESP_OK) {
    txOk++;
    if (txFailRecent) txFailRecent--;
    return true;
  }
  txFail++;
  if (txFailRecent < 100) txFailRecent++;
  return false;
}

// ---------------------------------------------------------------- 1 件ぶんの中身を作る
uint8_t checksum(uint16_t id, const uint8_t* d, uint8_t dlc) {
  uint32_t s = (id & 0xFF) + (id >> 8) + dlc;
  for (int i = 0; i + 1 < dlc; i++) s += d[i];
  return s & 0xFF;
}

void putWheels(uint8_t* d, float kmh) {
  uint64_t acc = 0;
  for (int w = 0; w < 4; w++) {
    float rf = kmh / WHEEL_K[w];
    if (rf < 0) rf = 0;
    if (rf > 8191) rf = 8191;
    uint64_t r = (uint64_t)(rf + 0.5f);
    acc |= r << (51 - 13 * w);           // 先頭から 13 ビットずつ（D0 の一番上から）
  }
  for (int i = 0; i < 7; i++) d[i] = (acc >> (56 - 8 * i)) & 0xFF;
}

Mode mode = M_IDLE;
float fixedKmh = 0;

// 車速を入れている 4 か所（でかい数字・距離計がどれを見ているかを試すため、別々に変えられる）
static const uint16_t GRP_ID[4] = {0x080, 0x021, 0x052, 0x055};
float grpOvr[4] = {-1, -1, -1, -1};   // idtest・only の間だけ使う（-1＝使わない）
float rpmTest = -1;                   // tachotest の間だけ使う回転

int grpOf(uint16_t id) {
  for (int g = 0; g < 4; g++) if (GRP_ID[g] == id) return g;
  return -1;
}

float curRpm() {
  if (rpmTest >= 0) return rpmTest;
  return engineRpm();
}

// その場所に入れる値（km/h）。タコの場所には「回転 ÷ 100」
float grpKmh(int g, float kmh) {
  if (grpOvr[g] >= 0) return grpOvr[g];
  bool tacho = (cfg.tachoMask & (1 << g)) && (rpmTest >= 0 || (cfg.tachoMode == 1 && mode == M_RUN));
  if (tacho) return curRpm() / 100.0f;
  return kmh;
}

// ---------------------------------------------------------------- 目が疲れない車速（2.5.4）
// センサーの速さを smooth 秒でなめらかにして、0.4 km/h より小さい揺れはメーターに出さない（数字がチラチラしない）。
// 止まったらすぐ 0。smooth 0 で 2.5.3 までと同じ（そのまま出す）
float smoothSec = 0.5f;
float kmhSmooth = 0, kmhShown = 0;
uint32_t kmhSmoothUs = 0;

void speedTick() {
  float raw = sensorKmh();
  uint32_t now = micros();
  float dt = kmhSmoothUs ? (float)(uint32_t)(now - kmhSmoothUs) / 1e6f : 0.0f;
  kmhSmoothUs = now;
  if (dt > 0.2f) dt = 0.2f;
  if (smoothSec < 0.05f || raw < 0.5f) {             // そのまま、か、止まった
    kmhSmooth = kmhShown = raw < 0.5f ? 0.0f : raw;
    return;
  }
  kmhSmooth += (raw - kmhSmooth) * (dt / (smoothSec + dt));
  float d = kmhSmooth - kmhShown;
  if (d >= 0.4f || d <= -0.4f) kmhShown = kmhSmooth;
}

// 距離の数（2.5.5）：送っている速さ（なめらかにした平均。0.4 の揺れ止めは使わない）を積み上げる
static const double DIST_PER_KM = 5100.0;
double distCnt = 0;
uint32_t distUs = 0;

void distTick() {
  uint32_t now = micros();
  float k = mode == M_SEND ? fixedKmh : mode == M_RUN ? kmhSmooth : 0.0f;
  if (distUs && k > 0) {
    float dt = (float)(uint32_t)(now - distUs) / 1e6f;
    if (dt > 0.2f) dt = 0.2f;
    distCnt += (double)k * dt / 3600.0 * DIST_PER_KM;
    if (distCnt >= 1048576.0) distCnt -= 1048576.0;  // 64 の倍数で引く（下 6 ビットは変わらない）
  }
  distUs = now;
}

uint8_t distByte() { return (uint8_t)((uint32_t)distCnt & 0x3F); }

float curKmh() {
  if (mode == M_SEND) return fixedKmh;
  if (mode == M_RUN) return kmhShown;
  return 0;
}

// 速度でシフト表示：2 km/h 以上で D。D のあと 0 km/h（0.5 未満）が 1 秒続いたら N。P は電源を入れた時だけ
void kmhShiftTick() {
  if (revOn()) {                                     // R の間：抜けた時に止まっていれば N（P には戻さない）
    kmhShift = 0x20;
    kmhZeroSince = 0;
    return;
  }
  float k = curKmh();
  if (k >= 2.0f) {
    kmhShift = 0x10;
    kmhZeroSince = 0;
  } else if (k < 0.5f) {
    if (kmhShift == 0x10) {
      uint32_t ms = millis();
      if (!kmhZeroSince) kmhZeroSince = ms | 1;
      else if (ms - kmhZeroSince >= 1000) { kmhShift = 0x20; kmhZeroSince = 0; }
    }
  } else {
    kmhZeroSince = 0;                                // 0.5〜2 km/h はそのまま
  }
}

void buildFrame(int i, float kmh, uint8_t* d) {
  const Msg& m = TABLE[i];
  memset(d, 0, 8);
  if (hasOvr[i]) {                      // set で変えている時は、その中身のまま（チェックサムだけ計算）
    memcpy(d, ovr[i], 8);
  } else {
    memcpy(d, m.d, 8);
    float k = kmh < 0 ? 0 : kmh;
    int g = grpOf(m.id);
    if (g >= 0) k = grpKmh(g, k);
    if (k < 0) k = 0;
    uint32_t v = (uint32_t)(k * 100.0f + 0.5f);
    if (v > 65535) v = 65535;
    switch (m.id) {
      case 0x080:
        d[0] = v >> 8;
        d[1] = v & 0xFF;
        d[2] = (d[2] & ~0x40) | (tailOn() ? 0x40 : 0x00);   // スモール（tail on／off）
        break;
      case 0x021:
        d[1] = v >> 8;
        d[2] = v & 0xFF;
        break;
      case 0x052:
        d[3] = (d[3] & 0x7F) | (k >= 0.5f ? 0x80 : 0x00);
        d[4] = v >> 8;
        d[5] = v & 0xFF;
        break;
      case 0x055:
        putWheels(d, k);
        break;
      case 0x04A:
        d[0] = (d[0] & ~0x01) | (tailOn() ? 0x01 : 0x00);   // スモール（tail on／off）
        break;
      case 0x05A:
        d[0] = shiftCode();
        d[6] = distByte();              // 距離の数（2.5.5）
        break;
      case 0x028:
        d[1] = distByte();              // 距離の数（2.5.5）。メーターの距離計はこれで進む
        break;
      case 0x180:
        d[0] &= ~0x01;                  // 運転席ベルト：いつも「付けている」
        break;
      case 0x63B: {
        uint16_t ds = (uint16_t)(millis() / 100);
        d[6] = ds >> 8;
        d[7] = ds & 0xFF;
        break;
      }
    }
  }
  if (m.cs) d[m.dlc - 1] = checksum(m.id, d, m.dlc);
}

// ---------------------------------------------------------------- 決まった間隔で流す
void scheduleAll() {
  uint32_t now = millis();
  for (int i = 0; i < NMSG; i++) {
    sentN[i] = 0;
    nextAt[i] = now + (uint32_t)((i * 7) % (TABLE[i].per < 50 ? TABLE[i].per : 50));   // 少しずつずらして始める
  }
}

void txTick() {
  if (mode == M_IDLE) return;
  uint32_t now = millis();
  float kmh = -1;
  for (int i = 0; i < NMSG; i++) {
    if ((int32_t)(now - nextAt[i]) < 0) continue;
    uint16_t per = TABLE[i].per;
    nextAt[i] += per;
    if ((int32_t)(now - nextAt[i]) > (int32_t)per) nextAt[i] = now + per;   // 遅れたら追いつこうとしない
    if (isOwn[i] || isSkip[i]) continue;
    if (kmh < 0) kmh = curKmh();
    uint8_t d[8];
    buildFrame(i, kmh, d);
    if (canSend(TABLE[i].id, d, TABLE[i].dlc)) sentN[i]++;
  }
}

// ---------------------------------------------------------------- 受ける（メーター自身の ID を覚える）
struct IdStat {
  uint16_t id;
  uint8_t  dlc;
  uint8_t  d[8];
  uint32_t n;
};
IdStat stats[48];
int nStats = 0;
bool statOn = false;

void rxDrain() {
  if (!canOn) return;
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    rxCount++;
    if (m.extd || m.rtr) continue;
    uint16_t id = m.identifier;
    int i = findMsg(id);
    if (i >= 0 && !isOwn[i]) {          // こちらも送っている ID をメーターが出している → こちらはやめる
      isOwn[i] = true;
      if (listAdd(cfg.own, &cfg.nOwn, id)) saveCfg();
      Con.printf("  メーターが自分で出している ID を見つけた：%03X（これは送らないようにした）\n", id);
    }
    if (statOn) {
      IdStat* s = nullptr;
      for (int k = 0; k < nStats; k++) if (stats[k].id == id) s = &stats[k];
      if (!s && nStats < 48) {
        s = &stats[nStats++];
        memset(s, 0, sizeof(IdStat));
        s->id = id;
      }
      if (s) {
        s->n++;
        s->dlc = m.data_length_code;
        memcpy(s->d, m.data, 8);
      }
    }
  }
}

// ---------------------------------------------------------------- まとめて回す
// ---------------------------------------------------------------- 車速を Bluetooth に流す（2.5.6）
// kmhon で始めて、0.1 秒ごとに「@K 45.3」。Bluetooth にだけ出す（USB には出さない）。スマホが切れたら止める
bool kmhStream = false;
uint32_t kmhStreamMs = 0;
void kmhStreamTick() {
  if (!kmhStream) return;
  if (!btHasClient()) { kmhStream = false; return; }
  uint32_t ms = millis();
  if (ms - kmhStreamMs < 100) return;
  kmhStreamMs = ms;
  if ((int32_t)(ms - btMuteUntil) < 0) return;
  float k = (mode == M_RUN) ? kmhShown : sensorKmh();
  if (k < 0) k = 0;
  // パルスの数と、最後のパルスの時刻（2.5.7）。アプリはこれで距離と加速度を正確に出す
  uint32_t c, tp;
  noInterrupts();
  c = spdCount;
  tp = spdRing[(spdHead + RING - 1) % RING];
  interrupts();
  uint32_t tn = micros();
  float ppk = 637.0f * cfg.ppr * 100.0f / (cfg.adj > 1.0f ? cfg.adj : 100.0f);   // 本当の 1km あたりのパルス
  char b[72];
  int n = snprintf(b, sizeof b, "@K %.1f %lu %lu %lu %.1f\n", k, (unsigned long)c, (unsigned long)tp, (unsigned long)tn, ppk);
  Con.flushBt();                                     // 書きかけの行と混ざらないように
  uint32_t t0 = millis();
  SerialBT.write((const uint8_t*)b, n);
  if (millis() - t0 > 100) btMuteUntil = millis() + 5000;
}

void tick() {
  readInputs();
  speedTick();
  distTick();
  odoTick();
  kmhShiftTick();
  txTick();
  rxDrain();
  canService();
  ledTick();
  kmhStreamTick();
}

bool userAbort() {
  bool hit = false;
  while (Serial.available()) { Serial.read(); hit = true; }
  uint8_t tmp[32];
  while (btReadBytes(tmp, sizeof tmp)) hit = true;   // Bluetooth から何か来ても止める
  Con.flushBt();
  return hit;
}

// ms のあいだ普段どおり動かす（何か送られたら false）
bool runFor(uint32_t ms) {
  uint32_t t0 = millis();
  while (millis() - t0 < ms) {
    tick();
    if (userAbort()) return false;
    delay(1);
  }
  return true;
}

void setMode(Mode m) {
  if (m != M_IDLE && mode == M_IDLE) scheduleAll();
  mode = m;
  ledMode = (m == M_IDLE) ? LED_IDLE : LED_RUN;
}

// ---------------------------------------------------------------- 状態表示
const char* shiftName(uint8_t c) {
  switch (c) {
    case 0x80: return "P";
    case 0x40: return "R";
    case 0x20: return "N";
    case 0x10: return "D";
    case 0x00: return "なし";
    default:   return "?";
  }
}

void printStatus() {
  const char* mn[] = {"待機（何も送らない）", "変換", "固定速度"};
  Con.printf("\n[Mollet Xi メーター変換器 %s]\n", FW_VER);
  Con.printf("  モード      ：%s%s\n", mn[mode], cfg.autorun ? "（電源オンで変換）" : "");
  Con.printf("  CAN         ：%u kbps  %s\n", cfg.kbps, canOn ? "送受信" : "止まっている");
  Con.printf("  車速        ：%.1f km/h を送信中（なめらか %.1f 秒・smooth で変える）\n", curKmh(), smoothSec);
  if (odoActive) Con.printf("  距離計      ：odo で進めている途中（あと %.1f km・%.0f km/h）\n", odo.remainKm, odo.kmh);
  Con.printf("  センサー    ：%.1f km/h（1回転 %u パルス、補正 %.1f %%）パルス累計 %lu\n", sensorKmh(), cfg.ppr, cfg.adj,
                (unsigned long)spdCount);
  Con.printf("  10番の読み  ：%.1f km/h（1km %u パルスとして）パルス累計 %lu\n", spdoKmh(), cfg.spdoPpk, (unsigned long)spdoCount);
  Con.printf("  回転        ：%.0f rpm（1回転 %.1f 回の火花として）パルス累計 %lu\n", engineRpm(), cfg.rpmPpr10 / 10.0f, (unsigned long)rpmCount);
  Con.print("  タコ        ：");
  if (!cfg.tachoMask) Con.print("場所が決まっていない（idtest で確かめて tachoid）");
  else {
    for (int g = 0; g < 4; g++) if (cfg.tachoMask & (1 << g)) Con.printf("%03X ", GRP_ID[g]);
    Con.print(cfg.tachoMode ? "に回転 ÷ 100 を入れている" : "（tacho on で使う）");
  }
  Con.println();
  Con.printf("  スモール    ：%s（tail on／off。線は読まない）\n", tailOn() ? "点灯＝メーターは夜の明るさ" : "消灯＝メーターは昼の明るさ");
  Con.printf("  Bluetooth   ：%s\n", btStateText());
  uint8_t sc = shiftCode();
  if (cfg.shiftMode == 1) {
    Con.printf("  シフト      ：%s（%02X）線で：", shiftName(sc), sc);
    for (int i = 0; i < 4; i++) Con.printf(" %s=%s", SFT_NAME[i], dbSft[i].state ? "入" : "-");
    Con.printf("  どれも無い時 %02X\n", cfg.shiftOther);
  } else {
    if (cfg.shiftMode == 4 || cfg.shiftMode == 2) Con.printf("  シフト      ：%s（%02X）%s\n", shiftName(sc), sc, cfg.shiftMode == 4 ? "出さない" : "固定");
    else Con.printf("  シフト      ：%s（%02X）速度で（電源で P・走ると D・止まると N）。バックランプの線（D32）%s\n", shiftName(sc), sc,
                    revOff ? "は見ない（rev on で見る）" : dbRev.state ? "入＝R" : "-");
  }
  int sending = 0;
  for (int i = 0; i < NMSG; i++) if (!isOwn[i] && !isSkip[i]) sending++;
  Con.printf("  流している  ：%d / %d 種類", sending, NMSG);
  if (cfg.nOwn) {
    Con.print("　メーター自身：");
    for (int k = 0; k < cfg.nOwn; k++) Con.printf(" %03X", cfg.own[k]);
  }
  if (cfg.nSkip) {
    Con.print("　止めた：");
    for (int k = 0; k < cfg.nSkip; k++) Con.printf(" %03X", cfg.skip[k]);
  }
  Con.println();
  Con.printf("  送信        ：成功 %lu  失敗 %lu  受信 %lu\n", (unsigned long)txOk, (unsigned long)txFail, (unsigned long)rxCount);
  if (canOn) {
    twai_status_info_t si;
    if (twai_get_status_info(&si) == ESP_OK) {
      const char* st = si.state == TWAI_STATE_RUNNING ? "正常" : si.state == TWAI_STATE_BUS_OFF ? "バスオフ" : si.state == TWAI_STATE_RECOVERING ? "復帰中" : "停止";
      Con.printf("  バス        ：%s（送信エラー %lu、受信エラー %lu）\n", st, (unsigned long)si.tx_error_counter, (unsigned long)si.rx_error_counter);
    }
  }
  if (txFail > 0 && txOk == 0) Con.println("  ※送信が全部失敗：メーターの電源（3・5・7番）と CAN の配線を確認");
}

void printIds() {
  Con.println("  ID   長さ 間隔ms  状態        送った数");
  for (int i = 0; i < NMSG; i++) {
    const char* st = isOwn[i] ? "メーター自身" : isSkip[i] ? "止めた" : hasOvr[i] ? "set で変更中" : "送る";
    Con.printf("  %03X  %u   %5u  %-12s %lu\n", TABLE[i].id, TABLE[i].dlc, TABLE[i].per, st, (unsigned long)sentN[i]);
  }
}

void printHelp() {
  Con.println("\n--- コマンド ---");
  Con.println("st              今の状態");
  Con.println("kmhon / kmhoff  Bluetooth に車速（@K 45.3）を 0.1 秒ごとに流す／止める（マップ見る君のアプリ用・画面には出ない）");
  Con.println("run             変換（電源を入れたら自動でこれ）");
  Con.println("stop            何も送らない（メーターの警告灯が点くはず）");
  Con.println("send 60         60 km/h を送り続ける（send off で変換に戻す）");
  Con.println("check           0→20→40→60→80→100 km/h を 3 秒ずつ（メーターと 10番を見る）");
  Con.println("tail on         メーターを夜の明るさに（スモール点灯の印）。tail off で昼に戻す。覚えておく");
  Con.println("shift kmh       シフト表示を速度で：電源を入れたら P、走ると D、止まると N。バックランプの線が 12V なら R（最初はこれ）");
  Con.println("rev off         バックランプの線（D32）を見ない。rev on で見る（最初は見る）");
  Con.println("shift off       シフト表示を出さない");
  Con.println("shift auto      シフト表示を P・R・N・D の線で");
  Con.println("shift d         シフト表示を固定（p r n d か 16進の値）");
  Con.println("shiftother 10   線の時、P・R・N・D どれも来ない時（2・L）の値。00＝表示なし、10＝D");
  Con.println("shifttest       シフトの値を 4 秒ずつ順に送る（メーターに何が出るか見る）");
  Con.println("idtest          車速の 4 か所を順に試す（でかい数字と距離計がどれを見ているか）");
  Con.println("only 080 60     その ID だけ 60 km/h、ほかの 3 か所は 0（only off で戻す）");
  Con.println("rpm             回転を 1 秒ごとに 10 回出す（プラグコードの線の確認）");
  Con.println("rpmppr 0.5      1 回転の火花の数（プラグコード 1 本・デスビ＝0.5、コイルの線＝1.5）");
  Con.println("tachoid 080     でかい数字に回転を出す ID（idtest で分かった物。none で消す）");
  Con.println("tacho on        タコを使う（tacho off で車速に戻す）");
  Con.println("tachotest       回転を 0→9000→0 と送って、でかい数字を見る（線はいらない）");
  Con.println("lcdscan         液晶の IDLE STOP の時間（00:00:00）がどの ID で動くか探す（ID ごと、5 分くらい）");
  Con.println("lcdscan 04C     その ID の中を 1 バイトずつ試す");
  Con.println("odotest 199     その速さを 60 秒だけ送る（トリップが 199÷60＝3.3 km 進むか見る）");
  Con.println("odoadd 1234 199 距離計を 1234 km 進める（199 km/h で。終わると自動で止まる。電源が切れても続きから）");
  Con.println("odo / odostop   進め具合を見る／やめる");
  Con.println("ids             流している ID の一覧");
  Con.println("skip 3D1        その ID を送らない　unskip 3D1／unskip all で戻す");
  Con.println("forget          覚えた「メーター自身の ID」を忘れる（メーターを替えた時）");
  Con.println("set 045 01 50…  中身を一時的に変える（試す用、電源を切ると戻る）。set 045 off で戻す");
  Con.println("listen 3        メーターから来る通信を 3 秒見る");
  Con.println("ppr 4           車速センサー 1 回転のパルス数");
  Con.println("smooth 0.5      車速の表示をなめらかに（秒。大きいほどゆっくり、0 でそのまま。最初は 0.5）");
  Con.println("adj 100         車速の補正 %（メーターが 3% 低く出るなら 103）");
  Con.println("spdo 2548       メーター 10番の 1km あたりのパルス数");
  Con.println("bitrate 500     CAN の速さ（LA300S のメーターは 500）");
  Con.println("reset           設定を最初に戻す");
  Con.println("bt              Bluetooth の様子（bt off で止める・bt on で動かす。名前 " BT_NAME "）");
  Con.println("reboot          ESP32 を再起動する（Bluetooth からのリセット）");
}

// ---------------------------------------------------------------- 試すためのコマンド
void doCheck() {
  Mode keep = mode;
  float keepKmh = fixedKmh;
  setMode(M_SEND);
  const float sp[] = {0, 20, 40, 60, 80, 100, 0};
  for (float k : sp) {
    fixedKmh = k;
    if (!runFor(3000)) {
      fixedKmh = keepKmh;
      setMode(keep);
      Con.println("中止しました");
      return;
    }
    Con.printf("  %3.0f km/h を送信中 → 10番 %.1f km/h（メーターの表示も見て）\n", k, spdoKmh());
  }
  fixedKmh = keepKmh;
  setMode(keep);
}

void doShiftTest() {
  static const uint8_t codes[] = {0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01, 0x00};
  Mode keep = mode;
  if (mode == M_IDLE) setMode(M_RUN);
  Con.println("シフトの値を 4 秒ずつ送ります。メーターに何が出たかメモする（何か送ると中止）");
  for (uint8_t c : codes) {
    shiftTest = c;
    Con.printf("  %02X を送信中（記録では %s）\n", c, shiftName(c));
    if (!runFor(4000)) {
      Con.println("中止しました");
      break;
    }
  }
  shiftTest = -1;
  setMode(keep);
}

// 4 か所を順に試す。でかい数字と、トリップ（0.1km）がどれで動くかを見る
bool idStep(const char* title, const float* v, uint32_t ms) {
  for (int g = 0; g < 4; g++) grpOvr[g] = v[g];
  Con.printf("\n%s\n   ", title);
  for (int g = 0; g < 4; g++) Con.printf(" %03X=%.0f", GRP_ID[g], v[g]);
  Con.println(" km/h");
  uint32_t t0 = millis();
  while (millis() - t0 < ms) {
    if (!runFor(10000 < ms - (millis() - t0) ? 10000 : ms - (millis() - t0))) return false;
    Con.printf("    %2lu 秒  10番の読み %.1f km/h\n", (unsigned long)((millis() - t0) / 1000), spdoKmh());
  }
  return true;
}

void doIdTest() {
  Mode keep = mode;
  if (mode == M_IDLE) setMode(M_RUN);
  Con.println("車速を入れている 4 か所を順に試します（全部で 3 分半。何か送ると中止）");
  Con.println("先にメーターの右のノブでトリップ（0.1km まで出る方）にして、数字をメモしておく。");
  Con.println("各ステップで「でかい数字」「トリップがいくつ進んだか」「点いた警告灯」をメモする。");
  Con.println("※ 本体の距離計も最大 3 km ちょっと進みます");
  Con.println("  1/5 のトリップの進みで分かる：0.3 km＝080、0.7 km＝021、1.0 km＝052、1.3 km＝055");
  static const float all[4] = {20, 40, 60, 80};
  bool ok = idStep("[1/5] 4 か所に別々の速さ（60 秒）。でかい数字はどれになった？トリップは何 km 進んだ？", all, 60000);
  for (int g = 0; ok && g < 4; g++) {
    float v[4] = {0, 0, 0, 0};
    v[g] = 60;
    char t[160];
    snprintf(t, sizeof t, "[%d/5] %03X だけ 60 km/h（30 秒）。でかい数字は 60 になる？トリップは進む？", g + 2, GRP_ID[g]);
    ok = idStep(t, v, 30000);
  }
  for (int g = 0; g < 4; g++) grpOvr[g] = -1;
  setMode(keep);
  if (!ok) { Con.println("中止しました"); return; }
  Con.println("\n終わり。メモした「でかい数字・トリップの進み・警告灯」と、上の 10番の読みを Claude に送って。");
  Con.println("でかい数字だけが動いて、トリップが進まない ID があれば、それがタコに使える（tachoid）。");
}

void doRpm() {
  Con.printf("回転を 1 秒ごとに 10 回（1 回転 %.1f 回の火花として。何か送ると中止）\n", cfg.rpmPpr10 / 10.0f);
  for (int i = 0; i < 10; i++) {
    uint32_t c0 = rpmCount;
    if (!runFor(1000)) { Con.println("中止しました"); return; }
    Con.printf("  %5.0f rpm   1 秒の火花 %lu 回\n", engineRpm(), (unsigned long)(rpmCount - c0));
  }
  Con.println("アイドリングで 2 倍・半分に出る時は rpmppr を変える。ばらつく時はプラグコードに巻く数を 1 回ずつ変える。");
}

void doTachoTest() {
  if (!cfg.tachoMask) { Con.println("先に idtest で確かめて、tachoid で場所を決める"); return; }
  Mode keep = mode;
  if (mode == M_IDLE) setMode(M_RUN);
  Con.println("回転を 0→9000→0 と送ります（1 秒ずつ）。でかい数字が 0→90→0 になり、トリップが進まなければ OK");
  bool ok = true;
  for (int r = 0; ok && r <= 9000; r += 500) { rpmTest = r; Con.printf("  %4d rpm → %2d\n", r, r / 100); ok = runFor(1000); }
  for (int r = 8500; ok && r >= 0; r -= 500) { rpmTest = r; Con.printf("  %4d rpm → %2d\n", r, r / 100); ok = runFor(1000); }
  rpmTest = -1;
  setMode(keep);
  Con.println(ok ? "終わり" : "中止しました");
}

// ---------------------------------------------------------------- 液晶の IDLE STOP の時間を探す
// 車速の 4 か所（距離計が動く）は触らない。中身を 12 → FF に変えて、元に戻す
bool lcdSkip(uint16_t id) {
  return id == 0x080 || id == 0x021 || id == 0x052 || id == 0x055;
}

void sendNow(int i) {
  nextAt[i] = millis();
}

// i の中身を pat にする（byteIdx が -1 なら全部、チェックサムのバイトは除く）
bool lcdPhase(int i, uint8_t pat, int byteIdx, uint32_t ms) {
  const Msg& m = TABLE[i];
  memcpy(ovr[i], m.d, 8);
  int n = m.cs ? m.dlc - 1 : m.dlc;
  for (int k = 0; k < n; k++) if (byteIdx < 0 || k == byteIdx) ovr[i][k] = pat;
  hasOvr[i] = true;
  sendNow(i);
  return runFor(ms);
}

bool lcdRestore(int i, uint32_t ms) {
  hasOvr[i] = false;
  sendNow(i);
  return runFor(ms);
}

// 1 か所を試す：12 を 3 秒 → FF を 3 秒 → 元に戻して 2 秒
bool lcdTry(int i, int byteIdx, const char* title) {
  Con.printf("%s  12 …", title);
  bool ok = lcdPhase(i, 0x12, byteIdx, 3000);
  if (ok) {
    Con.print(" FF …");
    ok = lcdPhase(i, 0xFF, byteIdx, 3000);
  }
  if (ok) Con.print(" 戻す");
  bool ok2 = lcdRestore(i, ok ? 2000 : 100);
  Con.println();
  return ok && ok2;
}

void doLcdScan(int only) {
  Mode keep = mode;
  if (mode == M_IDLE) setMode(M_RUN);
  Con.println("液晶の IDLE STOP の時間（00:00:00）がどこから来ているか探します（何か送ると中止）");
  Con.println("先にメーターの右のノブで「IDLE STOP」の表示にしておく。");
  Con.println("1 つずつ中身を 12 → FF → 元 と変えます。時間の数字が変わった番号と、その時の数字をメモ。");
  Con.println("警告灯が点くのは気にしなくていい（元に戻すと消える）。距離計の ID（080・021・052・055）は触らない。");
  bool ok = true;
  if (only < 0) {
    int total = 0, no = 0;
    for (int i = 0; i < NMSG; i++) if (!lcdSkip(TABLE[i].id) && !isOwn[i] && !isSkip[i]) total++;
    for (int i = 0; ok && i < NMSG; i++) {
      if (lcdSkip(TABLE[i].id) || isOwn[i] || isSkip[i]) continue;
      char t[48];
      snprintf(t, sizeof t, "  %2d/%d  %03X", ++no, total, TABLE[i].id);
      ok = lcdTry(i, -1, t);
    }
    if (ok) Con.println("終わり。時間の数字が変わった番号（と ID）を Claude に。どれでも変わらなければ、それも教えて。");
  } else {
    const Msg& m = TABLE[only];
    int n = m.cs ? m.dlc - 1 : m.dlc;
    for (int k = 0; ok && k < n; k++) {
      char t[48];
      snprintf(t, sizeof t, "  %d/%d  %03X の D%d", k + 1, n, m.id, k);
      ok = lcdTry(only, k, t);
    }
    if (ok) Con.println("終わり。時間の数字が変わった D の番号と、12 と FF の時の数字を Claude に。");
  }
  if (!ok) Con.println("中止しました（元に戻した）");
  setMode(keep);
}

// ---------------------------------------------------------------- 距離計を進める（odo）
// メーターの距離計は、CAN の車速を時間で積んで進む。机の上で速い車速を流して、決めた km だけ進める。
// 戻すことはできない（メーターの中の記憶を書き換えないと減らない）。
void odoSave() {
  if (prefs.begin("mxmeter2", false)) {
    if (odoActive) prefs.putBytes("odo", &odo, sizeof(OdoJob));
    else if (prefs.getBytesLength("odo")) prefs.remove("odo");
    prefs.end();
  }
}

void odoLoad() {
  if (prefs.begin("mxmeter2", true)) {
    if (prefs.getBytesLength("odo") == sizeof(OdoJob)) {
      OdoJob o;
      prefs.getBytes("odo", &o, sizeof(OdoJob));
      if (o.magic == ODO_MAGIC && o.remainKm > 0 && o.kmh >= 10 && o.kmh <= 650) {
        odo = o;
        odoActive = true;
      }
    }
    prefs.end();
  }
}

void odoPrintLeft() {
  double h = odo.remainKm / odo.kmh;
  int hh = (int)h, mm = (int)((h - hh) * 60 + 0.5);
  if (mm == 60) { hh++; mm = 0; }
  Con.printf("odo：あと %.1f km（%.0f km/h で あと %d 時間 %d 分）・ここまで %.1f km\n", odo.remainKm, odo.kmh, hh, mm, odo.doneKm);
}

void odoBegin() {
  odoActive = true;
  fixedKmh = odo.kmh;
  setMode(M_SEND);
  ledMode = LED_BUSY;
  odoLastMs = odoSaveMs = millis();
  odoSpd0 = spdCount;
}

void odoEnd(const char* why) {
  double done = odo.doneKm;
  odoActive = false;
  odoSave();
  fixedKmh = 0;
  setMode(cfg.autorun ? M_RUN : M_IDLE);
  if (why) Con.printf("\nodo：%s（ここまで %.1f km 送った）\n", why, done);
  else Con.printf("\nodo：終わり（%.1f km 送った）。メーターの距離を見て、足りなければ odoadd で足す\n", done);
}

void odoTick() {
  if (!odoActive) return;
  uint32_t now = millis();
  uint32_t dt = now - odoLastMs;
  odoLastMs = now;
  if (spdCount - odoSpd0 >= 3) {             // 車が動いた。メーターに嘘の車速を出さない
    odoEnd("車速センサーにパルスが来た（車が動いた）のでやめた");
    return;
  }
  fixedKmh = odo.kmh;
  ledMode = LED_BUSY;
  double d = (double)odo.kmh * dt / 3600000.0;
  odo.doneKm += d;
  odo.remainKm -= d;
  if (odo.remainKm <= 0) {
    odoEnd(nullptr);
    return;
  }
  if (now - odoSaveMs >= 60000) {
    odoSaveMs = now;
    odoSave();
    odoPrintLeft();
  }
}

void doOdoTest(float kmh) {
  Mode keep = mode;
  float keepK = fixedKmh;
  fixedKmh = kmh;
  setMode(M_SEND);
  Con.printf("%.0f km/h を 60 秒だけ送ります（何か送ると中止）。先にトリップ（0.1km まで出る方）をメモ\n", kmh);
  bool ok = runFor(60000);
  fixedKmh = keepK;
  setMode(keep);
  if (!ok) { Con.println("中止しました"); return; }
  Con.printf("終わり。トリップが %.1f km 進んでいれば、この速さで odoadd が使える\n", kmh / 60.0f);
  Con.println("少なかったら、メーターがその速さを数えていない。odotest 199 など遅くして試す");
}

void doListen(uint32_t ms) {
  nStats = 0;
  statOn = true;
  bool ok = runFor(ms);
  statOn = false;
  Con.printf("メーターから来た通信（%lu ms、%d 種類）%s\n", (unsigned long)ms, nStats, ok ? "" : "（途中で止めた）");
  for (int i = 0; i < nStats; i++) {
    Con.printf("  %03X  %4lu 回  ", stats[i].id, (unsigned long)stats[i].n);
    for (int j = 0; j < stats[i].dlc && j < 8; j++) Con.printf(" %02X", stats[i].d[j]);
    Con.println();
  }
  if (nStats == 0) Con.println("  何も来ない（メーターが何も出していないか、電源・CAN の配線）");
}

// ---------------------------------------------------------------- コマンド
long num(const char* s, int base) { return strtol(s, nullptr, base); }

bool parseShift(const char* s, uint8_t* out) {
  String t = s;
  t.toLowerCase();
  if (t == "p") *out = 0x80;
  else if (t == "r") *out = 0x40;
  else if (t == "n") *out = 0x20;
  else if (t == "d") *out = 0x10;
  else {
    char* e = nullptr;
    long v = strtol(s, &e, 16);
    if (!e || *e || v < 0 || v > 0xFF) return false;
    *out = (uint8_t)v;
  }
  return true;
}

// ---------------------------------------------------------------- Bluetooth：保存・書き込み（2.5）
void loadBt() {
  btOff = false;
  if (prefs.begin("mxmeter2", true)) {
    uint8_t v = 0;
    if (prefs.getBytesLength("bt") == 1) prefs.getBytes("bt", &v, 1);
    btOff = v == 1;
    prefs.end();
  }
}

void loadRev() {
  revOff = false;
  if (prefs.begin("mxmeter2", true)) {
    uint8_t v = 0;
    if (prefs.getBytesLength("rev") == 1) prefs.getBytes("rev", &v, 1);
    revOff = v == 1;
    prefs.end();
  }
}

void loadSmooth() {
  smoothSec = 0.5f;
  if (prefs.begin("mxmeter2", true)) {
    uint8_t v = 5;
    if (prefs.getBytesLength("smooth") == 1) prefs.getBytes("smooth", &v, 1);
    if (v > 30) v = 5;
    smoothSec = v / 10.0f;
    prefs.end();
  }
}

void saveSmooth() {
  if (prefs.begin("mxmeter2", false)) {
    uint8_t v = (uint8_t)(smoothSec * 10.0f + 0.5f);
    prefs.putBytes("smooth", &v, 1);
    prefs.end();
  }
}

void saveRev() {
  if (prefs.begin("mxmeter2", false)) {
    uint8_t v = revOff ? 1 : 0;
    prefs.putBytes("rev", &v, 1);
    prefs.end();
  }
}

void saveBt() {
  if (prefs.begin("mxmeter2", false)) {
    uint8_t v = btOff ? 1 : 0;
    prefs.putBytes("bt", &v, 1);
    prefs.end();
  }
}

// 来ている物を捨てる。quietMs のあいだ何も来なくなるまで待つ（0 なら今あるだけ）
void btDiscard(uint32_t quietMs) {
  uint8_t tmp[64];
  while (btReadBytes(tmp, sizeof tmp)) {}
  uint32_t t = millis();
  while (quietMs && millis() - t < quietMs) {
    if (btReadBytes(tmp, sizeof tmp)) t = millis();
    else delay(2);
  }
}

// 書き込む君の「Bluetooth で書き込む」
//   スマホ：ota 大きさ md5 → ここ：OTA READY 4096 → スマホが 4096 バイトずつ送る → 1 つ書くごとに OTA ACK 合計
//   全部来たら md5 とイメージを確かめて OTA OK → 再起動。だめなら OTA NG 理由（今のファームのまま動き続ける）
//   書いている間（1 分くらい）はメーターに何も送らない（警告灯が点いても、再起動で戻る）
static const size_t OTA_CHUNK = 4096;
uint8_t otaBuf[OTA_CHUNK];

void doOta(uint32_t size, const char* md5) {
  if (!cmdFromBt) { Con.println("ota は書き込む君の「Bluetooth で書き込む」が使う（USB からは使わない）"); return; }
  if (size < 1024 || strlen(md5) != 32) { Con.println("OTA NG 大きさか md5 がおかしい"); Con.flushBt(); return; }
  Mode before = mode;
  setMode(M_IDLE);
  if (!Update.begin(size)) {
    Con.printf("OTA NG 始められない（%s）\n", Update.errorString());
    Con.flushBt();
    setMode(before);
    return;
  }
  Update.setMD5(md5);
  btDiscard(0);                                    // ota の行の後ろの改行などを捨てる
  Con.printf("OTA READY %u\n", (unsigned)OTA_CHUNK);
  Con.flushBt();
  uint32_t got = 0, lastMs = millis();
  size_t fill = 0;
  const char* why = nullptr;
  while (got < size) {
    size_t need = (size - got) < OTA_CHUNK ? (size - got) : OTA_CHUNK;
    size_t k = btReadBytes(otaBuf + fill, need - fill);
    if (k && got == 0 && fill == 0) {              // 頭に改行が残っていたら捨てる（イメージは E9 で始まる）
      size_t sk = 0;
      while (sk < k && (otaBuf[sk] == '\r' || otaBuf[sk] == '\n')) sk++;
      if (sk) { memmove(otaBuf, otaBuf + sk, k - sk); k -= sk; }
    }
    if (k) { fill += k; lastMs = millis(); }
    if (fill == need) {
      if (Update.write(otaBuf, need) != need) { why = Update.errorString(); break; }
      got += need;
      fill = 0;
      Con.printf("OTA ACK %lu\n", (unsigned long)got);
      Con.flushBt();
      digitalWrite(PIN_LED, (got / OTA_CHUNK) & 1);
    } else if (!k) {
      if (!SerialBT.hasClient()) { why = "Bluetooth が切れた"; break; }
      if (millis() - lastMs > 15000) { why = "15 秒なにも来ない"; break; }
      delay(1);
    }
  }
  if (!why && !Update.end()) why = Update.errorString();   // md5 とイメージの中を確かめる
  if (why) {
    Update.abort();
    Con.printf("OTA NG %s（今のファームのまま）\n", why);
    Con.flushBt();
    btDiscard(800);                                // 送られてきている残りを捨てる
    setMode(before);
    return;
  }
  Con.println("OTA OK 書けた。再起動する");
  Con.flushBt();
  delay(800);
  ESP.restart();
}

void handle(String s) {
  s.trim();
  if (!s.length()) return;
  // マップ見る君のアプリが 3 秒ごとに送ってくる。画面に出さない（2.5.6）
  if (s.equalsIgnoreCase("kmhon")) { if (cmdFromBt) kmhStream = true; return; }
  if (s.equalsIgnoreCase("kmhoff")) { kmhStream = false; return; }
  Con.printf("> %s\n", s.c_str());
  char buf[128];
  s.toCharArray(buf, sizeof(buf));
  char* tok[12];
  int n = 0;
  char* p = strtok(buf, " \t");
  while (p && n < 12) { tok[n++] = p; p = strtok(nullptr, " \t"); }
  if (n == 0) return;
  String c = tok[0];
  c.toLowerCase();
  String a1 = n >= 2 ? String(tok[1]) : String("");
  a1.toLowerCase();

  if (odoActive && !(c == "help" || c == "?" || c == "st" || c == "odo" || c == "odostop")) {
    Con.println("odo で距離計を進めている途中。st・odo・odostop だけ使える（odostop でやめてから）");
    return;
  }
  if (c == "help" || c == "?") printHelp();
  else if (c == "st") printStatus();
  else if (c == "bt") {
    if (a1 == "off") {
      btOff = true;
      saveBt();
      Con.println("Bluetooth を止める（次に電源を入れても止めたまま。USB で bt on と打つと動く）");
      Con.flushBt();
      if (btReady) { delay(200); btReady = false; SerialBT.end(); }
    } else if (a1 == "on") {
      btOff = false;
      saveBt();
      btLaunch();
      Con.println("Bluetooth を動かす（名前 " BT_NAME "。スマホの Bluetooth の設定でペアリングしてからつなぐ）");
    } else {
      Con.printf("Bluetooth：%s\n", btStateText());
    }
  }
  else if (c == "smooth") {
    if (n >= 2) {
      float v = atof(tok[1]);
      if (v < 0) v = 0;
      if (v > 3) v = 3;
      smoothSec = (int)(v * 10.0f + 0.5f) / 10.0f;
      saveSmooth();
    }
    if (smoothSec < 0.05f) Con.println("車速：そのまま出す（なめらかにしない）");
    else Con.printf("車速：%.1f 秒でなめらかに。0.4 km/h より小さい揺れは出さない\n", smoothSec);
  }
  else if (c == "rev") {
    if (a1 == "off") { revOff = true; saveRev(); }
    else if (a1 == "on") { revOff = false; saveRev(); }
    Con.printf("バックランプの線（D32）：%s\n", revOff ? "見ない（rev on で見る）" : dbRev.state ? "見る。今は入（R）" : "見る。今は -");
  }
  else if (c == "reboot") {
    Con.println("再起動する");
    Con.flushBt();
    delay(300);
    ESP.restart();
  }
  else if (c == "ota") {
    if (n < 3) Con.println("ota は書き込む君の「Bluetooth で書き込む」が使う");
    else doOta(strtoul(tok[1], nullptr, 10), tok[2]);
  }
  else if (c == "odo") {
    if (odoActive) odoPrintLeft();
    else Con.println("odo：何もしていない（odoadd 1234 199 で始める）");
  }
  else if (c == "odostop") {
    if (odoActive) odoEnd("やめた");
    else Con.println("odo：何もしていない");
  }
  else if (c == "odotest") {
    float k = n >= 2 ? atof(tok[1]) : 199.0f;
    if (k < 10 || k > 650) { Con.println("odotest 10〜650（km/h）"); return; }
    doOdoTest(k);
  }
  else if (c == "odoadd") {
    if (n < 2) { Con.println("odoadd 1234 199（進める km と、送る km/h）"); return; }
    double km = atof(tok[1]);
    float k = n >= 3 ? atof(tok[2]) : 199.0f;
    if (km < 0.1 || km > 999999) { Con.println("進める km は 0.1〜999999"); return; }
    if (k < 10 || k > 650) { Con.println("送る速さは 10〜650 km/h"); return; }
    odo.magic = ODO_MAGIC;
    odo.remainKm = km;
    odo.doneKm = 0;
    odo.kmh = k;
    odoBegin();
    odoSave();
    Con.printf("odo：距離計を %.1f km 進めます（%.0f km/h）。終わると自動で止まる\n", km, k);
    odoPrintLeft();
    Con.println("電源が切れても、次に電源が入ったら続きから。スマホを外して J1 に 12V を入れても続く");
    Con.println("車速センサーにパルスが来たら（車が動いたら）自動でやめる。やめる時は odostop");
  }
  else if (c == "ids") printIds();
  else if (c == "run") {
    cfg.autorun = 1;
    saveCfg();
    setMode(M_RUN);
    Con.println("変換（電源を入れたら自動でこれになる）");
  }
  else if (c == "stop") {
    cfg.autorun = 0;
    saveCfg();
    setMode(M_IDLE);
    Con.println("待機（何も送らない。電源を入れても待機のまま。run で戻す）");
  }
  else if (c == "send") {
    if (a1 == "off") { setMode(M_RUN); Con.println("変換に戻しました"); return; }
    fixedKmh = n >= 2 ? atof(tok[1]) : 60.0f;
    if (fixedKmh < 0) fixedKmh = 0;
    setMode(M_SEND);
    Con.printf("%.1f km/h を送り続けます（send off で変換に戻す）\n", fixedKmh);
  }
  else if (c == "check") doCheck();
  else if (c == "tail") {
    if (a1 == "on") { cfg.tailMode = 1; saveCfg(); }
    else if (a1 == "off") { cfg.tailMode = 2; saveCfg(); }
    Con.println(tailOn() ? "スモール点灯：メーターは夜の明るさ（tail off で昼に戻す）" : "スモール消灯：メーターは昼の明るさ（tail on で夜の明るさ）");
  }
  else if (c == "shift" && n >= 2) {
    if (a1 == "off") cfg.shiftMode = 4;
    else if (a1 == "auto" || a1 == "pin") cfg.shiftMode = 1;
    else if (a1 == "kmh" || a1 == "speed") cfg.shiftMode = 0;
    else {
      uint8_t v;
      if (!parseShift(tok[1], &v)) { Con.println("shift kmh / off / auto / p r n d / 16進の値"); return; }
      cfg.shiftMode = 2;
      cfg.shiftFixed = v;
    }
    saveCfg();
    Con.printf("シフト表示：%s\n", cfg.shiftMode == 4 ? "出さない" : cfg.shiftMode == 1 ? "線で" : cfg.shiftMode == 2 ? shiftName(cfg.shiftFixed) : "速度で（電源を入れたら P・走ると D・止まると N）");
  }
  else if (c == "shiftother" && n >= 2) {
    uint8_t v;
    if (!parseShift(tok[1], &v)) { Con.println("shiftother 00 か 10 など"); return; }
    cfg.shiftOther = v;
    saveCfg();
    Con.printf("P・R・N・D どれも来ない時：%02X（%s）\n", v, shiftName(v));
  }
  else if (c == "shifttest") doShiftTest();
  else if ((c == "skip" || c == "unskip") && n >= 2) {
    if (c == "unskip" && a1 == "all") {
      cfg.nSkip = 0;
    } else {
      uint16_t id = num(tok[1], 16) & 0x7FF;
      if (findMsg(id) < 0) { Con.println("その ID は流していない（ids で一覧）"); return; }
      if (c == "skip") listAdd(cfg.skip, &cfg.nSkip, id);
      else listDel(cfg.skip, &cfg.nSkip, id);
    }
    saveCfg();
    applyLists();
    Con.println("変えました（ids で確認）");
  }
  else if (c == "forget") {
    cfg.nOwn = 0;
    saveCfg();
    applyLists();
    Con.println("メーター自身の ID を忘れました（聞こえたらまた覚える）");
  }
  else if (c == "set" && n >= 2) {
    uint16_t id = num(tok[1], 16) & 0x7FF;
    int i = findMsg(id);
    if (i < 0) { Con.println("その ID は流していない（ids で一覧）"); return; }
    if (n >= 3 && String(tok[2]) == "off") { hasOvr[i] = false; Con.println("元に戻しました"); return; }
    memcpy(ovr[i], TABLE[i].d, 8);
    for (int k = 2; k < n && k - 2 < 8; k++) ovr[i][k - 2] = num(tok[k], 16) & 0xFF;
    hasOvr[i] = true;
    Con.printf("%03X を", id);
    for (int k = 0; k < TABLE[i].dlc; k++) Con.printf(" %02X", ovr[i][k]);
    Con.println(TABLE[i].cs ? " にしました（最後のバイトは計算し直す）" : " にしました");
  }
  else if (c == "listen") doListen(n >= 2 ? atoi(tok[1]) * 1000UL : 3000UL);
  else if (c == "idtest") doIdTest();
  else if (c == "only" && n >= 2) {
    if (a1 == "off") { for (int g = 0; g < 4; g++) grpOvr[g] = -1; Con.println("4 か所とも元に戻しました"); return; }
    int g = grpOf(num(tok[1], 16) & 0x7FF);
    if (g < 0) { Con.println("only 080 / 021 / 052 / 055 のどれか"); return; }
    float v = n >= 3 ? atof(tok[2]) : 60.0f;
    if (v < 0) v = 0;
    for (int k = 0; k < 4; k++) grpOvr[k] = 0;
    grpOvr[g] = v;
    if (mode == M_IDLE) setMode(M_RUN);
    Con.printf("%03X だけ %.0f km/h、ほかの 3 か所は 0（only off で戻す）\n", GRP_ID[g], v);
  }
  else if (c == "rpm") doRpm();
  else if (c == "rpmppr" && n >= 2) {
    int v = (int)(atof(tok[1]) * 10.0f + 0.5f);
    if (v < 5 || v > 80) { Con.println("rpmppr 0.5 / 1 / 1.5 / 2 / 3 など"); return; }
    cfg.rpmPpr10 = v;
    saveCfg();
    Con.printf("1 回転 %.1f 回の火花\n", v / 10.0f);
  }
  else if (c == "tachoid" && n >= 2) {
    uint8_t m = 0;
    if (!(a1 == "none")) {
      for (int k = 1; k < n; k++) {
        int g = grpOf(num(tok[k], 16) & 0x7FF);
        if (g < 0) { Con.println("tachoid 080 / 021 / 052 / 055（いくつでも）か none"); return; }
        m |= 1 << g;
      }
    }
    cfg.tachoMask = m;
    if (!m) cfg.tachoMode = 0;
    saveCfg();
    Con.print("回転を入れる場所：");
    if (!m) Con.print("なし");
    for (int g = 0; g < 4; g++) if (m & (1 << g)) Con.printf("%03X ", GRP_ID[g]);
    Con.println();
  }
  else if (c == "tacho" && n >= 2) {
    if (a1 == "on") {
      if (!cfg.tachoMask) { Con.println("先に idtest で確かめて、tachoid で場所を決める"); return; }
      cfg.tachoMode = 1;
    } else cfg.tachoMode = 0;
    saveCfg();
    Con.println(cfg.tachoMode ? "タコ：でかい数字に回転 ÷ 100（68 ＝ 6800 回転）" : "タコを使わない（でかい数字は車速）");
  }
  else if (c == "tachotest") doTachoTest();
  else if (c == "lcdscan") {
    int only = -1;
    if (n >= 2) {
      only = findMsg(num(tok[1], 16) & 0x7FF);
      if (only < 0) { Con.println("その ID は流していない（ids で一覧）"); return; }
      if (lcdSkip(TABLE[only].id)) { Con.println("車速の ID は距離計が動くので試さない"); return; }
      if (isOwn[only]) { Con.println("その ID はメーター自身が出している"); return; }
    }
    doLcdScan(only);
  }
  else if (c == "ppr" && n >= 2) { cfg.ppr = constrain(atoi(tok[1]), 1, 100); saveCfg(); Con.printf("1回転 %u パルス\n", cfg.ppr); }
  else if (c == "adj" && n >= 2) { cfg.adj = constrain(atof(tok[1]), 50.0f, 200.0f); saveCfg(); Con.printf("補正 %.1f %%\n", cfg.adj); }
  else if (c == "spdo" && n >= 2) { cfg.spdoPpk = constrain(atoi(tok[1]), 100, 60000); saveCfg(); Con.printf("10番 1km %u パルス\n", cfg.spdoPpk); }
  else if (c == "bitrate" && n >= 2) {
    cfg.kbps = atoi(tok[1]);
    if (cfg.kbps != 125 && cfg.kbps != 250 && cfg.kbps != 1000) cfg.kbps = 500;
    saveCfg();
    canBegin(cfg.kbps);
    Con.printf("CAN %u kbps\n", cfg.kbps);
  }
  else if (c == "reset") {
    setDefaults();
    saveCfg();
    applyLists();
    for (int i = 0; i < NMSG; i++) hasOvr[i] = false;
    canBegin(cfg.kbps);
    setMode(M_RUN);
    btOff = false;
    saveBt();
    btLaunch();
    revOff = false;
    saveRev();
    smoothSec = 0.5f;
    saveSmooth();
    Con.println("設定を最初に戻しました（変換で動いています）");
  }
  else Con.println("? 分からないコマンド（help で一覧）");
}

String line;      // USB で来ている途中の行
String btLine;    // Bluetooth で来ている途中の行

void pollSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r' || ch == '\n') {
      if (line.length()) { cmdFromBt = false; handle(line); line = ""; }
    } else if (line.length() < 120) {
      line += ch;
    }
  }
  if (btReady) {
    uint8_t ch;
    while (btReadBytes(&ch, 1)) {
      if (ch == '\r' || ch == '\n') {
        if (btLine.length()) {
          String l = btLine;
          btLine = "";
          cmdFromBt = true;
          handle(l);
          cmdFromBt = false;
        }
      } else if (btLine.length() < 120) {
        btLine += (char)ch;
      }
    }
  }
  Con.flushBt();
}

// ---------------------------------------------------------------- 起動
void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_SPEED, INPUT_PULLUP);
  pinMode(PIN_SPDO, INPUT_PULLUP);
  pinMode(PIN_RPM, INPUT_PULLUP);
  pinMode(PIN_REV, INPUT_PULLUP);
  for (int i = 0; i < 4; i++) pinMode(PIN_SFT[i], INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_SPEED), isrSpeed, FALLING);
  attachInterrupt(digitalPinToInterrupt(PIN_SPDO), isrSpdo, FALLING);
  attachInterrupt(digitalPinToInterrupt(PIN_RPM), isrRpm, FALLING);
  loadCfg();
  loadBt();
  loadRev();
  loadSmooth();
  kmhShift = 0x80;           // 電源を入れたら P
  kmhZeroSince = 0;
  canBegin(cfg.kbps);
  // メーターは電源が入ってすぐ周りを探すので、待たずにすぐ流し始める
  setMode(cfg.autorun ? M_RUN : M_IDLE);
  btLaunch();                 // Bluetooth は裏で動かし始める（CAN は待たない）
  Con.printf("\nMollet Xi メーター変換器 %s（LA300S の記録 36 種類）\n", FW_VER);
  Con.println(btOff ? "Bluetooth は止めている（bt on で動かす）" : "Bluetooth：" BT_NAME "（スマホからつなげる）");
  Con.println(cfg.autorun ? "変換で動いています（st で状態、help で一覧）" : "待機中（run で変換）");
  odoLoad();
  if (odoActive) {
    odoBegin();
    Con.println("odo：前の続きから距離計を進めます（odostop でやめる）");
    odoPrintLeft();
  }
}

void loop() {
  pollSerial();
  tick();
  delay(1);
}
