package com.noixi.mapmiru;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

// スマホが起きた時・アプリを入れ直した時に、待ち受け（AutoService）を動かす
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent in) {
        if (!AutoService.isAuto(c)) return;
        Intent i = new Intent(c, AutoService.class);
        i.putExtra("boot", Intent.ACTION_BOOT_COMPLETED.equals(in.getAction()));
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i);
            else c.startService(i);
        } catch (Exception ignored) { }
    }
}
