from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import httpx

SANDBOX_LIBS_DIR = Path(__file__).resolve().parents[2] / "sandbox_libs"
if str(SANDBOX_LIBS_DIR) not in sys.path:
    sys.path.insert(0, str(SANDBOX_LIBS_DIR))

from forge_ai import MockLLM  # noqa: E402

from . import security


async def test_ai_connection(settings: dict[str, Any]) -> dict[str, Any]:
    mode = settings.get("mode", "mock")
    start = time.perf_counter()

    if mode == "mock":
        return {
            "ok": True,
            "mode": "mock",
            "model": "mock-offline-2027",
            "latency_ms": 1,
            "message": "Offline Mock AI работает без ключей и интернета.",
        }

    if mode == "gemini":
        api_key = (settings.get("gemini_api_key") or "").strip()
        model = (settings.get("gemini_model") or "gemini-2.5-flash").strip()
        if not api_key:
            return {
                "ok": False,
                "mode": "gemini",
                "model": model,
                "latency_ms": 0,
                "message": "Укажите Gemini API Key из Google AI Studio (aistudio.google.com/apikey).",
            }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": "Reply with OK"}]}],
            "generationConfig": {"maxOutputTokens": 16, "temperature": 0.0},
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, params={"key": api_key}, json=payload)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            if resp.status_code == 200:
                return {
                    "ok": True,
                    "mode": "gemini",
                    "model": model,
                    "latency_ms": elapsed_ms,
                    "message": f"Подключение к Google AI Studio ({model}) успешно!",
                }
            return {
                "ok": False,
                "mode": "gemini",
                "model": model,
                "latency_ms": elapsed_ms,
                "message": f"Gemini API вернул HTTP {resp.status_code}: {resp.text[:250]}",
            }
        except httpx.HTTPError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "ok": False,
                "mode": "gemini",
                "model": model,
                "latency_ms": elapsed_ms,
                "message": f"Сетевая ошибка Gemini API: {exc}",
            }

    if mode == "local_gguf":
        base_url = (settings.get("local_base_url") or "http://localhost:8080/v1").rstrip("/")
        model = (settings.get("local_model") or "Qwen4-35B-A3B-GGUF").strip()
        ssrf_err = security.validate_outbound_llm_url(base_url)
        if ssrf_err:
            return {
                "ok": False,
                "mode": "local_gguf",
                "model": model,
                "latency_ms": 0,
                "message": ssrf_err,
            }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{base_url}/models")
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            if resp.status_code == 200:
                return {
                    "ok": True,
                    "mode": "local_gguf",
                    "model": model,
                    "latency_ms": elapsed_ms,
                    "message": f"Локальный OpenAI-compatible сервер ({base_url}) отвечает!",
                }
            return {
                "ok": False,
                "mode": "local_gguf",
                "model": model,
                "latency_ms": elapsed_ms,
                "message": f"Сервер {base_url}/models вернул HTTP {resp.status_code}",
            }
        except httpx.HTTPError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "ok": False,
                "mode": "local_gguf",
                "model": model,
                "latency_ms": elapsed_ms,
                "message": f"Локальный GGUF сервер не найден на {base_url}: {exc}",
            }

    return {
        "ok": False,
        "mode": mode,
        "model": "",
        "latency_ms": 0,
        "message": f"Неизвестный режим AI: {mode}",
    }


async def run_ai_playground(
    settings: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> dict[str, Any]:
    mode = settings.get("mode", "mock")
    start = time.perf_counter()

    if mode == "mock":
        def _responder(prompt: str, sys_prompt: str) -> str:
            sys_preview = f"[System: {sys_prompt[:60]}] " if sys_prompt else ""
            return (
                f"{sys_preview}Mock AI response for prompt: {prompt[:160]}\n"
                "{\"status\": \"ok\", \"mode\": \"mock\", \"tip\": \"Переключите режим на Gemini или Local GGUF в настройках для живых ответов.\"}"
            )

        llm = MockLLM(responder=_responder)
        result = llm.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "ok": True,
            "mode": "mock",
            "model": result["model"],
            "response": result["content"],
            "usage": result["usage"],
            "latency_ms": elapsed_ms,
            "error": None,
        }

    if mode == "gemini":
        api_key = (settings.get("gemini_api_key") or "").strip()
        model = (settings.get("gemini_model") or "gemini-2.5-flash").strip()
        if not api_key:
            return {
                "ok": False,
                "mode": "gemini",
                "model": model,
                "response": "",
                "usage": {},
                "latency_ms": 0,
                "error": "Gemini API Key не настроен. Переключитесь на Mock или добавьте ключ в AI Settings.",
            }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        if system_prompt.strip():
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, params={"key": api_key}, json=payload)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            if resp.status_code != 200:
                return {
                    "ok": False,
                    "mode": "gemini",
                    "model": model,
                    "response": "",
                    "usage": {},
                    "latency_ms": elapsed_ms,
                    "error": f"Gemini HTTP {resp.status_code}: {resp.text[:300]}",
                }
            data = resp.json()
            candidates = data.get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            text = "".join(p.get("text", "") for p in parts)
            usage = data.get("usageMetadata", {})
            return {
                "ok": True,
                "mode": "gemini",
                "model": model,
                "response": text,
                "usage": {
                    "prompt_tokens": usage.get("promptTokenCount", 0),
                    "completion_tokens": usage.get("candidatesTokenCount", 0),
                    "total_tokens": usage.get("totalTokenCount", 0),
                },
                "latency_ms": elapsed_ms,
                "error": None,
            }
        except httpx.HTTPError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "ok": False,
                "mode": "gemini",
                "model": model,
                "response": "",
                "usage": {},
                "latency_ms": elapsed_ms,
                "error": f"Ошибка запроса Gemini: {exc}",
            }

    if mode == "local_gguf":
        base_url = (settings.get("local_base_url") or "http://localhost:8080/v1").rstrip("/")
        model = (settings.get("local_model") or "Qwen4-35B-A3B-GGUF").strip()
        ssrf_err = security.validate_outbound_llm_url(base_url)
        if ssrf_err:
            return {
                "ok": False,
                "mode": "local_gguf",
                "model": model,
                "response": "",
                "usage": {},
                "latency_ms": 0,
                "error": ssrf_err,
            }
        messages = []
        if system_prompt.strip():
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(f"{base_url}/chat/completions", json=payload)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            if resp.status_code != 200:
                return {
                    "ok": False,
                    "mode": "local_gguf",
                    "model": model,
                    "response": "",
                    "usage": {},
                    "latency_ms": elapsed_ms,
                    "error": f"Local GGUF HTTP {resp.status_code}: {resp.text[:300]}",
                }
            data = resp.json()
            choices = data.get("choices") or []
            text = choices[0].get("message", {}).get("content", "") if choices else ""
            return {
                "ok": True,
                "mode": "local_gguf",
                "model": data.get("model", model),
                "response": text,
                "usage": data.get("usage", {}),
                "latency_ms": elapsed_ms,
                "error": None,
            }
        except httpx.HTTPError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "ok": False,
                "mode": "local_gguf",
                "model": model,
                "response": "",
                "usage": {},
                "latency_ms": elapsed_ms,
                "error": f"Ошибка локального GGUF сервера ({base_url}): {exc}",
            }

    return {
        "ok": False,
        "mode": mode,
        "model": "",
        "response": "",
        "usage": {},
        "latency_ms": 0,
        "error": f"Неизвестный режим: {mode}",
    }
