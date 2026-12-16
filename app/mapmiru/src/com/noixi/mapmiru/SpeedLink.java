package com.noixi.mapmiru;

import android.Manifest;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothSocket;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;

import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentLinkedQueue;

/*
  車速をメーター変換器（MolletXi-Meter・ファーム 2.5.6 から）に Bluetooth（SPP）でつないでもらう。
  つないだら「kmhon」を送ると、向こうが 0.1 秒ごとに「@K 45.3」を流してくる。3 秒ごとに kmhon を送り直す。
  切れたら 3 秒あけてつなぎ直す。見つけた相手の住所（MAC）は覚えておく。
  1.6.2：勝手につながるように
   ・相手を一度知ったら（ペアリング済み・前につながった）、探さずに 4 秒ごとにつなぎにいく（ずっと）
   ・前にうまくいったつなぎ方から試す（1 回が短くなる）
   ・アプリを前に出した時・スマホの Bluetooth を入れた時は、待たずにすぐつなぎにいく
   ・つながったのに車速が 6 秒来ない時は、つなぎ直す
   ・近くを探す（Wi-Fi が詰まる）のは、相手を知らない時だけ・1 分に 1 回まで
*/
class SpeedLink {
    static final String NAME = "MolletXi-Meter";
    static final UUID SPP = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB");

    final Context ctx;
    final SharedPreferences sp;
    volatile boolean on;
    volatile String st = "off";   // off perm btoff search nf conn ok lost
    volatile float kmh = 0;
    volatile long at = 0;         // 最後に車速が来た時刻
    volatile long lines = 0;
    // 来た行を画面（JS）が取りに来るまでためる：「受けた時刻,速さ,パルス数,パルス時刻us,今us,1kmのパルス数」
    final ConcurrentLinkedQueue<String> q = new ConcurrentLinkedQueue<String>();
    Thread th;
    volatile BluetoothSocket sock;
    final Object napLock = new Object();
    volatile boolean kicked = false;
    long lastDisc = 0;
    BroadcastReceiver btRx;

