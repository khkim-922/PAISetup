"""바깥 원천에 HTTP 로 묻는 한 자리 — 답을 JSON 이나 바이트로 내고, 못 닿거나 요청이 많다고 막히면 다시 묻지 않고 형 있는 예외로 알린다.

부르는 꼴 — ``get_json(url, source)`` · ``post_json(url, body, source)`` · ``get_bytes(url, source)``.
내는 것 — 답 본문. **404 는 ``None``** 이다(원천이 「그런 것은 없다」고 답했다). 망 · 시한 · 5xx · 깨진 본문은 ``Unreached`` 를
던진다 — 부르는 쪽은 그것을 「못 쟀다」로 적고, 「없다」로 읽지 않는다.

인증서 — ``truststore`` 가 깔려 있으면 OS 인증서 저장소를 쓰고, 없으면 표준 라이브러리의 기본 맥락(윈도에서는 OS 저장소의 루트를
읽는다)으로 간다. 키 · 토큰은 하나도 보내지 않는다.
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request

from consts import HTTP_TIMEOUT, USER_AGENT

try:
    import truststore

    _CONTEXT = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:
    _CONTEXT = ssl.create_default_context()


class Unreached(Exception):
    """원천에 못 닿았다 — ``source`` 는 원천 이름, 글은 까닭이다."""

    def __init__(self, source: str, reason: str):
        super().__init__(f"{source}: {reason}")
        self.source = source
        self.reason = reason

    def line(self) -> dict:
        """이 원천을 못 쟀다는 줄 — ``collect`` 의 ``coverage`` 에 선다."""
        return {"source": self.source, "ok": False, "reason": self.reason}


class TooLarge(Exception):
    """받으려던 본문이 한도를 넘었다 — 받지 않았다."""


def _open(
    request: urllib.request.Request, source: str, max_bytes: int | None
) -> bytes | None:
    """요청 하나를 보내 본문을 낸다. 404 는 None, 나머지 실패는 Unreached · 한도 넘침은 TooLarge."""
    request.add_header("User-Agent", USER_AGENT)
    try:
        with urllib.request.urlopen(
            request, timeout=HTTP_TIMEOUT, context=_CONTEXT
        ) as response:
            length = response.headers.get("Content-Length")
            if max_bytes is not None and length and int(length) > max_bytes:
                raise TooLarge(f"{length} bytes")
            body = response.read(max_bytes + 1 if max_bytes is not None else -1)
            if max_bytes is not None and len(body) > max_bytes:
                raise TooLarge(f"> {max_bytes} bytes")
            return body
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise Unreached(source, f"HTTP {error.code}") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise Unreached(source, str(getattr(error, "reason", error))) from error


def _json(body: bytes | None, source: str):
    if body is None:
        return None
    try:
        return json.loads(body)
    except ValueError as error:
        raise Unreached(
            source, "본문이 JSON 이 아니다 — 차단 장비의 안내 쪽일 수 있다"
        ) from error


def get_json(url: str, source: str, accept: str = "application/json"):
    """GET 해서 JSON 을 낸다 — 404 면 None."""
    request = urllib.request.Request(url, headers={"Accept": accept})
    return _json(_open(request, source, None), source)


def post_json(url: str, body: dict, source: str, accept: str = "application/json"):
    """JSON 본문을 POST 해서 JSON 을 낸다 — 404 면 None."""
    data = json.dumps(body).encode()
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": accept},
    )
    return _json(_open(request, source, None), source)


def get_bytes(url: str, source: str, max_bytes: int) -> bytes | None:
    """GET 해서 바이트를 낸다 — 404 면 None, 한도를 넘으면 TooLarge.

    ⚠ 차단 장비는 막은 주소에 200 과 HTML 안내 쪽을 준다 — 그 본문을 파일 · 캐시로 받으면 해시가 어긋나 「바꿔치기」로 읽히니
    HTML 로 시작하는 본문은 못 닿음으로 던진다.
    """
    body = _open(urllib.request.Request(url), source, max_bytes)
    if body is not None and body.lstrip()[:15].lower().startswith(
        (b"<!doctype html", b"<html")
    ):
        raise Unreached(source, "본문이 HTML 안내 쪽이다 — 차단 장비가 막았을 수 있다")
    return body
