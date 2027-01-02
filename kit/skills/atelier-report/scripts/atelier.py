"""아뜰리에로 보고를 짓고 · 고치고 · 받고 · 화면에 열고 · 지우는 명령마다의 차례를 이끌고, 진행 줄 · 받은 판의 경로 · 메일로 보내는 명령 · 「다음:」 줄의 말을 짓는다 — 서버를 부르는 것은 `door`, 사람 말을 이름과 번호로 가리는 것은
`resolve` 다.

    python -X utf8 -I atelier.py <command> …   # 명령과 인자는 --help(`parser` 가 원본)

내는 것 — 사람이 읽을 글줄을 표준 출력에, 끝 줄은 늘 「다음: …」. 받은 판은 ``HTML:`` · ``화면:`` 줄, 장표 판은 ``PDF:`` 줄도. 종료 값은
``stop.py`` 머리말.
"""

from __future__ import annotations

import argparse
import pathlib
from typing import NamedTuple
import sys
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))   # -I 로 돌면 이 폴더가 sys.path 에 없다 — 곁의 손가락을 싣는다

import door as doors  # noqa: E402
import local  # noqa: E402
import locked  # noqa: E402
import resolve  # noqa: E402
import screen  # noqa: E402
import source  # noqa: E402
import swap  # noqa: E402
from stop import EXIT_CONFIG, EXIT_FAIL, EXIT_OK, Stop  # noqa: E402

NO_OPEN = "--no-open"             # 판이 서도 고치기 화면을 안 띄운다 — 보는 사람이 없거나 바로 이어 고칠 판이라 끝 판만 띄울 때
# 명령 줄에 싣는 제목에서 비슷한 꼴로 바꾸는 따옴표 — PowerShell 은 굽은 홑따옴표에서도 글을 닫고, 겹따옴표는 프로그램에 넘기다 흘린다
SHELL_QUOTES = str.maketrans({**dict.fromkeys("'‘’‚‛", "′"), '"': "″"})
SHARE_ALL, SHARE_ME = "all", "me"   # 문서를 누가 보나 — 화면의 「모두에게」 · 「나만」
SAME_SHOWN = 5                     # 지난 글과 같은 꼴이라는 까닭으로 대는 같은 줄의 수 — 화면과 같다
NOTE_LINE = 90                     # 판 줄이 고친 말에서 싣는 글자 수 — 한 줄에 서게
PAGE_WORDS = {resolve.PAGE_ASKED: "", resolve.PAGE_BY_ADVICE: "(추천이 골랐다)", resolve.PAGE_FALLBACK: "(추천이 지면을 안 짚었다)",
              resolve.PAGE_NAMED: "(디자인을 짚어 추천을 안 받았다 — 웹페이지로)"}


