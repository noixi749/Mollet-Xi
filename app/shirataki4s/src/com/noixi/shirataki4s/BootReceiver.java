package com.noixi.shirataki4s;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

// ナビ（A5L など）の電源が入った時に、メーターを開く見張り役（WakeService）を起こす。
// 「ナビが起きたら自動で開く」を入にしている時だけ動く。
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (!WakeService.isOn(c)) return;
        // アプリを入れ直した時は見張り役だけ起こす（画面は開かない）
        boolean boot = i == null || !Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction());
        WakeService.start(c, boot);
    }
}
