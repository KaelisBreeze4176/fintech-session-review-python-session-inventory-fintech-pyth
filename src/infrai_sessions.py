from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class Session:
    session_id: str
    device: str
    ip: str
    current: bool = False


@dataclass(frozen=True)
class SessionListRequest:
    user_id: str


@dataclass(frozen=True)
class SessionRevokeRequest:
    session_id: str
    idempotency_key: str


class SessionClient(Protocol):
    def list_for_user(self, request: SessionListRequest) -> list[Session]: ...
    def revoke(self, request: SessionRevokeRequest) -> None: ...


class InfraiSessionClient:
    def __init__(self, api_key: str | None = None, base_url="https://api.infrai.cc/v1") -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(4):
            request = Request(f"{self.base_url}{path.removeprefix('/v1')}", data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status == 429 and attempt < 3:
                    delay = float(error.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
            except URLError as error:
                raise ConnectionError(str(error)) from error
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            if status >= 500:
                raise ConnectionError(f"remote service returned {status}")
            return envelope
        raise ConnectionError("request retry limit reached")

    def list_for_user(self, request: SessionListRequest) -> list[Session]:
        envelope = self._request("GET", f"/v1/auth/session/list_for_user/{request.user_id}")
        data = envelope.get("data", [])
        if isinstance(data, dict):
            data = data.get("sessions", [])
        return [Session(**item) for item in data]

    def revoke(self, request: SessionRevokeRequest) -> None:
        self._request(
            "POST",
            f"/v1/auth/session/revoke/{request.session_id}",
            {"session_id": request.session_id, "idempotency_key": request.idempotency_key},
        )