def main(argv=None) -> int:
    """명령 하나를 풀어 그 손을 부르고, 멈추면 「못 했다:」 · 「다음:」 두 줄과 그 종료 값을 낸다."""
    args = parser().parse_args(argv)
    try:
        door = doors.from_env(getattr(args, "model", ""), getattr(args, "context", ""), getattr(args, "effort", ""))
        if getattr(args, "within", None):
            door.within(args.within)
        args.fn(args, door)
    except Stop as exc:
        print(f"못 했다: {exc}")
        print(f"다음: {exc.next_step}")
        return exc.code
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """명령마다의 인자 표."""
    p = argparse.ArgumentParser(prog="atelier.py", description="사내 아뜰리에로 보고를 짓고 고친다 — 머리말이 계약이다")
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("designs", help="디자인 목록 — slug · 어울림 · 설명 한 줄씩")
    q.set_defaults(fn=cmd_designs)
    q = sub.add_parser("docs", help="내 문서함 — 문서를 주면 그 문서의 판 줄")
    q.set_defaults(fn=cmd_docs)
    q.add_argument("doc", nargs="?", default="", help="판 줄을 볼 문서 이름")
    q = sub.add_parser("about", help="맡기기 전 안내 — 짓기 전에 고르는 것(형태 · 원문구조 · 공개 · 세부 · 모델)의 뜻과 인자(모델 없음)")
    q.set_defaults(fn=cmd_about)
    q.add_argument("--source-file", default="", help="지을 원문 — 주면 같은 꼴의 지난 글에 남긴 말도 찾아 낸다")
    add_like(q)
    q = sub.add_parser("features", help="아뜰리에가 하는 일 전부 — 말로 시키면 되는 것과 화면에서 하는 것(모델 없음)")
    q.set_defaults(fn=cmd_features)
    q = sub.add_parser("make", help="새 문서를 짓는다 — 추천 또는 짚은 디자인 → 설계 → 렌더 → 자체 점검 → 받기")
    q.set_defaults(fn=cmd_make)
    origin = q.add_mutually_exclusive_group(required=True)
    origin.add_argument("--source-file",
                        help="보고 글(UTF-8) — 그림은 ![캡션](경로) 줄로 그 자리에 적는다. .html 이면 갈아입히기(옷만 새 디자인으로)")
    origin.add_argument("--from-doc", help="이 서버의 문서 — 그 판을 원문으로 새 문서를 다시 짓는다(디자인만 바꾸기 · 갈아입히기)")
    q.add_argument("--from-version", type=int, default=None, metavar="N",
                   help="--from-doc 의 판 번호(docs <문서> 의 판 줄) — 안 주면 최신")
    q.add_argument("--design", default="", help="디자인 slug(designs 의 첫 칸) — 안 주면 서버의 추천이 고른다")
    q.add_argument("--mode", default=resolve.DEFAULT_MODE, choices=(*resolve.ADVICE_PAGE.values(), resolve.AUTO_MODE),
                   help="지면의 형태 — 뜻은 about 이 낸다. auto 는 추천이 고른 지면")
    q.add_argument("--dial", default="", help="원문구조 — 원문을 얼마나 바꿔도 되나. 사람이 말했을 때만 준다 — 안 주면 디자인을 안 짚은 판에만 추천이 글을 보고 정하고, 디자인을 짚은 판에는 지면마다 서는 단이 적용된다. 단의 이름과 뜻은 about 이 낸다")
    q.add_argument("--extra", default="", help="사람이 한 말 — 누가 볼 글인가 · 어디에 쓰나 · 어떻게 정리하나. 추천과 짓기가 함께 읽는다")
    q.add_argument("--attach", action="append", default=[], metavar="파일",
                   help="원문 첨부(엑셀 · PPT · PDF · 그림) — 여럿이면 되풀이한다. 잠긴(DRM) 문서는 이 PC 의 오피스로 읽어 글과 그림만 보낸다")
    q.add_argument("--no-emoji", action="store_true", help="이모지표현을 끈다 — 뜻은 about 이 낸다")
    q.add_argument("--no-motion", action="store_true", help="움직임을 끈다 — 뜻은 about 이 낸다")
    q.add_argument("--safe-mode", action="store_true", help="세이프모드로 짓는다(문서형태만) — 뜻은 about 이 낸다")
    q.add_argument("--share", default=SHARE_ALL, choices=(SHARE_ALL, SHARE_ME),
                   help="지은 문서를 누가 보나 — all 모두에게(동료의 문서함에도 선다) · me 나만(관리자에게는 보인다)")
    add_like(q)
    q.add_argument("--without", action="append", default=[], metavar="열쇠",
                   help="지난번부터 이어 온 말 가운데 이번에 뺄 것 — about 이 낸 줄의 첫 칸. 여럿이면 되풀이한다")
    q.add_argument("--apart", action="store_true", help="서버가 같은 꼴로 짚은 지난 글과 다른 글이다 — 남긴 말을 안 싣는다")
    add_model(q)
    add_no_open(q)
    add_within(q)
    q = sub.add_parser("keep", help="「다음에도 이렇게」 — 그 문서에서 한 말을 같은 꼴의 다음 글에도 서게 남긴다(모델 없음)")
    q.set_defaults(fn=cmd_keep)
    q.add_argument("doc", help="그 말을 한 문서 이름")
    q.add_argument("text", help="남길 말 한 줄 — 다음 글을 지을 때마다 아뜰리에에 함께 간다")
    q = sub.add_parser("fix", help="다시 짓지 않고 다음 판을 낸다 — 글자 직접 고치기 · 그림 손질(모델 없음) · 말로 고치기")
    q.set_defaults(fn=cmd_fix)
    q.add_argument("doc", help="고칠 문서 이름")
    q.add_argument("--swap", nargs="+", action="append", default=[], metavar=("옛글", "새글 [몇째]"),
                   help="글자 직접 고치기 — 지면에 보이는 옛 글(한 문단 · 한 칸 안)을 새 글로. 짝마다 되풀이하고 한 번에 모아 준다. "
                        "새 글의 빈 줄은 문단을 나누고 홑 줄바꿈은 문단 안 줄바꿈이다. "
                        "같은 글이 여러 곳이면 몇째를 수로 붙인다(1 부터)")
    q.add_argument("--swap-file", nargs="+", action="append", default=[], metavar=("옛파일", "새파일 [몇째]"), help="길거나 여러 줄인 짝 — UTF-8 글 파일로")
    q.add_argument("--drop", nargs="+", action="append", default=[], metavar=("뺄글", "몇째"),
                   help="글자 빼기 — 지면에 보이는 글(한 문단 · 한 칸 안). 문단의 글 전부면 문단이 빠지고, 표 칸이면 칸은 남는다")
    q.add_argument("--figure", action="append", default=[], metavar="N:손질",
                   help="그림 손질 — 2:width=600 · 2:width=150%% · 2:height=300 · 2:remove · 2:after=<그 블록에만 든 글자>. "
                        "한 그림은 쉼표로 묶고(after 는 맨 끝), 그림마다 되풀이한다")
    q.add_argument("--ask", default="", help="고칠 것을 말로 — 디자인 · 배치 · 지면 짜임, 원문이 바뀐 것 · 표 · 그림을 넣고 빼는 것. "
                                              "바뀐 원문 · 그림은 --attach 로 함께 싣는다")
    q.add_argument("--attach", action="append", default=[], metavar="파일[@after=글자]",
                   help="--ask 에 실을 바뀐 원문(글 · 엑셀 · PPT · PDF)이나 그림 — 여럿이면 되풀이한다. 그림은 파일@after=<그 판의 블록 하나에만 든 글자> "
                        "로 그 블록 뒤에 앉히고, 자리를 안 주면 서버가 정한다")
    add_model(q)
    add_no_open(q)
    add_within(q)
    q = sub.add_parser("autofix", help="알아서 고치기 — 행방 판정 → 지면 그림 → 고치기를 서버가 한 흐름으로 돌린다")
    q.set_defaults(fn=cmd_autofix)
    q.add_argument("doc", help="고칠 문서 이름")
    add_model(q)
    add_no_open(q)
    q = sub.add_parser("fetch", help="판 하나를 받는다 — 안 주면 최신")
    q.set_defaults(fn=cmd_fetch)
    q.add_argument("doc", help="문서 이름")
    q.add_argument("--version", type=int, default=None, help="받을 판 번호(docs <문서> 의 v 칸)")
    q.add_argument("--show", action="store_true", help="받은 HTML 을 이 PC 의 기본 브라우저로 띄워 사람이 바로 본다")
    q = sub.add_parser("open", help="아뜰리에 화면을 이 자격으로 연다 — 문서를 주면 그 고치기 화면")
    q.set_defaults(fn=cmd_open)
    q.add_argument("doc", nargs="?", default="", help="문서 이름 — 비우면 첫 화면")
    q = sub.add_parser("serve", help="이 PC 의 아뜰리에 서버를 띄운다 — 떠 있으면 그렇다고만")
    q.set_defaults(fn=cmd_serve)
    q = sub.add_parser("share", help="지은 문서를 나만 보게 내리거나 다시 모두에게 연다 — 지은 사람만 된다")
    q.set_defaults(fn=cmd_share)
    q.add_argument("doc", help="문서 이름")
    q.add_argument("who", choices=(SHARE_ALL, SHARE_ME), help="all 모두에게 · me 나만(관리자에게는 보인다)")
    q = sub.add_parser("discard", help="서버에서 문서를 지운다 — 열쇠 없이는 미리 보기와 열쇠만 낸다")
    q.set_defaults(fn=cmd_discard)
    q.add_argument("doc", help="문서 이름")
    q.add_argument("--key", default="", help="미리 보기가 낸 열쇠 — 사람이 「지워」 한 뒤에만 준다")
    return p


def add_model(q: argparse.ArgumentParser) -> None:
    """서버의 모델이 도는 명령에 그 모델을 짚는 깃발을 단다."""
    q.add_argument("--model", default="", metavar="이름",
                   help="아뜰리에가 쓸 모델 — 사람이 모델을 말했을 때만 준다. 이름과 결제되는 곳은 about 이 낸 목록 그대로다. 이 대화가 도는 모델과는 다른 것이고, "
                        "없는 이름이면 다른 모델로 대신 짓지 않고 멈춘다")
    window = q.add_mutually_exclusive_group()
    window.add_argument("--long", dest="context", action="store_const", const=doors.CONTEXT_LONG, default="",
                        help="긴 창(약 90만 토큰)으로 짓는다 — 창을 고르는 갈래(about 의 「창」 줄)에만 먹는다. 안 주면 모델마다 서버가 정한 창이다")
    window.add_argument("--no-long", dest="context", action="store_const", const=doors.CONTEXT_DEFAULT,
                        help="기본 창으로 짓는다 — 긴 창이 기본인 모델도 기본 창으로 간다")
    q.add_argument("--effort", default="", metavar="정도",
                   help="노력 정도(생각 깊이) — 사람이 말했을 때만 준다. 고를 값은 about 의 「노력」 줄이 댄다. 높을수록 지면이 늦게 선다. "
                        "모델이 그 값을 못 받으면 서버가 그 모델의 윗단으로 내린다")


def add_no_open(q: argparse.ArgumentParser) -> None:
    """판을 세우는 명령에 화면을 안 띄우는 깃발을 단다."""
    q.add_argument(NO_OPEN, action="store_true",
                   help="새 판의 고치기 화면을 브라우저로 안 띄운다 — 보는 사람이 없거나, 바로 autofix · fix 로 이어 고칠 때")


def add_within(q: argparse.ArgumentParser) -> None:
    """몇 분 도는 명령에 통틀어 기다릴 시한을 단다."""
    q.add_argument("--within", type=int, default=None, metavar="초",
                   help="통틀어 이만큼만 기다리고 못 지었으면 멈춘다 — 끝나기를 앞에서 기다리는 자리에서 준다. 안 주면 서버가 끝낼 때까지다")


def add_like(q: argparse.ArgumentParser) -> None:
    """지난 글을 사람이 짚는 깃발을 단다."""
    q.add_argument("--like", default="", metavar="문서",
                   help="사람이 짚은 지난 문서(「지난주 그 보고처럼」) — 원문이 안 닮았어도 그 글에 남긴 말을 쓴다")


