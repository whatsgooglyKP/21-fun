"""The host persona ("Max Volume", an original gameshow MC) and the call state machine.

The host speaks only in its own voice. It never imitates the celebrities, never quotes
their films, and says the parody disclaimer in the intro.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Optional, Protocol

from app import DISCLAIMER, HOST_NAME, SHOW_NAME
from app.challenges import Challenge, Celebrity, norm_text

YES = {"yes", "yeah", "yep", "yup", "sure", "absolutely", "definitely", "post", "post it", "do it", "yes please"}
NEG = {"no", "nope", "nah", "don't", "dont", "do not", "private", "delete", "keep it", "never", "not"}
READY = {"ready", "go", "yes", "yeah", "yep", "let's go", "lets go", "do it", "start", "ok", "okay", "sure", "hit it"}
REPEAT = {"repeat", "again", "what", "huh", "say that again", "one more time", "pardon", "sorry"}
BYE = {"bye", "goodbye", "no", "nope", "done", "hang up", "that's it", "im done", "i'm done", "nah"}


def _has(t: str, words: set[str]) -> bool:
    return any((" " + w + " ") in (" " + t + " ") for w in words)


def text(token: str) -> dict:
    return {"type": "text", "token": token, "last": True, "interruptible": True}


def speak_seconds(s: str) -> float:
    return min(12.0, 0.8 + len(s.split()) / 2.7)


def intro_greeting(ch: Challenge) -> str:
    opts = "; ".join(f"press {c.dtmf} for {c.name}" for c in ch.celebrities)
    return (f"Welcome to {SHOW_NAME}, the impressions hotline! I'm your host, {HOST_NAME}. "
            f"Quick note: {DISCLAIMER} Your impression gets recorded so we can score it. "
            f"This week's challenge: {', '.join(c.name for c in ch.celebrities[:-1])}, and {ch.celebrities[-1].name}. "
            f"Everybody reads the same line, in your own voice, twenty-one seconds max. "
            f"Who are you taking on? Say a name, or {opts}.")


def confirm_line(c: Celebrity) -> str:
    return (f"{c.name}! Bold. Here's your line, word for word: {c.phrase} "
            f"Say ready when you want the countdown, or say repeat to hear it again.")


def countdown_line(c: Celebrity) -> str:
    return f"Locking you in for {c.name}. Your own voice, give it everything. Countdown, then the beep, then you are on. Here we go!"


CHEERS = ["Now THAT is how you work a phone line. The crowd is losing it!",
          "Chef's kiss. I'd put that on a highlight reel.",
          "Somebody check the studio, because the roof just came off!"]
SOLID = ["Solid take! A little more swagger and you're on the podium.",
         "Not bad at all. The judges are nodding. Slowly. But nodding.",
         "Respectable! Your mom would vote for it twice."]
ROASTS = ["Bold choice. Wrong choice, but bold.",
          "I've heard more {name} from a parking meter. Keep practicing!",
          "That impression went into witness protection halfway through.",
          "Twenty-one seconds I will never get back. Kidding! Mostly."]


def reaction(score: dict, take_id: str, celeb: Celebrity, cfg: dict) -> str:
    if score.get("llm_reaction"):
        return score["llm_reaction"]
    n = int(hashlib.sha256(take_id.encode()).hexdigest()[:6], 16)
    total = score["total"]
    r = cfg.get("reactions", {})
    pool = CHEERS if total >= r.get("cheer_at", 75) else ROASTS if total < r.get("roast_below", 50) else SOLID
    return pool[n % len(pool)].format(name=celeb.name)


def verdict_line(score: dict, take_id: str, celeb: Celebrity, cfg: dict) -> str:
    b = score["breakdown"]
    s = score.get("script")
    words = f" You hit {s['matched']} of {s['phrase_words']} words." if s else ""
    ref = ", measured against the reference" if score["mode"] == "reference" else ""
    return (f"The judges have spoken! Your {celeb.name} scored {round(score['total'])} out of 100{ref}. "
            f"Pace {b['pace']:.0f}, energy {b['energy']:.0f}, pitch {b['pitch']:.0f}, style {b['style_match']:.0f}, out of ten."
            f"{words} {reaction(score, take_id, celeb, cfg)} "
            f"Want to post your take to the public gallery so people can vote on it? Say yes or no. Or press 1 for yes, 2 for no.")


class Services(Protocol):
    scoring_cfg: dict

    async def wait_for_score(self, take_id: str) -> Optional[dict]: ...
    def post_take(self, take_id: str) -> tuple[bool, list[str]]: ...
    def keep_private(self, take_id: str) -> None: ...


class HostSession:
    """One Conversation Relay WebSocket session. handle() returns outgoing messages.

    Pseudo-message {"_sleep": seconds} asks the transport to wait (lets TTS finish before 'end').
    """

    def __init__(self, challenge: Challenge, services: Services):
        self.ch = challenge
        self.svc = services
        self.phase = "intro"
        self.state = "pick"
        self.celeb: Optional[Celebrity] = None
        self.take_id: Optional[str] = None
        self.unclear = 0
        self.consented: Optional[bool] = None
        self.ended = False
        self.log: list[tuple[str, str]] = []

    def _say(self, s: str) -> dict:
        self.log.append(("host", s))
        return text(s)

    def _end(self, data: dict[str, Any], after: str = "") -> list[dict]:
        self.ended = True
        out = []
        if after:
            out += [self._say(after), {"_sleep": speak_seconds(after)}]
        out.append({"type": "end", "handoffData": json.dumps(data)})
        return out

    async def handle(self, msg: dict) -> list[dict]:
        t = msg.get("type")
        if t == "setup":
            return await self._setup(msg)
        if t == "prompt":
            if not msg.get("last", True):
                return []
            self.log.append(("caller", msg.get("voicePrompt", "")))
            return self._route(msg.get("voicePrompt", ""), dtmf=None)
        if t == "dtmf":
            self.log.append(("caller-dtmf", msg.get("digit", "")))
            return self._route("", dtmf=str(msg.get("digit", "")))
        return []  # interrupt / info / error: nothing to say

    async def _setup(self, msg: dict) -> list[dict]:
        params = msg.get("customParameters") or {}
        self.phase = params.get("phase", "intro")
        if self.phase != "verdict":
            return []  # welcomeGreeting already played the intro
        self.take_id = params.get("take_id")
        self.celeb = self.ch.get(params.get("celebrity_id", ""))
        self.state = "consent"
        score = await self.svc.wait_for_score(self.take_id) if self.take_id else None
        if not score or not self.celeb:
            self.state = "again"
            return [self._say("Our judges dropped their scorecards. That take didn't score, so it stays private. "
                              "Want another go? Say again, or say goodbye.")]
        return [self._say(verdict_line(score, self.take_id, self.celeb, self.svc.scoring_cfg))]

    def _route(self, utter: str, dtmf: Optional[str]) -> list[dict]:
        if self.ended:
            return []
        t = norm_text(utter)
        if self.state == "pick":
            c = self.ch.match(dtmf or t)
            if not c:
                names = ", ".join(f"{x.name}, press {x.dtmf}" for x in self.ch.celebrities)
                return [self._say(f"Didn't catch that. Pick one: {names}.")]
            self.celeb, self.state = c, "confirm"
            return [self._say(confirm_line(c))]
        if self.state == "confirm":
            other = self.ch.match(t) if t else None
            if other and other is not self.celeb and not _has(t, READY):
                self.celeb = other
                return [self._say(confirm_line(other))]
            if _has(t, REPEAT):
                return [self._say(f"Here it is again: {self.celeb.phrase} Say ready when you are.")]
            if dtmf in {"1", "#"} or _has(t, READY):
                return self._end({"action": "record", "celebrity_id": self.celeb.id, "week_id": self.ch.week_id},
                                 after=countdown_line(self.celeb))
            if _has(t, {"change", "different", "someone else", "switch", "no"}):
                self.state = "pick"
                return [self._say("No problem. Who do you want instead?")]
            return [self._say("Say ready for the countdown, or repeat to hear the line again.")]
        if self.state == "consent":
            if dtmf == "2" or (t and _has(t, NEG)):
                return self._decline()
            if dtmf == "1" or (t and _has(t, YES)):
                self.consented = True
                ok, reasons = self.svc.post_take(self.take_id)
                self.state = "again"
                if ok:
                    msg = "Posted! It's live in this week's gallery, where people can listen and vote."
                else:
                    msg = "Our content filter flagged that take, so it stays private. No hard feelings."
                return [self._say(msg + " Want another go? Say again, or say goodbye.")]
            self.unclear += 1
            if self.unclear >= 2:
                return self._decline(prefix="I'll take that as a no. ")
            return [self._say("I need a clear yes or no. Post it to the public gallery? Press 1 for yes, 2 for no.")]
        if self.state == "again":
            if dtmf == "1" or _has(t, {"again", "another", "yes", "yeah", "one more", "retry", "redo"}):
                return self._end({"action": "restart"}, after="Back to the stage!")
            if dtmf == "2" or _has(t, BYE) or t:
                return self._end({"action": "hangup"}, after=f"Thanks for playing {SHOW_NAME}! {DISCLAIMER} Goodbye!")
        return []

    def _decline(self, prefix: str = "") -> list[dict]:
        self.consented = False
        self.svc.keep_private(self.take_id)
        self.state = "again"
        return [self._say(prefix + "Kept private, and the recording is deleted. Want another go? Say again, or say goodbye.")]

    def on_close(self) -> None:
        """Caller hung up mid-verdict without saying yes: never post, delete audio."""
        if self.phase == "verdict" and self.take_id and self.consented is None:
            self.svc.keep_private(self.take_id)
