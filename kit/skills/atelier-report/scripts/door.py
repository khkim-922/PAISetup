"""아뜰리에 서버의 주소와 쓸 모델(회사 GPT · Copilot · 내 키)과 그 키를 정해 추천 · 렌더 · 고치기 · 문서함을 부르고, 키가 없거나 거절되거나 서버에 못 닿으면 다른 모델로 넘어가지 않고 까닭과 바꾸는 법을 들어 멈춘다.

서버는 ``URL_ENV`` · 없으면 ``DEFAULT_URL`` 이다. 갈래 · 모델은 ``PROVIDER_ENV`` · ``MODEL_ENV`` 로 바꾸고(사람이 짚은 모델은
그 모델을 든 갈래로 간다 — ``picked_model``), 비우면 ``PROVIDER`` ·
``MODEL`` 이다 — Copilot 앱이 불렀거나(``in_copilot``) 회사 키 없이 Copilot 토큰(``COPILOT_KEY_ENVS`` 차례)이 든 자리는 ``COPILOT_PROVIDER``
다(모델만 비면 그 갈래의 첫 모델). 키가 없거나 거절되면 다른 갈래로 넘어가지 않고, 막힌 갈래와 바꾸는 법(``KEY_FIX``)을 말하고 멈춘다.
키는 서버의 갈래 표가 그 갈래에 댄 키 묶음의 환경값(``KEY_ENV_OF_GROUP`` · 우선순위 차례)에서 읽고(Copilot 묶음은 다 비면 CLI 로그인 — ``copilot_cli_token``), 표가 그 갈래를 ``local``(서버 PC 의
구독 로그인)로 대면 키 없이 간다. 시스템 프록시를 안 탄다.

보내는 몸통의 칸 이름과 판을 얹는 문의 착지(``Landed``)는 이 파일에만 선다 — 목록 · 고침 틀 같은 읽기 답은 그대로 내고 곁의
``resolve.py`` 가 가린다. 계약은 atelier ``docs/reference/http-api.md`` (곁의 ``../references/SOURCES.md`` 「빌린 것」). 거절 · 못 닿음 ·
JSON 아님 · 드라이런 · 문서 대신 온 말은 ``Stop`` 으로 올린다.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from atelier_host import ATELIER_HOST
from stop import EXIT_CONFIG, EXIT_FAIL, Stop

DEFAULT_URL = f"{ATELIER_HOST}:8765"   # 사내 아뜰리에 서버
URL_ENV = "ATELIER_URL"
KEY_ENV = "ANTHROPIC_AUTH_TOKEN"   # 설치가 까는 회사 게이트웨이 키 — 아뜰리에의 회사 묶음(회사 Claude · 회사 GPT)이 같은 키를 받는다
GOOGLE_KEY_ENV = "GOOGLE_API_KEY"   # 「내 키로 Gemini」 갈래의 구글 키 — ⚠ `GEMINI_API_KEY` 는 사내 Gemini CLI 가 회사 키를 심는 이름이라 안 읽는다(서버의 구글 묶음도 같다)
OWN_KEY_ENV = "CLAUDE_CREDIT_API_KEY"   # 아뜰리에의 「내 키로 Claude」 갈래에 싣는 내 API 키
# 「내 Copilot 구독」 갈래에 싣는 내 GitHub 토큰 — 앞의 것이 우선이다:
#   1) 명시 덮어쓰기(ATELIER_COPILOT_TOKEN) — ⚠ 새 PAT 를 심을 때는 이 이름에 심는다(`COPILOT_GITHUB_TOKEN` 에
#      Copilot 권한만 든 PAT 를 심으면 이 PC 의 Copilot CLI 까지 그 토큰으로 돌아 GitHub 도구를 잃는다)
#   2) Copilot CLI 토큰(COPILOT_GITHUB_TOKEN)
#   3) Copilot Desktop 이 프로세스에 심어 주는, 앱에서 고른 계정의 GitHub 토큰(GH_TOKEN)
#   4) 환경값이 다 비면 이 PC 의 Copilot CLI 에 로그인한 계정의 토큰(`copilot_cli_token`) — Claude Code 처럼 토큰을 안 심어 주는
#      앱에서 불러도, 그 사람이 Copilot CLI 에 회사 계정으로 로그인해 두었으면 손 없이 선다
COPILOT_KEY_ENV = "ATELIER_COPILOT_TOKEN"
COPILOT_KEY_ENVS = (COPILOT_KEY_ENV, "COPILOT_GITHUB_TOKEN", "GH_TOKEN")
COPILOT_CONFIG = os.path.join(os.path.expanduser("~"), ".copilot", "config.json")   # Copilot CLI 가 로그인한 계정을 적는 파일
COPILOT_CRED_TARGET = "{host}:{login}.copilot-cli"   # Copilot CLI 가 그 계정의 토큰을 Windows 자격 증명에 두는 이름
COPILOT_CLI_SOURCE = "Copilot CLI 로그인"           # 키가 환경값이 아니라 CLI 로그인에서 왔을 때 `_key_env` 자리에 서는 이름
# 서버 갈래 표의 키 묶음(`key_group`) → 그 묶음의 키가 든 환경값 줄(앞의 것이 우선) — 묶음 이름은 atelier `app/gateway.py` 의
# `KEY_GROUP_*` 의 손사본(SOURCES.md 「빌린 것」). ⚠ 묶음이 다른 갈래에 키를 실으면 그 키가 남의 서비스로 나간다 — 표에 없는
# 묶음의 갈래는 싣지 않고 멈춘다
KEY_ENV_OF_GROUP = {
    "posco": (KEY_ENV,),
    "anthropic-key": (OWN_KEY_ENV,),
    "gemini": (GOOGLE_KEY_ENV,),
    "copilot": COPILOT_KEY_ENVS,
}
PROVIDER = "openai"                # 아뜰리에의 「회사 GPT」 갈래
COPILOT_PROVIDER = "copilot"       # 아뜰리에의 「내 Copilot 구독」 갈래 — Copilot 앱이 부른 자리와, 회사 키 없이 Copilot 토큰만 든 자리의 기본
# 이 스크립트를 부른 앱의 표지 — 앱이 제가 띄운 명령에 심는 환경값이다. 데스크톱 앱도 Copilot CLI 와 같은 런타임으로 명령을 띄운다
COPILOT_MARKS = ("COPILOT_AGENT_SESSION_ID", "COPILOT_CLI")
OTHER_APP_MARKS = ("CLAUDECODE", "CODEX_THREAD_ID")   # Claude Code · Codex
MODEL = "gpt-6.1-sol"              # 모델을 안 짚었을 때 회사 GPT 로 쓰는 모델 — 아뜰리에 화면의 시작 모델과 같다
# 사람이 고르는 창 — 서버 `gateway.CONTEXTS` 의 값과 같다(창 머리 `creds_headers.context` 에 싣는다)
CONTEXT_LONG, CONTEXT_DEFAULT = "long", "default"
PROVIDER_ENV = "ATELIER_REPORT_PROVIDER"   # 서버의 `ATELIER_PROVIDER`(제 기본 갈래)와 이름을 가른다 — 같은 PC 에서 서버를 띄우면 그 값을 서버도 읽는다
MODEL_ENV = "ATELIER_REPORT_MODEL"
# 키 묶음 → 그 키가 없거나 거절됐을 때 사람에게 건넬 다음 걸음
KEY_FIX = {
    "posco": f"회사 키({KEY_ENV})는 설치(PAISetup)가 깐다. 회사 키가 없거나 거둬졌거나 한도가 없으면 Copilot 으로 짓는다 — Copilot 앱에서 "
             f"회사 계정(EP아이디_PFM)을 고르고 그 앱에서 다시 시키거나, 여기서 쓰려면 {PROVIDER_ENV}={COPILOT_PROVIDER} 로 다시 부른다",
    "copilot": f"Copilot 앱에서 회사 계정(EP아이디_PFM)을 고르고 새 대화에서 다시 시킨다(고른 계정의 GH_TOKEN 이 자동으로 든다 — "
               f"{COPILOT_KEY_ENV} · COPILOT_GITHUB_TOKEN 이 심겨 있으면 그것이 앞서니 그 값을 갈거나 지운다). 앱 없이 쓰려면 Copilot CLI 에 "
               f"회사 계정으로 로그인하면(`copilot` 을 열고 /login) 그 토큰을 저절로 읽는다. 그것도 안 되면 회사 계정으로 "
               f"만든 GitHub 토큰 — 「Copilot Requests」 권한만 단 fine-grained PAT, 회사가 PAT 를 막았으면 회사 계정으로 로그인한 "
               f"`gh auth token` — 을 사용자 환경값 {COPILOT_KEY_ENV} 에 심고 새 셸에서 다시 연다. 회사 키가 살아 있으면 "
               f"{PROVIDER_ENV}={PROVIDER} 로 다시 부른다",
}
ASK_FIRST = "어느 쪽으로 할지는 사람이 고른다 — 묻지 않고 갈래를 바꿔 다시 부르지 않는다"
TELL_AS_IS = "그 말을 사람에게 그대로 전한다"
KEY_REFUSED = 401                  # 서버가 「저쪽이 키 · 토큰을 안 받았다」에만 내는 상태
MAYBE_KEY_REFUSED = (403, 500)     # 한도 · 정책의 거절이 다른 까닭과 섞여 오는 상태 — 서버의 말로만 갈린다
NOT_THERE = 404                    # 그 문이 아직 없는 서버 · 그 판 곁에 없는 파일이 내는 상태
REQUEST_TIMEOUT_S = 1800           # 렌더 · 고치기 한 문의 상한 — 서버가 게이트웨이를 기다리는 시한(ATELIER_TIMEOUT_S)보다 길게
READING_TIMEOUT_S = 60             # 늘 떠 있는 손(`pc_reader`)이 서버에 한 번 묻고 답을 기다리는 시한(초) — 문서 하나가 오가는 데 넉넉하고, 매달린 연결에 하루를 안 잃는다
LAST_CALLS_S = 30                  # 명령의 시한(`Door.within`)이 다 된 뒤에도 부름 하나에 주는 초 — 자체 점검이 시한을 다 써도 지어 둔 판은 받는다
HTML_SUFFIX, PDF_SUFFIX = ".html", ".pdf"   # 판이 서버에 선 두 꼴 — PDF 는 장표 판만 낸다
STAMP_SUFFIX = ".stamp.md"                  # 그 판을 지은 AI 가 곁에 남긴 말 — 사람에게 묻지 않고 정한 것이 여기 든다
CARRY = "?download"                         # 판의 주소 뒤에 붙으면 서버 밖에서 열 HTML 이 온다 — 화면의 「HTML 받기」가 쓰는 것
PROBE_TIMEOUT_S = 3                # 떠 있나만 묻는 한 번의 상한 — 떠 있는 서버는 /api/status 를 곧바로 답한다
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")   # 이 PC 를 가리키는 서버 주소 — 그 서버는 `serve` 가 띄울 수 있다


@dataclass(frozen=True)
class Landed:
    """판을 얹는 문(렌더 · 자체 점검 · 말로 고치기 · 그림 문)이 낸 착지 — 문서 · 판 번호 · 고친 노트 · 잘렸나 · 손질이 없어 안 구웠나 ·
    고친 곳의 수 · 알아서 고치기가 스스로 찾아 고친 것(``suggested``)."""

    doc: str
    version: int
    note: str = ""
    cut: bool = False
    unchanged: bool = False
    applied: int = 0
    suggested: tuple[str, ...] = ()


def landed(body: dict, doc: str = "") -> Landed:
    """착지 한 벌의 답을 `Landed` 로 — 답에 문서가 없으면 부른 문서(``doc``)다."""
    return Landed(body.get("doc") or doc, int(body["version"]), str(body.get("note") or ""),
                  bool(body.get("cut")), bool(body.get("unchanged")), int(body.get("applied") or 0), tuple(body.get("suggested") or ()))


def landed_or_said(body: dict, doc: str) -> Landed | str:
    """고치는 문의 답 — 새 판이 섰으면 그 착지, 고칠 것을 안 냈으면 그 말."""
    return landed(body, doc) if body.get("version") else str(body.get("reply") or "(빈 말)")


@dataclass(frozen=True)
class Plan:
    """설계 문이 낸 것 — 설계서가 앉은 문서와 설계서 글."""

    doc: str
    text: str


def order(source: str, design: str, mode: str, *, extra: str = "", emoji: bool = True, redress: bool = False, dial: str = "",
          files: list | None = None, again: dict | None = None, private: bool = False, origins: tuple[str, ...] = (),
          advice: dict | None = None) -> dict:
    """새 문서 한 판의 주문 — 설계와 렌더가 같은 한 벌을 받는다(화면의 「짓기」도 그렇다).

    ``dial`` 이 빈 글자면 칸을 안 실어 서버가 지면의 시작값을 세운다. ``again`` 은 함께 갈 남긴 말의 칸(`resolve.carried`)이다. ``private`` 면
    나만 보는 문서로 세우고, ``origins`` 는 원문이 온 문서들이다 — 그 가운데 비공개가 있으면 서버가 새 문서도 비공개로 세운다. ``advice`` 는
    지은 문서가 지킬 추천의 말(`resolve.promise`)이다."""
    return {**(again or {}), **(advice or {}), "source": source, "design": design, "mode": mode, "extra": extra,
            "files": files or [], "emoji": emoji, "redress": redress, "private": private, "from": list(origins),
            **({"transform_dial": dial} if dial else {})}


def provider_row(status: dict, provider: str) -> dict:
    """갈래 표(`/api/status` 의 `providers`)에서 쓸 갈래 줄 — 표에 없으면 `Stop`(설정), 이 서버에서 막혔으면 `Stop`(서버)."""
    rows = {r.get("id"): r for r in status.get("providers") or []}
    row = rows.get(provider)
    if row is None:
        raise Stop(EXIT_CONFIG, f"이 서버에 갈래 {provider} 가 없다 — 열린 갈래: {', '.join(map(str, rows)) or '없음'}",
                   f"{PROVIDER_ENV} 를 열린 갈래로 준다. {ASK_FIRST}")
    if not row.get("reach"):
        others = ", ".join(str(i) for i, r in rows.items() if r.get("reach")) or "없음"
        raise Stop(EXIT_FAIL, f"갈래 {provider} 가 이 서버에서 막혔다 — {row.get('why') or '까닭을 안 댔다'}",
                   f"{TELL_AS_IS}. 이 서버에서 닿는 갈래({others})로 바꾸려면 {PROVIDER_ENV} 로 준다. {ASK_FIRST}")
    return row


def usable_models(status: dict) -> list[tuple[str, str]]:
    """지금 이 PC 에서 짚을 수 있는 (모델, 갈래) — 서버에서 닿고, 보류가 아니고, 그 갈래의 키가 이 PC 에 든 것."""
    return [(model, row["id"]) for row in status.get("providers") or [] if row.get("reach") and has_key(row)
            for model in row.get("models") or [] if model not in (row.get("held") or ())]


def label_of(status: dict, provider: str) -> str:
    """갈래의 화면 이름표(「회사 Claude」 · 「내 Copilot 구독」) — 무엇으로 결제되나를 말한다. 표에 없으면 갈래 이름 그대로."""
    return next((r.get("label") for r in status.get("providers") or [] if r.get("id") == provider and r.get("label")), provider)


def choices(status: dict, provider: str, pinned: bool) -> list[tuple[str, str]]:
    """``--model`` 로 짚으면 받는 (모델, 갈래) 를 고르는 차례대로 — ``provider`` 의 것이 먼저고, ``pinned`` 면 그 갈래만이다."""
    return sorted((r for r in usable_models(status) if r[1] == provider or not pinned), key=lambda r: r[1] != provider)


def models_by_place(status: dict, rows: list[tuple[str, str]]) -> str:
    """`choices` 를 결제되는 곳마다 묶은 글 — 「회사 Claude(anthropic): a · b / …」. 차례가 고르는 차례다."""
    places = dict.fromkeys(p for _, p in rows)
    return " / ".join(f"{label_of(status, place)}({place}): {' · '.join(m for m, p in rows if p == place)}" for place in places)


def has_key(row: dict) -> bool:
    """그 갈래로 부를 자격이 이 PC 에 있나 — 키 없이 가는 갈래(``local``)는 늘 참이다."""
    key_envs = KEY_ENV_OF_GROUP.get(row.get("key_group"), ())
    return bool(row.get("local")) or bool(env_name(*key_envs)) or (key_envs is COPILOT_KEY_ENVS and bool(copilot_cli_token()))


def picked_model(status: dict, asked: str, provider: str, pinned: bool) -> tuple[str, str]:
    """사람이 짚은 모델 이름 → (서버 표의 이름, 갈래). 여러 갈래가 들면 ``provider`` 가 먼저고, ``pinned`` 면 그 갈래만 본다. 짚을 수 있는
    표에 없으면 `Stop`(설정) — 다른 모델로 대신 짓지 않는다."""
    rows = choices(status, provider, pinned)
    found = [r for r in rows if r[0].casefold() == asked.casefold()]
    if not found:
        raise Stop(EXIT_CONFIG, f"짚은 모델 {asked} 로 지을 수 없다 — 다른 모델로 대신 짓지 않았다"
                                + (f"({PROVIDER_ENV} 가 갈래를 {provider} 로 정해 두었다)" if pinned else ""),
                   f"지금 쓸 수 있는 모델: {models_by_place(status, rows) or '없음'} — 사람이 말한 모델이 이 가운데 있으면 그 이름 "
                   "그대로 --model 로 주고, 없으면 사람에게 이 목록을 보이고 고르게 한다")
    return found[0]


def env_name(*names: str) -> str:
    """환경값 이름들에서 값이 든 첫 이름을 낸다(앞의 것이 우선) — 다 비면 빈 글자."""
    return next((name for name in names if os.environ.get(name, "").strip()), "")


def env_value(*names: str) -> str:
    """환경값 이름들에서 비어 있지 않은 첫 값을 낸다(앞의 것이 우선) — 다 비면 빈 글자."""
    return os.environ.get(env_name(*names), "").strip()


def copilot_cli_login() -> tuple[str, str]:
    """이 PC 의 Copilot CLI 에 마지막으로 로그인한 (host, login) — 설정 파일이 없거나 못 읽으면 빈 둘. 파일 머리의 ``//`` 줄은 걷고 읽는다."""
    try:
        with open(COPILOT_CONFIG, encoding="utf-8") as f:
            user = json.loads("".join(l for l in f if not l.lstrip().startswith("//"))).get("lastLoggedInUser") or {}
    except (OSError, ValueError, AttributeError):
        return "", ""
    return str(user.get("host") or ""), str(user.get("login") or "")


