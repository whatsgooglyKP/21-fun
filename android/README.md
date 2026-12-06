# 21-fun Android app (Trusted Web Activity)

Wraps https://two1-fun.onrender.com as a Trusted Web Activity (full screen, no URL bar) using
[Bubblewrap](https://github.com/GoogleChromeLabs/bubblewrap). Package id: `com.whatsgooglykp.twentyonefun`.
Zero spend: no Play Console account is needed to sideload the APK.

- `twa-manifest.json` is the source of truth (host, colors, icons, package id). Signing key path is outside the repo.
- `tools/apply_patches.py` re-applies our edits after `bubblewrap update` (RECORD_AUDIO permission + one-time mic prompt).
- `config/assetlinks.json` (served at `/.well-known/assetlinks.json`) holds the signing certificate SHA-256 so Chrome
  trusts the app and hides the URL bar. If the keystore ever changes, update that fingerprint.

## Rebuild
```bash
export JAVA_HOME=/workspace/android-tooling/jdk17 ANDROID_HOME=/workspace/android-tooling/sdk
export BUBBLEWRAP_KEYSTORE_PASSWORD="$(cat /workspace/twilio-voice-hack/android-keys/keystore-password.txt)"
export BUBBLEWRAP_KEY_PASSWORD="$BUBBLEWRAP_KEYSTORE_PASSWORD"
cd android
bubblewrap update --manifest=./twa-manifest.json --skipVersionUpgrade   # only if twa-manifest.json changed
python3 tools/apply_patches.py
bubblewrap build --skipPwaValidation      # -> app-release-signed.apk (git-ignored)
```
Bump `appVersionCode` / `appVersion` in `twa-manifest.json` for each release you hand out.

The keystore (`21-fun-release.jks`) and its password live in `/workspace/twilio-voice-hack/android-keys/` and must never be
committed. Losing it means later APKs cannot update an installed copy.
