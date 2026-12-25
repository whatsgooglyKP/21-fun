# ..2-1 fun native Android app (Kotlin + Jetpack Compose + Firebase)

The native version of the web app at https://two1-fun.onrender.com. It is built to ship on Google Play without depending on
Render. **Phase 1:** core game, on-device scoring, Firebase community backend wired to the local emulator, rules with tests,
and Play Store prep in `play/`.

| | |
|---|---|
| Package | `com.whatsgooglykp.twentyonefun.app` (separate from the web-wrapper TWA `com.whatsgooglykp.twentyonefun`, so both can be installed side by side) |
| minSdk / targetSdk | 26 / 36 |
| Stack | Kotlin 2.1.21, AGP 8.9.1, Gradle 8.11.1, Compose BOM 2024.12.01, Firebase BOM 33.7.0 |
| Content | `celebrity_bank.json` (44 profiles, all reusing the 100-quote presidential pool in `phrase_pool.json`; the bank already carries each phrase and its attribution, so the app ships no separate phrase data), `config/scoring.json`, and `challenges/WEEK.json`, copied from the web app at build time by `:app:syncWebContent`, so there is one source of truth |

## What's in it
- **Play tab:** a random celebrity card (name in a red pill, the 1 to 3 sentence public-domain line, and the attribution
  "Author, Work, Year" taken from the bank's `phrase.source`). Swipe right or tap Record to record. Swipe left or tap Skip
  to skip.
- **Recording:** a visual-only 3-2-1 countdown with the full line on screen (nothing is read aloud), a start beep, up to
  21 s of capture with the line in plain white (no word highlighting), then the end buzzer. Stop, 2.5 s of quiet and the 21 s cap
  all land on a **Score It?** (green) / **Do-Over** (red) screen: nothing is scored until you tap Score It?, and Do-Over restarts the 3-2-1. Reduced motion (system "Remove animations") turns off card tilt and animation.
- **Score:** the same profile-mode math as the web app with no transcript (`scoring/`). That means delivery 40,
  style 25 (heuristic) and commitment 15, renormalized to 100 because script accuracy has no transcript on the phone.
  It shows a breakdown for pace, energy, pitch and style. **Parity:** a unit test runs the Kotlin scorer and the Python
  scorer on the same WAVs (`tools/make_parity_fixtures.py`).
- **Post:** a consent checkbox, then the WAV uploads to Storage and a record goes to Firestore.
- **This week:** the 3-celebrity challenge, from Firestore `challenges/{weekId}` or the bundled `challenges/WEEK.json`.
- **Feed:** visible takes with playback, 1 to 5 star votes (one per user per take, no self-votes), and reports
  (3 reports auto-hide a take).
- **Create Your Own** tab: swipe (or Prev/Next) through the 44 celebrities with search and a type filter, lock one; swipe through the 100 presidential quotes (most recognized first, optional fit-to-21-s filter), lock one; then the normal 3-2-1, Stop, Score It? / Do-Over flow, scored with that celebrity's voice profile against that quote. Pages are lazy, so the full list never means many heavy cards.
- Every card shows its attribution and its rank ("#N of 100 most recognized", our estimate, not survey data). Version 0.1.3.
- A parody / not-affiliated disclaimer sits on every screen.

## Build and test
```bash
export JAVA_HOME=/workspace/android-tooling/jdk17 ANDROID_HOME=/workspace/android-tooling/sdk
cd native-android
./gradlew testDebugUnitTest   # scoring, completeness, parity, bank and attribution, WAV, plus screenshot renders -> docs/screenshots/
./gradlew assembleDebug       # app/build/outputs/apk/debug/app-debug.apk (talks to the local emulator suite)
TWENTYONEFUN_KEYSTORE_PASSWORD_FILE=/workspace/twilio-voice-hack/android-keys/keystore-password.txt \
  ./gradlew bundleRelease     # app/build/outputs/bundle/release/app-release.aab, signed with the existing 21-fun key
```
Signing reads the keystore from outside the repo (`../../android-keys/21-fun-release.jks`, or the `TWENTYONEFUN_KEYSTORE`
env var). The password comes from `TWENTYONEFUN_KEYSTORE_PASSWORD` or `..._PASSWORD_FILE` and is never printed or
committed. Without it, `bundleRelease` produces an unsigned bundle.

### Security rules tests (Firebase Local Emulator Suite, no real project)
```bash
cd native-android/firebase && npm install
npm run test:rules           # starts auth+firestore+storage emulators for project demo-21fun and runs test/rules.test.mjs
```
This uses firebase-tools 13.x, which runs on Java 17. Newer firebase-tools versions need Java 21.

## Run against the local emulator
1. `cd native-android/firebase && npm run emulators` starts Auth :9099, Firestore :8085, Storage :9199 and the UI at
   :4000. Firestore uses 8085 because 8080 is often taken.
2. In another shell, `npm run seed` copies `challenges/WEEK.json` into the emulator.
3. Debug builds use `demo-21fun` and point at `10.0.2.2` (the Android emulator's alias for your computer). For a real phone
   on the same Wi-Fi, build with `./gradlew assembleDebug -PfirebaseEmulatorHost=<your computer's LAN IP>`.
4. Install `app-debug.apk`, then record, post, vote and report. Watch the data in the emulator UI.

Phase-1 testing was done with JVM unit tests, rules tests on the emulator, and Robolectric screen renders. **No Android
emulator or real phone has run this build yet.** On the build box, `/dev/kvm` isn't accessible and no system image is installed.

## Connect a real Firebase project (Kevin, free to start)
1. Go to https://console.firebase.google.com and click **Add project** (for example `two1-fun`). Turning off Google
   Analytics is fine. The project starts on the free **Spark** plan.
2. Add an Android app with package `com.whatsgooglykp.twentyonefun.app`. Optionally add the SHA-256 of the signing key,
   which you'll need if Google sign-in is added later.
3. Download `google-services.json` and save it as `native-android/app/google-services.json`. It is git-ignored, and
   `app/google-services.json.example` shows the shape. The Gradle build applies the Google Services plugin only when that
   file exists.
4. **Authentication** > Sign-in method > enable **Anonymous**.
5. **Firestore Database** > Create database (production mode, in a US region).
6. **Storage** > Get started. New projects now need the **Blaze (pay as you go)** plan for Cloud Storage. Blaze still
   includes a free allowance, but first set a budget alert: Google Cloud console > Billing > **Budgets & alerts** >
   create a **$1** budget with email alerts at 50%, 90% and 100%. A budget alert only notifies you; it doesn't stop
   charges. Keep the 1 MB per-take cap in the Storage rules.
7. Deploy rules and indexes from `native-android/firebase/`:
   `npx firebase login`, then `npx firebase deploy --only firestore:rules,firestore:indexes,storage --project <your-project-id>`.
8. Add a weekly challenge: create a document `challenges/2026-W50` in the Firestore console with the same fields as
   `challenges/WEEK.json`, or edit the seed script to point at the real project with admin credentials.
9. Rebuild the release AAB. Release builds use the real project, and debug builds keep using the emulator.

## Play Store
Everything is in `play/`: the privacy policy (live at https://two1-fun.onrender.com/privacy), the Data safety answers,
the content rating draft, the store listing copy, the graphics, and `release-checklist.md`, which covers the $25
account, ID verification, the AAB and Play App Signing, the 12-tester / 14-day closed test, and production.

## Stubbed / not yet built
- Google sign-in (anonymous only for now), in-app delete-my-data, blocking users, and terms of use. All of these are
  needed before production, per the checklist.
- Leaderboard (the AI plus crowd blended score from the web app) and an admin takedown UI. For now, takedowns are done in
  the Firebase console.
- Rate limits beyond one vote per user per take (for example, posts per hour) would need Cloud Functions or App Check.
- Whisper script accuracy. The phone uses the same no-transcript weighting that the live web app uses.
- R8 minification is off.