def cmd_designs(args, door: doors.Door) -> None:
    """디자인 목록 손 — 서버의 디자인 줄을 slug · 어울림 · 설명 한 줄씩. 모델이 이 글로 디자인을 골라 설명은 안 자른다."""
    rows = door.designs()
    for d in rows:
        about = " ".join(str(d.get("description") or "").split())
        print(f"{d.get('slug')} — 어울림: {d.get('fits') or '-'} · {about}")
    print(f"다음: 사람 말에 맞는 slug 하나를 골라 make --design <slug> 로 짓는다 — 둘 이상이 맞으면 그 줄들을 사람에게 보이고 고르게 한다"
          f"(디자인 {len(rows)} 개)")


def cmd_docs(args, door: doors.Door) -> None:
    """문서함 손 — 문서를 안 주면 내가 지울 수 있는(내가 지은) 문서 줄, 주면 그 문서의 판 줄."""
    rows = door.docs()
    if args.doc:
        say_versions(resolve.doc_row(rows, args.doc))
        return
    own, others = resolve.mine(rows)
    for r in own:
        print(f"{r.get('id')} — {r.get('title') or '(제목 없음)'} · {r.get('design')} · {r.get('mode')} · "
              f"판 {len(r.get('versions') or [])} · {str(r.get('created') or '')[:16]}{' · 나만' if r.get('private') else ''}")
    print(f"다음: 문서 하나의 판 줄은 docs <문서> · 받기는 fetch <문서> [--version N]"
          f"(내 문서 {len(own)} 개 · 남의 문서 {others} 개는 안 싣는다)")


def say_versions(row: dict) -> None:
    """문서 하나의 판 줄 — 번호 · 시각 · 무엇을 고친 판인가(걷힌 판은 그렇다고)."""
    print(f"문서 {row.get('id')} — {row.get('title') or '(제목 없음)'} · {row.get('design')} · {row.get('mode')}"
          + (" · 나만" if row.get("private") else ""))
    for v in row.get("versions") or []:
        what = "걷혔다" if v.get("removed") else (v.get("note") or v.get("patch_note") or "지은 판")
        print(f"  v{v.get('n')} · {str(v.get('created') or '')[:16]} · {' '.join(str(what).split())[:NOTE_LINE]}")
    print(f"다음: 판 하나를 받으려면 fetch \"{row.get('id')}\" --version <N>")


def cmd_about(args, door: doors.Door) -> None:
    """맡기기 전 안내 손 — 짓기 전에 고르는 것 전부의 이름과 설명을 서버의 화면 글 그대로, 그것을 시키는 인자 · 결제되는 곳마다의 모델과 함께 낸다."""
    found = screen.features(door.screen())
    lost = screen.gone(found)
    for title, keys in screen.BEFORE_MAKING:
        print(f"{title}:")
        say_features([f for f in found if f.key in keys])
        if missing := [key for key in keys if key in lost]:
            print(f"  (화면에서 설명을 못 읽었다: {' · '.join(screen.HANDS[key] for key in missing)})")
    say_dial(door, found)
    say_models(door)
    if args.source_file or args.like:
        say_again(find_again(door, args.like, "", source.read_source(args.source_file) if args.source_file else None))
    print("다음: 줄인 판을 청받았으면 누가 줄일지부터 고른다(SKILL.md 「원문」). make 를 배경으로 띄우며 사람에게 한 번에 말한다 — "
          "누가 어떻게 받아 무엇으로 보는 글로 알고 짓나(지면을 가를 것을 모르면 띄우기 전에 묻는다) · 몇 분 걸린다 · 자체점검까지 해서 준다 · 알아서 고치기도 이어 돌릴까 · 원문구조는 디자인을 안 짚은 판에 추천이 글을 보고 정한다(디자인을 짚으면 지면마다 서는 단이 적용된다 · 사람이 단을 말했으면 --dial <열쇠>) · "
          "무슨 모델로 짓고 어디로 결제되나 · 위에 지난번처럼 줄이 섰으면 어느 글처럼 짓고 무슨 말이 함께 가나 · "
          "다 되면 아뜰리에의 고치기 화면이 저절로 뜨니 보고 거기서 고치면 된다 — 설명은 위 말 그대로")


def cmd_features(args, door: doors.Door) -> None:
    """기능 안내 손 — 아뜰리에 화면에 선 기능 전부를, 말로 시키면 이 스크립트가 하는 것과 화면에서만 하는 것으로 갈라 화면의 설명 그대로 낸다."""
    found = screen.features(door.screen())
    print("말로 시키면 여기서 하는 것:")
    say_features([f for f in found if f.key in screen.HANDS])
    print("아뜰리에 화면에서 하는 것(open 으로 연다):")
    say_features([f for f in found if f.key not in screen.HANDS])
    if lost := screen.gone(found):
        print(f"이 스킬은 아는데 지금 화면에 없는 칸: {' · '.join(lost)} — 아뜰리에가 걷었거나 이름을 바꿨다")
    print("다음: 사람이 물은 것에 맞는 줄만 골라 설명 그대로 말한다 — 위쪽은 말로 시키면 된다고, 아래쪽은 open 으로 화면을 띄워 드리겠다고")


def say_features(found: list[screen.Feature]) -> None:
    """화면의 기능 줄 — 이름 · 설명 · 시키는 명령(화면에서만 하는 것이면 명령이 없다)."""
    for f in found:
        hand = screen.HANDS.get(f.key)
        print(f"  {f.name}" + (f" — {f.tip}" if f.tip else "") + (f" → {hand}" if hand else ""))


def say_dial(door: doors.Door, found: list[screen.Feature]) -> None:
    """원문구조 줄 — 이름과 설명, 단마다의 뜻, 안 주면 누가 정하나(디자인을 짚어 추천이 안 도는 판은 지면마다 서는 단)."""
    label, tips, words = screen.dial_label(door.screen()), screen.dial_tips(door.script()), door.dial_words()
    print(" — ".join(filter(None, label)) if label else "원문구조 — 화면에서 설명을 못 읽었다")
    for key, name in words.items():
        print(f"  {name}(--dial {key}) — {tips.get(key) or '화면에서 설명을 못 읽었다'}")
    dial, names = door.status().get("dial") or {}, {f.key: f.name for f in found}
    unset = [(names.get(f"modes{screen.KEY_SEP}{body}", body), key) for body, key in (dial.get("defaults") or {}).items()]
    unset.append(("갈아입히기", dial.get("redress_default")))
    print("  안 주면 — 추천이 글을 보고 정한다. 디자인을 짚으면 추천이 안 돌아 " + " · ".join(f"{who} {words.get(key, key)}" for who, key in unset if key))


