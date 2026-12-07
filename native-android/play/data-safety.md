# Data safety form answers (draft for Play Console > Policy > App content > Data safety)

Based on what the phase-1 build actually does. Re-check before you submit, especially if Google sign-in, analytics or crash
reporting are added later. Also cross-check Google's Firebase disclosure guide:
https://firebase.google.com/docs/android/play-data-disclosure

## Overview questions
| Question | Answer | Why |
|---|---|---|
| Does your app collect or share any of the required user data types? | **Yes** | Posted takes (audio) and an anonymous user ID go to Firebase. |
| Is all of the user data collected by your app encrypted in transit? | **Yes** | The Firebase SDKs use HTTPS/TLS. Release builds never talk to the plain-HTTP emulator. |
| Do you provide a way for users to request that their data is deleted? | **Yes** | Email request described at /privacy. In-app delete is planned before production (see release checklist). |
| Account creation method | **Anonymous / no account creation by the user** (OAuth: only if Google sign-in is added later) | |

## Data types
"Collected" means it leaves the device. Audio that is recorded and scored but never posted stays on the phone, so it is **not** collected.

| Category > Type | Collected | Shared | Processed ephemerally | Required or optional | Purposes |
|---|---|---|---|---|---|
| Audio > Voice or sound recordings | Yes (only takes the user posts) | No | No | **Optional** (the app works without posting) | App functionality |
| Personal info > User IDs (random Firebase anonymous UID) | Yes | No | No | Required to post, vote or report | App functionality, Account management, Fraud prevention, security, and compliance |
| App activity > Other user-generated content (take metadata: celebrity, line, score; report reasons) | Yes | No | No | Optional | App functionality, Fraud prevention, security, and compliance |
| App activity > Other actions (star votes) | Yes | No | No | Optional | App functionality |

Everything else: **not collected**. That includes location, contacts, photos/videos, files, calendar, messages, health,
financial info, web browsing, device or other IDs used for ads, and crash logs or diagnostics (no Crashlytics or Analytics SDK
in this build).

"Shared" is **No** for all types. Google Firebase is a service provider processing data for us, which Play doesn't count
as sharing. Other players hearing a take is a transfer the user starts by choosing to post, which Play also exempts.

## If you later add...
- **Google sign-in:** add Personal info > Name and Email address (Collected, Optional, App functionality and Account
  management), and update /privacy first.
- **Crashlytics or Analytics:** add App info and performance > Crash logs and Diagnostics, plus Device or other IDs.
