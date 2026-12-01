"""BI-Matrix 클라이언트가 서버와 주고받는 꼴 — 보낼 본문을 짓고 받은 답을 표로 푼다. 망에 닿지 않는다.

부르는 꼴::

    body = query_body(conn, sql, user)        # LocalAgent.maf 에 POST 할 본문(bytes)
    why = refusal(raw)                        # 거절이면 서버의 까닭 글, 아니면 None
    table = parse_table(raw)                  # {"columns": [...], "types": [...], "rows": [[...], ...]} — 서버가 거절했으면 Refused

꼴은 클라이언트(`DataSourceBase.Execute` · `MTXEncoder` · `SEED`)와 같다 — SQL 과 사용자 번호는 SEED(ECB · 열쇠 「MATRIXVERSION1.0」 · 모자란
자리는 0 으로 채움)로 감싼 Base64 를 URL 인코딩해 싣는다. 답은 「4 바이트 길이(리틀 엔디언) + gzip」 덩어리가 잇따르고, 풀면 첫머리가 열
정의(``<@s@>이름<@t@>형<@t@>…<@r@>…end-of-schema``), 그 뒤가 줄(``값<@t@>값<@r@>``)이다. 빈 값은 ``<@n@>``, 거절은 ``<@e@>까닭`` 이다.
"""

from __future__ import annotations

import base64
import gzip
import struct
import urllib.parse
import uuid
import warnings

with warnings.catch_warnings():
    warnings.simplefilter("ignore")                      # SEED 는 cryptography 의 옛 암호 묶음에 산다 — 그 경고는 이 손의 일이 아니다
    from cryptography.hazmat.decrepit.ciphers.algorithms import SEED
    from cryptography.hazmat.primitives.ciphers import Cipher, modes

SEED_KEY = b"MATRIXVERSION1.0"
BLOCK = 16
COL, ROW, SCHEMA, END_SCHEMA, NULL, REFUSED = "<@t@>", "<@r@>", "<@s@>", "end-of-schema", "<@n@>", "<@e@>"
NUMERIC_TYPES = {"2", "3", "4", "5", "6", "14", "20", "131"}   # 열 정의의 형 번호 가운데 수 — ADO 형 번호 그대로다


class Refused(Exception):
    """서버가 ``<@e@>`` 로 거절했다 — 메시지가 서버의 말이다."""


def seed(text: str) -> str:
    """클라이언트의 ``MTXEncoder.Encrypt(encSEED, text)`` 와 같은 글자."""
    data = text.encode("utf-8")
    data += b"\0" * (-len(data) % BLOCK)
    enc = Cipher(SEED(SEED_KEY), modes.ECB()).encryptor()
    return base64.b64encode(enc.update(data) + enc.finalize()).decode("ascii")


def query_body(conn: str, sql: str, user: str) -> bytes:
    """SELECT 하나를 보내는 본문 — 연결 코드 · 채운 SQL · 사용자 번호. ``hashcode`` 는 요청마다 새 값이다(클라이언트가 그렇게 보낸다)."""
    return urllib.parse.urlencode({"Connection": conn, "MaxRecord": "0", "sqlText": seed(sql), "UID": seed(user),
                                   "hashcode": uuid.uuid4().hex.upper()}).encode("ascii")


def refusal(raw: bytes) -> str | None:
    """답이 거절(``<@e@>까닭``)이면 그 까닭 글, 아니면 None — 거절은 길이 머리 없이 맨 앞부터 글이다."""
    mark = REFUSED.encode()
    return raw[len(mark):].decode("utf-8", "replace") if raw.startswith(mark) else None


def unpack(raw: bytes) -> str:
    """길이 머리 + gzip 덩어리들을 바이트로 다 이은 뒤 한 번에 푼 글 — 덩어리 경계가 줄이나 한글 한 자 가운데에 걸려도 안 깨진다. 거절
    (``refusal``)이면 꼴이 아니라 거절 글 그대로다. 꼴이 아닌 답(로그인 화면 · 잘린 덩어리)은 ``Refused``."""
    if refusal(raw) is not None:
        return raw.decode("utf-8", "replace")
    parts, at = [], 0
    try:
        while at < len(raw):
            size = struct.unpack("<I", raw[at:at + 4])[0]
            parts.append(gzip.decompress(raw[at + 4:at + 4 + size]))
            at += 4 + size
        return b"".join(parts).decode("utf-8")
    except (struct.error, OSError, EOFError, UnicodeDecodeError) as exc:
        raise Refused(f"답이 BI-Matrix 꼴이 아니다({type(exc).__name__}) — 앞머리 {raw[:80]!r}") from exc


def parse_table(raw: bytes) -> dict:
    """답 하나 → 열 이름 · 열 형(``"num"`` · ``"text"``) · 줄. 수 열의 값은 float, 빈 값은 None. 거절이면 ``Refused``."""
    text = unpack(raw)
    if text.startswith(REFUSED):
        raise Refused(text[len(REFUSED):].strip())
    head, found, body = text.partition(END_SCHEMA)
    if not found:
        raise Refused(f"답에 열 정의가 없다: {text[:200]!r}")
    columns, types = [], []
    for spec in head.replace(SCHEMA, "").split(ROW):
        if spec:
            name, kind = (spec.split(COL) + [""])[:2]
            columns.append(name)
            types.append("num" if kind in NUMERIC_TYPES else "text")
    rows = []
    for line in body.split(ROW)[:-1]:                    # 줄마다 ROW 로 끝나 마지막 조각은 늘 빈 꼬리다
        cells = line.split(COL)
        if len(cells) != len(columns):
            raise Refused(f"줄의 칸 수({len(cells)})가 열 수({len(columns)})와 다르다: {line[:120]!r}")
        rows.append([None if v == NULL else (float(v) if t == "num" and v != "" else v) for v, t in zip(cells, types)])
    return {"columns": columns, "types": types, "rows": rows}
