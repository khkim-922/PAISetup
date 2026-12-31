"""파견의 대화를 회사 Copilot CLI 로 잇는 손가락 — ``dispatch_claude`` 와 같은 이름들을 낸다. 사용자의 Copilot 홈 그대로 띄운다.

묻는 곳은 회사 계정뿐이다 — 환경의 GitHub 토큰은 로그인을 이기므로 뺀다. 자리 글은 시스템 글에 더할 깃발이 없어 새 대화의 첫 말 앞에 싣는다.
"""

from __future__ import annotations

import functools
import pathlib
import re
import time
from collections.abc import Sequence
from datetime import datetime
from typing import Any

import agent_copilot
import agent_copilot_server
import agent_run as B
from dispatch_heard import Heard, noted
from dispatch_model import EFFORTS, newest, table
import talk_line as TL  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from brief_const import CLI_COPILOT, FOR_TASKS
from launch_base import SESSION_REFUSED, TIER_OFF, Cli, Line
from launch_options import Options

NAME, KIND = "Copilot", CLI_COPILOT
SQUEEZE, SILENT = "/compact", True      # 명령줄에 시킨다 — 서버(``--headless``)로 시키면 도구 목록 없이 물어 앞말을 캐시에서 못 읽는다
LEAD_S, UNTOLD_S = 90, 5 * 60      # 캐시가 식기 얼마 앞에 요약하나 · 식는 때를 안 적은 대화는 마지막 말 뒤 이만큼만 산다고 본다
COLD_AT = re.compile(r'"cacheExpiresAt":"([^"]+)"')
FRONT = re.compile(r"--(available-tools|excluded-tools|no-custom-instructions|add-dir|allow-all)\b")      # Copilot 은 열어 준 폴더까지 시스템 글에 적는다
NO_SESSION = re.compile(r"\b(?:no|unknown|could not find|cannot find)\b(?: \w+){0,2} session|\bsession\b.{0,60}\bnot found", re.I)
# 이름으로 댄 모델 · 새 대화의 단계 · 이은 대화의 단계를 안 내줄 때의 말이 다 다르다
REFUSED = re.compile(rf"\bmodel\b.{{0,80}}(?:not available|not supported|unavailable|not enabled)|does not support reasoning effort|{SESSION_REFUSED}|{TIER_OFF}", re.I | re.S)
REASONS = ((re.compile(r"model.{0,80}(not available|not supported|unavailable|not enabled)", re.I | re.S),
            "이 Copilot 계정에서는 에이전트가 쓰는 모델을 쓸 수 없습니다"),
           (re.compile(r"quota|usage limit|rate limit|limit exceeded|\b429\b", re.I), "Copilot 사용 한도가 차서 지금은 답할 수 없습니다"),
           (re.compile(r"no authentication|not logged in|\b401\b|unauthorized", re.I), "Copilot 로그인이 풀렸습니다. 방에서는 못 하고, 자리에서 PC 에 copilot login 을 쳐 다시 로그인하셔야 합니다"))
TO_MODEL = "images and they have been attached"      # 그림을 받는 모델에 그림을 실을 때 Copilot 이 넘기는 글에 스스로 더하는 말
NOT_SEEN = "이 PC 의 Copilot 이 그림을 모델에 건네지 않아 못 봤습니다. 그림의 내용을 글로 적어 주시면 그것으로 답하겠습니다"
AUTO = "auto"
TIERS = {"max": "가장 높은 단계", "high": "높은 단계", "standard": "기본 단계"}      # Copilot 이 모델을 스스로 고를 때의 단계
WINDOW, SQUEEZE_AT_ENV = 272_000, "COPILOT_BACKGROUND_COMPACTION_THRESHOLD"      # 요약하는 때는 창의 몫으로만 받는다 — 창은 ``--context default`` 의 크기로 묶는다(더 작은 모델이면 그만큼 일찍 요약한다)
LISTED = re.compile(r'^ +- "([a-z0-9.-]+)"$', re.M)      # ``copilot help config`` 의 ``model`` 칸에 한 줄씩 서는 이름
UNTOLD = "이 PC 의 Copilot 이 고를 수 있는 단계를 지금 대 주지 않았습니다. 잠시 뒤 다시 적어 주시거나 모델 이름으로 골라 주세요"
HELP_S, ASKED_S = 30, 60      # 도움말을 기다리는 끝 · 한 번 받은 목록을 다시 쓰는 동안(초) — 파견서 하나를 가리며 여러 번 본다
UNLISTED = "이 PC 의 Copilot 이 고를 수 있는 모델을 대 주지 않았습니다. 모델 이름을 통째로 적어 주시면 그 이름으로 해 봅니다"


