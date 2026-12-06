# Phone adapter (optional, not part of the core app)

The core 21 Seconds product is the browser web app. Everything that used to connect a phone
number — TwiML, Conversation Relay over WebSocket, `<Record>`, webhooks, and the call
simulator — lives in this folder so it can be copied back later.

The core test suite (`pytest` from the project root) does **not** collect these tests
and does not import this folder.

## What's in here

| File | Role |
|---|---|
| `twiml.py` | TwiML builders for Conversation Relay and `<Record>` |
| `host.py` | Max Volume call state machine (intro → record handoff → verdict → consent) |
| `security.py` | Request signature validation |
| `hook.py` | `attach_phone_routes(app, settings, hotline)` — mount the webhooks on a FastAPI app |
| `scripts/simulate_call.py` | Local end-to-end call simulator (no live account required) |
| `tests/` | Host, TwiML, and webhook tests |

## How to wire it back in

1. Copy this folder's modules somewhere importable, or add this directory to `PYTHONPATH`.
2. Extend core `Settings` (or set environment variables) with:
   - `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`
   - `VALIDATE_TWILIO_SIGNATURE=true`
   - `PUBLIC_BASE_URL` as a public `https://` origin (the WebSocket URL is derived from it)
   - `TTS_PROVIDER` / `TTS_VOICE` / `SAY_VOICE` for Conversation Relay and `<Say>`
   - `DELETE_TWILIO_RECORDINGS_AFTER_DOWNLOAD` (recommended: true)
3. In your app factory, after `create_app()`:

   ```python
   import sys
   from pathlib import Path
   sys.path.insert(0, str(Path("extras/twilio-adapter").resolve()))
   from hook import attach_phone_routes
   app = create_app(settings, hotline)
   attach_phone_routes(app, settings, hotline)
   ```

4. Point the phone number's Voice webhook to `POST {PUBLIC_BASE_URL}/twilio/voice`.
5. Complete Conversation Relay onboarding on the account you use, and keep the
   number reachable for as long as you need it.

The adapter talks to the same `Hotline` scoring, consent, filter, and gallery
code as the browser app. It records the 21-second take with `<Record maxLength="21" playBeep="true">`
because Conversation Relay delivers transcripts, not raw audio. See the module
docstrings for the documentation URLs that informed that choice.

## Run the adapter tests

```bash
cd ../..   # impressions-hotline/
PYTHONPATH=".:extras/twilio-adapter" ./venv/bin/python -m pytest extras/twilio-adapter/tests
```

These tests may need a small Settings shim (the core Settings object no longer
carries phone-provider fields). See `hook.py` for the attributes it expects.

## Costs and accounts

Wiring this back in requires an upgraded account (trial accounts cannot use
Conversation Relay), a phone number, and a public HTTPS/WSS URL. Conversation
Relay was listed at about $0.07/min on the public US voice pricing page
(current as of October 2026; re-check before spending). Do not spend without
an explicit OK.
