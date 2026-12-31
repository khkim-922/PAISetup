"""문서에서 바꿀 것마다 어느 인자로 받고 ``--help`` 에 뭐라고 보이나를 정하고, 명령줄과 --ops 파일을 바꿀 것 한 벌로 푼다.

--ops 의 바꿀 것이 어느 앱의 것이고 무엇과 함께 오나는 형제 스킬 drm-office-read 의 표(``putback.json``)에서 읽는다. 제 깃발이 있는 바꿀 것의 도움말만 ``EDIT_CHANGES`` 가
손으로 든다."""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

from ecm_base import ArgsError, PUT_BACK_OPS
from ecm_change import Changes
from ecm_args import ARGS
import ep_command


@dataclass(frozen=True)
class Change:
    """편집 패스의 바꿀 것 하나."""
    flags: tuple[str, ...]   # ARGS 의 열쇠들
    word: str
    unmeasured: tuple[str, ...] = ()   # 받되 어느 PC 에서도 안 잰 앱 — --help 가 「회사에서 안 쟀다」를 낸다


def alone_word(*ops: str) -> str:
    """--help 의 「홀로만 준다」 — 바꿀 것 ``ops`` 가 입히는 손의 같은 손 칸(``hand``)을 쓰는 다른 바꿀 것과 함께 올 수 있나. 입구는 손이 다른 바꿀 것을 한
    부름에 함께 오면 거절하므로, 손이 같은 것만 함께 온다 — 그 표(``putback.json`` 의 ``ops``)에서 읽는다. 함께 오는 것이 없으면 「홀로만 준다」."""
    hands = {r["hand"] for r in PUT_BACK_OPS if r["op"] in ops}
    mates = sorted({r["op"] for r in PUT_BACK_OPS if r["hand"] in hands and r["op"] not in ops})
    return "홀로만 준다" if not mates else f"{' · '.join(mates)} 와만 함께 준다"


# --ops 의 바꿀 것(위 칸 열쇠 밖)이 함께 올 수 있는 것 — 인자 도움말과 바꿀 것 표가 함께 쓴다
JSON_OPS_ALONE = alone_word(*(r['op'] for r in PUT_BACK_OPS if r['keys'][0] not in Changes().ops()))

EDIT_CHANGES = {
    "replace": Change(("replace", "replace_file"),
                      "글 일부 — 문서 글자에 꼭 한 번 나오는 조각만(한 문단 · 한 칸 안, 빈칸 수는 너그럽게). 조각이 길거나 따옴표가 들면 UTF-8 "
                      "파일 둘로. 바꾼 글은 그 자리의 서식을 따른다. 엑셀은 수식 칸을 안 고친다", unmeasured=("Word",)),
    "insert": Change(("insert_from", "after"),
                     "끼워 넣기 — 평문 파일의 장(파워포인트) · 시트(엑셀)를 --after 의 뒤(0 은 맨 앞 · 안 주면 끝)에, 본문(워드)을 끝에 "
                     "옮긴다. 옮긴 장은 받는 덱의 디자인을 따른다", unmeasured=("Word",)),
    "rebuild": Change(("rebuild_from", "drop_pivots", "drop_design"),
                      "갈아 끼우기 — 평문 파일 하나의 시트(엑셀 · 시트 사이 수식과 이름은 이 문서 안을 가리킨다) · 장(파워포인트 · "
                      f"받는 덱의 마스터와 장 크기를 입는다) · 본문(워드)으로 옛 내용을 통째로 바꾼다. {alone_word('rebuild')} · 멈추면 저장하지 않는다. "
                      "엑셀에 피벗이 있으면 --drop-pivots 없이, 차트 · 표 · 그림 · 도형 · 메모 · 입력 규칙 · 조건부 서식이 있으면 --drop-design 없이는 "
                      "멈춘다 — 둘 다 손이 잃을 것을 대며 멈춘 뒤, 사람이 잃어도 된다고 답했을 때만 준다",
                      unmeasured=("Word",)),
    "sheets": Change(("sheets_from",),
                     "시트 갈아 끼우기 — 평문 통합 문서의 시트마다 이름이 같은 시트의 내용만 바꾼다. 피벗 · 다른 시트의 수식은 남고, 그 "
                     "시트를 원본으로 쓰는 피벗은 같은 열 · 새 끝 행까지 다시 걸어 새로 고친다(다른 시트 수식의 범위는 안 넓힌다). 피벗이 "
                     "이웃 칸을 덮거나 오류 칸이 새로 나면 옛 판으로 되돌린다. 그 시트에 메모 · 입력 규칙 · 조건부 서식이 있으면 --drop-design "
                     f"없이는 멈춘다. {alone_word('sheets')}"),
    "--ops": Change(("ops",),
                    "입히는 손의 바꿀 것 하나를 ops JSON 개체(UTF-8 파일)로 — 자리를 골라 그 자리만 고치고, 못 할 것은 손대기 전에 거절하고, 같은 부름을 "
                    "두 번 받아도 한 번만 든다. 앱마다 받는 것은 아래 줄, 값의 꼴 · 다시 부름 · 못 고칠 까닭은 drm-office-read scripts/ 의 "
                    f"그 파일 머리. {JSON_OPS_ALONE}", unmeasured=("Word",)),
}
EDIT_CHANGE_ARGS = tuple(a for c in EDIT_CHANGES.values() for a in c.flags)
APP_WORD = {"Word": "워드", "Excel": "엑셀", "PPT": "파워포인트"}   # --help 가 앱 이름을 사람 말로 낼 때