def copilot_cli_token() -> str:
    """Copilot CLI 에 로그인한 계정의 GitHub 토큰 — Windows 자격 증명에서 읽는다. Windows 가 아니거나 로그인 · 토큰이 없으면 빈 글자."""
    host, login = copilot_cli_login()
    if os.name != "nt" or not (host and login):
        return ""
    import ctypes
    from ctypes import wintypes as w

    class Cred(ctypes.Structure):
        _fields_ = [("Flags", w.DWORD), ("Type", w.DWORD), ("TargetName", w.LPWSTR), ("Comment", w.LPWSTR),
                    ("LastWritten", w.FILETIME), ("CredentialBlobSize", w.DWORD), ("CredentialBlob", ctypes.POINTER(ctypes.c_char)),
                    ("Persist", w.DWORD), ("AttributeCount", w.DWORD), ("Attributes", ctypes.c_void_p),
                    ("TargetAlias", w.LPWSTR), ("UserName", w.LPWSTR)]

    found = ctypes.POINTER(Cred)()
    advapi = ctypes.windll.advapi32
    if not advapi.CredReadW(COPILOT_CRED_TARGET.format(host=host, login=login), 1, 0, ctypes.byref(found)):   # 1 = 일반 자격 증명
        return ""
    try:
        blob = ctypes.string_at(found.contents.CredentialBlob, found.contents.CredentialBlobSize)
    finally:
        advapi.CredFree(found)
    text = blob.decode("utf-16-le", "replace") if b"\0" in blob else blob.decode("utf-8", "replace")   # CLI 는 UTF-16 으로 둔다
    return text.strip("\0 \r\n")