def say_models(door: doors.Door) -> None:
    """모델 줄 — 안 짚으면 무엇으로 짓고 어디로 결제되나, 짚을 수 있는 모델을 결제되는 곳마다. 안 짚은 모델을 지금 못 쓰면 그렇다고 한다."""
    status = door.status()
    rows = doors.choices(status, door.provider, door.pinned)
    model = door.asked or door.model or next((m for m, p in rows if p == door.provider), "")
    place = next((p for m, p in rows if m.casefold() == model.casefold() and (door.asked or p == door.provider)), "")
    print(f"짓는 모델 — 안 짚으면 {model or '갈래의 첫 모델'} · 결제되는 곳 {doors.label_of(status, place or door.provider)}"
          + ("" if place else " — 지금 이 PC 에서 못 쓴다(키가 없거나 서버에서 막혔다). 아래에서 사람이 고르게 한다"))
    print("  사람이 모델을 말했으면(이 대화의 모델과 다른 것이다) make --model <이름> — 결제되는 곳마다: "
          + (doors.models_by_place(status, rows) or "지금 쓸 수 있는 것이 없다"))
    print(f"  같은 이름이 여러 곳에 있으면 먼저 선 곳으로 간다 — 결제되는 곳을 정해 두려면 환경값 {doors.PROVIDER_ENV} 에 괄호 안 이름을 준다"
          + (f"(지금 {door.provider} 로 정해져 있다)" if door.pinned else ""))
    windows = [r for r in status.get("providers") or [] if r.get("context_choice")]
    if windows:
        print("  창 — " + " / ".join(f"{doors.label_of(status, r['id'])}({r['id']}): 안 주면 긴 창 {' · '.join(r.get('long_models') or []) or '없음'} · 나머지 기본 창"
                                    for r in windows)
              + " — 사람이 긴 창 · 기본 창을 말했으면 make · autofix · fix 에 --long · --no-long")
    for r in (r for r in status.get("providers") or [] if r.get("efforts")):
        given = " · ".join(f"{m} {e}" for m, e in (r.get("effort_defaults") or {}).items())
        print(f"  노력 — {doors.label_of(status, r['id'])}({r['id']}): {' · '.join(r['efforts'])} — 안 주면 {given or '모델 기본'}"
              " · 사람이 생각 깊이를 말했으면 --effort <값>")


def find_again(door: doors.Door, like: str, base: str, src: source.Source | None) -> dict:
    """같은 꼴의 지난 글 — 사람이 짚은 문서(``like``), 다시 짓는 판의 바탕 문서(``base``), 원문의 차례로 찾는다. 밖에서 온 완성 HTML 은 안
    찾는다(화면과 같다). 짚은 문서가 문서함에 없으면 `Stop` 이고, 못 찾아봤으면 그 말만 하고 빈 것으로 둔다 — 짓는 일을 막을 까닭이 아니다."""
    doc = resolve.doc_row(door.docs(), like)["id"] if like else base
    if not doc and (not src or src.redress):
        return {}
    try:
        found = door.again({"doc": doc} if doc else {"source": src.text})
        if like and not found.get("last"):
            print(f"문서 {like} 에서 이어 올 말이 없다 — 내가 지은 문서가 아니거나, 이 서버가 아직 「지난번처럼」을 모른다", flush=True)
        return found
    except Stop as exc:
        print(f"지난번에 남긴 말을 못 찾아봤다 — {exc}", flush=True)
        return {}


def say_again(found: dict) -> None:
    """지난번처럼 줄 — 어느 글과 왜 같은 꼴인가 · 함께 갈 남긴 말(열쇠와 글) · 그 글에서만 한 말 · 지난번 디자인. 없으면 아무 말도 안 한다."""
    last = found.get("last")
    if not last:
        return
    same = found.get("same") or []
    print(f"지난번처럼 — 「{last['title']}」(문서 {last['doc']}) 글과 같은 꼴이다"
          + (f" · 같은 줄 {len(same)}곳: {' · '.join(same[:SAME_SHOWN])}" if same else ""))
    for word in found.get("words") or []:
        print(f"  {word['id']} · {word['text']} — 남긴 말이라 함께 간다(이번에 빼려면 make --without {word['id']})")
    for said in found.get("said") or []:
        print(f"  지난 글에서만 한 말(안 간다) · {said}")
    if last.get("design"):
        print(f"  지난번 디자인 · {last['design']} — 사람이 같은 디자인을 바라면 make --design {last['design']}")
    print("  다른 글이면 make --apart · 안 가는 말을 늘 지키려면 " + f'keep "{last["doc"]}" "<그 말>"')


def cmd_keep(args, door: doors.Door) -> None:
    """남기기 손 — 그 문서에서 한 말을 같은 꼴의 다음 글에도 서게 남기고, 그 글에 지금 남은 말을 다 보인다."""
    text = " ".join(args.text.split())
    if not text:
        raise Stop(EXIT_CONFIG, "남길 말이 비었다", "다음 글에도 지킬 말 한 줄을 준다")
    kind = door.keep(resolve.doc_row(door.docs(), args.doc)["id"], text)
    words = kind.get("words") or []
    print(f"남겼다: 「{text}」 — 「{kind.get('name')}」 글을 지을 때마다 함께 간다")
    for word in words:
        print(f"  {word['id']} · {word['text']}")
    print("다음: 남은 말이 서로 어긋나면 나중 것이 이긴다고 말하고, 고치거나 지울 말이 있으면 open 으로 첫 화면을 띄워 「내 디자인」의 "
          f"「늘 짓는 글」에서 하게 한다(남은 말 {len(words)} 개)")


def cmd_make(args, door: doors.Door) -> None:
    """새 문서 손 — 원문 → 지난 글에 남긴 말 → 디자인 → 설계 → 렌더 → 자체 점검 → 받기 → 다음 줄을 엮는다."""
    src = make_source(args, door)
    files = source.attachments(args.attach, lambda paths: locked.read(door, paths, with_figures=True))
    door.heads()   # 갈래를 먼저 잰다 — 아래 줄이 고른 모델을 찍는다
    again, kept_words = resolve.carried(find_again(door, args.like, args.from_doc or "", src), args.apart, args.without)
    extra = args.extra.strip()
    words, motion = door.status().get("mode_words") or {}, not args.no_motion
    if args.mode != resolve.AUTO_MODE:
        resolve.mode_cell(args.mode, words, motion=motion, safe=args.safe_mode)   # 안 되는 짝은 추천을 부르기 전에 멈춘다
    asked_dial = resolve.dial_word(args.dial, door.dial_words()) if args.dial else ""
    picked = pick_design(args.design, src, files, door, extra)
    page_word, how = resolve.page_mode(args.mode, picked.page, advised=not args.design)
    mode = resolve.mode_cell(page_word, words, motion=motion, safe=args.safe_mode)
    advice = resolve.promise(picked.page, page_word, picked.why, picked.situation)
    emoji = page_word == resolve.DEFAULT_MODE and not args.no_emoji   # 메일 편집기에서만 깨진다 — 화면의 시작값과 같다
    dial = asked_dial or picked.dial
    print(f"2/4 설계 — 모드 {mode}{PAGE_WORDS[how]}" + (" · 갈아입히기" if src.redress else "")
          + (f" · 원문구조 {door.dial_words().get(dial, dial)}{'' if asked_dial else '(추천이 골랐다)'}" if dial else "") + (" · 이모지 끔" if args.no_emoji else "")
          + (f" · 그림 {len(src.images)} 장({', '.join(src.images)})" if src.images else "")
          + (f" · 첨부 {len(files)} 개" if files else "") + (" · 나만" if args.share == SHARE_ME else "")
          + (f" · 요청 「{extra}」" if extra else ""), flush=True)
    if advice:
        print(f"   추천의 말대로 짓는다 — {picked.why}", flush=True)
    if kept_words:
        print(f"   지난번부터 이어 온 말 {len(kept_words)} 개를 함께 보낸다 — " + " · ".join(f"「{w}」" for w in kept_words), flush=True)
    landed = build(door, doors.order(src.text, picked.design, mode, extra=extra, emoji=emoji, advice=advice,
                                     redress=src.redress, dial=dial, files=files, again=again,
                                     private=args.share == SHARE_ME, origins=(args.from_doc,) if args.from_doc else ()))
    doc, version = landed.doc, self_check(door, landed)
    print(f"지었다: 문서 {doc} · 판 {version} · {by_model(door)}" + (" · 상한에 걸려 잘렸다" if landed.cut else ""), flush=True)     # 받기 앞이다 — 받다가 멈춰도 다시 짓지 않고 이 문서에서 잇는다
    kept = keep_version(door, resolve.doc_row(door.docs(), doc), version)
    say_kept(door, doc, version, kept)
    say_decided(door, doc, landed.version, version)
    opened = not args.no_open and show_version(door, doc)
    say_next(doc, kept, opened, lost=resolve.lost_figures(len(src.images) + sum(len(f.get("figures", [])) for f in files), kept.raw))


