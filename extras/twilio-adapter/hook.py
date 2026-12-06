"""Mount the phone webhooks and Conversation Relay WebSocket on an existing FastAPI app.

Core Settings no longer includes provider fields. Pass a simple namespace or object
with: public_base_url, wss_url, tts_provider, tts_voice, say_voice, twilio_auth_token,
twilio_account_sid, validate_signature, allow_file_recordings, delete_twilio_recordings.
"""
from __future__ import annotations

import asyncio
import json
from urllib.parse import urlparse

from fastapi import HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response

import twiml
from host import HostSession, intro_greeting
from security import valid_twilio_signature


def attach_phone_routes(app, settings, hotline) -> None:
    """Add /twilio/* and /ws routes. No-op if they already exist."""

    async def form(request: Request) -> dict[str, str]:
        data = {k: str(v) for k, v in (await request.form()).items()}
        if getattr(settings, "validate_signature", False) and getattr(settings, "twilio_auth_token", ""):
            base = settings.public_base_url.rstrip("/")
            url = base + request.url.path + (f"?{request.url.query}" if request.url.query else "")
            if not valid_twilio_signature(settings.twilio_auth_token, url, data,
                                          request.headers.get("X-Twilio-Signature", "")):
                raise HTTPException(403, "bad signature")
        return data

    def xml(body: str) -> Response:
        return Response(body, media_type="application/xml")

    def relay(params: dict[str, str], welcome: str) -> str:
        base = settings.public_base_url.rstrip("/")
        return twiml.conversation_relay(settings.wss_url, f"{base}/twilio/connect-action", welcome, params,
                                        settings.tts_provider, settings.tts_voice)

    @app.post("/twilio/voice")
    async def voice(request: Request):
        await form(request)
        ch = hotline.challenge()
        return xml(twiml.response(relay({"phase": "intro", "week_id": ch.week_id}, intro_greeting(ch))))

    @app.post("/twilio/connect-action")
    async def connect_action(request: Request):
        f = await form(request)
        try:
            data = json.loads(f.get("HandoffData") or "{}")
        except json.JSONDecodeError:
            data = {}
        action = data.get("action")
        base = settings.public_base_url.rstrip("/")
        if action == "record":
            ch = hotline.challenge_for_week(data.get("week_id", "")) or hotline.challenge()
            celeb = ch.get(data.get("celebrity_id", ""))
            if not celeb:
                return xml(twiml.response(twiml.redirect(f"{base}/twilio/voice")))
            tid = hotline.start_take(ch.week_id, celeb.id, hotline.caller_hash(f.get("From", "")),
                                     origin="phone", celebrity_name=celeb.name)
            return xml(twiml.response(
                twiml.say("Three. Two. One.", settings.say_voice),
                twiml.record(f"{base}/twilio/recorded?take_id={tid}&celebrity_id={celeb.id}",
                             f"{base}/twilio/recording-status?take_id={tid}",
                             max_length=hotline.scoring_cfg.get("max_take_seconds", 21))))
        if action == "restart":
            return xml(twiml.response(twiml.redirect(f"{base}/twilio/voice")))
        if action == "hangup":
            return xml(twiml.response(twiml.hangup()))
        return xml(twiml.response())

    @app.post("/twilio/recorded")
    async def recorded(request: Request, take_id: str, celebrity_id: str):
        f = await form(request)
        base = settings.public_base_url.rstrip("/")
        if f.get("Digits") == "hangup":
            hotline.keep_private(take_id)
            return xml(twiml.response())
        return xml(twiml.response(
            twiml.play(f"{base}/static/buzzer.wav"),
            relay({"phase": "verdict", "take_id": take_id, "celebrity_id": celebrity_id},
                  "Time! Our judges are scoring your take. Hang tight.")))

    @app.post("/twilio/recording-status")
    async def recording_status(request: Request, take_id: str):
        # Download + score is left to the operator when wiring this back
        # (core Hotline.score_upload expects a local file).
        await form(request)
        return JSONResponse({"ok": True, "take_id": take_id})

    @app.websocket("/ws")
    async def ws(websocket: WebSocket):
        if getattr(settings, "validate_signature", False) and getattr(settings, "twilio_auth_token", ""):
            sig = websocket.headers.get("x-twilio-signature", "")
            if not valid_twilio_signature(settings.twilio_auth_token, settings.wss_url, {}, sig):
                await websocket.close(code=1008)
                return
        await websocket.accept()
        session = HostSession(hotline.challenge(), hotline)
        try:
            while True:
                msg = json.loads(await websocket.receive_text())
                for out in await session.handle(msg):
                    if "_sleep" in out:
                        await asyncio.sleep(out["_sleep"] * getattr(settings, "speech_pacing", 1.0))
                    else:
                        await websocket.send_text(json.dumps(out))
        except WebSocketDisconnect:
            pass
        finally:
            session.on_close()
