package com.noixi.mapmiru;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.Uri;
import android.net.wifi.WifiManager;
import android.net.wifi.WifiNetworkSpecifier;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/*
  マップ見る君（アプリ）
  ESP32（ファーム MolletXi_MapMon）が出す Wi-Fi「MapMiru-L500V」に、アプリの中からつなぐ。
  スマホのモバイルデータはそのまま使える（この Wi-Fi はアプリだけが使う）。
  画面は assets/index.html。ESP32 への読み書きは、ここ（Java）が Wi-Fi を指定して行う。
  専用スマホ（「自動で開く」ON）の時：
  ・充電が始まったら（キー ON で車の USB に電気が来たら）AutoService がこの画面を前に出す
  ・Wi-Fi はスマホの設定で保存した MapMiru-L500V に自動でつながるのを使う（「接続」の画面を出さない）
  ・全画面・横向き。充電が止まって 20 秒たったら画面を閉じる（スマホは眠る）
*/
public class MainActivity extends Activity {
    static final String SSID = "MapMiru-L500V";
    static final String PASS = "molletxi";
    static final String BASE = "http://192.168.4.1";
    static final int REQ_PERM = 1;
    static final int REQ_FILE = 2;
    static final int REQ_NOTIF = 3;
    static final int REQ_BT = 4;
    static final long SLEEP_MS = 20000;