def key_of(row: dict) -> tuple[str, str]:
    """그 갈래 줄의 키가 든 곳의 이름과 키 — 환경값(우선순위 차례의 첫 것)이고, Copilot 묶음은 다 비면 CLI 로그인이다. 묶음의 환경값을
    모르거나 어디에도 키가 없으면 `Stop`(설정)."""
    group = row.get("key_group")
    key_envs = KEY_ENV_OF_GROUP.get(group)
    if key_envs is None:
        raise Stop(EXIT_CONFIG, f"갈래 {row.get('id')} 의 키가 어느 환경값에 드는지 이 스크립트가 모른다"
                                f"(키 묶음 {group or '없음'})",
                   f"{PROVIDER_ENV} 를 다른 갈래로 고치거나 비운다 — 그 갈래는 아뜰리에 화면에서 쓴다")
    name = env_name(*key_envs)
    if name:
        return name, env_value(name)
    token = copilot_cli_token() if key_envs is COPILOT_KEY_ENVS else ""
    if token:
        return f"{COPILOT_CLI_SOURCE}({copilot_cli_login()[1]})", token
    names = " · ".join(key_envs) + (f" · {COPILOT_CLI_SOURCE}" if key_envs is COPILOT_KEY_ENVS else "")
    raise Stop(EXIT_CONFIG, f"키가 없다 — 갈래 {row.get('id')} 의 키가 드는 {names} 가 비었다",
               f"사람에게 말한다 — {KEY_FIX.get(group, f'{names} 에 키를 심고 새 셸에서 다시 연다')}. {ASK_FIRST}")