def build(door: doors.Door, order: dict) -> doors.Landed:
    """설계를 받아 그 위에서 첫 판을 짓는다 — 화면의 「짓기」처럼 중간에 안 묻고, 설계서가 물은 것은 짓는 모델이 정한다. 어느 걸음이든 멈추면 그 걸음을
    든 `Stop` 이다 — 설계 없이는 짓지 않는다."""
    try:
        plan = door.plan(order)
    except Stop as exc:
        raise Stop(exc.code, f"설계에서 멈췄다 — 지은 판은 없다. {exc}", exc.next_step) from exc
    if order["private"]:
        keep_private(door, plan.doc)
    print(f"3/4 렌더 — 문서 {plan.doc}", flush=True)
    try:
        return door.render(order, plan, screen.script_text(door.script(), screen.DELEGATE))
    except Stop as exc:
        raise Stop(exc.code, f"설계는 섰는데 렌더에서 멈췄다 — 문서 {plan.doc} 에 설계서만 남았다. {exc}",
                   f'{exc.next_step} · 그 설계서에서 이으려면 open "{plan.doc}" 으로 화면에 띄운다(make 는 설계부터 다시 한다)') from exc


def self_check(door: doors.Door, built: doors.Landed) -> int:
    """자체 점검을 돌리고 무엇을 했나 말한 뒤 지금 최신 판 번호를 낸다. 못 돌아도 지은 판은 섰으니 그 말만 한다."""
    print("4/4 자체 점검", flush=True)
    try:
        got = door.selfcheck(built.doc)
    except Stop as exc:
        print(f"   자체 점검을 건너뛰었다 — {exc}", flush=True)
        return built.version
    if isinstance(got, str):
        print(f"   고친 것이 없다 — {got}", flush=True)
        return built.version
    print(f"   {got.applied} 곳을 스스로 고쳤다" + (f" · {got.note}" if got.note else "")
          + (" · 한 번에 못 끝나 하려던 것이 남았다(사람에게 말한다)" if got.cut else ""), flush=True)
    return got.version


def say_decided(door: doors.Door, doc: str, first: int, last: int) -> None:
    """지은 AI 가 사람에게 묻지 않고 정한 것 — 방금 선 판들(``first`` … ``last``) 가운데 가장 나중에 적은 것을 낸다. 없으면 아무 말도 안 한다."""
    head = str(door.status().get("set_head") or "")
    try:
        rows = next((found for n in range(last, first - 1, -1) if (found := resolve.decided(door.stamp(doc, n), head))), [])
    except Stop as exc:
        print(f"아뜰리에가 스스로 정한 것이 있나 못 읽었다 — {exc}")
        return
    if rows:
        print("이렇게 정했다 — 안 묻고 정한 것이라 사람에게 전하고, 바꾸자면 곁의 부탁을 fix --ask 로 보낸다:")
    for what, ask in rows:
        print(f"  {what}" + (f" → 「{ask}」" if ask else ""))


def by_model(door: doors.Door) -> str:
    """이 판을 지은 모델의 말 — 사람에게 건너가야 시킨 모델과 다른 판이 메일로 나가기 전에 드러난다."""
    return f"지은 모델 {door.model}(결제된 곳 {doors.label_of(door.status(), door.provider)} · 사람에게 함께 말한다)"


def keep_private(door: doors.Door, doc: str) -> None:
    """방금 선 문서를 비공개로 못 박는다. ⚠ 설계 · 렌더의 `private` 칸을 모르는 옛 서버는 그 칸을 말없이 흘려 모두에게 세운다 — 답만 봐서는
    모르니 비공개 문을 한 번 더 밟고, 못 밟았으면 보일 수 있다고 말하며 `Stop`."""
    try:
        door.share(doc, True)
    except Stop as exc:
        raise Stop(exc.code, f"문서 {doc} 가 섰는데 비공개로 못 내렸다 — 지금 동료에게 보일 수 있다. 짓기는 멈췄다. {exc}",
                   f'사람에게 그렇게 말하고, share "{doc}" {SHARE_ME} 로 다시 내리거나 discard "{doc}" 로 지울지 묻는다') from exc


def make_source(args, door: doors.Door) -> source.Source:
    """렌더에 실을 원문 — 원문 파일이면 그 파일, ``--from-doc`` 이면 그 문서의 판(``--from-version`` · 없으면 최신)을 갈아입히기 원문으로."""
    if args.source_file:
        if args.from_version is not None:
            raise Stop(EXIT_CONFIG, "--from-version 은 --from-doc 과만 쓴다", "판을 고르려면 --from-doc <문서> 를 함께 준다")
        return source.read_source(args.source_file)
    row = resolve.doc_row(door.docs(), args.from_doc)
    version = resolve.version_of(row, args.from_version)
    print(f"0/4 원문 — 문서 {args.from_doc} 의 v{version}", flush=True)
    return source.html_source(door.page(args.from_doc, version, private=bool(row.get("private"))).decode("utf-8"))


class Picked(NamedTuple):
    """정해진 디자인 — slug 와, 추천이 골랐으면 그 추천이 짚은 지면 · 까닭 · 글에서 읽은 상황 · 원문구조의 열쇠(사람이 짚었으면 다 빈 글자)."""
    design: str
    page: str = ""
    why: str = ""
    situation: str = ""
    dial: str = ""


def pick_design(word: str, src: source.Source, files: list[dict], door: doors.Door, extra: str) -> Picked:
    """디자인 하나를 정한다 — 짚은 slug 는 목록에 대어 세우고, 안 짚었으면 원문과 첨부의 글자, 사람이 한 말(``extra``)로 추천을 받아 고른다."""
    designs = door.designs()
    if word:
        design = resolve.design_slug(word, designs)
        print(f"1/4 디자인 — {design}(짚었다) · {door.base} · {door.provider} · {door.model}", flush=True)
        return Picked(design)
    print(f"1/4 추천 — {door.base} · {door.provider} · {door.model}", flush=True)
    reply, situation = door.advise("\n\n".join([src.advise_on, *door.texts(files)]), extra)
    design, page, why = resolve.advice_pick(reply, designs)
    print(f"   디자인 {design}", flush=True)
    return Picked(design, page, why, situation, resolve.advice_dial(reply, door.dial_words()))


class Kept(NamedTuple):
    """이 PC 에 받아 둔 판 하나 — HTML 경로 · 그 바이트 · 문서 제목 · 형태(메일 손의 낱말 — ``mail`` · ``web`` · ``deck``) · 비공개 문서인가,
    장표 판이면 PDF 경로(못 받았으면 None 과 까닭)."""
    path: pathlib.Path
    raw: bytes
    title: str
    form: str
    private: bool = False
    pdf: pathlib.Path | None = None
    pdf_why: str = ""


