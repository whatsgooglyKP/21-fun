"""Provider-agnostic LLM interface. Bring your own key; 'mock' is deterministic and free.

Uses plain HTTPS via httpx (no vendor SDKs). Real providers are only called when
LLM_PROVIDER is set and a key is present.
"""
from __future__ import annotations

import os
from typing import Optional, Protocol

import httpx

DEFAULT_MODELS = {  # placeholders; set LLM_MODEL to a current model for your account
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "gemini": "gemini-2.0-flash",
}


class LLMProvider(Protocol):
    name: str

    def complete(self, system: str, user: str, json_mode: bool = True) -> str: ...


class MockProvider:
    """Deterministic, offline. Callers detect name == 'mock' and use local heuristics."""
    name = "mock"

    def complete(self, system: str, user: str, json_mode: bool = True) -> str:
        return "{}"


class _HTTPProvider:
    name = "http"

    def __init__(self, api_key: str, model: str, client: Optional[httpx.Client] = None, timeout: float = 12.0):
        if not api_key:
            raise ValueError(f"{self.name}: missing API key")
        self.api_key, self.model = api_key, model
        self.client = client or httpx.Client(timeout=timeout)


class OpenAIProvider(_HTTPProvider):
    name = "openai"

    def complete(self, system: str, user: str, json_mode: bool = True) -> str:
        body = {"model": self.model, "temperature": 0.4,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        r = self.client.post("https://api.openai.com/v1/chat/completions", json=body,
                             headers={"Authorization": f"Bearer {self.api_key}"})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


class AnthropicProvider(_HTTPProvider):
    name = "anthropic"

    def complete(self, system: str, user: str, json_mode: bool = True) -> str:
        body = {"model": self.model, "max_tokens": 400, "temperature": 0.4, "system": system,
                "messages": [{"role": "user", "content": user + ("\nRespond with JSON only." if json_mode else "")}]}
        r = self.client.post("https://api.anthropic.com/v1/messages", json=body,
                             headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"})
        r.raise_for_status()
        return "".join(p.get("text", "") for p in r.json()["content"])


class GeminiProvider(_HTTPProvider):
    name = "gemini"

    def complete(self, system: str, user: str, json_mode: bool = True) -> str:
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0.4, **({"responseMimeType": "application/json"} if json_mode else {})}}
        r = self.client.post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                             json=body, headers={"x-goog-api-key": self.api_key})
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def make_provider(name: str, model: str = "", client: Optional[httpx.Client] = None) -> LLMProvider:
    name = (name or "mock").lower()
    if name == "mock":
        return MockProvider()
    keys = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}
    cls = {"openai": OpenAIProvider, "anthropic": AnthropicProvider, "gemini": GeminiProvider}.get(name)
    if not cls:
        raise ValueError(f"unknown LLM provider '{name}'")
    return cls(os.environ.get(keys[name], ""), model or DEFAULT_MODELS[name], client=client)
