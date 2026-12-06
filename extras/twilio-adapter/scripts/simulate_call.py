"""End-to-end local call simulator. No Twilio, no network, no keys, zero cost.

Starts the real server on localhost, then plays Twilio's part: webhook POSTs with fake call
parameters, Conversation Relay WebSocket messages (setup/prompt/dtmf), the <Record> action and
recordingStatusCallback (pointing at a local Piper-generated WAV via file://), then votes on the
gallery and prints the leaderboard.

  ./venv/bin/python scripts/simulate_call.py --celebrity "JASON STATHAM" --consent yes
  ./venv/bin/python scripts/simulate_call.py --celebrity 3 --reference --consent no
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]  # impressions-hotline/
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
import uvicorn  # noqa: E402
import websockets  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def make_reference_challenges(tmp: Path) -> Path:
    """Copy challenges and attach the locally generated stand-in reference WAVs (NOT celebrity audio)."""
    d = tmp / "challenges"
    d.mkdir(parents=True)
    for p in (ROOT / "challenges").glob("*.json"):
        raw = json.loads(p.read_text())
        for c in raw["celebrities"]:
            wav = ROOT / "references" / f"stand-in-{c['id']}.wav"
            if wav.exists():
                c["reference_clip"] = {
                    "path": str(wav), "source_url": "local://generated-by-scripts/make_samples.py",
                    "license": "Public domain", "attribution": "Locally generated Piper TTS stand-in (not celebrity audio)",
                    "transcript": c["phrase"]["text"]}
        (d / p.name).write_text(json.dumps(raw))
    return d


def say(who: str, text: str) -> None:
    print(f"  {who:>7} | {text}")


async def ws_turns(url: str, setup: dict, turns: list[dict]) -> list[dict]:
    """Open a Conversation Relay-style WebSocket, send setup + caller turns, collect server messages."""
    got: list[dict] = []
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps(setup))

        async def drain(timeout: float) -> None:
            while True:
                try:
                    m = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                except (asyncio.TimeoutError, websockets.ConnectionClosed):
                    return
                got.append(m)
                if m["type"] == "text":
                    say("HOST", m["token"])
                elif m["type"] == "end":
                    say("RELAY", f"end session, handoffData={m.get('handoffData')}")
                    return
                timeout = 1.0
        await drain(30.0 if setup["customParameters"].get("phase") == "verdict" else 1.0)
        for t in turns:
            if got and got[-1]["type"] == "end":
                break
            say("CALLER", t.get("voicePrompt") or f"[presses {t.get('digit')}]")
            await ws.send(json.dumps(t))
            await drain(15.0)
    return got


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--celebrity", default="Jason Statham", help="what the caller says or keys (any case, alias, or 1-3)")
    ap.add_argument("--consent", choices=["yes", "no", "hangup"], default="yes")
    ap.add_argument("--take", default=None, help="WAV to use as the caller's 21-second take")
    ap.add_argument("--reference", action="store_true", help="grade against the local stand-in reference WAV")
    ap.add_argument("--stt", default=os.environ.get("TAKE_STT", "whisper"), choices=["whisper", "none"])
    ap.add_argument("--keep", action="store_true", help="keep the temp DB folder")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="sim-", dir=ROOT / "data" if (ROOT / "data").exists() else None))
    os.environ.update({
        "DATABASE_PATH": str(tmp / "sim.sqlite3"), "RECORDINGS_DIR": str(tmp / "recordings"),
        "ALLOW_FILE_RECORDINGS": "true", "VALIDATE_TWILIO_SIGNATURE": "false", "LLM_PROVIDER": "mock",
        "TAKE_STT": args.stt, "TWILIO_AUTH_TOKEN": "", "SCORE_WAIT_SECONDS": "60", "SPEECH_PACING": "0.05",
    })
    if args.reference:
        os.environ["CHALLENGES_DIR"] = str(make_reference_challenges(tmp))
    port = free_port()
    os.environ["PUBLIC_BASE_URL"] = f"http://127.0.0.1:{port}"
    from app.main import create_app  # import after env is set
    import sys as _sys
    from pathlib import Path as _P
    _sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
    from hook import attach_phone_routes


    app = create_app()
    attach_phone_routes(app, app.state.hotline.s, app.state.hotline)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.05)
    base, wsurl = f"http://127.0.0.1:{port}", f"ws://127.0.0.1:{port}/ws"
    caller = {"From": "+15555550123", "To": "+15555550100", "CallSid": "CAsimulated000000000000000000000001", "AccountSid": "ACsim"}
    http = httpx.Client(base_url=base, timeout=60)
    hl = app.state.hotline
    print(f"== 21 Seconds call simulator (server {base}, LLM={hl.llm.name}, STT={hl.transcriber.name}, "
          f"mode={'reference' if args.reference else 'profile'})")

    # 1) Incoming call webhook -> TwiML <Connect><ConversationRelay>
    tw = http.post("/twilio/voice", data=caller).text
    root = ET.fromstring(tw)
    cr = root.find("./Connect/ConversationRelay")
    assert cr is not None, tw
    print(f"\n[1] POST /twilio/voice -> <ConversationRelay url={cr.get('url')} voice={cr.get('voice')}>")
    say("HOST", cr.get("welcomeGreeting"))

    # 2) Intro WebSocket session: pick celebrity, hear line, ready -> end(record)
    print("\n[2] Conversation Relay session (intro)")
    params = {p.get("name"): p.get("value") for p in cr.findall("Parameter")}
    setup = {"type": "setup", "sessionId": "VXsim1", "callSid": caller["CallSid"], "from": caller["From"], "to": caller["To"],
             "direction": "inbound", "customParameters": params}
    pick = {"type": "dtmf", "digit": args.celebrity} if args.celebrity.isdigit() else {"type": "prompt", "voicePrompt": f"I'll do {args.celebrity}", "last": True}
    msgs = asyncio.run(ws_turns(wsurl, setup, [pick, {"type": "prompt", "voicePrompt": "ready", "last": True}]))
    end = next(m for m in msgs if m["type"] == "end")
    handoff = json.loads(end["handoffData"])

    # 3) Connect action -> <Say> countdown + <Record maxLength=21 playBeep>
    tw = http.post("/twilio/connect-action", data={**caller, "SessionStatus": "ended", "HandoffData": end["handoffData"]}).text
    rec = ET.fromstring(tw).find("Record")
    print(f"\n[3] POST /twilio/connect-action -> <Say>{ET.fromstring(tw).find('Say').text}</Say> "
          f"<Record maxLength={rec.get('maxLength')} playBeep={rec.get('playBeep')} finishOnKey={rec.get('finishOnKey')}>")
    action, status_cb = urlparse(rec.get("action")), urlparse(rec.get("recordingStatusCallback"))
    take_id = re.search(r"take_id=([0-9a-f]+)", action.query).group(1)
    take_wav = Path(args.take) if args.take else ROOT / "samples" / f"take-{handoff['celebrity_id']}.wav"
    if not take_wav.resolve().is_relative_to(ROOT / "samples"):
        shutil.copy(take_wav, ROOT / "samples" / "sim-upload.wav")
        take_wav = ROOT / "samples" / "sim-upload.wav"
    say("CALLER", f"[performs 21-second take: {take_wav.name}] ... BZZZT")

    # 4) Twilio would POST the Record action and, when the file is ready, recordingStatusCallback
    rec_url = f"file://{take_wav.resolve()}"
    digits = "hangup" if args.consent == "hangup" else ""
    tw = http.post(f"{action.path}?{action.query}", data={**caller, "RecordingUrl": rec_url, "RecordingDuration": "12", "Digits": digits}).text
    http.post(f"{status_cb.path}?{status_cb.query}", data={**caller, "RecordingStatus": "completed", "RecordingUrl": rec_url,
                                                          "RecordingSid": "REsim", "RecordingDuration": "12"})
    if args.consent == "hangup":
        time.sleep(1.0)
        t = hl.db.get_take(take_id)
        print(f"\n[4] Caller hung up during the take -> status={t['status']}, audio kept={bool(t['audio_path'])}")
        server.should_exit = True
        th.join(timeout=5)
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)
        print("\n== simulation complete")
        return 0
    root = ET.fromstring(tw)
    cr = root.find("./Connect/ConversationRelay")
    print(f"\n[4] POST /twilio/recorded -> <Play>{root.find('Play').text}</Play> + <ConversationRelay phase=verdict>")
    say("HOST", cr.get("welcomeGreeting"))

    # 5) Verdict session: score, react, ask consent
    print("\n[5] Conversation Relay session (verdict)")
    params = {p.get("name"): p.get("value") for p in cr.findall("Parameter")}
    setup = {**setup, "sessionId": "VXsim2", "customParameters": params}
    answer = {"type": "prompt", "voicePrompt": "Yes, post it!" if args.consent == "yes" else "No thanks, keep it private.", "last": True}
    msgs = asyncio.run(ws_turns(wsurl, setup, [answer, {"type": "prompt", "voicePrompt": "goodbye", "last": True}]))
    end = next((m for m in msgs if m["type"] == "end"), None)
    if end:
        tw = http.post("/twilio/connect-action", data={**caller, "SessionStatus": "ended", "HandoffData": end["handoffData"]}).text
        print(f"\n[6] POST /twilio/connect-action -> {tw.split('<Response>')[1].split('</Response>')[0]}")

    t = hl.db.get_take(take_id)
    sc = t["score"]
    print(f"\n[7] Take {take_id}: status={t['status']}, caller stored as hash {t['caller_hash'][:12]}..., "
          f"raw number in DB: {'+15555550123' in json.dumps(t)}")
    if sc:
        print(f"    transcript: {t['transcript']!r}")
        print(f"    AI score {sc['total']} ({sc['mode']} mode, style via {sc['style_source']})")
        for k, v in sc["components"].items():
            print(f"      {k:<22} {v['points']:>6.2f} / {v['weight']:<5}  (raw {v['value']:.3f})")
        print(f"      breakdown: {sc['breakdown']}")
        for n in sc["notes"]:
            print(f"      note: {n}")

    # 8) Gallery + votes + leaderboard
    if t["status"] == "posted":
        print("\n[8] Web: gallery, votes, leaderboard")
        g = http.get("/gallery").text
        print(f"    /gallery lists take: {take_id in g}; disclaimer shown: {'Not affiliated with or endorsed by anyone named' in g}")
        print(f"    /media/{take_id}.wav -> {http.get(f'/media/{take_id}.wav').status_code}")
        voters = [httpx.Client(base_url=base) for _ in range(3)]  # separate browsers (cookies)
        for i, (vc, r) in enumerate(zip(voters, [5, 4, 5])):
            v = vc.post("/api/vote", data={"take_id": take_id, "rating": r}).json()
            print(f"    voter {i + 1} rates {r}: ok={v['ok']} votes={v['votes']} blended={v['blended']}")
        dup = voters[0].post("/api/vote", data={"take_id": take_id, "rating": 1})
        print(f"    same browser votes twice -> HTTP {dup.status_code} {dup.json()['reason']}")
        print(f"    leaderboard: {http.get('/api/leaderboard').json()}")
    else:
        m = http.get(f"/media/{take_id}.wav").status_code
        print(f"\n[8] Not posted -> /media returns {m}; audio file deleted: {not (hl.s.recordings_dir / (take_id + '.wav')).exists()}")

    server.should_exit = True
    th.join(timeout=5)
    if not args.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n== simulation complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
