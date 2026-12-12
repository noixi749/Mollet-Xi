package com.noixi.shirataki4s;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;

// 見張り役：ナビの画面がついたら（電源が入った・眠り（BGSleep）から起きた）SHIRATAKI 4スト を前に出す。
// 画面がついたことは、動いている間しか分からないので、通知を出して動き続ける。
// Android 9 のナビ用。Android 10 以上のスマホでは、裏からアプリを開くことが OS に止められる。
public class WakeService extends Service {
    static final String CH = "wake";
    static final String PREF = "shirataki4s";
    final Handler h = new Handler(Looper.getMainLooper());
    BroadcastReceiver scr;

    static boolean isOn(Context c) {
        return "1".equals(c.getSharedPreferences(PREF, MODE_PRIVATE).getString("autostart", ""));
    }

    static void setOn(Context c, boolean on) {
        c.getSharedPreferences(PREF, MODE_PRIVATE).edit().putString("autostart", on ? "1" : "0").apply();
        if (on) start(c, false);
        else c.stopService(new Intent(c, WakeService.class));
    }

    static void start(Context c, boolean openNow) {
        Intent s = new Intent(c, WakeService.class).putExtra("open", openNow);
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(s);
            else c.startService(s);
        } catch (Exception e) { /* 起こせない時はあきらめる */ }
    }

    @Override
    public IBinder onBind(Intent i) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm != null)
            nm.createNotificationChannel(new NotificationChannel(CH, "メーターの自動起動", NotificationManager.IMPORTANCE_MIN));
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, CH)
                .setSmallIcon(getApplicationInfo().icon)
                .setContentTitle("SHIRATAKI 4スト")
                .setContentText("待機中：ナビが起きたらメーターを開きます")
                .setContentIntent(pi)
                .setOngoing(true)
                .build();
        try { startForeground(7, n); } catch (Exception e) { /* なし */ }

        scr = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) { openSoon(); }
        };
        IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_ON);
        f.addAction(Intent.ACTION_USER_PRESENT);
        try { registerReceiver(scr, f); } catch (Exception e) { scr = null; }
    }

    @Override
    public int onStartCommand(Intent i, int flags, int id) {
        if (!isOn(this)) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (i != null && i.getBooleanExtra("open", false)) openSoon();
        return START_STICKY;
    }

    // ナビは起きた直後に自分のホーム画面を出すことがあるので、少し待ってから開き、念のためもう一回
    void openSoon() {
        h.removeCallbacksAndMessages(null);
        h.postDelayed(opener, 1500);
        h.postDelayed(opener, 5000);
    }

    final Runnable opener = new Runnable() {
        public void run() {
            if (!isOn(WakeService.this) || MainActivity.shown) return;
            try {
                startActivity(new Intent(WakeService.this, MainActivity.class)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT));
            } catch (Exception e) { /* 開けない時はあきらめる */ }
        }
    };

    @Override
    public void onDestroy() {
        h.removeCallbacksAndMessages(null);
        if (scr != null) {
            try { unregisterReceiver(scr); } catch (Exception e) { /* なし */ }
            scr = null;
        }
        super.onDestroy();
    }
}
