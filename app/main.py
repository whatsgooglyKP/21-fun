"""Twenty-One Seconds: standalone impressions web app, recorded in the browser."""
from __future__ import annotations

import os
import secrets
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import DISCLAIMER, HOST_NAME, SHOW_NAME
from .bank import load_bank_meta, picker_card, public_card
from .config import Settings, load_settings
from .db import blended_score, leaderboard
from .phrase_pool import pool_by_id, pool_cards
from .security import hash_value
from .services import Hotline
from . import tts as tts_mod

HERE = Path(__file__).resolve().parent


def create_app(settings: Optional[Settings] = None, hotline: Optional[Hotline] = None) -> FastAPI:
    s = settings or load_settings()
    hl = hotline or Hotline(s)
    app = FastAPI(title=SHOW_NAME, docs_url=None, redoc_url=None)
    app.state.hotline = hl
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    tpl = Jinja2Templates(directory=HERE / "templates")
    tpl.env.globals.update(DISCLAIMER=DISCLAIMER, SHOW_NAME=SHOW_NAME, HOST_NAME=HOST_NAME)

    @app.middleware("http")
    async def voter_cookie(request: Request, call_next):
        vid = request.cookies.get("vid")
        request.state.vid = vid or secrets.token_hex(16)
        resp = await call_next(request)
        if not vid:
            resp.set_cookie("vid", request.state.vid, max_age=60 * 60 * 24 * 365, httponly=True, samesite="lax")
        return resp

    def ip_hash(request: Request) -> str:
        return hash_value(request.client.host if request.client else "unknown", s.ip_hash_salt)

    def page_ctx(request: Request, week_id: Optional[str] = None, tab: str = "generate") -> dict:
        ch = hl.challenge_for_week(week_id) if week_id else hl.challenge()
        if not ch:
            raise HTTPException(404, "unknown week")
        names = {c.id: c.name for c in ch.celebrities}
        for t in hl.db.posted(ch.week_id):
            if t.get("celebrity_name"):
                names.setdefault(t["celebrity_id"], t["celebrity_name"])
        pool = [public_card(c) for c in hl.pool()]
        return {
            "request": request, "ch": ch, "names": names, "tab": tab,
            "is_current": ch.week_id == hl.challenge().week_id,
            "pool": pool, "first": pool[0] if pool else None,
            "next_card": pool[1] if len(pool) > 1 else (pool[0] if pool else None),
        }

    # ----- PWA (manifest + service worker at the site root so scope is "/")
    @app.get("/manifest.webmanifest")
    async def manifest():
        return FileResponse(HERE / "static" / "manifest.webmanifest", media_type="application/manifest+json",
                            headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/sw.js")
    async def service_worker():
        return FileResponse(HERE / "static" / "sw.js", media_type="text/javascript",
                            headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})

    @app.get("/offline", response_class=HTMLResponse)
    async def offline(request: Request):
        return tpl.TemplateResponse(request, "offline.html", {"request": request, "tab": "generate"})

    @app.api_route("/privacy", methods=["GET", "HEAD"], response_class=HTMLResponse)
    async def privacy(request: Request):
        # Privacy policy for the web app and the native Android app (Play Store listing links here).
        return tpl.TemplateResponse(request, "privacy.html", {"request": request, "tab": "privacy"})

    @app.get("/.well-known/assetlinks.json")
    async def assetlinks():
        f = HERE.parent / "config" / "assetlinks.json"
        if not f.exists():
            raise HTTPException(404)
        return FileResponse(f, media_type="application/json", headers={"Cache-Control": "public, max-age=300"})

    # ----- pages
    @app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
    async def generate(request: Request):
        return tpl.TemplateResponse(request, "generate.html", page_ctx(request, tab="generate"))

    @app.get("/challenge", response_class=HTMLResponse)
    async def challenge_page(request: Request, week: Optional[str] = None):
        return tpl.TemplateResponse(request, "challenge.html", page_ctx(request, week, tab="challenge"))

    @app.get("/create", response_class=HTMLResponse)
    async def create_page(request: Request):
        return tpl.TemplateResponse(request, "create.html", page_ctx(request, tab="create"))

    @app.get("/gallery", response_class=HTMLResponse)
    async def gallery(request: Request, week: Optional[str] = None):
        ctx = page_ctx(request, week, tab="gallery")
        ctx["takes"] = hl.db.posted(ctx["ch"].week_id)
        return tpl.TemplateResponse(request, "gallery.html", ctx)

    @app.get("/leaderboard", response_class=HTMLResponse)
    async def board(request: Request, week: Optional[str] = None):
        ctx = page_ctx(request, week, tab="leaderboard")
        ctx["rows"] = leaderboard(hl.db, ctx["ch"].week_id, hl.scoring_cfg["leaderboard"])
        return tpl.TemplateResponse(request, "leaderboard.html", ctx)

    # ----- APIs
    @app.get("/api/pool")
    async def api_pool():
        return {"week_id": hl.challenge().week_id, "celebrities": [public_card(c) for c in hl.pool()]}

    @app.get("/api/create/celebrities")
    async def api_create_celebrities():
        """Compact list (no phrases) for the Create Your Own celebrity picker."""
        meta = load_bank_meta(s.celebrity_bank)
        return {"celebrities": [picker_card(c, meta.get(c.id)) for c in hl.pool()]}

    @app.get("/api/create/quotes")
    async def api_create_quotes():
        """The 100 presidential quotes, ranked 1 (most recognized) to 100, for the Create Your Own text picker."""
        return {"ranking_note": "Rank is our estimate of how widely recognized each line is, not survey data.",
                "quotes": pool_cards()}

    @app.get("/api/challenge")
    async def api_challenge():
        ch = hl.challenge()
        return {"week_id": ch.week_id, "title": ch.title, "celebrities": [public_card(c) for c in ch.celebrities]}

    @app.post("/api/take")
    async def api_take(request: Request, celebrity_id: str = Form(...), origin: str = Form("generator"),
                       quote_id: str = Form(""), heard: str = Form(""), audio: UploadFile = File(...)):
        celeb = hl.find_celebrity(celebrity_id)
        if not celeb:
            raise HTTPException(404, "unknown celebrity")
        quote_id = (quote_id or "").strip()
        if quote_id and quote_id not in pool_by_id():
            raise HTTPException(404, "unknown quote")
        if origin == "create" and not quote_id:
            raise HTTPException(400, "Create Your Own needs a locked quote")
        celeb = hl.with_quote(celeb, quote_id or None)
        suffix = Path(audio.filename or "take.webm").suffix.lower() or ".webm"
        if suffix not in {".wav", ".webm", ".ogg", ".oga", ".mp3", ".mp4", ".m4a", ".aac", ".flac"}:
            raise HTTPException(415, "unsupported audio type")
        week = hl.challenge()
        tid = hl.start_take(week.week_id, celeb.id, hl.caller_hash(request.state.vid),
                            origin=origin if origin in {"generator", "weekly", "create"} else "generator",
                            celebrity_name=celeb.name, quote_id=quote_id or None)
        raw = Path(tempfile.mkdtemp(dir=hl.s.recordings_dir)) / f"upload{suffix}"
        raw.write_bytes(await audio.read())
        score = hl.score_upload(tid, raw, heard=(heard or "").strip()[:2000] or None)
        raw.unlink(missing_ok=True)
        raw.parent.rmdir() if raw.parent.exists() else None
        t = hl.db.get_take(tid)
        if not score or not t or t["status"] != "scored":
            return JSONResponse({"ok": False, "take_id": tid, "status": t["status"] if t else "failed",
                                 "error": (t or {}).get("filter_reasons") or "scoring_failed"}, status_code=422)
        return {"ok": True, "take_id": tid, "status": "scored", "score": score,
                "transcript": t.get("transcript"), "verdict": hl.verdict_text(tid),
                "celebrity": public_card(celeb)}

    @app.post("/api/consent")
    async def api_consent(take_id: str = Form(...), post: str = Form(...)):
        t = hl.db.get_take(take_id)
        if not t:
            raise HTTPException(404)
        yes = str(post).strip().lower() in {"1", "true", "yes", "post"}
        if yes:
            ok, reasons = hl.post_take(take_id)
            return {"ok": ok, "status": hl.db.get_take(take_id)["status"], "reasons": reasons}
        hl.keep_private(take_id)
        return {"ok": True, "status": "private", "reasons": []}

    @app.get("/api/tts")
    async def api_tts(text: str = ""):
        if not text or len(text) > 800:
            raise HTTPException(400)
        path = tts_mod.synth(text, s.tts_cache, s.piper_bin, s.piper_model)
        if not path:
            return JSONResponse({"ok": False, "reason": "tts_unavailable"}, status_code=404)
        return FileResponse(path, media_type="audio/wav")

    @app.get("/api/leaderboard")
    async def api_board(week: Optional[str] = None):
        ch = hl.challenge_for_week(week) if week else hl.challenge()
        rows = leaderboard(hl.db, ch.week_id, hl.scoring_cfg["leaderboard"])
        return [{"take_id": r["id"], "name": r["display_name"], "celebrity_id": r["celebrity_id"],
                 "celebrity_name": r.get("celebrity_name") or r["celebrity_id"],
                 "ai_score": r["ai_score"], "votes": r["votes"],
                 "avg_rating": round(r["avg_rating"], 2), "blended": r["blended"],
                 "origin": r.get("origin")} for r in rows]

    @app.get("/media/{take_id}.wav")
    async def media(take_id: str):
        t = hl.db.get_take(take_id)
        if not t or t["status"] != "posted" or not t.get("audio_path") or not Path(t["audio_path"]).exists():
            raise HTTPException(404)
        return FileResponse(t["audio_path"], media_type="audio/wav")

    @app.post("/api/vote")
    async def vote(request: Request, take_id: str = Form(...), rating: int = Form(...)):
        t = hl.db.get_take(take_id)
        if not t or t["status"] != "posted":
            raise HTTPException(404)
        if not 1 <= rating <= 5:
            raise HTTPException(422, "rating must be 1-5")
        vcfg = hl.scoring_cfg.get("voting", {})
        ok, why = hl.db.add_vote(take_id, hash_value(request.state.vid, s.ip_hash_salt), ip_hash(request), rating,
                                 per_ip_per_take=vcfg.get("per_ip_per_take", 5),
                                 per_ip_per_hour=vcfg.get("per_ip_per_hour", 60))
        n, avg = hl.db.vote_stats(take_id)
        return JSONResponse({"ok": ok, "reason": why, "votes": n, "avg_rating": round(avg, 2),
                             "blended": blended_score(t["ai_score"] or 0, n, avg, hl.scoring_cfg["leaderboard"])},
                            status_code=200 if ok else 429 if why == "rate_limited" else 409)

    @app.post("/api/report")
    async def report(request: Request, take_id: str = Form(...), reason: str = Form("")):
        if not hl.db.get_take(take_id):
            raise HTTPException(404)
        n = hl.db.add_report(take_id, hash_value(request.state.vid, s.ip_hash_salt), reason,
                             hide_at=hl.scoring_cfg.get("voting", {}).get("reports_to_auto_hide", 3))
        return {"ok": True, "reports": n}

    @app.post("/admin/takedown/{take_id}")
    async def takedown(request: Request, take_id: str):
        tok = request.headers.get("X-Admin-Token", "")
        if not s.admin_token or not secrets.compare_digest(tok, s.admin_token):
            raise HTTPException(403)
        if not hl.takedown(take_id):
            raise HTTPException(404)
        return {"ok": True}

    @app.api_route("/healthz", methods=["GET", "HEAD"])
    @app.api_route("/health", methods=["GET", "HEAD"])
    async def healthz():
        return {"ok": True, "week": hl.challenge().week_id, "llm": hl.llm.name,
                "stt": hl.transcriber.name, "pool": len(hl.pool())}

    # Never serve the hidden reference-clip folder (even if someone guesses a path).
    @app.api_route("/references/{rest:path}", methods=["GET", "HEAD"])
    async def references_blocked(rest: str):
        raise HTTPException(404)

    return app


def get_app() -> FastAPI:
    return create_app()
