package com.noixi.suitori;

import android.Manifest;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.wifi.WifiNetworkSpecifier;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/*
  点火マップ吸い取りくん（アプリ）
  純正デスビの進角（ガバナ・負圧）をタイミングライトで測って、12×8 の点火マップにする。
  回転と負圧は、マップ見る君の箱（ファーム MolletXi_MapMon）が出す Wi-Fi「MapMiru-L500V」から読む。
  つなぎ方はマップ見る君のアプリと同じ（アプリの中から Wi-Fi を指定してつなぐ。モバイルデータはそのまま）。
  画面は assets/index.html。
*/
public class MainActivity extends Activity {
    static final String SSID = "MapMiru-L500V";
    static final String PASS = "molletxi";
    static final String BASE = "http://192.168.4.1";
    static final int REQ_PERM = 1;

    WebView web;
    final Handler h = new Handler(Looper.getMainLooper());
    final ExecutorService pool = Executors.newFixedThreadPool(3);
    ConnectivityManager cm;
    ConnectivityManager.NetworkCallback cbSpec;
    ConnectivityManager.NetworkCallback cbWifi;
    volatile Network specNet;   // アプリが頼んでつないだ MapMiru
    volatile Network wifiNet;   // 設定から手でつないだ Wi-Fi（古い Android 用）
    volatile String state = "none";

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.parseColor("#0b0d10"));
        getWindow().setNavigationBarColor(Color.parseColor("#0b0d10"));
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);  // 測っている間は画面を消さない
        cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);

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
        if (hasPerms()) requestSpec();
        else requestPermissions(needPerms(), REQ_PERM);
    }

    @Override
    protected void onStart() {
        super.onStart();
        if (web != null) { web.onResume(); web.resumeTimers(); }
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (web != null) { web.onPause(); web.pauseTimers(); }
    }

    @Override
    protected void onDestroy() {
        unreg(cbSpec); cbSpec = null;
        unreg(cbWifi); cbWifi = null;
        pool.shutdownNow();
        super.onDestroy();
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
        if (code == REQ_PERM) requestSpec();  // 許可がなくても一度は試す（機種によってはいらない）
    }

    // ---------- Wi-Fi ----------
    void unreg(ConnectivityManager.NetworkCallback cb) {
        if (cb == null) return;
        try { cm.unregisterNetworkCallback(cb); } catch (Exception ignored) { }
    }

    void watchWifi() {
        try {
            NetworkRequest req = new NetworkRequest.Builder()
                    .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                    .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .build();
            cbWifi = new ConnectivityManager.NetworkCallback() {
                @Override public void onAvailable(Network n) { wifiNet = n; }
                @Override public void onLost(Network n) { if (n.equals(wifiNet)) wifiNet = null; }
            };
            cm.registerNetworkCallback(req, cbWifi);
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
                @Override public void onLost(Network n) { if (n.equals(specNet)) { specNet = null; state = "lost"; } }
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
        public void connect() {
            h.post(new Runnable() {
                public void run() {
                    if (hasPerms()) requestSpec();
                    else requestPermissions(needPerms(), REQ_PERM);
                }
            });
        }

        // コピー（SHIRATAKI 4スト に貼る用）
        @JavascriptInterface
        public void copy(final String s) {
            h.post(new Runnable() {
                public void run() {
                    try {
                        ClipboardManager cb = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                        cb.setPrimaryClip(ClipData.newPlainText("吸い取りくん", s));
                        if (Build.VERSION.SDK_INT < 33)
                            Toast.makeText(MainActivity.this, "コピーしました", Toast.LENGTH_SHORT).show();
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "コピーできませんでした", Toast.LENGTH_SHORT).show();
                    }
                }
            });
        }

        // 共有（LINE・ドライブなどに送って残す）
        @JavascriptInterface
        public void share(final String s, final String title) {
            h.post(new Runnable() {
                public void run() {
                    try {
                        Intent i = new Intent(Intent.ACTION_SEND);
                        i.setType("text/plain");
                        i.putExtra(Intent.EXTRA_SUBJECT, title);
                        i.putExtra(Intent.EXTRA_TEXT, s);
                        startActivity(Intent.createChooser(i, "保存・共有"));
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "共有できませんでした", Toast.LENGTH_SHORT).show();
                    }
                }
            });
        }

        @JavascriptInterface
        public String version() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; }
            catch (Exception e) { return "?"; }
        }
    }
}