@dataclass(frozen=True)
class TableOp:
    """--ops 로 주는 바꿀 것의 한 앱 — 입히는 손의 바꿀 것 표(drm-office-read 값 파일 ``putback.json`` 의 ``ops``)의 줄에서 뽑는다. --help 가
    앱마다 한 줄로 낸다."""
    op: str     # ops JSON 의 열쇠
    app: str    # 받는 앱 — Word · Excel · PPT
    head: str   # 값의 꼴 · 다시 부름 · 못 고칠 까닭을 머리에 든 그 손의 파일(drm-office-read scripts/ 아래)
    word: str   # 무엇을 하나


# 바꿀 것 표의 줄 가운데 제 깃발이 없는 것(``Changes().ops()`` 의 열쇠가 아닌 것)만 --ops 로 준다 — 표의 차례 · 앱마다 한 줄
TABLE_OPS = tuple(TableOp(row["op"], app, row["files"][0], row["word"]) for row in PUT_BACK_OPS
                  if row["keys"][0] not in Changes().ops() for app in row["apps"])
# --ops 의 꼴을 이르는 말 — 깃발의 말 · 잘못 준 파일의 말
OPS_HEAD_WORD = "열쇠가 바꿀 것이고 값의 꼴은 drm-office-read scripts/ 의 그 파일 머리다(편집 명령의 --help 「--ops 의 바꿀 것」)"


def table_ops_lines() -> list[str]:
    """--help 의 「--ops 의 바꿀 것」 — 앱마다 바꿀 것 · 그 꼴을 든 파일 · 무엇을 하나."""
    lines = ["  --ops 의 바꿀 것 — 앱마다 「열쇠(꼴을 머리에 든 파일)」"]
    for app in dict.fromkeys(t.app for t in TABLE_OPS):
        lines.append(f"    {APP_WORD.get(app, app)}")
        lines += [f"      {t.op}({t.head}) {t.word}" for t in TABLE_OPS if t.app == app]
    return lines


def change_forms(change: "Change") -> str:
    """바꿀 것 하나의 깃발들과 받는 값 — ``ARGS`` 의 꼴에서 읽는다. 여러 번 줄 수 있으면 「…」."""
    forms = []
    for (flag, *_), kw in (ARGS[a] for a in change.flags):
        value = kw.get("metavar") or ()
        forms.append(" ".join([flag, *(f"<{v}>" for v in ((value,) if isinstance(value, str) else value))])
                     + (" …" if kw.get("action") == "append" else ""))
    return " · ".join(forms)


def changes_map() -> str:
    """편집 명령의 --help 끝 — 바꿀 것마다 깃발과 하는 일, --ops 의 바꿀 것, 안 잰 앱."""
    lines = ["바꿀 것 — 「…」 는 여러 번 줄 수 있다"]
    for key, c in EDIT_CHANGES.items():
        lines += [f"  {key}: {change_forms(c)}", f"      {c.word}"]
    return "\n".join([*lines, *table_ops_lines(), *([f"⚠ {unmeasured_word()}"] if unmeasured_word() else [])])


