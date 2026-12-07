"""Second-opinion classifier hook.

The duty packet and the sidecar stay in place. `_client` is the only swap
point: tests pass a fake callable, and the default callable asks Gemini.
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
import httpx

_STATUSES = (
    "covered",
    "partial",
    "missing",
    "not_applicable",
    "undetermined",
    "conflict",
    "violation",
)
_HYDROGEN = "gemini-4-hydrogen"
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
_OPENAI_URL = "https://api.openai.com/v1/chat/completions"
_PACE_SECONDS = 12.0
_bound_key = threading.local()
_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "jev_duty_status",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "status": {"type": "string", "enum": list(_STATUSES)},
                "clause_ids": {"type": "array", "items": {"type": "string"}},
                "reason": {"type": "string"},
                "confidence": {"type": "number"},
            },
            "required": ["status", "clause_ids", "reason", "confidence"],
        },
    },
}
_SYSTEM = (
    "You assign one compliance status to the duty in the JSON packet. "
    f"status must be one of: {', '.join(_STATUSES)}. "
    "clause_ids must be copied from policy_clauses. "
    "Reply with JSON only: status, clause_ids, reason, confidence."
)


class JevError(Exception):
    """Raised when a replacement client cannot answer. Analysis keeps the rules score."""


class JevDailyQuota(JevError):
    """This key's daily free allowance is spent. The duty can move to another key."""


def load_openai_api_key() -> str:
    """Return the OpenAI key, ignoring Gemini lines in OPENAI_key.txt.

    Pytest keeps the file unread so the suite does not call a provider.
    """
    current = os.environ.get("OPENAI_API_KEY", "").strip()
    if current.startswith("sk-"):
        return current
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return ""
    for path in _key_file_candidates():
        for line in path.read_text(encoding="utf-8").splitlines():
            token = _credential(line)
            if token.startswith("sk-"):
                os.environ["OPENAI_API_KEY"] = token
                return token
    return ""


def gemini_keys_from_text(raw: str) -> list[str]:
    """Last token of each line, skipping a labeled OpenAI key."""
    keys: list[str] = []
    for line in raw.splitlines():
        token = _credential(line)
        if token and not token.startswith("sk-"):
            keys.append(token)
    return keys