    WebView web;
    final Handler h = new Handler(Looper.getMainLooper());
    final ExecutorService pool = Executors.newFixedThreadPool(3);
    final ExecutorService upPool = Executors.newSingleThreadExecutor();
    ConnectivityManager cm;
    ConnectivityManager.NetworkCallback cbSpec;
    ConnectivityManager.NetworkCallback cbWifi;
    volatile Network specNet;   // アプリが頼んでつないだ MapMiru
    volatile Network wifiNet;   // 設定から手でつないだ Wi-Fi（古い Android 用）
    volatile String state = "none";
    volatile int nLost = 0;     // Wi-Fi が切れた回数（画面の「切れた回数」用）
    volatile boolean uploading = false;
    boolean fs = false;
    boolean auto = false;
    BroadcastReceiver powerRx;
    WifiManager.WifiLock wlock;   // 見ている間はスマホの Wi-Fi を省電力にしない（返事が遅れて切れたように見えるのを防ぐ）
    SpeedLink spd;   // 車速：メーター変換器から Bluetooth（1.5 から）
    final Runnable sleepR = new Runnable() {
        public void run() {
            getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            finish();
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.parseColor("#0b0d10"));
        getWindow().setNavigationBarColor(Color.parseColor("#0b0d10"));
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true); }
        else getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        auto = AutoService.isAuto(this);

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0b0d10"));
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setTextZoom(100);
        web.setWebViewClient(new WebViewClient());
        web.addJavascriptInterface(new Bridge(), "MM");
        web.loadUrl("file:///android_asset/index.html");
        setContentView(web);

        watchWifi();
        if (auto) {
            // 専用スマホ：スマホの設定で保存した Wi-Fi に自動でつながるのを待つ（「接続」の画面は出さない）
            state = "sys";
            AutoService.start(this);
            fs = true;
        } else if (hasPerms()) requestSpec();
        else requestPermissions(needPerms(), REQ_PERM);
        watchPower();
        handleIntent(getIntent());
        spd = new SpeedLink(this);
        spd.start();
    }

    @Override
    protected void onNewIntent(Intent in) {
        super.onNewIntent(in);
        setIntent(in);
        handleIntent(in);
    }

    void handleIntent(Intent in) {
        if (in == null || !in.getBooleanExtra("auto", false)) return;
        try {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            if (nm != null) nm.cancel(AutoService.ID_GO);
        } catch (Exception ignored) { }
        h.removeCallbacks(sleepR);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (auto) { fs = true; applyFs(); }
    }

    // 充電が止まったら（エンジンを切ったら）20 秒で画面を閉じる。つながったら取り消す
    void watchPower() {
        powerRx = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent in) {
                String a = in.getAction();
                if (Intent.ACTION_POWER_DISCONNECTED.equals(a)) {
                    if (auto) { h.removeCallbacks(sleepR); h.postDelayed(sleepR, SLEEP_MS); }
                } else if (Intent.ACTION_POWER_CONNECTED.equals(a)) {
                    h.removeCallbacks(sleepR);
                    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_POWER_CONNECTED);
        f.addAction(Intent.ACTION_POWER_DISCONNECTED);
        try {
            if (Build.VERSION.SDK_INT >= 33) registerReceiver(powerRx, f, Context.RECEIVER_NOT_EXPORTED);
            else registerReceiver(powerRx, f);
        } catch (Exception e) {
            powerRx = null;
        }
    }

    void openSettings(String action, boolean withPkg) {
        try {
            Intent i = new Intent(action);
            if (withPkg) i.setData(Uri.parse("package:" + getPackageName()));
            startActivity(i);
        } catch (Exception e) {
            try { startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))); }
            catch (Exception ignored) { }
        }
    }

    @Override
    protected void onStart() {
        super.onStart();
        if (web != null) { web.onResume(); web.resumeTimers(); }
        lockWifi(true);
        if (spd != null) spd.kick();
    }

    void lockWifi(boolean on) {
        try {
            if (on) {
                if (wlock == null) {
                    WifiManager wm = (WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
                    int mode = Build.VERSION.SDK_INT >= 29 ? WifiManager.WIFI_MODE_FULL_LOW_LATENCY : WifiManager.WIFI_MODE_FULL_HIGH_PERF;
                    wlock = wm.createWifiLock(mode, "mapmiru");
                    wlock.setReferenceCounted(false);
                }
                if (!wlock.isHeld()) wlock.acquire();
            } else if (wlock != null && wlock.isHeld()) wlock.release();
        } catch (Exception ignored) { }
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (web != null && !uploading) { web.onPause(); web.pauseTimers(); }
        if (!uploading) lockWifi(false);
    }

    @Override
    protected void onDestroy() {
        unreg(cbSpec); cbSpec = null;
        unreg(cbWifi); cbWifi = null;
        lockWifi(false);
        h.removeCallbacks(sleepR);
        if (spd != null) spd.release();
        if (powerRx != null) { try { unregisterReceiver(powerRx); } catch (Exception ignored) { } powerRx = null; }
        pool.shutdownNow();
        upPool.shutdownNow();
        super.onDestroy();
    }

    @Override
    public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f && fs) applyFs();
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(window.__mmBack?window.__mmBack():false)", new ValueCallback<String>() {
            public void onReceiveValue(String v) {
                if (!"true".equals(v)) finish();
            }
        });
    }

    // ---------- 許可 ----------
    String[] needPerms() {
        if (Build.VERSION.SDK_INT >= 33) return new String[]{Manifest.permission.NEARBY_WIFI_DEVICES};
        if (Build.VERSION.SDK_INT >= 29) return new String[]{Manifest.permission.ACCESS_FINE_LOCATION};
        return new String[0];
    }

    boolean hasPerms() {
        for (String p : needPerms())
            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false;
        return true;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        // 許可がなくても一度は試す（機種によってはいらない）
        if (code == REQ_PERM) requestSpec();
        if (code == REQ_BT && spd != null) spd.start();
    }

    // ---------- Wi-Fi ----------
    void unreg(ConnectivityManager.NetworkCallback cb) {
        if (cb == null) return;
        try { cm.unregisterNetworkCallback(cb); } catch (Exception ignored) { }
    }

    // 手でつないだ Wi-Fi も見ておく（Android 9 以前はこちらだけ）
    void watchWifi() {
        try {
            NetworkRequest req = new NetworkRequest.Builder()
                    .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                    .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .build();
            cbWifi = new ConnectivityManager.NetworkCallback() {
                @Override public void onAvailable(Network n) { wifiNet = n; }
                @Override public void onLost(Network n) { if (n.equals(wifiNet)) { wifiNet = null; if (specNet == null) nLost++; } }
            };
            // request にしておくと、インターネットの無い Wi-Fi でも「使っている」扱いになり、スマホが勝手に外しにくい
            try { cm.requestNetwork(req, cbWifi); }
            catch (Exception e) { cm.registerNetworkCallback(req, cbWifi); }
        } catch (Exception e) {
            cbWifi = null;
        }
    }

    // アプリから MapMiru-L500V につなぐ（Android 10 以上）。最初の 1 回だけ「接続」を押す画面が出る
    void requestSpec() {
        if (Build.VERSION.SDK_INT < 29) { state = "manual"; return; }
        unreg(cbSpec);
        cbSpec = null;
        specNet = null;
        state = "ask";
        try {
            WifiNetworkSpecifier spec = new WifiNetworkSpecifier.Builder()
                    .setSsid(SSID)
                    .setWpa2Passphrase(PASS)
                    .build();
            NetworkRequest req = new NetworkRequest.Builder()
                    .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                    .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .setNetworkSpecifier(spec)
                    .build();
            final ConnectivityManager.NetworkCallback cb = new ConnectivityManager.NetworkCallback() {
                @Override public void onAvailable(Network n) { specNet = n; state = "ok"; }
                @Override public void onLost(Network n) { if (n.equals(specNet)) { specNet = null; state = "lost"; nLost++; } }
                @Override public void onUnavailable() { specNet = null; state = "ng"; }
            };
            cbSpec = cb;
            cm.requestNetwork(req, cb);
        } catch (Exception e) {
            state = "ng";
        }
    }

    Network useNet() {
        Network n = specNet;
        return n != null ? n : wifiNet;
    }

    HttpURLConnection open(String path) throws Exception {
        URL u = new URL(BASE + path);
        Network n = useNet();
        return (HttpURLConnection) (n != null ? n.openConnection(u) : u.openConnection());
    }

    static String readAll(InputStream is) throws Exception {
        if (is == null) return "";
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[2048];
        int k;
        while ((k = is.read(buf)) > 0) bo.write(buf, 0, k);
        is.close();
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    void js(final String code) {
        h.post(new Runnable() {
            public void run() { if (web != null) web.evaluateJavascript(code, null); }
        });
    }

    void doReq(int id, String method, String path, int to) {
        int code = 0;
        String body = "";
        HttpURLConnection c = null;
        try {
            c = open(path);
            c.setConnectTimeout(to);
            c.setReadTimeout(to);
            c.setUseCaches(false);
            c.setRequestProperty("Connection", "close");   // 箱（ESP32）は 1 回ごとに切るので、使い回さない
            c.setRequestMethod(method);
            if ("POST".equals(method)) {
                c.setDoOutput(true);
                c.setFixedLengthStreamingMode(0);
                c.getOutputStream().close();
            }
            code = c.getResponseCode();
            body = readAll(code < 400 ? c.getInputStream() : c.getErrorStream());
        } catch (Exception e) {
            code = 0;
        } finally {
            if (c != null) c.disconnect();
        }
        js("window.__mmResp&&window.__mmResp(" + id + "," + code + "," + JSONObject.quote(body) + ")");
    }

    // ---------- 全画面 ----------
    void applyFs() {
        View d = getWindow().getDecorView();
        if (fs) {
            d.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
            setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        } else {
            d.setSystemUiVisibility(0);
            setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        }
    }

    // ---------- ファームの更新 ----------
    void fw(String stage, int pct, String msg) {
        js("window.__mmFw&&window.__mmFw(" + JSONObject.quote(stage) + "," + pct + "," + JSONObject.quote(msg) + ")");
    }

    @Override
    protected void onActivityResult(int code, int res, Intent data) {
        super.onActivityResult(code, res, data);
        if (code != REQ_FILE) return;
        if (res != RESULT_OK || data == null || data.getData() == null) { fw("cancel", 0, "やめました"); return; }
        final Uri uri = data.getData();
        upPool.execute(new Runnable() { public void run() { upload(uri); } });
    }

    void upload(Uri uri) {
        uploading = true;
        HttpURLConnection c = null;
        try {
            InputStream is = getContentResolver().openInputStream(uri);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int k;
            while ((k = is.read(buf)) > 0) {
                bo.write(buf, 0, k);
                if (bo.size() > 3 * 1024 * 1024) break;
            }
            is.close();
            byte[] bin = bo.toByteArray();
            // ESP32 のアプリの .bin は 0xE9 で始まる。全部入り（merged）は 0xFF で始まるのではじく
            if (bin.length < 100000 || bin.length > 1900000 || (bin[0] & 0xFF) != 0xE9) {
                fw("ng", 0, "この .bin は使えません。MolletXi_MapMon.bin（merged じゃないほう）を選んでください");
                return;
            }
            if (useNet() == null) { fw("ng", 0, "マップ見る君につながっていません"); return; }
            String bd = "----mapmiru" + System.currentTimeMillis();
            byte[] head = ("--" + bd + "\r\nContent-Disposition: form-data; name=\"f\"; filename=\"MolletXi_MapMon.bin\"\r\n"
                    + "Content-Type: application/octet-stream\r\n\r\n").getBytes(StandardCharsets.UTF_8);
            byte[] tail = ("\r\n--" + bd + "--\r\n").getBytes(StandardCharsets.UTF_8);
            c = open("/update");
            c.setConnectTimeout(5000);
            c.setReadTimeout(60000);
            c.setUseCaches(false);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + bd);
            c.setFixedLengthStreamingMode(head.length + bin.length + tail.length);
            OutputStream os = c.getOutputStream();
            os.write(head);
            int last = -1;
            for (int off = 0; off < bin.length; off += 4096) {
                int n = Math.min(4096, bin.length - off);
                os.write(bin, off, n);
                int pct = (int) ((off + n) * 100L / bin.length);
                if (pct != last && pct % 5 == 0) { last = pct; fw("send", pct, "書いています " + pct + "%"); }
            }
            os.write(tail);
            os.flush();
            os.close();
            int code = c.getResponseCode();
            String body = readAll(code < 400 ? c.getInputStream() : c.getErrorStream());
            if (code == 200 && body.contains("書けました")) fw("ok", 100, "書けました。30 秒ほどで再起動してつながります");
            else fw("ng", 0, "書けませんでした。もう一度選んでください");
        } catch (Exception e) {
            fw("ng", 0, "書けませんでした（" + e.getClass().getSimpleName() + "）");
        } finally {
            if (c != null) c.disconnect();
            uploading = false;
        }
    }

    // ---------- 画面から呼ぶ ----------
    class Bridge {
        @JavascriptInterface
        public void req(final int id, final String method, final String path, final int to) {
            pool.execute(new Runnable() {
                public void run() { doReq(id, method, path, Math.max(300, Math.min(to, 10000))); }
            });
        }

        @JavascriptInterface
        public String state() {
            if (specNet != null) return "ok";
            if (wifiNet != null && !"ok".equals(state)) return "wifi";
            return state;
        }

        @JavascriptInterface
        public int lost() { return nLost; }

        // 配置・設定を覚える（WebView の保存より確実。アプリを上書きで更新しても残る）
        @JavascriptInterface
        public String kvGet(String k) {
            try { return getSharedPreferences("mmkv", MODE_PRIVATE).getString(k, null); }
            catch (Exception e) { return null; }
        }

        @JavascriptInterface
        public void kvSet(String k, String v) {
            try { getSharedPreferences("mmkv", MODE_PRIVATE).edit().putString(k, v).apply(); }
            catch (Exception ignored) { }
        }

        @JavascriptInterface
        public void connect() {
            h.post(new Runnable() {
                public void run() {
                    if (hasPerms()) requestSpec();
                    else requestPermissions(needPerms(), REQ_PERM);
                }
            });
        }

        @JavascriptInterface
        public void fullscreen() {
            h.post(new Runnable() { public void run() { fs = !fs; applyFs(); } });
        }

        @JavascriptInterface
        public boolean isFull() { return fs; }

        @JavascriptInterface
        public void pickFirmware() {
            h.post(new Runnable() {
                public void run() {
                    Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("*/*");
                    try { startActivityForResult(i, REQ_FILE); }
                    catch (Exception e) { fw("ng", 0, "ファイルを選ぶ画面が開けません"); }
                }
            });
        }

        // ---- 専用スマホ（エンジンをかけたら勝手に開く） ----
        @JavascriptInterface
        public String autoInfo() {
            try {
                JSONObject o = new JSONObject();
                NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
                o.put("auto", AutoService.isAuto(MainActivity.this));
                o.put("sdk", Build.VERSION.SDK_INT);
                o.put("overlay", Settings.canDrawOverlays(MainActivity.this));
                boolean notif = nm != null && nm.areNotificationsEnabled();
                if (Build.VERSION.SDK_INT >= 33)
                    notif = notif && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
                o.put("notif", notif);
                o.put("fsiNeed", Build.VERSION.SDK_INT >= 34);
                o.put("fsi", Build.VERSION.SDK_INT < 34 || (nm != null && nm.canUseFullScreenIntent()));
                o.put("battery", pm != null && pm.isIgnoringBatteryOptimizations(getPackageName()));
                o.put("plugged", AutoService.plugged(MainActivity.this));
                return o.toString();
            } catch (Exception e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public void setAuto(final boolean on) {
            h.post(new Runnable() {
                public void run() {
                    AutoService.prefs(MainActivity.this).edit().putBoolean("auto", on).apply();
                    auto = on;
                    if (on) {
                        AutoService.start(MainActivity.this);
                        if (Build.VERSION.SDK_INT >= 33
                                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
                    } else {
                        AutoService.stop(MainActivity.this);
                        h.removeCallbacks(sleepR);
                    }
                }
            });
        }

        @JavascriptInterface
        public void openAutoSetting(final String what) {
            h.post(new Runnable() {
                public void run() {
                    if ("overlay".equals(what)) openSettings(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, true);
                    else if ("notif".equals(what)) {
                        if (Build.VERSION.SDK_INT >= 33
                                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
                        else {
                            try {
                                Intent i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
                                i.putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
                                startActivity(i);
                            } catch (Exception e) { openSettings(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, true); }
                        }
                    }
                    else if ("fsi".equals(what) && Build.VERSION.SDK_INT >= 34) openSettings(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, true);
                    else if ("battery".equals(what)) openSettings(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, true);
                    else if ("wifi".equals(what)) openSettings(Settings.ACTION_WIFI_SETTINGS, false);
                }
            });
        }

        // ---- 車速（メーター変換器から Bluetooth） ----
        @JavascriptInterface
        public String spd() {
            try {
                JSONObject o = new JSONObject();
                SpeedLink l = spd;
                if (l == null) return "{}";
                o.put("on", l.on);
                o.put("st", l.st);
                o.put("v", (double) l.kmh);
                o.put("age", l.at > 0 ? System.currentTimeMillis() - l.at : -1);
                o.put("n", l.lines);
                return o.toString();
            } catch (Exception e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public String spdTake() {
            SpeedLink l = spd;
            return l == null ? "[]" : l.take();
        }

        @JavascriptInterface
        public void setSpd(final boolean on) {
            h.post(new Runnable() {
                public void run() {
                    if (spd == null) return;
                    if (on) {
                        boolean miss = false;
                        for (String p : SpeedLink.needPerms())
                            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) miss = true;
                        if (miss) requestPermissions(SpeedLink.needPerms(), REQ_BT);
                    }
                    spd.setOn(on);
                }
            });
        }

        @JavascriptInterface
        public void openBtSetting() {
            h.post(new Runnable() { public void run() { openSettings(Settings.ACTION_BLUETOOTH_SETTINGS, false); } });
        }

        @JavascriptInterface
        public String version() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; }
            catch (Exception e) { return "?"; }
        }
    }
}