def unmeasured_word() -> str:
    """안 잰 앱의 바꿀 것을 한 줄로 — 표의 unmeasured 칸에서 짓는다(--ops 줄은 그 앱의 --ops 바꿀 것을 다 낸다). 없으면 빈 글자. 편집
    명령의 --help 가 낸다."""
    by_app: dict[str, list[str]] = {}
    for key, c in EDIT_CHANGES.items():
        for app in c.unmeasured:
            keys = [t.op for t in TABLE_OPS if t.app == app] if c.flags == ("ops",) else [key]
            by_app.setdefault(app, []).extend(keys)
    return " · ".join(
        f"{APP_WORD.get(app, app)} 문서의 바꿀 것({' · '.join(keys)})은 회사에서 안 쟀다 — 고치다 멈추면 문서는 서버에 잠긴 채 남아 사람이 "
        "cancel-edit 로 풀어야 한다(창에 저장된 고침은 버려진다). 고치기 전에 사람에게 이 말을 한다" for app, keys in by_app.items())


def changes_of(args) -> Changes:
    """명령줄의 바꿀 것 → ``Changes``. 조각 파일은 ``ep_command.text_file`` 로 읽는다 — UTF-8 · 앞의 BOM 과 끝 줄바꿈은 걷는다(파워셸이
    붙인 BOM 이 새 판의 글에 안 보이는 글자로 실리지 않게). 없거나 UTF-8 이 아니면 ``ArgsError``."""
    def read(name: str) -> str:
        try:
            return ep_command.text_file(name, "--replace-file 의 파일")
        except ep_command.Stop as exc:
            raise ArgsError(str(exc)) from exc

    pairs = [(old, new) for old, new in args.replace or ()]
    for old_file, new_file in args.replace_file or ():
        pairs.append((read(old_file), read(new_file)))
    changes = Changes(tuple(pairs), tuple(pathlib.Path(p) for p in args.insert_from or ()), args.after,
                   pathlib.Path(args.rebuild_from) if args.rebuild_from else None, bool(args.drop_pivots),
                   pathlib.Path(args.sheets_from) if args.sheets_from else None, json_ops_of(args.ops) if args.ops else None,
                   drop_design=bool(args.drop_design))
    if changes.empty() and (changes.after is not None or changes.drop_pivots or changes.drop_design):
        raise ArgsError(f"바꿀 것({change_flags_word()}) 없이 --after · --drop-pivots · --drop-design 만 줬다 — 자리와 답일 뿐 바꿀 것이 아니다. "
                        "아무것도 안 했다(잠그지도 않았다)")
    return changes


def change_flags_word() -> str:
    """바꿀 것의 깃발들 — --after 는 자리, --drop-pivots · --drop-design 은 갈아 끼우기에 붙는 답일 뿐 바꿀 것이 아니라 뺀다."""
    return " · ".join(ARGS[key][0][0] for key in EDIT_CHANGE_ARGS if key not in ("after", "drop_pivots", "drop_design"))


def json_ops_of(name: str) -> dict:
    """``--ops`` 의 파일 → 입히는 손의 ops 개체. UTF-8 JSON 개체 하나여야 하고, 다른 깃발이 드는 열쇠(``Changes().ops()`` 의
    열쇠)는 안 받는다. 바꿀 것이 하나도 없는 개체도 안 받는다 — 편집 열기가 잠그기만 하고 끝난다. 무엇이 어느 앱의 바꿀 것인가 · 값의 꼴은 입히는 손이 가린다. 못 쓸
    파일이면 ``ArgsError``."""
    try:
        got = json.loads(ep_command.text_file(name, "--ops 의 파일"))
    except ep_command.Stop as exc:
        raise ArgsError(str(exc)) from exc
    except json.JSONDecodeError as exc:
        raise ArgsError(f"--ops 의 파일이 JSON 이 아니다: {exc}") from exc
    if not isinstance(got, dict):
        raise ArgsError(f"--ops 의 파일은 JSON 개체 하나다 — {OPS_HEAD_WORD}")
    if all(value in (None, "", [], {}) for value in got.values()):
        raise ArgsError(f"--ops 의 파일에 바꿀 것이 없다(빈 개체이거나 값이 다 비었다) — 아무것도 안 했다(잠그지도 않았다). {OPS_HEAD_WORD}")
    flagged = sorted(set(got) & set(Changes().ops()))
    if flagged:
        raise ArgsError(f"--ops 에 {' · '.join(flagged)} 를 넣지 않는다 — 그 바꿀 것은 제 깃발(--replace · --insert-from · --rebuild-from · "
                        "--sheets-from)로 준다")
    return got