class Door:
    """아뜰리에 서버 한 대 — 자격 머리를 실어 JSON 문을 두드린다. 문마다의 메서드가 몸통 칸을 짓고 답을 가린다."""

    def __init__(self, base: str, provider: str, model: str, *, asked: str = "", pinned: bool = False, context: str = "",
                 effort: str = ""):
        """``asked`` 는 사람이 짚은 모델, ``pinned`` 는 사람이 갈래를 정해 두었나 — 짚었으면 자격을 지을 때 `picked_model` 이 둘을 다시 정한다.
        ``context`` · ``effort`` 는 사람이 고른 창(`CONTEXT_LONG` · `CONTEXT_DEFAULT`) · 노력 정도 — 비면 서버가 모델마다 정한 값이다."""
        self.base = base.rstrip("/")
        self.context, self.effort = context, effort.strip().lower()
        self.provider, self.model = provider, model
        self.asked, self.pinned = asked, pinned
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self._heads = None
        self._key_env = self._key_group = ""   # 실은 키가 든 환경값 이름과 그 키 묶음 — 키 없는 갈래면 빈 글자
        self._status = None
        self._screen = None
        self._until = None   # 이 때까지만 기다린다(`within`) — 없으면 문마다의 시한뿐이다

    def within(self, seconds: float) -> None:
        """지금부터 이 명령의 부름을 통틀어 ``seconds`` 초까지만 기다린다."""
        self._until = time.monotonic() + seconds

    def send(self, method: str, path: str, body=None, *, creds=True, raw=False, within: float = REQUEST_TIMEOUT_S):
        """문 하나를 ``within`` 초 안에 두드려 답 JSON(``raw`` 면 바이트)을 낸다 — ``creds`` 면 자격 머리를 싣는다. 거절 · 못 닿음 · JSON 아님은 `Stop`."""
        if self._until is not None:
            within = min(within, max(LAST_CALLS_S, self._until - time.monotonic()))
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("content-type", "application/json")
        if creds:
            for name, value in self.heads().items():
                req.add_header(name, value)
        try:
            with self.opener.open(req, timeout=within) as res:
                payload = res.read()
        except urllib.error.HTTPError as exc:
            try:
                why = json.loads(exc.read().decode("utf-8")).get("error", "")
            except (ValueError, AttributeError):
                why = ""
            raise Stop(EXIT_FAIL, f"아뜰리에가 {path} 를 {exc.code} 로 거절했다 — {why or exc.reason}",
                       self.refused_next(exc.code) if creds else TELL_AS_IS) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise Stop(EXIT_FAIL, f"아뜰리에 서버 {self.base} 에 못 닿았다({exc})",
                       "이 PC 의 아뜰리에 서버가 안 떴다 — serve 로 띄운 뒤 하던 명령을 다시 부른다" if self.is_local() else
                       f"그 서버가 떠 있나 · 이 PC 가 그 망 안인가 본다. 주소가 다르면 {URL_ENV} 로 준다") from exc
        if raw:
            return payload
        try:
            return json.loads(payload.decode("utf-8"))
        except ValueError as exc:   # 아뜰리에가 아닌 서버(포털 · 다른 포트)가 HTML 로 답했다
            raise Stop(EXIT_FAIL, f"{self.base}{path} 가 JSON 이 아닌 답을 냈다 — 아뜰리에 서버가 아닌가",
                       f"주소를 본다 — 다르면 {URL_ENV} 로 준다") from exc

    def refused_next(self, code: int) -> str:
        """자격을 실은 문의 거절(상태 ``code``) 뒤 다음 걸음 — 키가 막힌 거절이거나 그럴 수 있으면 막힌 갈래와 바꾸는 법을 함께 낸다."""
        if not self._key_env or code not in (KEY_REFUSED, *MAYBE_KEY_REFUSED):
            return TELL_AS_IS
        blocked = f"막힌 것은 갈래 {self.provider} 의 키({self._key_env})다"
        fix = KEY_FIX.get(self._key_group, f"{self._key_env} 의 키를 갈고 새 셸에서 다시 연다")
        when = "" if code == KEY_REFUSED else "그 말이 키 · 한도 · 정책 이야기면 "
        return f"{TELL_AS_IS}. {when}{blocked} — {fix}. {ASK_FIRST}"

    def heads(self) -> dict:
        """자격 머리 — 첫 부름에 갈래 표로 고른 갈래를 재고 굳힌다. 머리 이름을 안 대면 `Stop`, 갈래 · 키는 `provider_row` · `key_env_of`."""
        if self._heads is None:
            status = self.status()
            names = status.get("creds_headers") or {}
            if not all(names.get(k) for k in ("key", "provider", "model")):
                raise Stop(EXIT_FAIL, "아뜰리에가 자격 머리 이름을 안 댔다(/api/status 의 creds_headers)",
                           "서버 판이 이 스크립트와 맞는지 본다")
            if self.asked:
                self.model, self.provider = picked_model(status, self.asked, self.provider, self.pinned)
            row = provider_row(status, self.provider)
            heads = {names["provider"]: self.provider}
            if not row.get("local"):   # 구독 갈래에 실으면 서버가 그 키를 구독 토큰으로 받는다
                (self._key_env, heads[names["key"]]), self._key_group = key_of(row), row["key_group"]
            if not self.model:
                self.model = next(iter(row.get("models") or []), "")
            heads[names["model"]] = self.model
            # 창은 서버가 그 머리 이름을 대고 그 갈래가 창을 고를 때만 싣는다 — 안 고르는 갈래면 말하고 멈춘다
            if self.context:
                if not (names.get("context") and row.get("context_choice")):
                    raise Stop(EXIT_CONFIG, f"갈래 {self.provider} 는 창을 못 고른다 — --long · --no-long 은 창을 고르는 갈래에만 먹는다",
                               "about 의 「창」 줄이 댄 갈래로 짓거나 --long · --no-long 을 빼고 다시 부른다")
                heads[names["context"]] = self.context
            # 노력은 그 갈래가 댄 값(`efforts`) 가운데 하나라야 한다 — 아니면 고를 값을 대고 멈춘다
            if self.effort:
                allowed = row.get("efforts") or []
                if not (names.get("effort") and self.effort in allowed):
                    raise Stop(EXIT_CONFIG, f"노력 {self.effort} 를 갈래 {self.provider} 에서 못 고른다"
                               + (f" — 고를 값: {' · '.join(allowed)}" if allowed else " — 이 갈래는 노력을 안 고른다"),
                               "about 의 「노력」 줄이 댄 값으로 다시 부르거나 --effort 를 뺀다")
                heads[names["effort"]] = self.effort
            self._heads = heads
        return self._heads

    def is_local(self) -> bool:
        """서버 주소가 이 PC 를 가리키나 — 그 서버는 `serve` 가 띄운다."""
        return urllib.parse.urlsplit(self.base).hostname in LOCAL_HOSTS

    def port(self) -> int:
        """서버 주소의 포트 — 안 적혔으면 http 기본 80."""
        return urllib.parse.urlsplit(self.base).port or 80

    def alive(self) -> bool:
        """`GET /api/status` 가 곧바로 답하나 — 떠 있나만 본다(답의 값은 안 쓰고, 못 닿음 · 거절은 거짓)."""
        try:
            with self.opener.open(self.base + "/api/status", timeout=PROBE_TIMEOUT_S) as res:
                return res.status == 200
        except (urllib.error.URLError, OSError):
            return False

    def status(self) -> dict:
        """`GET /api/status` — 갈래 표 · 자격 머리 이름 · 다이얼 낱말. 한 부름에 한 번만 묻는다."""
        if self._status is None:
            self._status = self.send("GET", "/api/status", creds=False)
        return self._status

    def dial_words(self) -> dict[str, str]:
        """변형 다이얼의 낱말 표(열쇠 → 화면 이름표) — `/api/status` 의 `dial.words`."""
        return (self.status().get("dial") or {}).get("words") or {}

    def designs(self) -> list[dict]:
        """`GET /api/designs` — 사람 앞에 설 디자인 줄(slug · description · fits …). 지참 MD 칸(custom)은 뺀다."""
        return [d for d in self.send("GET", "/api/designs", creds=False) if not d.get("custom")]

    def reading_next(self, eye: bool) -> dict:
        """`POST /api/pc/next` — 이 PC 의 일감(`job` — 없으면 None)과 다시 물을 때까지 쉴 초(`wait`). ``eye`` 는 지면을 찍을 수 있나다."""
        return self.send("POST", "/api/pc/next", {"eye": eye}, creds=False, within=READING_TIMEOUT_S)

    def reading_beat(self) -> None:
        """`POST /api/pc/beat` — 아직 하는 중이다."""
        self.send("POST", "/api/pc/beat", {}, creds=False, within=READING_TIMEOUT_S)

    def reading_done(self, number: int, answer: dict) -> bool:
        """`POST /api/pc/done` — 읽거나 찍은 것을 돌려준다. 기다리던 쪽이 떠났으면 거짓."""
        return bool(self.send("POST", "/api/pc/done", {"id": number, "answer": answer}, creds=False, within=READING_TIMEOUT_S).get("kept"))

    def docs(self, *, owned: bool = True) -> list[dict]:
        """`GET /api/docs` — 문서함의 이름표 줄(id · title · design · mode · versions · deletable · private), 최신이 앞.

        ``owned`` 면 자격 머리를 싣는다 — 서버가 `deletable`(이 자격이 지은 문서인가)을 실어 온 키의 지문으로 가른다.
        내 것을 가를 일이 없는 부름(받기)은 ``owned=False`` 로 키 없이 읽는다 — 그때 `deletable` 은 늘 거짓이고 비공개 문서는
        목록에 없다."""
        return self.send("GET", "/api/docs", creds=owned)

    def need_real(self, answer: dict) -> None:
        """모델이 안 돈 답(드라이런)이면 `Stop`(설정) — 그 글로 이어 가면 견본이 사람의 문서로 선다."""
        if answer.get("dry_run"):
            raise Stop(EXIT_CONFIG, f"서버가 드라이런으로 답했다 — 키가 안 먹었거나 이 서버가 갈래 {self.provider} 를 닫았다",
                       "심긴 키가 살아 있는지 · 서버의 ATELIER_SITES 에 그 갈래의 담장이 열렸는지 본다")

    def texts(self, files: list[dict]) -> list[str]:
        """`POST /api/doctext` — 첨부(`source.attachments` 의 칸)마다 뽑은 글자. 이 PC 가 이미 읽은 잠긴 문서는 그 글이고, 글자가 없는 파일(그림)은
        빠진다. 그림이 앉을 자리표는 글이 아니라 걷는다. 모델을 안 부른다."""
        token = (self.status().get("attach") or {}).get("figure_token") or ""
        seat = re.compile(re.escape(token).replace(re.escape("{n}"), r"\d+")) if "{n}" in token else None
        unread = [f for f in files if "text" not in f]
        read = iter(self.send("POST", "/api/doctext", {"files": unread}, creds=False)["files"] if unread else ())
        said = [str((f if "text" in f else next(read)).get("text") or "") for f in files]
        return [text for word in said if (text := (seat.sub("", word) if seat else word).strip())]

    def advise(self, source: str, extra: str = "") -> tuple[str, str]:
        """`POST /api/advise` — (형태와 디자인 하나를 고르라는 추천 답 글, 추천이 글에서 읽은 상황). ``extra`` 는 사람이 한 말(누가 볼 글인가 · 어디에 쓰나 ·
        바라는 점)이고, 그 칸을 모르는 서버는 흘려 넘긴다. 드라이런으로 답하면 `Stop`(설정)."""
        advice = self.send("POST", "/api/advise", {"source": source, "single": True, "extra": extra})
        self.need_real(advice)
        read = advice.get("reading") or {}
        unsaid = read.get("unsaid")
        return advice.get("reply") or "", " ".join(filter(None, (read.get("situation"), unsaid and f"안 적힌 것 — {unsaid}")))

    def again(self, what: dict) -> dict:
        """`POST /api/again/find` — 새 글(``{"source": 글}``)과 같은 꼴의 지난 글, 또는 짚은 문서(``{"doc": 문서}``)의 것: 어느 늘 짓는
        글인가(`kind`) · 남긴 말(`words`) · 그 글에서만 한 말(`said`) · 지난 문서(`last`) · 겹친 줄(`same`). 없으면 빈 dict — 이 문이
        아직 없는 서버도 그렇다. 모델을 안 부른다."""
        try:
            return self.send("POST", "/api/again/find", what)
        except Stop as exc:
            if getattr(exc.__cause__, "code", 0) == NOT_THERE:
                return {}
            raise

    def reader_kit(self) -> bytes:
        """`GET /api/pcread` — 잠긴 문서를 이 PC 에서 읽을 코드의 꾸러미(zip 바이트). 그 문이 없는 옛 서버면 `Stop`(서버)."""
        try:
            return self.send("GET", "/api/pcread", creds=False, raw=True)
        except Stop as exc:
            if getattr(exc.__cause__, "code", 0) == NOT_THERE:
                raise Stop(EXIT_FAIL, f"서버 {self.base} 가 옛 판이라 잠긴 문서를 읽을 코드를 못 받았다",
                           "아뜰리에 서버를 새 판으로 다시 띄운 뒤 부른다. 문서는 서버로 안 갔다") from exc
            raise

    def keep(self, doc: str, text: str) -> dict:
        """`POST /api/again/keep` — 그 문서에서 한 말을 같은 꼴의 다음 글에도 서게 남긴다. 답은 그 늘 짓는 글의 줄(name · words …)."""
        return self.send("POST", "/api/again/keep", {"doc": doc, "text": text, "was": text})["kind"]

    def plan(self, order: dict) -> Plan:
        """`POST /api/plan` — 주문(`order`)의 설계서를 받는다. 새 문서가 여기서 서고 설계서가 그 안에 남는다. 드라이런이면 `Stop`(설정)."""
        answer = self.send("POST", "/api/plan", order)
        self.need_real(answer)
        return Plan(answer["doc"], answer["plan"])

    def render(self, order: dict, plan: Plan, reply: str) -> Landed:
        """`POST /api/render` — 설계서(``plan``) 위에서 그 문서의 첫 판을 짓고 그 착지를 낸다. ``order`` 는 설계를 받은 그 주문이고, ``reply`` 는
        설계서에 하는 대답이다. 문서 대신 말이 오면(되물음 · 끊김) 그 말을 든 `Stop`(서버), 드라이런이면 `Stop`(설정)."""
        answer = self.send("POST", "/api/render", {**order, "doc": plan.doc, "reply": reply,
                                                   "thread": [{"role": "assistant", "text": plan.text}]})
        if not answer.get("doc") or "reply" in answer:
            raise Stop(EXIT_FAIL, "문서 대신 말이 왔다" + (" — 만들다 끊겼다" if answer.get("cut") else "")
                       + f":\n{answer.get('reply') or '(빈 말)'}",
                       "그 물음에 답할 것을 원문에 더해 다시 짓거나, 아뜰리에 화면에서 잇는다")
        self.need_real(answer)
        return landed(answer)

    def stamp(self, doc: str, version: int) -> str:
        """`GET /out/<문서>/v<N>.stamp.md` — 그 판을 지은 AI 가 곁에 남긴 말. 안 남긴 판이면 빈 글자."""
        try:
            return self.send("GET", self.page_path(doc, version, STAMP_SUFFIX), raw=True).decode("utf-8", "replace")
        except Stop as exc:
            if getattr(exc.__cause__, "code", 0) == NOT_THERE:
                return ""
            raise

    def selfcheck(self, doc: str) -> Landed | str:
        """`POST /api/selfcheck` — 그 문서의 최신 판을 서버가 스스로 점검해 고친 판의 착지, 고칠 것이 없으면 그 말."""
        return landed_or_said(self.send("POST", "/api/selfcheck", {"doc": doc}), doc)

    def recheck(self, doc: str, version: int, ask: str) -> str:
        """`POST /api/recheck` — 부탁한 것(``ask``)이 그 판의 지면에 섰나를, 고친 쪽이 아닌 눈이 지면 그림만 보고 적은 줄들
        (`resolve.not_landed` 가 읽는다). 지면을 못 찍는 서버면 `Stop`."""
        return str(self.send("POST", "/api/recheck", {"doc": doc, "version": version, "ask": ask}).get("reply") or "")

    def script(self) -> str:
        """`GET /app.js` — 화면 스크립트."""
        return self.send("GET", "/app.js", creds=False, raw=True).decode("utf-8", "replace")

    def screen(self) -> str:
        """`GET /` — 화면 HTML. 한 번 받으면 이 문이 든다."""
        if self._screen is None:
            self._screen = self.send("GET", "/", creds=False, raw=True).decode("utf-8", "replace")
        return self._screen

    def autofix(self, doc: str) -> Landed | str:
        """`POST /api/autofix` — 서버가 행방 판정 → 지면 그림 → 고치기를 한 흐름으로 돌려 세운 다음 판의 착지. 고칠 것을 안 냈으면
        그 말(``고칠 것 없음 — …``). 고칠 재료가 없거나 판이 그새 바뀌었으면 서버가 거절해 `Stop`."""
        return landed_or_said(self.send("POST", "/api/autofix", {"doc": doc}), doc)

    def patch(self, doc: str, ask: str, version: int, files: list | None = None, *, edits: list | None = None, stand_in: bool = False) -> Landed | str:
        """`POST /api/patch` 의 반영(``go``) — 요청으로 ``version`` 판(최신이어야 한다)을 고친 다음 판의 착지. 모델이 고칠 것을 안 냈으면 그 말.

        ``edits`` 는 지면에서 직접 고친 글자(`swap.edits`) — 그것만 있으면 ``ask`` 는 빈 글자다. 서버가 사람이 고친 자리로 적어 뒤의 고침이 안 되돌린다.

        ``files`` 는 바뀐 원문 · 그림 첨부(`source.attachments` 의 칸) — 문서는 보충 원문으로, 그림은 본문 그림으로 서고 ``at`` 을
        든 그림은 그 블록 뒤에 앉는다. ``stand_in`` 은 사람의 말이 아니라 고친 뒤 확인이 대신 보낸 요청이라는 표다 — 서버가 사람의 부탁으로
        안 남긴다. 판이 그새 바뀌었으면 서버가 409 로 거절한다."""
        body = {"doc": doc, "version": version, "go": True, "thread": [{"role": "user", "text": ask}] if ask else []}
        if files:
            body["files"] = files
        if edits:
            body["edits"] = edits
        if stand_in:
            body["stand_in"] = True
        return landed_or_said(self.send("POST", "/api/patch", body), doc)

    def fix_page(self, doc: str, version: int) -> dict:
        """`POST /api/fix/page` — 그 판의 고침 틀(블록 · 그림 형편 · 그림 문이 여나). 아무것도 안 바꾼다."""
        return self.send("POST", "/api/fix/page", {"doc": doc, "version": version})

    def fix_figures(self, doc: str, version: int, ops: list[dict]) -> Landed:
        """`POST /api/fix/figures` — 그림 손질(크기 · 옮기기 · 빼기)로 모델 없이 다음 판을 굽고 그 착지(손질이 없으면 ``unchanged``)."""
        return landed(self.send("POST", "/api/fix/figures", {"doc": doc, "version": version, "fig_ops": ops}), doc)

    def discard(self, doc: str) -> dict:
        """`POST /api/doc/discard` — 문서를 통째로 걷는다(되돌릴 수 없다). 내 것이 아니면 서버가 403 으로 거절한다."""
        return self.send("POST", "/api/doc/discard", {"doc": doc})

    def share(self, doc: str, private: bool) -> None:
        """`POST /api/doc/private` — 내 문서를 나만 보게 내리거나(``private``) 모두에게 연다. 이미 그 상태여도 된다. 지은 자격이 아니면
        서버가 403 으로 거절한다."""
        self.send("POST", "/api/doc/private", {"doc": doc, "private": private})

    def handoff(self, doc: str) -> tuple[str, int]:
        """`POST /api/handoff` — 그 문서(비면 자격만)와 이 자격을 한 번만 받히는 넘김 표의 (온 주소, 받힐 수 있는 초)."""
        ticket = self.send("POST", "/api/handoff", {"doc": doc})
        return self.base + ticket["url"], int(ticket.get("ttl") or 0)

    def page(self, doc: str, version: int, *, private: bool = False, carry: bool = False) -> bytes:
        """`GET /out/<문서>/v<N>.html` — 그 판의 HTML 바이트. 장표 판은 서버가 넘기는 틀을 붙여 낸다. 비공개 문서(``private``)는 자격
        머리를 실어야 열린다 — 안 실으면 없는 문서(404)다. ``carry`` 는 서버 밖에서 열 파일이다 — 글꼴 · 라이브러리가 속에 든다. 안 주면
        그것들을 서버 주소로 걸어, 파일로 열면 안 온다."""
        return self.send("GET", self.page_path(doc, version) + (CARRY if carry else ""), creds=private, raw=True)

    def pdf(self, doc: str, version: int, *, private: bool = False) -> bytes:
        """`GET /out/<문서>/v<N>.pdf` — 장표 판을 서버가 장마다 한 쪽으로 찍은 A4 PDF 바이트. 못 찍으면 `Stop`(서버의 503 까닭).
        ``private`` 는 `page` 와 같다."""
        return self.send("GET", self.page_path(doc, version, PDF_SUFFIX), creds=private, raw=True)

    def page_path(self, doc: str, version: int, suffix: str = HTML_SUFFIX) -> str:
        """그 판이 서버에 선 길 — 받기와 사람에게 보일 화면 주소가 같은 길이다."""
        return f"/out/{urllib.parse.quote(doc)}/v{version}{suffix}"


