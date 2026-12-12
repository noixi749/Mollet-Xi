package com.noixi.shirataki4s;

import android.Manifest;
import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattDescriptor;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;
import java.util.UUID;


public class MainActivity extends Activity {
    // ファーム MolletXi_Shirataki4S と同じ
    static final UUID SVC = UUID.fromString("5a1e0001-7c4b-4d2a-9e51-736869726174");
    static final UUID CMD = UUID.fromString("5a1e0002-7c4b-4d2a-9e51-736869726174");
    static final UUID STA = UUID.fromString("5a1e0003-7c4b-4d2a-9e51-736869726174");
    static final UUID CCCD = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");

    WebView web;
    final Handler h = new Handler(Looper.getMainLooper());
    SharedPreferences sp;
    BluetoothAdapter adapter;
    BluetoothLeScanner scanner;
    BluetoothGatt gatt;
    BluetoothGattCharacteristic cCmd;
    boolean scanning = false;
    boolean ready = false;
    boolean writing = false;
    boolean wantConnected = false;
    boolean visible = false;
    final LinkedList<byte[]> queue = new LinkedList<>();
    String connState = "none";
    android.media.ToneGenerator tone;  // 水温の警告の音

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.parseColor("#0b0d10"));
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setNavigationBarColor(Color.parseColor("#0b0d10"));
        sp = getSharedPreferences("shirataki4s", MODE_PRIVATE);
        BluetoothManager bm = (BluetoothManager) getSystemService(BLUETOOTH_SERVICE);
        adapter = bm != null ? bm.getAdapter() : null;

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0b0d10"));
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setTextZoom(100);
        web.setWebViewClient(new WebViewClient());
        web.addJavascriptInterface(new Bridge(), "S4");
        web.loadUrl("file:///android_asset/index.html");
        setContentView(web);
        askPerms();
        // 「ナビが起きたら自動で開く」が入なら、見張り役が止まっていても起こし直す
        if (WakeService.isOn(this)) WakeService.start(this, false);
    }

    // 見張り役（WakeService）が「もう前に出ているか」を見る用
    static volatile boolean shown = false;

    @Override
    protected void onStart() {
        super.onStart();
        shown = true;
        visible = true;
        String a = sp.getString("addr", "");
        if (a.length() > 0) {
            wantConnected = true;
            h.postDelayed(new Runnable() { public void run() { connectTo(sp.getString("addr", "")); } }, 400);
        }
    }

    @Override
    protected void onStop() {
        super.onStop();
        shown = false;
        visible = false;
        stopScan();
        wantConnected = false;
        closeGatt();
    }

    boolean fs = false;

    @SuppressWarnings("deprecation")
    void applyFs() {
        android.view.View d = getWindow().getDecorView();
        if (fs) {
            d.setSystemUiVisibility(android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | android.view.View.SYSTEM_UI_FLAG_FULLSCREEN
                    | android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | android.view.View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | android.view.View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                    | android.view.View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
            setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        } else {
            d.setSystemUiVisibility(0);
            setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f && fs) applyFs();
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(window.onBack?window.onBack():false)", new android.webkit.ValueCallback<String>() {
            public void onReceiveValue(String v) {
                if (!"true".equals(v)) finish();
            }
        });
    }

    @Override
    protected void onDestroy() {
        closeGatt();
        if (tone != null) { tone.release(); tone = null; }
        super.onDestroy();
    }

    // ---------- 許可 ----------
    String[] needPerms() {
        if (Build.VERSION.SDK_INT >= 31)
            return new String[]{Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT};
        return new String[]{Manifest.permission.ACCESS_FINE_LOCATION};
    }

    boolean hasPerms() {
        for (String p : needPerms())
            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false;
        return true;
    }

    void askPerms() {
        if (!hasPerms()) requestPermissions(needPerms(), 1);
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        js("perm", hasPerms() ? "\"ok\"" : "\"ng\"");
        if (hasPerms() && visible && sp.getString("addr", "").length() > 0) {
            wantConnected = true;
            connectTo(sp.getString("addr", ""));
        }
    }

    // ---------- JS へ ----------
    void js(final String type, final String jsonArg) {
        h.post(new Runnable() {
            public void run() {
                if (web != null)
                    web.evaluateJavascript("window.onNative&&window.onNative(" + JSONObject.quote(type) + "," + jsonArg + ")", null);
            }
        });
    }

    void setConn(String s) {
        connState = s;
        js("conn", JSONObject.quote(s));
    }

    // ---------- さがす ----------
    final ScanCallback scanCb = new ScanCallback() {
        @Override
        public void onScanResult(int type, ScanResult r) {
            report(r);
        }

        @Override
        public void onBatchScanResults(List<ScanResult> rs) {
            for (ScanResult r : rs) report(r);
        }

        @Override
        public void onScanFailed(int err) {
            scanning = false;
            js("scanEnd", "\"失敗 " + err + "\"");
        }

        void report(ScanResult r) {
            try {
                JSONObject o = new JSONObject();
                o.put("addr", r.getDevice().getAddress());
                String n = r.getScanRecord() != null ? r.getScanRecord().getDeviceName() : null;
                o.put("name", n != null ? n : "?");
                o.put("rssi", r.getRssi());
                js("scan", o.toString());
            } catch (Exception e) { /* なし */ }
        }
    };

    void startScan() {
        if (!hasPerms()) { askPerms(); return; }
        if (adapter == null || !adapter.isEnabled()) { js("scanEnd", "\"Bluetooth が切れてる\""); return; }
        scanner = adapter.getBluetoothLeScanner();
        if (scanner == null) { js("scanEnd", "\"Bluetooth が使えない\""); return; }
        List<ScanFilter> f = new ArrayList<>();
        f.add(new ScanFilter.Builder().setServiceUuid(new ParcelUuid(SVC)).build());
        ScanSettings s = new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build();
        try {
            scanner.startScan(f, s, scanCb);
            scanning = true;
            h.postDelayed(new Runnable() {
                public void run() {
                    if (scanning) { stopScan(); js("scanEnd", "\"\""); }
                }
            }, 12000);
        } catch (SecurityException e) {
            js("scanEnd", "\"許可がない\"");
        }
    }

    void stopScan() {
        if (scanning && scanner != null) {
            try { scanner.stopScan(scanCb); } catch (Exception e) { /* なし */ }
        }
        scanning = false;
    }

    // ---------- つなぐ ----------
    void connectTo(String addr) {
        if (addr == null || addr.length() == 0) return;
        if (!hasPerms()) { askPerms(); return; }
        if (adapter == null || !adapter.isEnabled()) { setConn("btoff"); return; }
        closeGatt();
        try {
            BluetoothDevice d = adapter.getRemoteDevice(addr);
            setConn("connecting");
            gatt = d.connectGatt(this, false, gattCb, BluetoothDevice.TRANSPORT_LE);
        } catch (Exception e) {
            setConn("none");
        }
    }

    void closeGatt() {
        ready = false;
        writing = false;
        cCmd = null;
        synchronized (queue) { queue.clear(); }
        if (gatt != null) {
            try { gatt.disconnect(); gatt.close(); } catch (Exception e) { /* なし */ }
            gatt = null;
        }
        if (!"none".equals(connState)) setConn("none");
    }

    void retryLater() {
        h.postDelayed(new Runnable() {
            public void run() {
                if (wantConnected && visible && gatt == null) connectTo(sp.getString("addr", ""));
            }
        }, 2500);
    }

    final BluetoothGattCallback gattCb = new BluetoothGattCallback() {
        @Override
        public void onConnectionStateChange(final BluetoothGatt g, int status, int state) {
            if (state == BluetoothProfile.STATE_CONNECTED) {
                h.post(new Runnable() {
                    public void run() {
                        try { if (!g.requestMtu(247)) g.discoverServices(); } catch (SecurityException e) { /* なし */ }
                    }
                });
            } else if (state == BluetoothProfile.STATE_DISCONNECTED) {
                h.post(new Runnable() {
                    public void run() {
                        if (g == gatt) {
                            try { g.close(); } catch (Exception e) { /* なし */ }
                            gatt = null;
                            ready = false;
                            cCmd = null;
                            setConn("none");
                            retryLater();
                        }
                    }
                });
            }
        }

        @Override
        public void onMtuChanged(final BluetoothGatt g, int mtu, int status) {
            h.post(new Runnable() {
                public void run() {
                    try { g.discoverServices(); } catch (SecurityException e) { /* なし */ }
                }
            });
        }

        @Override
        public void onServicesDiscovered(final BluetoothGatt g, int status) {
            h.post(new Runnable() {
                public void run() {
                    BluetoothGattService s = g.getService(SVC);
                    if (s == null) { setConn("wrong"); return; }
                    cCmd = s.getCharacteristic(CMD);
                    BluetoothGattCharacteristic st = s.getCharacteristic(STA);
                    if (cCmd == null || st == null) { setConn("wrong"); return; }
                    try {
                        g.setCharacteristicNotification(st, true);
                        BluetoothGattDescriptor d = st.getDescriptor(CCCD);
                        if (d != null) {
                            d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
                            writing = true;
                            if (!g.writeDescriptor(d)) { writing = false; onReady(); }
                        } else {
                            onReady();
                        }
                    } catch (SecurityException e) { /* なし */ }
                }
            });
        }

        @Override
        public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int status) {
            h.post(new Runnable() {
                public void run() {
                    writing = false;
                    onReady();
                }
            });
        }

        @Override
        public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic c, int status) {
            h.post(new Runnable() {
                public void run() {
                    writing = false;
                    pump();
                }
            });
        }

        // Android 12 まで
        @Override
        @SuppressWarnings("deprecation")
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c) {
            byte[] v = c.getValue();
            if (v != null) data(v);
        }

        // Android 13 から
        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c, byte[] v) {
            if (v != null) data(v);
        }
    };

    void data(byte[] v) {
        String s = new String(v, StandardCharsets.UTF_8).trim();
        if (s.startsWith("{") && s.endsWith("}")) js("data", s);
    }

    void onReady() {
        ready = true;
        setConn("ready");
        enqueue("CFG?".getBytes(StandardCharsets.UTF_8));
        enqueue("MAP?".getBytes(StandardCharsets.UTF_8));
    }

    void enqueue(byte[] b) {
        synchronized (queue) { queue.add(b); }
        pump();
    }

    @SuppressWarnings("deprecation")
    void pump() {
        if (writing || !ready || gatt == null || cCmd == null) return;
        byte[] b;
        synchronized (queue) {
            if (queue.isEmpty()) return;
            b = queue.removeFirst();
        }
        try {
            cCmd.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
            cCmd.setValue(b);
            writing = true;
            if (!gatt.writeCharacteristic(cCmd)) {
                writing = false;
                js("err", "\"送れなかった\"");
            }
        } catch (SecurityException e) {
            writing = false;
        }
    }


    // ---------- JS から ----------
    class Bridge {
        @JavascriptInterface
        public String get(String k) { return sp.getString(k, ""); }

        @JavascriptInterface
        public void put(String k, String v) { sp.edit().putString(k, v).apply(); }

        @JavascriptInterface
        public boolean btOn() { return adapter != null && adapter.isEnabled(); }

        @JavascriptInterface
        public boolean perms() { return hasPerms(); }

        @JavascriptInterface
        public void askPerm() { h.post(new Runnable() { public void run() { askPerms(); } }); }

        @JavascriptInterface
        public void enableBt() {
            h.post(new Runnable() {
                public void run() {
                    try { startActivity(new Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE)); } catch (Exception e) { /* なし */ }
                }
            });
        }

        @JavascriptInterface
        public void scan() { h.post(new Runnable() { public void run() { startScan(); } }); }

        @JavascriptInterface
        public void stopScanJs() { h.post(new Runnable() { public void run() { stopScan(); } }); }

        @JavascriptInterface
        public void connect(final String addr) {
            h.post(new Runnable() {
                public void run() {
                    stopScan();
                    sp.edit().putString("addr", addr).apply();
                    wantConnected = true;
                    connectTo(addr);
                }
            });
        }

        @JavascriptInterface
        public void forget() {
            h.post(new Runnable() {
                public void run() {
                    wantConnected = false;
                    sp.edit().remove("addr").apply();
                    closeGatt();
                }
            });
        }

        @JavascriptInterface
        public String state() { return connState; }


        // 命令をそのまま送る（CFG? / MAP? / SET 行 列 値 など）
        @JavascriptInterface
        public boolean sendRaw(final String s) {
            if (!ready) return false;
            final byte[] b = s.getBytes(StandardCharsets.UTF_8);
            h.post(new Runnable() { public void run() { enqueue(b); } });
            return true;
        }

        @JavascriptInterface
        public void fullscreen() { h.post(new Runnable() { public void run() { fs = !fs; applyFs(); } }); }

        @JavascriptInterface
        public boolean isFull() { return fs; }

        // ナビが起きたら自動で開く（A5L など Android 9 のナビ用）
        @JavascriptInterface
        public boolean getAuto() { return WakeService.isOn(MainActivity.this); }

        @JavascriptInterface
        public void setAuto(final boolean on) {
            h.post(new Runnable() { public void run() { WakeService.setOn(MainActivity.this, on); } });
        }

        @JavascriptInterface
        public String version() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; }
            catch (Exception e) { return "?"; }
        }

        @JavascriptInterface
        @SuppressWarnings("deprecation")
        public void vibrate(int ms) {
            Vibrator v = (Vibrator) getSystemService(VIBRATOR_SERVICE);
            if (v != null) v.vibrate(VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE));
        }

        // 警告の音（アラームの音量で鳴らす。マナーモードでも鳴りやすい）
        @JavascriptInterface
        public void beep(final int ms) {
            h.post(new Runnable() {
                public void run() {
                    try {
                        if (tone == null) tone = new android.media.ToneGenerator(android.media.AudioManager.STREAM_ALARM, 100);
                        tone.startTone(android.media.ToneGenerator.TONE_CDMA_ALERT_CALL_GUARD, ms);
                    } catch (Exception e) { /* 鳴らせない時は振動だけ */ }
                }
            });
        }
    }
}
