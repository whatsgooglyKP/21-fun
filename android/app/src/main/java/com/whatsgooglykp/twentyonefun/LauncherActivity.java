package com.whatsgooglykp.twentyonefun;

import android.Manifest;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;

/**
 * Opens the 21-fun site as a Trusted Web Activity. Before the first launch it asks for the microphone once
 * (RECORD_AUDIO) so impressions can be recorded; the app launches either way and the site's own mic prompt
 * (handled by Chrome) still applies.
 */
public class LauncherActivity
        extends com.google.androidbrowserhelper.trusted.LauncherActivity {
    private static final int REQ_MIC = 2101;
    private static final String PREFS = "twentyonefun";
    private static final String KEY_ASKED = "mic_asked";
    private boolean waitingForMic = false;

    private boolean shouldAskForMic() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M) return false;
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) return false;
        SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
        return !p.getBoolean(KEY_ASKED, false);
    }

    @Override
    protected boolean shouldLaunchImmediately() {
        waitingForMic = shouldAskForMic();
        return !waitingForMic;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Setting an orientation crashes the app due to the transparent background on Android 8.0
        // Oreo and below. We only set the orientation on Oreo and above.
        if (Build.VERSION.SDK_INT > Build.VERSION_CODES.O) {
            setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_USER_PORTRAIT);
        } else {
            setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        }
        if (waitingForMic && Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(KEY_ASKED, true).apply();
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_MIC);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_MIC) {
            waitingForMic = false;
            launchTwa();   // launch whether or not the mic was granted
        }
    }

    @Override
    protected Uri getLaunchingUrl() {
        return super.getLaunchingUrl();
    }
}