def ready() -> None:
    agent_copilot.company_account()


def dispatched(cli: Cli, session: str, new: bool, got: Options, fenced: bool, _seat: pathlib.Path, _cwd: pathlib.Path) -> Line:
    return Line([str(cli.path), *TL.BASE[KIND], *([] if fenced else TL.unasked(KIND)), *got.args],
                ["--no-auto-update", "--context", "default", *(["--session-id", session] if new else TL.resumed_args(KIND, session))])


def opens(seat: str) -> str:
    return f"{seat}\n---\n\n"


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    return [arg for path in pictures for arg in ("--attachment", str(path))]


def at_desk(session: str) -> list[str]:
    return TL.resumed_args(KIND, session)


def env(given: dict[str, str]) -> dict[str, str]:
    """띄울 환경 — 사용자의 Copilot 홈을 그대로 쓰므로 띄우기 직전에 거기서 쓰는 계정을 회사 것으로 맞춘다."""
    agent_copilot.turn_to_company()
    return {**{k: v for k, v in given.items() if k.upper() not in B.TOKENS}, SQUEEZE_AT_ENV: f"{B.CONTEXT_MOST / WINDOW:.3f}"}


def over(session: str, given: dict[str, str]) -> None:
    """맺은 대화라고 알릴 곳이 없다 — 회사 프록시를 안 지난다."""


@functools.lru_cache(maxsize=64)
def warm(session: str, last: float) -> tuple[float, float]:
    """캐시 수명은 모델마다 달라 Copilot 이 부름마다 적어 두는 식는 때를 읽는다. 한 차례의 기록은 그 뒤로 안 바뀌어 한 번만 읽는다."""
    path = record(session)
    rows = [line for line in path.read_text(encoding="utf-8", errors="replace").split("\n") if '"session.usage_record"' in line and '"agentId":"' not in line] if path else []
    told = COLD_AT.search(rows[-1]) if rows else None
    cold = datetime.fromisoformat(told[1]).timestamp() if told else last + UNTOLD_S
    return cold - LEAD_S, cold


def rereads(_session: str) -> bool:
    return True


def record(session: str) -> pathlib.Path | None:
    path = agent_copilot.user_home() / "session-state" / session / "events.jsonl"
    return path if path.is_file() else None


# ── 모델 — 이름과 단계(``TIERS``)를 함께 받는다 ─────────────────────────────────

def usual(cli: Cli) -> list[list[str]]:
    """끝의 빈 차례(그분이 정해 두신 대로)는 「자동」을 또렷이 댄다 — 안 대면 이은 대화가 앞서 거절된 모델을 그대로 물고 있다."""
    tries = TL.tries_of(FOR_TASKS, cli)
    return [args or model_args(AUTO) for args in tries] if len(tries) > 1 else tries


def model_args(model: str) -> list[str]:
    return ["--model", AUTO, "--fusion-tier", model] if model in TIERS else ["--model", model]


def effort_args(effort: str, model: list[str]) -> list[str]:
    """Copilot 이 모델을 스스로 고르는 차례(``AUTO``)는 이 깃발을 받으면 통째로 거절하므로 빼고 띄운다."""
    return [] if AUTO in model else ["--reasoning-effort", effort]


def ran(e: dict[str, Any]) -> tuple[str, str] | None:
    used = e["data"]["usage"] if e.get("type") == "session.usage_record" and not e.get("agentId") else {}
    return (used.get("model") or "", used["reasoningEffort"]) if used.get("reasoningEffort") else None


def efforts(model: str) -> list[str]:
    """Copilot 이 모델을 스스로 고르는 동안에는 이 깃발을 거절한다. 계정의 목록이 그 모델의 것을 대면 그것이고, 안 대면 해 봐야 안다."""
    model = model or table(KIND, "errand")      # 안 댔으면 늘 쓰는 것 — 이 자리의 표가 이름을 들면 그 모델의 정도를 고를 수 있다
    if model in ("", AUTO, *TIERS):
        return []
    try:
        told = next((m.get("supportedReasoningEfforts") for m in _asked().get("models") or [] if m.get("id") == model), None)
    except B.Failed:
        told = None
    return [x for x in EFFORTS if told is None or x in told]


