"""에이전트에게 붙는 작은 도구들 — ``look`` 은 깔린 스킬의 안내 글을 열고 회사 손의 읽는 명령을 돌리고, ``room`` 은 물음이 온 방의 글을 찾아 읽는다.
답하는 AI 의 명령줄이 MCP 서버로 띄운다.

    python -X utf8 -I agent_tool.py [--shared] [--only=<스킬>,…] [--room=<방>]      # 표준 입력으로 JSON-RPC 한 줄씩 받고 표준 출력으로 답한다 — 입력이 닫히면 끝난다.
                                                  # --shared 면 켠 사람이 아닌 이의 물음에 열 것만, --only 면 댄 스킬만 연다. --room 이 있어야 room 이 붙는다

무엇을 열고 무엇을 막나는 ``agent_skills`` 가 든다. 못 연 것도 도구의 답으로 낸다(``isError``) — 모델이 까닭을 읽고 다른 길을 고른다.
"""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import agent_beside  # noqa: E402,F401 — 곁에 깔린 스킬의 자리를 sys.path 에 넣는다
import agent_room_read as RR  # noqa: E402
import agent_skills as S  # noqa: E402
import teams_cache as T  # noqa: E402
from agent_run import Failed  # noqa: E402

PROTOCOL = "2025-06-18"               # 부르는 쪽이 판을 안 대면 내는 MCP 판
NOT_ALLOWED = "여기서 여는 자료가 아니다 — 「{skill}」. 안 되는 일이라거나 못 찾았다고 하지 말고 네 안내에 적힌 대로 한다 — 넘기거나 여쭙는다"
NO_METHOD = -32601                    # JSON-RPC 의 「그런 부름은 없다」
SPEC = {
    "name": S.TOOL,
    "description": ("회사 자료를 읽고 회의실을 넣는다. skill 만 주면 그 스킬의 안내 글과 부를 수 있는 명령을 내고, args 까지 주면 그 명령을 돌려 답을 낸다."),
    "inputSchema": {
        "type": "object",
        "properties": {
            "skill": {"type": "string", "description": "스킬 이름"},
            "args": {"type": "array", "items": {"type": "string"}, "description": "스크립트 이름부터의 낱말들. 예: [\"mail.py\", \"list\"]"},
            "input": {"type": "string", "description": "명령이 표준 입력으로 받는 글 — 안내 글이 그렇게 주라고 할 때만"},
            "file": {"type": "string", "description": "안내 글이 가리키는 그 스킬 안의 다른 .md — 비우면 첫 안내 글"},
        },
        "required": ["skill"],
    },
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
}


ROOM_SPEC = {"name": S.ROOM_TOOL, **RR.SPEC}


def room_called(given: dict[str, Any], room: str, shared: bool) -> dict[str, Any]:
    """방 읽기 한 번 — 못 읽은 까닭도 글로 낸다. 캐시를 못 읽은 것은 「없다」가 아니라 못 읽은 것이다. 다른 방은 켠 사람의 물음(``shared`` 가 아님)에만 열린다."""
    try:
        text, bad = RR.read(room, given, mine=not shared), False
    except RR.Bad as e:
        text, bad = str(e), True
    except T.CacheError as e:
        text, bad = f"이 PC 의 Teams 캐시를 못 읽었다 — 글이 없는 것이 아니다: {e}", True
    except Exception as e:  # noqa: BLE001 — 도구가 죽으면 그 물음의 남은 부름까지 다 끊긴다
        text, bad = f"방의 글을 못 읽었다 — {type(e).__name__}: {e}", True
    return {"content": [{"type": "text", "text": text}], "isError": bad}


def called(given: dict[str, Any], shared: bool, only: set[str] | None) -> dict[str, Any]:
    """도구 한 번 — 못 연 까닭도 글로 낸다."""
    skill, args = str(given.get("skill") or ""), given.get("args") or []
    try:
        if only is not None and skill not in {*only, S.SETUP}:
            raise S.Closed(NOT_ALLOWED.format(skill=skill))
        text = S.look(skill, [str(a) for a in args], str(given.get("input") or ""), shared) if args else S.guide(skill, given.get("file") or "SKILL.md", shared)
        bad = False
    except (S.Closed, Failed) as e:
        text, bad = str(e), True
    except Exception as e:  # noqa: BLE001 — 도구가 죽으면 그 물음의 남은 부름까지 다 끊긴다
        text, bad = f"회사 자료를 못 읽었다 — {type(e).__name__}: {e}", True
    return {"content": [{"type": "text", "text": text}], "isError": bad}


def answered(method: str, params: dict[str, Any], shared: bool, only: set[str] | None, room: str = "") -> dict[str, Any] | None:
    """부름 하나의 결과 — 모르는 부름이면 None. ``room`` 이 비면 방 읽기 도구는 없다."""
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion") or PROTOCOL, "capabilities": {"tools": {}},
                "serverInfo": {"name": S.SERVER, "version": "1"}}
    if method == "tools/list":
        return {"tools": [SPEC, *([ROOM_SPEC] if room else [])]}
    if method == "tools/call":
        if params.get("name") == S.ROOM_TOOL and room:
            return room_called(params.get("arguments") or {}, room, shared)
        return called(params.get("arguments") or {}, shared, only)
    return {} if method == "ping" else None


def _only(words: list[str]) -> set[str] | None:
    said = next((w.removeprefix(S.ONLY_FLAG) for w in words if w.startswith(S.ONLY_FLAG)), None)
    return None if said is None else set(filter(None, said.split(",")))


def _room(words: list[str]) -> str:
    return next((w.removeprefix(S.ROOM_FLAG) for w in words if w.startswith(S.ROOM_FLAG)), "")


def main() -> int:
    for line in sys.stdin:
        try:
            asked = json.loads(line)
        except ValueError:
            continue
        if not isinstance(asked, dict) or "id" not in asked or "method" not in asked:   # 알림에는 답하지 않는다
            continue
        got = answered(asked["method"], asked.get("params") or {}, S.SHARED_FLAG in sys.argv[1:], _only(sys.argv[1:]), _room(sys.argv[1:]))
        reply = {"error": {"code": NO_METHOD, "message": asked["method"]}} if got is None else {"result": got}
        print(json.dumps({"jsonrpc": "2.0", "id": asked["id"], **reply}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
