"""TwiML builders (plain strings; no Twilio SDK needed). Verified against:
- <ConversationRelay>: https://www.twilio.com/docs/voice/twiml/connect/conversationrelay
- <Record>: https://www.twilio.com/docs/voice/twiml/record
"""
from __future__ import annotations

from typing import Optional
from xml.sax.saxutils import quoteattr, escape


def _attrs(**kw) -> str:
    return "".join(f" {k}={quoteattr(str(v))}" for k, v in kw.items() if v is not None)


def response(*parts: str) -> str:
    return '<?xml version="1.0" encoding="UTF-8"?><Response>' + "".join(parts) + "</Response>"


def say(text: str, voice: Optional[str] = None) -> str:
    return f"<Say{_attrs(voice=voice)}>{escape(text)}</Say>"


def play(url: str) -> str:
    return f"<Play>{escape(url)}</Play>"


def hangup() -> str:
    return "<Hangup/>"


def redirect(url: str) -> str:
    return f'<Redirect method="POST">{escape(url)}</Redirect>'


def conversation_relay(ws_url: str, action_url: str, welcome: str, params: dict[str, str], tts_provider: str,
                       voice: str, interruptible: str = "any", welcome_interruptible: str = "any") -> str:
    p = "".join(f"<Parameter{_attrs(name=k, value=v)}/>" for k, v in params.items())
    cr = (f"<ConversationRelay{_attrs(url=ws_url, welcomeGreeting=welcome, welcomeGreetingInterruptible=welcome_interruptible, language='en-US', ttsProvider=tts_provider, voice=voice, interruptible=interruptible, dtmfDetection='true')}>"
          f"{p}</ConversationRelay>")
    return f"<Connect{_attrs(action=action_url, method='POST')}>{cr}</Connect>"


def record(action_url: str, status_callback: str, max_length: int = 21, transcribe_callback: Optional[str] = None) -> str:
    """Hard cap via maxLength; playBeep marks the start; '#' ends early; long timeout so dramatic pauses don't end it."""
    return "<Record" + _attrs(
        action=action_url, method="POST", maxLength=max_length, playBeep="true", timeout=8, finishOnKey="#",
        trim="trim-silence", recordingStatusCallback=status_callback, recordingStatusCallbackMethod="POST",
        recordingStatusCallbackEvent="completed",
        transcribe="true" if transcribe_callback else None, transcribeCallback=transcribe_callback) + "/>"
