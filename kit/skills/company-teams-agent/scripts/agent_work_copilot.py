"""업무 모드의 대화를 회사 Copilot CLI 로 잇는 손가락 — ``agent_work_claude`` 와 같은 이름들을 낸다. 사용자의 Copilot 홈 그대로 띄워 규범 · 스킬 · 훅이 다 실린다.

묻는 곳은 회사 계정뿐이다 — 환경의 GitHub 토큰은 로그인을 이기므로 뺀다. 이 자리를 알리는 글은 시스템 글에 더할 깃발이 없어 새 대화의 첫 말 앞에 싣는다.
"""

from __future__ import annotations

import functools
import json
import pathlib
import re
import time
from collections.abc import Sequence
from typing import Any

import agent_copilot
import agent_copilot_server
import agent_run as B
from agent_model import table
from agent_work_heard import Heard, stage
from agent_work_pick import BETTER, BOTTOM, COPILOT, LIGHTER, TIERS, TOP, newest
from agent_work_seat import seat
import talk_line as TL  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from brief_const import CLI_CLAUDE, CLI_COPILOT, FOR_TASKS
from launch_base import SESSION_REFUSED, TIER_OFF, Cli, Line

NAME, KIND = COPILOT, CLI_COPILOT
SQUEEZE = ""
LOOK = ("--available-tools", "view", "glob", "rg", "--disable-builtin-mcps")
JUDGE = ("--available-tools", "view", "--disable-builtin-mcps", "--no-custom-instructions")
NO_SESSION = re.compile(r"\b(?:no|unknown|could not find|cannot find)\b(?: \w+){0,2} session|\bsession\b.{0,60}\bnot found", re.I)
# 이름으로 댄 모델 · 새 대화의 단계 · 이은 대화의 단계를 안 내줄 때의 말이 다 다르다
REFUSED = re.compile(rf"\bmodel\b.{{0,80}}(?:not available|not supported|unavailable|not enabled)|{SESSION_REFUSED}|{TIER_OFF}", re.I | re.S)
REASONS = agent_copilot.REASONS
AUTO = "auto"
WINDOW, SQUEEZE_AT_ENV = 272_000, "COPILOT_BACKGROUND_COMPACTION_THRESHOLD"      # 요약하는 때는 창의 몫으로만 받는다 — 창은 ``--context default`` 의 크기로 묶는다(더 작은 모델이면 그만큼 일찍 요약한다)
LISTED = re.compile(r'^ +- "([a-z0-9.-]+)"$', re.M)      # ``copilot help config`` 의 ``model`` 칸에 한 줄씩 서는 이름
BY_NAME = "그 밖에 이름을 대시는 모델(요금제에 따라 안 될 수 있습니다)"
UNTOLD = "이 PC 의 Copilot 이 고를 수 있는 단계를 지금 대 주지 않았습니다. 잠시 뒤 다시 적어 주시거나 모델 이름으로 골라 주세요"
HELP_S, ASKED_S = 30, 60      # 도움말을 기다리는 끝 · 한 번 받은 목록을 다시 쓰는 동안(초) — 말 하나를 풀며 여러 번 본다
UNLISTED = "이 PC 의 Copilot 이 고를 수 있는 모델을 대 주지 않았습니다. 모델 이름을 통째로 적어 주시면 그 이름으로 해 봅니다"


def ready() -> None:
    agent_copilot.company_account()


def opening(_copied: bool) -> str:
    return f"{seat(table(CLI_CLAUDE, 'deep'))}\n---\n\n"      # 하위 에이전트에 대는 이름은 Copilot 에서도 claude 줄의 모델 가문이다


def talk(cli: Cli, session: str, new: bool, look: bool, source: str, _cwd: pathlib.Path) -> Line:
    """복제해 둔 대화(``copied``)는 새 번호를 잇는 것으로 연다."""
    return Line([str(cli.path), *TL.base_args(KIND), *(LOOK if look else ())],
                ["--no-auto-update", "--context", "default", *(["--session-id", session] if new and not source else TL.resumed_args(KIND, session))])


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    return agent_copilot.attached(pictures)


def judge(cli: Cli, _guide: pathlib.Path) -> Line:
    return Line([str(cli.path), *TL.BASE[KIND], *JUDGE], [])


def judge_head(guide: pathlib.Path) -> str:
    return f"{guide.read_text(encoding='utf-8')}\n---\n\n"


def copied(source: str) -> str:
    """명령줄에는 복제하는 깃발이 없어 먼저 복제해 두고 그 번호를 잇는다."""
    return agent_copilot_server.fork(source)