def keep_version(door: doors.Door, row: dict, version: int) -> Kept:
    """문서함 줄(``row``)의 판 하나를 서버에서 받아 이 PC 의 파일로 남긴다. 장표 판은 서버가 찍은 PDF 도 곁에 받는다 — 못 찍었으면
    HTML 만 남기고 까닭을 든다(장표 HTML 은 브라우저에서 한 장씩 넘겨 보인다)."""
    doc, private = row["id"], bool(row.get("private"))
    raw = door.page(doc, version, private=private, carry=True)
    kept = Kept(source.keep_html(doc, version, raw), raw, row.get("title") or "", page_form(row.get("mode") or ""), private)
    if kept.form != resolve.DECK_MODE:
        return kept
    try:
        return kept._replace(pdf=source.keep_html(doc, version, door.pdf(doc, version, private=private), doors.PDF_SUFFIX))
    except Stop as exc:
        return kept._replace(pdf_why=str(exc))


def page_form(mode: str) -> str:
    """문서함 줄의 모드 낱말 → 형태 — 몸통(``mail-safe`` 의 ``mail``)이 문서 · 장표면 그것이고, 나머지는 다 브라우저로 여는 웹페이지다."""
    if resolve.is_deck(mode):
        return resolve.DECK_MODE
    return resolve.DEFAULT_MODE if mode.split(resolve.MODE_SEP, 1)[0] == resolve.DEFAULT_MODE else resolve.ADVICE_PAGE["웹"]


def say_kept(door: doors.Door, doc: str, version: int, kept: Kept) -> None:
    """받은 판의 자리 줄 — HTML · 화면, 비공개면 누가 보나, 장표 판이면 PDF(못 받았으면 그 까닭)."""
    print(f"HTML: {kept.path}")
    print(f"화면: {door.base}{door.page_path(doc, version)}")
    if kept.private:
        print("공개: 나만 — 화면 주소를 남에게 건네도 안 열린다(관리자에게는 보인다)")
    if kept.pdf:
        print(f"PDF: {kept.pdf}")
    elif kept.pdf_why:
        print(f"PDF 를 못 받았다 — {kept.pdf_why}")


def say_next(doc: str, kept: Kept, opened: bool, lost: int = 0) -> None:
    """지은 · 고친 판의 다음 줄 — 화면에서 보고 고치기(``opened`` 는 그 화면이 떴나) · 이어 고치기 · 보내기. 지면에 안 선 그림이 있으면 그 말과
    고칠 길만 낸다."""
    if lost > 0:
        print(f"그림 {lost} 장이 지면에 안 섰다")
        print(f'다음: 사람에게 그림이 빠졌다고 말하고 fix "{doc}" 로 그림 형편을 본 뒤 --figure 로 놓거나, '
              + ("뜬 고치기 화면에서 놓게 한다" if opened else f'open "{doc}" 으로 화면에서 놓게 한다'))
        return
    print(f'다음: 사람이 알아서 고치기를 이어 돌리라 했으면 autofix "{doc}" · {"" if opened else "아니면 "}{screen_next(doc, opened)} · '
          f'말로 고칠 것을 주면 fix "{doc}" · 그대로 보내자면 {mail_next(kept)}')


def screen_next(doc: str, opened: bool) -> str:
    """사람을 고치기 화면으로 보내는 말 — 떴으면 거기서 보라고, 아니면 여는 명령부터."""
    return (f'고치기 화면이 떴으니 거기서 보고, 고칠 데가 있으면 「편집하기」를 눌러 고치라고 말하고, 「다 고쳤다」고 하면 fetch "{doc}" 로 최신 판을 받는다' if opened else
            f'open "{doc}" 으로 이 판을 화면에 띄우고 거기서 「편집하기」를 눌러 고치라고 말한다')


def mail_next(kept: Kept) -> str:
    """받은 판을 건네는 말 — 회사 밖이면 그 경로를 사람에게, 아니면 곁의 메일 손의 명령 둘: 사람 본인에게 바로 보내기(``to-me`` — 형태를 넘기면
    무엇이 본문이고 첨부인지는 그 손이 정한다)와 남에게 보낼 임시저장. 문서형태는 본문으로, 웹페이지 · 장표는 본문에 못 실어 첫 그림과 첨부로 간다."""
    html_file = kept.path.resolve().as_posix()
    file = kept.pdf.resolve().as_posix() if kept.pdf else html_file
    if source.outside():
        return f"회사 메일이 없는 자리다 — 이 {'PDF' if kept.pdf else 'HTML'} 경로와 화면 주소를 사람에게 건넨다: {file}"
    call = f'python -X utf8 -I "{source.mail_hand().as_posix()}"'
    title = " ".join(kept.title.split()).translate(SHELL_QUOTES) or "<제목>"
    to_me = (f"본인에게는 {call} to-me --subject '{title}' --page {kept.form} \"{html_file}\"" + (f' --pdf "{file}"' if kept.pdf else "")
             + " (사람이 시키면 확인 없이 바로 간다)")
    head = f'{call} draft new --subject "<제목>" --to-file "<임시 폴더>/to.txt"'
    if kept.form != resolve.DEFAULT_MODE:
        shot = f'--picture {kept.form} "{html_file}"'
        return (f'{to_me} · 남에게는 첨부로 {head} --body-file "<글 파일>" {shot} --attach "{file}" · 임시메일이 이미 섰으면 글은 두고 그림과 첨부만 갈아 '
                f'{call} draft draft <unid> {shot} --detach "<붙어 있는 옛 파일 이름>" --attach "{file}"')
    return (f'{to_me} · 남에게는 새 메일 본문으로 {head} --html-file "{html_file}" · 첨부로 {head} --body-file "<글 파일>" --attach "{html_file}" · '
            f'임시메일이 이미 섰으면 본문만 갈아 {call} draft draft <unid> --html-file "{html_file}"')


def cmd_fix(args, door: doors.Door) -> None:
    """다음 판 손 — 그림 손질은 판을 읽어 그림 문으로(모델 없음) 먼저, 글자 직접 고치기와 말로 고치기는 그 판 위에서 한 번에(바뀐 원문 · 그림을 실어).
    셋 다 없으면 그림 형편을 보인다."""
    ask, pairs = args.ask.strip(), swaps_of(args)
    if args.attach and not ask:
        raise Stop(EXIT_CONFIG, "--attach 는 --ask 와 함께만 간다 — 서버가 첨부를 요청과 함께 받는다",
                   "무엇이 바뀌었고 무엇을 넣고 빼는지를 --ask 「요청」 로 함께 준다")
    row = resolve.doc_row(door.docs(), args.doc)
    version = start = resolve.version_of(row, None)
    if not (args.figure or ask or pairs):
        raise Stop(EXIT_CONFIG, f"고칠 것을 안 줬다 — v{version} 판 · " + figure_words(door.fix_page(args.doc, version)),
                   "글자면 --swap 「옛 글」 「새 글」 · --drop 「뺄 글」, 그림이면 --figure 「N:손질」, 디자인 · 배치 · 지면 짜임이면 --ask 「요청」 을 준다")
    page = door.fix_page(args.doc, version) if pairs or args.figure else {}
    if pairs:
        swap.edits(pairs, page)   # 짝이 틀렸으면 그림 손질로 판이 오르기 전에 멈춘다
    if args.figure:
        landed = door.fix_figures(args.doc, version, resolve.fig_ops(args.figure, page))
        moved = "바뀐 것이 없어 판을 안 구웠다" if landed.unchanged else f"v{version} → v{landed.version}"
        print(f"그림 손질 — {moved}", flush=True)
        version = landed.version
    if ask or pairs:
        version = press(args, door, version, pairs)
    kept = keep_version(door, row, version)
    fixed = version != start
    print(f"고쳤다: 문서 {args.doc} · 판 {version}" + (f" · {by_model(door)}" if ask or pairs else "") if fixed else f"안 바뀌었다: 문서 {args.doc} · 판 {version} 그대로")
    say_kept(door, args.doc, version, kept)
    if ask or pairs:
        say_decided(door, args.doc, start + 1, version)
    say_next(args.doc, kept, fixed and not args.no_open and show_version(door, args.doc))