    SpeedLink(Context c) {
        ctx = c.getApplicationContext();
        sp = AutoService.prefs(ctx);
        on = sp.getBoolean("spd", false);
        // スマホの Bluetooth を入れたら、すぐつなぎにいく
        btRx = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent in) {
                if (in.getIntExtra(BluetoothAdapter.EXTRA_STATE, -1) == BluetoothAdapter.STATE_ON) kick();
            }
        };
        try {
            IntentFilter f = new IntentFilter(BluetoothAdapter.ACTION_STATE_CHANGED);
            if (Build.VERSION.SDK_INT >= 33) ctx.registerReceiver(btRx, f, Context.RECEIVER_EXPORTED);
            else ctx.registerReceiver(btRx, f);
        } catch (Exception e) { btRx = null; }
    }

    // 待っているのをやめて、すぐつなぎにいく（アプリを前に出した時など）
    void kick() {
        fails = 0;
        synchronized (napLock) { kicked = true; napLock.notifyAll(); }
        if (on) start();
    }

    void release() {
        stop();
        if (btRx != null) { try { ctx.unregisterReceiver(btRx); } catch (Exception ignored) { } btRx = null; }
    }

    static String[] needPerms() {
        if (Build.VERSION.SDK_INT >= 31)
            return new String[]{Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_SCAN};
        return new String[]{Manifest.permission.ACCESS_FINE_LOCATION};
    }

    boolean hasConnectPerm() {
        if (Build.VERSION.SDK_INT >= 31)
            return ctx.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED;
        return true;
    }

    boolean hasScanPerm() {
        String p = Build.VERSION.SDK_INT >= 31 ? Manifest.permission.BLUETOOTH_SCAN : Manifest.permission.ACCESS_FINE_LOCATION;
        return ctx.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED;
    }

    BluetoothAdapter adapter() {
        try {
            BluetoothManager m = (BluetoothManager) ctx.getSystemService(Context.BLUETOOTH_SERVICE);
            return m != null ? m.getAdapter() : null;
        } catch (Exception e) {
            return null;
        }
    }

    void setOn(boolean v) {
        on = v;
        sp.edit().putBoolean("spd", v).apply();
        if (v) start();
        else stop();
    }

    synchronized void start() {
        if (!on || (th != null && th.isAlive())) return;
        th = new Thread(new Runnable() { public void run() { loop(); } }, "spd");
        th.setDaemon(true);
        th.start();
    }

    synchronized void stop() {
        st = "off";
        closeSock();
        if (th != null) th.interrupt();
        th = null;
    }

    void closeSock() {
        BluetoothSocket s = sock;
        sock = null;
        if (s != null) try { s.close(); } catch (Exception ignored) { }
    }

    void nap(long ms) throws InterruptedException {
        long end = System.currentTimeMillis() + ms;
        synchronized (napLock) {
            while (!kicked && on) {
                long w = end - System.currentTimeMillis();
                if (w <= 0) break;
                napLock.wait(w);
            }
            kicked = false;
        }
    }

    // Bluetooth で探す・つなぐのを休みなく続けると、スマホの Wi-Fi（同じ 2.4GHz）が詰まって
    // マップ見る君が切れたように見える。失敗が続いたら間をあける（最大 60 秒）
    int fails = 0;

    void loop() {
        try {
            while (on && !Thread.currentThread().isInterrupted()) {
                try {
                    BluetoothAdapter ad = adapter();
                    if (!hasConnectPerm()) { st = "perm"; nap(2000); continue; }
                    if (ad == null || !ad.isEnabled()) { st = "btoff"; nap(2000); continue; }
                    BluetoothDevice d = find(ad);
                    if (d == null) { st = "nf"; nap(20000); continue; }
                    st = "conn";
                    BluetoothSocket s = connect(ad, d);
                    if (s == null) {
                        // 相手の電源がまだ／遠い：4 秒ごとにずっと（10 回続いたら 8 秒ごと）
                        fails++;
                        st = "lost";
                        nap(fails > 10 ? 8000 : 4000);
                        continue;
                    }
                    fails = 0;
                    sock = s;
                    sp.edit().putString("spdMac", d.getAddress()).apply();
                    st = "ok";
                    run(s);
                    closeSock();
                    if (on) { st = "lost"; nap(2000); }
                } catch (SecurityException e) {
                    st = "perm";
                    nap(3000);
                }
            }
        } catch (InterruptedException ignored) {
        }
        closeSock();
    }

    // ペアリング済みの中から名前で → 前に覚えた住所 → 近くを探す
    BluetoothDevice find(BluetoothAdapter ad) throws InterruptedException {
        try {
            Set<BluetoothDevice> b = ad.getBondedDevices();
            if (b != null) for (BluetoothDevice d : b) if (NAME.equals(d.getName())) return d;
        } catch (SecurityException e) { return null; }
        String mac = sp.getString("spdMac", null);
        if (mac != null) {
            try { return ad.getRemoteDevice(mac); } catch (Exception ignored) { }
        }
        if (!hasScanPerm()) return null;
        if (lastDisc != 0 && System.currentTimeMillis() - lastDisc < 60000) return null;   // 探すのは 1 分に 1 回まで
        lastDisc = System.currentTimeMillis();
        st = "search";
        return discover(ad);
    }

    BluetoothDevice discover(BluetoothAdapter ad) throws InterruptedException {
        final BluetoothDevice[] hit = new BluetoothDevice[1];
        BroadcastReceiver rx = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent in) {
                if (!BluetoothDevice.ACTION_FOUND.equals(in.getAction())) return;
                BluetoothDevice d = in.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
                try {
                    String n = in.getStringExtra(BluetoothDevice.EXTRA_NAME);
                    if (n == null && d != null) n = d.getName();
                    if (d != null && NAME.equals(n)) { synchronized (hit) { hit[0] = d; hit.notifyAll(); } }
                } catch (SecurityException ignored) { }
            }
        };
        try {
            IntentFilter f = new IntentFilter(BluetoothDevice.ACTION_FOUND);
            if (Build.VERSION.SDK_INT >= 33) ctx.registerReceiver(rx, f, Context.RECEIVER_EXPORTED);
            else ctx.registerReceiver(rx, f);
        } catch (Exception e) { return null; }
        try {
            if (ad.isDiscovering()) ad.cancelDiscovery();
            ad.startDiscovery();
            long end = System.currentTimeMillis() + 13000;
            synchronized (hit) {
                while (hit[0] == null && System.currentTimeMillis() < end) hit.wait(500);
            }
            return hit[0];
        } catch (SecurityException e) {
            return null;
        } finally {
            try { ad.cancelDiscovery(); } catch (Exception ignored) { }
            try { ctx.unregisterReceiver(rx); } catch (Exception ignored) { }
        }
    }

    // ペアリングなし → ペアリングあり → 番号 1 で直接、の順に試す
    BluetoothSocket connect(BluetoothAdapter ad, BluetoothDevice d) {
        try { if (ad.isDiscovering()) ad.cancelDiscovery(); } catch (Exception ignored) { }
        int good = sp.getInt("spdKind", -1);
        for (int t = 0; t < 3; t++) {
            int k = good >= 0 && good < 3 ? (t == 0 ? good : (t <= good ? t - 1 : t)) : t;
            BluetoothSocket s = null;
            try {
                if (k == 0) s = d.createInsecureRfcommSocketToServiceRecord(SPP);
                else if (k == 1) s = d.createRfcommSocketToServiceRecord(SPP);
                else {
                    Method m = d.getClass().getMethod("createRfcommSocket", int.class);
                    s = (BluetoothSocket) m.invoke(d, 1);
                }
                s.connect();
                if (k != good) sp.edit().putInt("spdKind", k).apply();
                return s;
            } catch (Exception e) {
                if (s != null) try { s.close(); } catch (Exception ignored) { }
                if (!on) return null;
            }
        }
        return null;
    }

    // たまった行を JSON の配列で渡して空にする
    String take() {
        StringBuilder sb = new StringBuilder("[");
        String x;
        int n = 0;
        while ((x = q.poll()) != null && n < 300) {
            if (n++ > 0) sb.append(',');
            sb.append('[').append(x).append(']');
        }
        return sb.append(']').toString();
    }

    void run(BluetoothSocket s) {
        try {
            InputStream is = s.getInputStream();
            OutputStream os = s.getOutputStream();
            byte[] hello = "\nkmhon\n".getBytes(StandardCharsets.UTF_8);
            os.write(hello);
            os.flush();
            long lastSend = System.currentTimeMillis();
            long t0 = lastSend;
            lines = 0;
            at = 0;
            StringBuilder line = new StringBuilder();
            byte[] buf = new byte[256];
            while (on && sock == s) {
                long now = System.currentTimeMillis();
                if (now - lastSend > 3000) {
                    os.write("kmhon\n".getBytes(StandardCharsets.UTF_8));
                    os.flush();
                    lastSend = now;
                }
                int n = is.available();
                if (n <= 0) {
                    // 来ていた車速が 8 秒止まったら、切れたことにしてつなぎ直す（向こうの電源が落ちた時など）
                    if (lines > 0 && now - at > 8000) return;
                    // つながったのに 6 秒たっても 1 行も来ない（古いつながりが残っていた等）：つなぎ直す
                    if (lines == 0 && now - t0 > 6000) return;
                    Thread.sleep(20);
                    continue;
                }
                n = is.read(buf, 0, Math.min(n, buf.length));
                if (n < 0) return;
                for (int i = 0; i < n; i++) {
                    char c = (char) (buf[i] & 0xFF);
                    if (c == '\n' || c == '\r') {
                        if (line.length() > 3 && line.charAt(0) == '@' && line.charAt(1) == 'K') {
                            try {
                                String[] t = line.substring(2).trim().split("\\s+");
                                float v = Float.parseFloat(t[0]);
                                if (v >= 0 && v < 400) {
                                    long now2 = System.currentTimeMillis();
                                    kmh = v; at = now2; lines++;
                                    StringBuilder sb = new StringBuilder();
                                    sb.append(now2).append(',').append(v);
                                    if (t.length >= 5) {
                                        for (int j = 1; j < 5; j++) { Double.parseDouble(t[j]); sb.append(',').append(t[j]); }
                                    }
                                    q.add(sb.toString());
                                    while (q.size() > 300) q.poll();
                                }
                            } catch (Exception ignored) { }
                        }
                        line.setLength(0);
                    } else if (line.length() < 120) {
                        line.append(c);
                    }
                }
            }
        } catch (Exception ignored) {
        }
    }
}
