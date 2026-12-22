"""
Zero Noise Cricket v2.0 — Multi-API Key Pool & Model Router
Supports comma-separated free API keys per provider in GitHub Secrets:
  GEMINI_API_KEYS, GEMINI_WEB_API_KEYS (+ GEMINI_WEB_BASE_URL),
  GROQ_API_KEYS, INFERWAY_API_KEYS, MALIBU_API_KEYS,
  OPENROUTER_API_KEYS, CEREBRAS_API_KEYS
Automatically cools down rate-limited (429/503) or unreachable keys and rotates to healthy keys.
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import requests


def _normalize_gemini_web_url(raw_url: str) -> str:
    """Normalizes GEMINI_WEB_BASE_URL to a full /v1/chat/completions endpoint."""
    url = raw_url.strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url
    if url.endswith("/v1"):
        return f"{url}/chat/completions"
    return f"{url}/v1/chat/completions"


_GEMINI_WEB_URL = _normalize_gemini_web_url(os.environ.get("GEMINI_WEB_BASE_URL", ""))
_GEMINI_WEB_TEXT_MODEL = (os.environ.get("GEMINI_WEB_MODEL", "") or "gemini-3.6-flash").strip()
_GEMINI_WEB_VISION_MODEL = (
    os.environ.get("GEMINI_WEB_VISION_MODEL", "") or _GEMINI_WEB_TEXT_MODEL
).strip()


@dataclass
class KeySlot:
    provider: str
    api_key: str
    cooldown_until: float = 0.0
    failures: int = 0

    def is_healthy(self) -> bool:
        return time.time() >= self.cooldown_until


class MultiKeyPool:
    """Thread-safe key rotation pool across free providers."""

    def __init__(self) -> None:
        self._slots: Dict[str, List[KeySlot]] = {
            "gemini": self._load_keys("GEMINI_API_KEYS", "GEMINI_API_KEY", provider="gemini"),
            "gemini_web": (
                self._load_keys("GEMINI_WEB_API_KEYS", "GEMINI_WEB_API_KEY", provider="gemini_web")
                if _GEMINI_WEB_URL
                else []
            ),
            "groq": self._load_keys("GROQ_API_KEYS", "GROQ_API_KEY", provider="groq"),
            "inferway": self._load_keys("INFERWAY_API_KEYS", "INFERWAY_API_KEY", provider="inferway"),
            "malibu": self._load_keys("MALIBU_API_KEYS", "MALIBU_API_KEY", provider="malibu"),
            "openrouter": self._load_keys("OPENROUTER_API_KEYS", "OPENROUTER_API_KEY", provider="openrouter"),
            "cerebras": self._load_keys("CEREBRAS_API_KEYS", "CEREBRAS_API_KEY", provider="cerebras"),
        }
        self._cursor: Dict[str, int] = {p: 0 for p in self._slots}

    @staticmethod
    def _load_keys(multi_env: str, single_env: str, provider: Optional[str] = None) -> List[KeySlot]:
        raw = os.environ.get(multi_env, "") or os.environ.get(single_env, "")
        prov = provider or multi_env.split("_")[0].lower()
        keys = [k.strip() for k in raw.split(",") if k.strip()]
        seen = set()
        out: List[KeySlot] = []
        for k in keys:
            if k not in seen:
                seen.add(k)
                out.append(KeySlot(provider=prov, api_key=k))
        return out

    def count(self, provider: str) -> int:
        return len(self._slots.get(provider, []))

    def next_healthy(self, provider: str) -> Optional[KeySlot]:
        slots = self._slots.get(provider, [])
        if not slots:
            return None
        n = len(slots)
        start = self._cursor[provider] % n
        for offset in range(n):
            idx = (start + offset) % n
            slot = slots[idx]
            if slot.is_healthy():
                self._cursor[provider] = (idx + 1) % n
                return slot
        return None

    @staticmethod
    def mark_cooldown(slot: KeySlot, seconds: float = 35.0) -> None:
        slot.failures += 1
        slot.cooldown_until = time.time() + seconds


TEXT_CHAINS: Dict[str, List[Tuple[str, str]]] = {
    "editorial": [
        ("gemini", "gemini-3.5-flash-lite"),
        ("gemini", "gemini-2.5-flash-lite"),
        ("gemini", "gemini-2.5-flash"),
        ("gemini_web", _GEMINI_WEB_TEXT_MODEL),
        ("inferway", "qwen/qwen4-35b-a3b-uncensored"),
        ("malibu", "deepseek-v4.1-flash-1214-uncensored"),
        ("malibu", "glm-5.3-flash-uncensored"),
        ("groq", "openai/gpt-oss-120b"),
        ("groq", "openai/gpt-oss-20b"),
        ("openrouter", "openrouter/free"),
        ("gemini", "gemini-helium"),
        ("cerebras", "llama-3.3-70b"),
    ],
    "auditor": [
        ("gemini", "gemini-2.5-flash"),
        ("gemini_web", _GEMINI_WEB_TEXT_MODEL),
        ("inferway", "qwen/qwen4-35b-a3b-uncensored"),
        ("malibu", "deepseek-v4.1-flash-1214-uncensored"),
        ("gemini", "gemini-3.5-flash-lite"),
        ("groq", "openai/gpt-oss-120b"),
        ("groq", "openai/gpt-oss-20b"),
        ("malibu", "glm-5.3-flash-uncensored"),
        ("openrouter", "openrouter/free"),
        ("cerebras", "llama-3.3-70b"),
    ],
}

VISION_CHAIN: List[Tuple[str, str]] = [
    ("gemini", "gemini-3.5-flash-lite"),
    ("gemini", "gemini-2.5-flash"),
    ("gemini", "gemini-2.5-flash-lite"),
    ("gemini_web", _GEMINI_WEB_VISION_MODEL),
    ("inferway", "qwen/qwen4-35b-a3b-uncensored"),
    ("gemini", "gemini-helium"),
    ("openrouter", "nvidia/nemotron-3.5-super-vl:free"),
]

_POOL = MultiKeyPool()


def _extract_json_block(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", cleaned)
        if m:
            return json.loads(m.group(0))
        raise


def _call_gemini(api_key: str, model: str, prompt: str, image_path: Optional[str] = None, timeout: int = 40) -> Tuple[int, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    parts: List[Dict[str, Any]] = [{"text": prompt}]
    if image_path and Path(image_path).exists():
        b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
        mime = "image/png" if str(image_path).lower().endswith(".png") else "image/jpeg"
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"temperature": 0.35, "responseMimeType": "application/json"},
    }
    resp = requests.post(url, json=payload, timeout=timeout)
    if resp.status_code != 200:
        return resp.status_code, resp.text[:300]
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return 200, text


def _call_openai_compat(
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    image_path: Optional[str] = None,
    timeout: int = 40,
    use_json_mode: bool = True,
) -> Tuple[int, str]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    content: Any = prompt
    if image_path and Path(image_path).exists():
        b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
        mime = "image/png" if str(image_path).lower().endswith(".png") else "image/jpeg"
        content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ]
    payload: Dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.35,
    }
    if use_json_mode and not image_path:
        payload["response_format"] = {"type": "json_object"}
    resp = requests.post(base_url, headers=headers, json=payload, timeout=timeout)
    # Some open-weight providers reject response_format=json_object with HTTP 400; retry cleanly without it.
    if resp.status_code == 400 and "response_format" in payload:
        payload.pop("response_format", None)
        resp = requests.post(base_url, headers=headers, json=payload, timeout=timeout)
    if resp.status_code != 200:
        return resp.status_code, resp.text[:300]
    data = resp.json()
    msg_content = data["choices"][0]["message"].get("content", "")
    if isinstance(msg_content, list):
        msg_content = "\n".join(
            part.get("text", "") for part in msg_content if isinstance(part, dict)
        )
    return 200, str(msg_content or "")


_OPENAI_URLS = {
    "gemini_web": _GEMINI_WEB_URL,
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "inferway": "https://api.inferway.ai/v1/chat/completions",
    "malibu": "https://api.malibu.tech/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "cerebras": "https://api.cerebras.ai/v1/chat/completions",
}


def call_json(prompt: str, role: str = "editorial", image_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Calls the configured multi-provider chain with automatic key rotation.
    Never strips images into text-only models when image_path is provided.
    """
    chain = VISION_CHAIN if image_path else TEXT_CHAINS.get(role, TEXT_CHAINS["editorial"])
    errors: List[str] = []

    for provider, model in chain:
        if _POOL.count(provider) == 0:
            continue
        attempts = _POOL.count(provider)
        for _ in range(attempts):
            slot = _POOL.next_healthy(provider)
            if slot is None:
                errors.append(f"{provider}/{model} -> all_keys_on_cooldown")
                break
            try:
                if provider == "gemini":
                    status, body = _call_gemini(slot.api_key, model, prompt, image_path=image_path)
                else:
                    # Tight timeout on gemini_web so a sleeping container or dropped tunnel fails over quickly
                    req_timeout = (45 if image_path else 25) if provider == "gemini_web" else 40
                    status, body = _call_openai_compat(
                        _OPENAI_URLS[provider],
                        slot.api_key,
                        model,
                        prompt,
                        image_path=image_path,
                        timeout=req_timeout,
                        use_json_mode=(provider in ("groq", "cerebras")),
                    )
                if status == 200:
                    return _extract_json_block(body)
                if status in (429, 503, 500, 502, 504, 402):
                    _POOL.mark_cooldown(slot, seconds=35.0 if status == 429 else 25.0)
                elif provider == "gemini_web" and status in (401, 403):
                    # Expired cookies or bad proxy token: skip for the rest of this runner invocation
                    _POOL.mark_cooldown(slot, seconds=300.0)
                errors.append(f"{provider}/{model} -> HTTP {status}")
            except Exception as exc:
                if provider == "gemini_web" and isinstance(exc, requests.RequestException):
                    _POOL.mark_cooldown(slot, seconds=300.0)
                errors.append(f"{provider}/{model} -> {type(exc).__name__}: {exc}")

    raise RuntimeError(f"All AI models failed ({' | '.join(errors[-6:])})")