def in_copilot() -> bool:
    """Copilot 앱이 이 스크립트를 불렀나 — 다른 앱의 표지가 함께 서면(한 앱이 다른 앱을 띄웠다) 어느 쪽이 안쪽인지 못 갈라 거짓이다."""
    return bool(env_name(*COPILOT_MARKS)) and not env_name(*OTHER_APP_MARKS)


def default_provider() -> str:
    """갈래를 안 짚은 자리의 갈래 — Copilot 앱이 불렀으면 토큰이 없어도 Copilot(회사 키로 조용히 안 가고 `key_of` 가 멈춘다),
    그 밖에는 회사 키가 없고 Copilot 토큰(환경값 · CLI 로그인)이 있을 때만 Copilot, 나머지는 회사 GPT."""
    if in_copilot() or (not env_name(KEY_ENV) and (env_name(*COPILOT_KEY_ENVS) or copilot_cli_token())):
        return COPILOT_PROVIDER
    return PROVIDER


def from_env(model: str = "", context: str = "", effort: str = "") -> Door:
    """환경값으로 서버 · 갈래 · 모델을 세운다 — ``model`` 은 사람이 이번에 짚은 모델이고 환경값보다 앞선다. 키는 서버의 갈래 표를 봐야 어느 것인지 알아 `Door.heads` 가 읽는다."""
    pinned = env_value(PROVIDER_ENV)
    provider = pinned or default_provider()
    return Door(env_value(URL_ENV) or DEFAULT_URL, provider, MODEL if provider == PROVIDER else "",
                asked=model or env_value(MODEL_ENV), pinned=bool(pinned), context=context,
                effort=effort)
