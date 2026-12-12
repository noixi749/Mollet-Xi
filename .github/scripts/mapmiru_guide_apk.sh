#!/usr/bin/env bash
# マップ見る君の作り方（アプリ）の APK を Gradle なしで作る（GitHub Actions の Android SDK を使う）。
# できたら apk/MapMiruGuide.apk。失敗したら前の APK はそのまま、apk/mapmiru-guide-build.txt にエラーを書く。
set -uo pipefail
APP=app/mapmiru-guide
OUT=build-mapmiru-guide
LOG=apk/mapmiru-guide-build.txt
SDK="${ANDROID_HOME:-$ANDROID_SDK_ROOT}"
BT="$SDK/build-tools/34.0.0"
JAR="$SDK/platforms/android-34/android.jar"
mkdir -p apk
rm -rf "$OUT"; mkdir -p "$OUT/gen" "$OUT/classes" "$OUT/dex"
VER=$(grep -o 'versionName="[^"]*"' $APP/AndroidManifest.xml | cut -d'"' -f2)

run() {
  echo "\$ $*" >>"$OUT/log.txt"
  "$@" >>"$OUT/log.txt" 2>&1
}
fail() {
  { echo "結果 失敗（$1）"; date '+時刻 %Y-%m-%d %H:%M'; echo "版 $VER"; echo "コミット ${GITHUB_SHA:0:7}"; echo "前の APK はそのまま"; echo; echo "--- 記録 ---"; tail -n 120 "$OUT/log.txt"; } >"$LOG"
  exit 0
}

run "$BT/aapt2" compile --dir $APP/res -o "$OUT/res.zip" || fail aapt2-compile
run "$BT/aapt2" link -I "$JAR" --manifest $APP/AndroidManifest.xml -A $APP/assets \
  -o "$OUT/base.apk" "$OUT/res.zip" --java "$OUT/gen" || fail aapt2-link
run javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 -cp "$JAR" -d "$OUT/classes" \
  $(find $APP/src "$OUT/gen" -name '*.java') || fail javac
run "$BT/d8" --release --min-api 24 --lib "$JAR" --output "$OUT/dex" $(find "$OUT/classes" -name '*.class') || fail d8
(cd "$OUT/dex" && zip -q ../base.apk classes.dex) || fail zip
run "$BT/zipalign" -p -f 4 "$OUT/base.apk" "$OUT/aligned.apk" || fail zipalign

KS="$OUT/key.p12"; PASS="${KAKERU_KS_PASS:-kakeru-debug}"
if [ -n "${KAKERU_KS_B64:-}" ]; then
  echo "$KAKERU_KS_B64" | base64 -d >"$KS"
  KEYNOTE="いつもの鍵（上書きで更新できる）"
else
  run keytool -genkeypair -keystore "$KS" -storetype PKCS12 -storepass "$PASS" -alias kakeru \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Naohisa Akiyama" || fail keytool
  KEYNOTE="仮の鍵（毎回ちがう。入れ直す時は前のをアンインストール）"
fi
run "$BT/apksigner" sign --ks "$KS" --ks-pass "pass:$PASS" --ks-key-alias kakeru \
  --out "$OUT/MapMiruGuide.apk" "$OUT/aligned.apk" || fail apksigner
run "$BT/apksigner" verify --print-certs "$OUT/MapMiruGuide.apk" || fail verify

cp "$OUT/MapMiruGuide.apk" apk/MapMiruGuide.apk
{ echo "結果 OK"; date '+時刻 %Y-%m-%d %H:%M'; echo "版 $VER"; echo "コミット ${GITHUB_SHA:0:7}";
  echo "大きさ $(stat -c %s apk/MapMiruGuide.apk) バイト"; echo "署名 $KEYNOTE"; echo; echo "--- 記録 ---"; tail -n 40 "$OUT/log.txt"; } >"$LOG"