def load_gemini_api_keys() -> list[str]:
    """Return the Gemini keys in OPENAI_key.txt. Pytest does not read the file."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return []
    for path in _key_file_candidates():
        keys = gemini_keys_from_text(path.read_text(encoding="utf-8"))
        if keys:
            return keys
    return []


def bind_gemini_key(key: str) -> None:
    """Pin the key used by the default client on this thread."""
    _bound_key.value = key


def _active_key() -> str:
    bound = getattr(_bound_key, "value", "")
    if bound:
        return bound
    keys = load_gemini_api_keys()
    if keys:
        return keys[0]
    return load_openai_api_key()


def _credential(raw: str) -> str:
    """Return the key token. A labeled line such as 'API key: …' keeps the last token."""
    parts = raw.strip().split()
    if not parts:
        return ""
    return parts[-1]


def _key_file_candidates() -> list[Path]:
    seen: set[Path] = set()
    found: list[Path] = []
    starts = [Path.cwd(), Path(__file__).resolve().parent]
    for start in starts:
        for root in (start, *start.parents):
            candidate = (root / "OPENAI_key.txt").resolve()
            if candidate in seen or not candidate.is_file():
                continue
            seen.add(candidate)
            found.append(candidate)
    return found


def run_workers(keys: list[str], jobs: list, run) -> tuple[list, list]:
    """Run jobs on one thread per key.

    `run(slot, key, job)` returns a result. JevDailyQuota puts that job back
    and stops the thread so another key can take it. Other exceptions leave
    the job unfinished. Idle threads wait while a sibling is still working.
    """
    state: dict[str, object] = {"pending": list(jobs), "busy": 0, "retired": set()}
    results: list = []
    unfinished: list = []
    wake = threading.Condition()

    def worker(slot: int, key: str) -> None:
        while True:
            with wake:
                while not state["pending"] and state["busy"] and slot not in state["retired"]:
                    wake.wait()
                if slot in state["retired"] or not state["pending"]:
                    return
                job = state["pending"].pop(0)
                state["busy"] = int(state["busy"]) + 1
            try:
                result = run(slot, key, job)
            except JevDailyQuota:
                with wake:
                    state["retired"].add(slot)
                    state["pending"].insert(0, job)
                    state["busy"] = int(state["busy"]) - 1
                    wake.notify_all()
                return
            except Exception:
                with wake:
                    unfinished.append(job)
                    state["busy"] = int(state["busy"]) - 1
                    wake.notify_all()
                continue
            with wake:
                results.append(result)
                state["busy"] = int(state["busy"]) - 1
                wake.notify_all()

    threads = [
        threading.Thread(target=worker, args=(slot, key), name=f"jev-{slot + 1}")
        for slot, key in enumerate(keys)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    unfinished.extend(state["pending"])
    return results, unfinished


class JevClient:
    """Second opinion. `_client` takes the duty payload and returns a status dict."""

    def __init__(self) -> None:
        self._client = self._gemini_client
        self.model_name = _HYDROGEN
        self._pace_lock = threading.Lock()
        self._next_ok: dict[int, float] = {}
        self._quota = threading.local()

    def quota_hit(self) -> bool:
        return bool(getattr(self._quota, "hit", False))

    def clear_quota(self) -> None:
        self._quota.hit = False

    def classify_applicable_duty(
        self,
        *,
        obligation_id: str,
        act: str,
        title: str,
        summary: str,
        requirement_elements: list[dict[str, object]],
        policy_clauses: list[dict[str, object]],
        fallback_: bool = False,
    ) -> dict[str, object]:
        payload = {
            "obligation_id": obligation_id,
            "act": act,
            "title": title,
            "summary": summary,
            "requirement_elements": requirement_elements,
            "policy_clauses": policy_clauses,
            "fallback": fallback_,
        }
        client = self._client
        if not callable(client):
            raise JevError("Jev unavailable")
        try:
            block = client(payload)
        except JevError:
            raise
        except Exception as exc:
            raise JevError("Jev unavailable") from exc
        if not isinstance(block, dict):
            raise JevError("Jev unavailable")
        return block

    def _gemini_client(self, payload: dict[str, object]) -> dict[str, object]:
        key = _active_key()
        if not key:
            raise JevError("Jev unavailable")
        model = _HYDROGEN if not key.startswith("sk-") else self.model_name
        if not key.startswith("sk-"):
            self.model_name = _HYDROGEN
        self._pace(key)
        return self._complete(key, model, payload)

    def _pace(self, key: str) -> None:
        slot = hash(key)
        with self._pace_lock:
            wait = self._next_ok.get(slot, 0.0) - time.monotonic()
            self._next_ok[slot] = time.monotonic() + max(wait, 0.0) + _PACE_SECONDS
        if wait > 0:
            time.sleep(wait)

    def _complete(self, key: str, model: str, payload: dict[str, object]) -> dict[str, object]:
        body = self._post(key, model, payload, _SCHEMA)
        if body is None:
            body = self._post(key, model, payload, {"type": "json_object"})
        if body is None:
            raise JevError("Jev unavailable")
        return _status_dict(body)

    def _post(
        self,
        key: str,
        model: str,
        payload: dict[str, object],
        response_format: dict[str, object],
    ) -> dict[str, object] | None:
        url = _OPENAI_URL if key.startswith("sk-") else _GEMINI_URL
        unknown_retried = False
        minute_tries = 0
        while True:
            try:
                response = httpx.post(
                    url,
                    headers={"Authorization": f"Bearer {key}"},
                    json={
                        "model": model,
                        "temperature": 0,
                        "response_format": response_format,
                        "messages": [
                            {"role": "system", "content": _SYSTEM},
                            {"role": "user", "content": json.dumps(payload)},
                        ],
                    },
                    timeout=180.0,
                )
            except httpx.HTTPError as exc:
                raise JevError("Jev unavailable") from exc
            if response.status_code < 400:
                return _message_json(response.json())
            if response.status_code == 429:
                kind = _quota_kind(response)
                if kind == "daily" or (kind == "unknown" and unknown_retried) or minute_tries >= 4:
                    self._quota.hit = True
                    raise JevDailyQuota("Jev unavailable: daily_quota")
                if kind == "unknown":
                    unknown_retried = True
                minute_tries += 1
                time.sleep(_PACE_SECONDS)
                continue
            if response.status_code == 400 and "response_format" in response.text.lower():
                return None
            if _model_rejected(response):
                raise JevError("Jev unavailable")
            code = _error_code(response)
            if code:
                raise JevError(f"Jev unavailable: {code}")
            raise JevError("Jev unavailable")


def _quota_kind(response: httpx.Response) -> str:
    text = response.text.lower()
    if "per day" in text or "daily" in text:
        return "daily"
    if "per minute" in text or "rate" in text:
        return "minute"
    if response.headers.get("retry-after"):
        return "minute"
    return "unknown"


def _error_code(response: httpx.Response) -> str:
    try:
        error = response.json().get("error") or {}
    except ValueError:
        return ""
    if not isinstance(error, dict):
        return ""
    return str(error.get("code") or "")


def _model_rejected(response: httpx.Response) -> bool:
    if response.status_code not in {400, 404}:
        return False
    text = response.text.lower()
    rejected = ("not found", "does not exist", "invalid", "unknown")
    return "model" in text and any(token in text for token in rejected)


def _message_json(body: dict[str, object]) -> dict[str, object]:
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise JevError("Jev unavailable")
    message = choices[0].get("message") if isinstance(choices[0], dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise JevError("Jev unavailable")
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end <= start:
            raise JevError("Jev unavailable") from None
        try:
            parsed = json.loads(content[start : end + 1])
        except json.JSONDecodeError as exc:
            raise JevError("Jev unavailable") from exc
    if not isinstance(parsed, dict):
        raise JevError("Jev unavailable")
    return parsed


def _status_dict(parsed: dict[str, object]) -> dict[str, object]:
    clause_ids = parsed.get("clause_ids") or []
    if not isinstance(clause_ids, list):
        clause_ids = []
    try:
        confidence = float(parsed.get("confidence") or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0
    return {
        "status": str(parsed.get("status") or ""),
        "clause_ids": [str(item) for item in clause_ids if item],
        "reason": str(parsed.get("reason") or ""),
        "confidence": confidence,
    }