def pick(want: str) -> str:
    """단계는 Copilot 이 이 계정에 연 것만, 모델은 Copilot 이 대는 이름 가운데 그 가문의 가장 새것 — 없으면 까닭을 든 Failed. 이름이 있어도 요금제가 막았나는 띄워 봐야 안다."""
    if want in TIERS:
        if want not in _open_tiers():
            raise B.Failed(f"이 Copilot 계정에는 {TIERS[want]}가 열려 있지 않습니다")
        return want
    if re.search(r"\d", want):
        return want
    names = _names()
    if not names:
        raise B.Failed(UNLISTED)
    if found := newest(names, want):
        return found
    raise B.Failed(f"이 PC 의 {NAME} 이 대는 모델에 그 이름이 없습니다")


def _asked() -> dict[str, Any]:
    return _asked_at(int(time.time() // ASKED_S))


@functools.lru_cache(maxsize=1)
def _asked_at(_when: int) -> dict[str, Any]:
    try:
        return agent_copilot_server.ask("models.list", {})
    except B.Failed as e:
        raise B.Failed(UNTOLD, e.detail) from None


def _open_tiers() -> list[str]:
    tiers = (_asked().get("auto") or {}).get("tiers") or []
    return [t["fusionTier"] for t in tiers if t.get("fusionTier") in TIERS and (t.get("status") or {}).get("enabled")]


def _listed() -> list[str]:
    return [m["id"] for m in _asked().get("models") or [] if m.get("id") and (m.get("policy") or {}).get("state") != "disabled"]


def _names() -> list[str]:
    """이 계정에 연 모델의 이름 — Copilot 이 계정의 목록을 안 내면 도움말에 적힌 이름이다."""
    try:
        if listed := _listed():
            return listed
    except B.Failed:
        pass
    try:
        said = B.run([*agent_copilot.command(), "help", "config"], "", pathlib.Path.home(), B.child_env(), HELP_S).stdout
    except B.Failed:
        return []
    return LISTED.findall(said.partition("`model`:")[2].partition("\n  `")[0])


def _showed(e: dict[str, Any]) -> bool:
    """그림을 모델에 실었다고 Copilot 이 적은 사건인가. ⚠ 답만 봐서는 그림을 보고 한 말인지 지어낸 말인지 모른다 — 붙인 물음에 이 사건이 없으면 못 본 것으로 친다. 그 말의 꼴이 바뀌면 못 봤다고 하는 쪽으로 틀린다."""
    return e.get("type") == "user.message" and TO_MODEL in str((e.get("data") or {}).get("transformedContent") or "")


class Reader:
    def __init__(self, pictured: bool = False) -> None:
        self._said, self._wrong, self._unseen = "", "", pictured

    def heard(self, e: dict[str, Any]) -> Heard:
        """사건 하나 — 마지막 말이 답이고, 그 앞의 말은 하는 동안의 혼잣말이다. 하위 에이전트의 것(``agentId``)은 지나친다."""
        data = e.get("data") if isinstance(e.get("data"), dict) else {}
        if e.get("agentId"):
            return Heard()
        self._unseen = self._unseen and not _showed(e)
        if e.get("type") == "session.error":
            self._wrong = str(data.get("message") or data.get("errorType") or "session.error")
        if e.get("type") == "session.compaction_complete" and not (data.get("success") or self._said):      # 답을 낸 뒤 스스로 하다 만 요약은 그 답과 상관없다
            self._wrong = str(data.get("error") or "요약 없이 끝났다")
        if e.get("type") == "tool.execution_start":
            return Heard(used=True, doing=noted(data.get("arguments")))
        if e.get("type") == "assistant.message" and str(data.get("content") or "").strip():
            self._said, self._wrong = data["content"], ""
            return Heard(said=self._said)
        return Heard()

    def ended(self, code: int) -> Heard:
        if code or self._wrong:
            return Heard(failed=self._wrong or f"종료 값 {code}")
        return Heard(answer=f"{self._said}\n\n({NOT_SEEN})" if self._unseen else self._said)
