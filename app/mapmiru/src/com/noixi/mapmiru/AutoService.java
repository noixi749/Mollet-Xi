package com.noixi.mapmiru;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.os.BatteryManager;
import android.os.Build;
import android.os.IBinder;

/*
  専用スマホ用：いつも小さく動いていて、充電が始まった（＝キーを回して車の USB に電気が来た）時に
  マップ見る君の画面を前に出す。
  ・画面を前に出すのに「他のアプリの上に重ねて表示」の許可を使う（Android 10 以上）
  ・それが効かない時のために、全画面の通知も出す（画面が消えている時は、これで画面が出る）
*/
public class AutoService extends Service {
    static final String CH_SVC = "svc";
    static final String CH_GO = "go";
    static final int ID_SVC = 1;
    static final int ID_GO = 2;

    BroadcastReceiver rx;

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("mapmiru", MODE_PRIVATE); }
    static boolean isAuto(Context c) { return prefs(c).getBoolean("auto", false); }

    static void start(Context c) {
        Intent i = new Intent(c, AutoService.class);
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i);
            else c.startService(i);
        } catch (Exception ignored) { }
    }

    static void stop(Context c) {
        try { c.stopService(new Intent(c, AutoService.class)); } catch (Exception ignored) { }
    }

    static boolean plugged(Context c) {
        try {
            Intent b = c.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            return b != null && b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0;
        } catch (Exception e) {
            return false;
        }
    }

    static void channels(Context c) {
        NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        NotificationChannel a = new NotificationChannel(CH_SVC, "待ち受け", NotificationManager.IMPORTANCE_MIN);
        a.setShowBadge(false);
        nm.createNotificationChannel(a);
        NotificationChannel b = new NotificationChannel(CH_GO, "エンジンがかかった時", NotificationManager.IMPORTANCE_HIGH);
        b.setSound(null, null);
        b.enableVibration(false);
        nm.createNotificationChannel(b);
    }

    // マップ見る君の画面を前に出す
    static void launch(Context c) {
        Intent i = new Intent(c, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        i.putExtra("auto", true);
        try { c.startActivity(i); } catch (Exception ignored) { }
        try {
            channels(c);
            PendingIntent pi = PendingIntent.getActivity(c, 1, i,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            Notification n = new Notification.Builder(c, CH_GO)
                    .setSmallIcon(android.R.drawable.ic_menu_mapmode)
                    .setContentTitle("マップ見る君")
                    .setContentText("エンジンがかかりました。押すと開きます")
                    .setCategory(Notification.CATEGORY_NAVIGATION)
                    .setContentIntent(pi)
                    .setFullScreenIntent(pi, true)
                    .setAutoCancel(true)
                    .build();
            NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
            if (nm != null) nm.notify(ID_GO, n);
        } catch (Exception ignored) { }
    }

    @Override
    public void onCreate() {
        super.onCreate();
        channels(this);
        rx = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent in) {
                if (Intent.ACTION_POWER_CONNECTED.equals(in.getAction()) && isAuto(c)) launch(c);
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_POWER_CONNECTED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(rx, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(rx, f);
    }

    @Override
    public int onStartCommand(Intent in, int flags, int id) {
        Intent open = new Intent(this, MainActivity.class);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, CH_SVC)
                .setSmallIcon(android.R.drawable.ic_menu_mapmode)
                .setContentTitle("マップ見る君")
                .setContentText("エンジンがかかるのを待っています")
                .setContentIntent(pi)
                .setOngoing(true)
                .build();
        try {
            if (Build.VERSION.SDK_INT >= 29) startForeground(ID_SVC, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE);
            else startForeground(ID_SVC, n);
        } catch (Exception e) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (!isAuto(this)) { stopSelf(); return START_NOT_STICKY; }
        // スマホが起きた時、もう充電中なら開く（電源につないだら起動する機種のため）
        if (in != null && in.getBooleanExtra("boot", false) && plugged(this)) launch(this);
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        try { unregisterReceiver(rx); } catch (Exception ignored) { }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent i) { return null; }
}
