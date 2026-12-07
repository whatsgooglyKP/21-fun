# Google Play release checklist for ..2-1 fun

Everything in this folder is a draft. Nobody has created a Google account, paid, or submitted anything. Steps marked
**Kevin** need your identity, your payment or your decision.

## 0. Before you pay: close the gaps in the app (in-repo work)
- [ ] Connect a real Firebase project (README > "Connect a real Firebase project") and build the release AAB with
      `app/google-services.json`. Without it, the release build runs with posting, the feed and voting turned off.
- [ ] Replace the contact placeholder on /privacy (`app/templates/privacy.html` and `play/privacy-policy.md`) with a
      support email you're OK making public.
- [ ] Add before production. Play's user-generated content policy expects these, and the current build doesn't have them yet:
      in-app **delete my take / delete my data**, a way to **block** another user's takes, and short **terms of use**
      that users accept before their first post.
- [ ] Record at least one real take on a real phone and confirm the mic, the countdown, the plain white line, the Score It? / Do-Over screen, the score,
      posting and playback all work. No device testing has been done yet.
- [ ] Calibrate scoring with real takes. The scores are labeled "beta, uncalibrated" in the app.
- [ ] Bump `versionCode` in `app/build.gradle.kts` for every upload.

## 1. Developer account (**Kevin**, $25 one time)
1. Go to https://play.google.com/console/signup and sign in with the Google account that should own the app.
2. Choose **Personal** (Organization needs a D-U-N-S number).
3. Pay the **$25 one-time** registration fee. This is your call and your card.
4. Complete **identity verification** with a government ID and legal name and address. It can take a few days. Your
   legal name is shown to users only if you choose; a personal account's developer page shows the developer name you pick.
5. Verify a contact email and phone number. Developer-account verification includes confirming you have access to an
   Android device through the Play Console mobile app.

## 2. Create the app in Play Console
1. Click **Create app**. Name: `..2-1 fun`, default language English (US), type **App**, **Free**. Accept the declarations.
2. Package name is fixed by the first upload: `com.whatsgooglykp.twentyonefun.app`.

## 3. App content (Policy > App content)
- Privacy policy URL: `https://two1-fun.onrender.com/privacy`
- Ads: No
- App access: All functionality available without special access
- Content rating: answer per `content-rating.md`
- Target audience: 18+ recommended (`content-rating.md`)
- Data safety: answer per `data-safety.md`
- Government, financial, health, news: No or none

## 4. Store listing
- Copy is in `store-listing.md`.
- Graphics are in `graphics/`: `icon-512.png` (512x512), `feature-graphic-1024x500.png`, and 5 phone screenshots in
  `graphics/phone-screenshots/` (1233x2460, under Play's 2:1 limit). The screenshots are renders with sample data, so
  swap in real device captures when you have them.

## 5. Upload the AAB and Play App Signing
1. Build: `TWENTYONEFUN_KEYSTORE_PASSWORD_FILE=/workspace/twilio-voice-hack/android-keys/keystore-password.txt ./gradlew bundleRelease`
   produces `app/build/outputs/bundle/release/app-release.aab`, signed with the existing 21-fun key
   (alias `twentyonefun`, SHA-256 `4D:8C:0B:10:...:54:61`, the same key that signs the web-wrapper APK).
2. On the first upload, accept **Play App Signing** (the default). Google generates and keeps the real app-signing key,
   and your keystore becomes the **upload key**. If the upload key is ever lost, Google can reset it, so the app stays
   safe as long as your Play account is.
3. **Back up** `/workspace/twilio-voice-hack/android-keys/` (keystore plus password) somewhere private and off this box.
4. Optional: if you'd rather not reuse the web-wrapper key as the upload key, generate a separate upload key before the
   first upload. It isn't required; ask and it can be created.

## 6. Closed test: 12 testers for 14 days (required for new personal accounts)
1. Testing > Closed testing > Create track (for example "friends"), then upload the AAB to it.
2. Add **at least 12 testers** (a Google Group or an email list). They must **opt in** with the link and install from Play.
3. Keep **12 or more opted-in testers for 14 days in a row**. Ask them to actually record, post and vote, and collect
   feedback.
4. After 14 days, Play Console unlocks **Apply for production**. Answer the questions about your test, such as how you
   recruited testers and what you changed.

## 7. Production
1. Production > Create release > choose the reviewed AAB, add release notes, then roll out (a staged rollout such as 20% is fine).
2. Review usually takes a few days. Apps built around real people's names get a closer look, so keep the
   parody / not-affiliated wording in the listing and in the app.
3. Keep the Firebase **$1 budget alert** on (README), and watch Storage usage after launch.

## Costs at a glance
- Play developer account: **$25 one time** (Kevin's decision).
- Firebase: Auth and Firestore have free tiers (Spark). Cloud Storage for new projects needs the **Blaze (pay as you go)**
  plan, which still includes a free allowance. Set the $1 budget alert before you upgrade.
- Render web app: free plan, unchanged.