def at_desk(session: str) -> list[str]:
    return TL.resumed_args(KIND, session)


def env(given: dict[str, str]) -> dict[str, str]:
    return {**{k: v for k, v in given.items() if k.upper() not in B.TOKENS}, SQUEEZE_AT_ENV: f"{B.CONTEXT_MOST / WINDOW:.3f}"}


def over(session: str, given: dict[str, str]) -> None:
    """맺은 대화라고 알릴 곳이 없다 — 회사 프록시를 안 지난다."""


def squeeze(session: str, model: list[str], _cwd: pathlib.Path, env: dict[str, str]) -> None:
    agent_copilot_server.squeeze(session, env, model[model.index("--model") + 1] if model else "")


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


def model_of(session: str) -> str:
    """그 대화가 지금 쓰는 모델이나 단계 — 다른 것으로 바꾸면 Copilot 이 대화에 적어 둔 것을 갈아 버려, 돌아갈 이름을 바꾸기 앞에 읽는다."""
    path, model, tier = record(session), "", ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if path else ():
        if '"session.' in line[:60]:
            try:
                data = json.loads(line).get("data") or {}
            except ValueError:
                continue
            model, tier = data.get("newModel") or data.get("selectedModel") or model, data.get("autoTier") or tier
    if model != AUTO:
        return model
    try:
        return next((t["fusionTier"] for t in _tiers() if t.get("id") == tier and t.get("fusionTier")), AUTO)
    except B.Failed:
        return AUTO


def pick(want: str, now: str) -> str:
    """단계는 Copilot 이 이 계정에 연 것만, 모델은 Copilot 이 대는 이름 가운데 그 가문의 가장 새것 — 없으면 까닭을 든 Failed. 이름이 있어도 요금제가 막았나는 띄워 봐야 안다."""
    if want in (BETTER, LIGHTER):
        rank = list(TIERS)                            # 높은 것부터
        at = rank.index(now) if now in rank else None
        there = rank[:at] if want == BETTER else rank[-1:] if at is None else rank[at + 1:]
        best = next((t for t in there if t in _open_tiers()), "")
        if not best:
            raise B.Failed((TOP if want == BETTER else BOTTOM).format(app=NAME))
        return best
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


def offers() -> list[str]:
    """Copilot 이 계정의 목록을 안 내면 이름은 도움말의 것이라, 되는 것처럼 늘어놓지 않는다."""
    try:
        return [*_open_tiers(), *(_listed() or [BY_NAME])]
    except B.Failed:
        return [BY_NAME]


def _asked() -> dict[str, Any]:
    return _asked_at(int(time.time() // ASKED_S))


@functools.lru_cache(maxsize=1)
def _asked_at(_when: int) -> dict[str, Any]:
    try:
        return agent_copilot_server.ask("models.list", {})
    except B.Failed as e:
        raise B.Failed(UNTOLD, e.detail) from None


def _tiers() -> list[dict[str, Any]]:
    return (_asked().get("auto") or {}).get("tiers") or []


def _open_tiers() -> list[str]:
    return [t["fusionTier"] for t in _tiers() if t.get("fusionTier") in TIERS and (t.get("status") or {}).get("enabled")]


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


class Reader:
    def __init__(self, pictured: bool = False) -> None:
        self._said, self._wrong, self._unseen = "", "", pictured

    def heard(self, e: dict[str, Any]) -> Heard:
        """사건 하나 — 마지막 말이 답이고, 그 앞의 말은 하는 동안의 혼잣말이다. 하위 에이전트의 것(``agentId``)은 지나친다."""
        data = e.get("data") if isinstance(e.get("data"), dict) else {}
        if e.get("agentId"):
            return Heard()
        self._unseen = self._unseen and not agent_copilot.showed(e)
        if e.get("type") == "session.error":
            self._wrong = str(data.get("message") or data.get("errorType") or "session.error")
        if e.get("type") == "tool.execution_start":
            return Heard(doing=stage(str(data.get("toolName") or ""), data.get("arguments")), said=self._said)
        if e.get("type") == "assistant.message" and str(data.get("content") or "").strip():
            self._said, self._wrong = data["content"], ""
        return Heard()

    def ended(self, code: int) -> Heard:
        if code or self._wrong:
            return Heard(failed=self._wrong or f"종료 값 {code}")
        return Heard(answer=f"{self._said}\n\n({agent_copilot.NOT_SEEN})" if self._unseen else self._said)