def swaps_of(args) -> list[swap.Pair]:
    """``--swap`` · ``--swap-file`` · ``--drop`` 의 짝들(빼기는 새 글이 빈 짝이다) — 꼴이 틀리거나 · 글이 비었거나 · 둘이 같으면 `Stop`(설정).

    ⚠ 빼기는 빈 인자로 받지 않는다 — Windows PowerShell 은 프로그램에 넘기는 빈 인자를 떨어뜨려, 뒤에 붙인 몇째가 새 글로 읽힌다."""
    pairs = []
    for given, words, read in [*((g, 2, str) for g in args.swap), *((g, 2, source.piece) for g in args.swap_file), *((g, 1, str) for g in args.drop)]:
        texts, nth = [read(word) for word in given[:words]], given[words:]
        if len(texts) < words or len(nth) > 1 or not all(n.isdecimal() and int(n) for n in nth):
            raise Stop(EXIT_CONFIG, f"바꿀 짝의 꼴이 아니다: {' · '.join(given)}",
                       "--swap 은 「옛 글」 「새 글」, --drop 은 「뺄 글」이고, 여러 곳이면 그 뒤에 몇째(1 부터의 수)를 준다")
        if not all(text.strip() for text in texts) or words == 2 and texts[0] == texts[1]:
            raise Stop(EXIT_CONFIG, f"「{'」 → 「'.join(texts)}」 는 바꿀 것이 아니다", "지면에 보이는 옛 글과 그와 다른 새 글을 준다 — 빼는 것이면 --drop 「뺄 글」")
        pairs.append(swap.Pair(texts[0], texts[1] if words == 2 else "", int(nth[0]) if nth else 0))
    return pairs


def press(args, door: doors.Door, version: int, pairs: list[swap.Pair]) -> int:
    """글자 직접 고치기와 말로 고치기를 한 번에 보내고, 고친 뒤 확인까지 한 지금 최신 판 번호를 낸다."""
    ask, picked = args.ask.strip(), [resolve.split_seat(word) for word in args.attach]
    # 그림은 안 받는다 — 읽은 글의 그림 번호가 이 문서에 이미 선 그림을 가리키게 된다
    files = source.attachments([path for path, _ in picked], lambda paths: locked.read(door, paths, with_figures=False))
    seated = any(snippet for _, snippet in picked)
    page = door.fix_page(args.doc, version) if pairs or seated else {}
    if seated:
        resolve.seat_files(files, [snippet for _, snippet in picked], page)
    edits = swap.edits(pairs, page) if pairs else []
    words = swap.told(edits, page) if edits else []
    print(f"고치기 — v{version} · {door.provider} · {door.model}" + (f" · 글자 직접 고치기 {len(edits)}곳" if edits else "") + (f" · 「{ask}」" if ask else "")
          + (f" · 첨부 {len(files)} 개" + (f"(자리 {sum('at' in f for f in files)})" if seated else "") if files else ""), flush=True)
    landed = door.patch(args.doc, ask, version, files, edits=edits)
    if isinstance(landed, str):
        raise Stop(EXIT_FAIL, f"아뜰리에가 고칠 것을 안 냈다 — 문서는 그대로다:\n{landed}",
                   "요청을 더 또렷하게 다시 주거나, 사람에게 open 으로 화면에서 고치기를 권한다")
    print(f"   v{version} → v{landed.version}" + (f" · {landed.note}" if landed.note else "")
          + (" · 상한에 걸려 잘렸다" if landed.cut else ""), flush=True)
    return settle(door, landed, "\n".join(filter(None, (ask, *words))))


def settle(door: doors.Door, landed: doors.Landed, ask: str) -> int:
    """고친 판에 부탁(``ask``)이 섰나를 다른 눈으로 확인하고, 안 보이는 줄이 있으면 화면처럼 한 번만 더 고친 뒤 지금 최신 판 번호를 낸다. 한 번에 못 끝난
    판은 대신 더 고치지 않는다. 확인은 곁일이라 못 돌아도 고친 판은 그대로 선다."""
    if not ask:
        return landed.version
    left = not_seen(door, landed.doc, landed.version, ask)
    if not left or landed.cut:
        return landed.version
    try:
        head = screen.script_text(door.script(), screen.RETRY_HEAD)
        if not head:
            return landed.version
        again = "\n".join([head, *left])
        got = door.patch(landed.doc, again, landed.version, stand_in=True)
    except Stop as exc:
        print(f"   한 번 더 고치지 못했다 — {exc}", flush=True)
        return landed.version
    if isinstance(got, str):
        print(f"   두 AI 의 말이 갈린다 — 고친 쪽은 이미 섰다고 한다: {got} (사람에게 그 자리를 봐 달라고 한다)", flush=True)
        return landed.version
    print(f"   안 보이는 것을 한 번 더 고쳤다 — v{landed.version} → v{got.version}", flush=True)
    not_seen(door, got.doc, got.version, again)
    return got.version


def not_seen(door: doors.Door, doc: str, version: int, ask: str) -> list[str]:
    """고친 뒤 확인을 돌려 아직 안 보인다는 줄을 말하고 낸다 — 확인을 못 돌았거나 판정 낱말을 모르는 서버면 빈 목록."""
    settled = door.status().get("recheck_settled") or []
    try:
        left = resolve.not_landed(door.recheck(doc, version, ask), settled) if settled else []
    except Stop as exc:
        print(f"   고친 뒤 확인을 건너뛰었다 — {exc}", flush=True)
        return []
    for line in left:
        print(f"   v{version} 에서 아직 안 보인다 · {line}", flush=True)
    return left


def figure_words(page: dict) -> str:
    """고침 틀의 그림 형편을 사람 말 한 줄로 — 그림마다 번호 · 지면에 섰나 · 정한 크기, 그리고 그림 문이 여나."""
    figures, opens, why = resolve.figure_state(page)
    rows = [f"그림 {fid}({'지면' if on else '빠짐'} · 폭 {width or '모름'}{'' if width_set else '(원본)'}"
            f"{f' · 높이 {height}' if height else ''})" for fid, on, width, width_set, height in figures]
    door_word = "그림 문이 연다" if opens else f"그림 문이 안 연다({why or '까닭 없음'})"
    return (" · ".join(rows) if rows else "그림 없음") + f" · {door_word}"


def cmd_autofix(args, door: doors.Door) -> None:
    """알아서 고치기 손 — 최신 판을 서버의 알아서 고치기에 넘기고, 판이 서면 받고, 고칠 것이 없다면 그 말을 낸다. 다음은 화면이다."""
    row = resolve.doc_row(door.docs(), args.doc)
    start = resolve.version_of(row, None)
    print(f"알아서 고치기 — v{start} · {door.provider} · {door.model}", flush=True)
    try:
        got = door.autofix(args.doc)
    except Stop as exc:
        raise Stop(exc.code, str(exc), f'{exc.next_step} · v{start} 는 그대로라 open "{args.doc}" 으로 화면에 띄울 수 있다') from exc
    if isinstance(got, str):
        print(f"안 바뀌었다: 문서 {args.doc} · 판 {start} 그대로 — {got}")
        print(f"다음: 그 말을 사람에게 전하고 {screen_next(args.doc, opened=False)}")
        return
    version = settle(door, got, "\n".join(got.suggested))
    kept = keep_version(door, row, version)
    print(f"고쳤다: 문서 {args.doc} · v{start} → v{version} · {by_model(door)}" + (f" · {got.note}" if got.note else "")
          + (" · 상한에 걸려 잘렸다" if got.cut else ""))
    say_kept(door, args.doc, version, kept)
    say_decided(door, args.doc, start + 1, version)
    opened = not args.no_open and show_version(door, args.doc)
    print(f"다음: {screen_next(args.doc, opened)} · 그대로 보내자면 {mail_next(kept)}")


def cmd_fetch(args, door: doors.Door) -> None:
    """판 받기 손 — 판 번호(안 주면 최신)를 골라 받고, 시키면 브라우저로 띄우고, 메일 손으로 넘기는 줄을 낸다.
    모델을 안 부르고 내 것도 안 가른다 — 목록 · 판 · PDF 를 다 키 없이 받고, 그 목록에 없을 때만 내 비공개 문서인지 키로 다시 묻는다."""
    rows = door.docs(owned=False)
    if all(r.get("id") != args.doc for r in rows):
        rows = door.docs()
    row = resolve.doc_row(rows, args.doc)
    version = resolve.version_of(row, args.version)
    kept = keep_version(door, row, version)
    print(f"받았다: 문서 {args.doc} · 판 {version}")
    say_kept(door, args.doc, version, kept)
    if args.show:
        print("브라우저로 띄웠다" if webbrowser.open(kept.path.resolve().as_uri())
              else f"브라우저를 못 띄웠다 — 이 파일을 연다: {kept.path}")
    print(f"다음: {mail_next(kept)}")


def cmd_serve(args, door: doors.Door) -> None:
    """이 PC 의 서버 손 — 떠 있으면 그렇다고, 아니면 포트를 재고 저장소의 파이썬으로 띄워 답할 때까지 기다린다."""
    if not door.is_local():
        raise Stop(EXIT_CONFIG, f"서버 {door.base} 는 이 PC 가 아니다 — 여기서 띄울 수 없다",
                   f"그 서버를 맡은 사람에게 묻는다. 이 PC 의 서버를 쓰려면 {doors.URL_ENV} 를 http://127.0.0.1:<포트> 로 준다")
    if door.alive():
        print(f"떠 있다: {door.base}")
        print("다음: 하던 명령을 다시 부른다")
        return
    port = door.port()
    local.need_port(port, doors.URL_ENV)
    root = local.repo()
    proc = local.start(root, port)
    print(f"띄우는 중 — {root} · 포트 {port}", flush=True)
    local.wait_up(proc, door.alive, root, port)
    print(f"떴다: {door.base} — 서버 로그는 {root / 'logs'}")
    print("다음: 하던 명령을 다시 부른다")


def cmd_open(args, door: doors.Door) -> None:
    """화면 열기 손 — 넘김 표를 받아 그 문서의 고치기 화면을, 문서가 없으면 첫 화면을 브라우저로 연다(못 띄우면 주소를 낸다)."""
    open_screen(door, args.doc)
    if args.doc:
        print(f"다음: 사람이 화면에서 「편집하기」를 눌러 고치고 「다 고쳤다」고 하면 fetch \"{args.doc}\" 로 최신 판을 받는다")


def show_version(door: doors.Door, doc: str) -> bool:
    """방금 선 판을 그 문서의 고치기 화면으로 띄운다 — 떴으면 참. 못 띄워도 판은 이미 섰으니 그 말만 하고 멈추지 않는다."""
    try:
        return open_screen(door, doc)
    except Stop as exc:
        print(f"고치기 화면을 못 띄웠다 — {exc}")
        return False


def open_screen(door: doors.Door, doc: str) -> bool:
    """넘김 표를 받아 그 문서의 고치기 화면을, 문서가 없으면 첫 화면을 브라우저의 새 탭으로 연다 — 떴으면 참, 못 띄웠으면 주소를 낸다. 표를
    못 받으면 `Stop`. 부를 때마다 새 탭이다 — 앞서 뜬 탭은 제 판에 머물러 새 판을 안 보이고, 사람이 고치던 글이 들었을 수 있다."""
    url, ttl = door.handoff(doc)
    opened = webbrowser.open(url)
    print((f"고치기 화면: 문서 {doc}" if doc else "첫 화면") + f" · {door.provider} · {door.model}" + ("" if opened else " — 브라우저를 못 띄웠다"))
    if not opened:
        print(f"이 주소를 {ttl} 초 안에 브라우저로 연다(한 번만 열린다): {url}")
    return opened


def cmd_share(args, door: doors.Door) -> None:
    """공개 바꾸기 손 — 내 문서를 나만 보게 내리거나 모두에게 연다."""
    doc = resolve.doc_row(door.docs(), args.doc)["id"]
    door.share(doc, args.who == SHARE_ME)
    if args.who == SHARE_ME:
        print(f"나만 본다: 문서 {doc} — 동료의 문서함에서 내려갔고 화면 주소도 남에게 안 열린다(관리자에게는 보인다)")
    else:
        print(f"모두에게 보인다: 문서 {doc} — 동료의 문서함에도 선다")
    print(f'다음: 사람에게 그렇게 알린다 · 되돌리려면 share "{doc}" {SHARE_ALL if args.who == SHARE_ME else SHARE_ME}')


def cmd_discard(args, door: doors.Door) -> None:
    """지우기 손 — 맞는 열쇠면 지우기 문을, 아니면 미리 보기와 지금 열쇠를 낸다."""
    row = resolve.doc_row(door.docs(), args.doc)
    state, key = resolve.discard_state(row, args.key)
    if state != resolve.DISCARD_GO:
        if state == resolve.DISCARD_STALE:
            print("열쇠가 맞지 않는다(틀렸거나, 미리 본 뒤 그 문서의 판이 바뀌었다) — 지금 판으로 다시 미리 본다")
        say_versions_brief(row)
        print("지우면 이 서버의 문서함 · 화면에서 그 문서의 판이 다 사라지고 되돌릴 수 없다. 서버 저장소에 이미 커밋된 판은 그 이력에 남는다(앱이 못 걷는다)")
        print(f"다음: 이 미리 보기를 사람에게 그대로 보이고, 「지워」 하면 discard \"{args.doc}\" --key {key}")
        return
    door.discard(args.doc)
    print(f"지웠다: 문서 {args.doc} — 서버 저장소에 이미 커밋된 판은 그 이력에 남는다")
    print("다음: 사람에게 지웠다고 알린다")


def say_versions_brief(row: dict) -> None:
    """지우기 미리 보기의 머리 한 줄 — 문서 · 제목 · 디자인 · 판 수 · 마지막 판 시각."""
    versions = row.get("versions") or []
    last = str(versions[-1].get("created") or "")[:16] if versions else "없음"
    print(f"지울 문서: {row.get('id')} — {row.get('title') or '(제목 없음)'} · {row.get('design')} · 판 {len(versions)} · "
          f"마지막 판 {last}")


if __name__ == "__main__":
    sys.exit(main())
