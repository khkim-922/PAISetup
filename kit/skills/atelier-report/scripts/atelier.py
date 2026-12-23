"""아뜰리에 손의 명령 — 사람의 동작 하나에 명령 하나로, 곁의 손가락(문 · 파일 · 사람 말 가리기)을 엮어 사내 아뜰리에로 보고를 짓고 고친다.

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
import resolve  # noqa: E402
import source  # noqa: E402
from stop import EXIT_CONFIG, EXIT_OK, Stop  # noqa: E402

DESIGN_LINE = 90                   # designs 가 설명에서 싣는 글자 수 — 한 줄에 서게
PAGE_WORDS = {resolve.PAGE_ASKED: "", resolve.PAGE_BY_ADVICE: "(추천이 골랐다)", resolve.PAGE_FALLBACK: "(추천이 지면을 안 짚었다)",
              resolve.PAGE_NAMED: "(디자인을 짚어 추천을 안 받았다 — 웹페이지로)"}


def main(argv=None) -> int:
    """명령 하나를 풀어 그 손을 부르고, 멈추면 「못 했다:」 · 「다음:」 두 줄과 그 종료 값을 낸다."""
    args = parser().parse_args(argv)
    try:
        args.fn(args, doors.from_env())
    except Stop as exc:
        print(f"못 했다: {exc}")
        print(f"다음: {exc.next_step}")
        return exc.code
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """열 명령의 인자 표."""
    p = argparse.ArgumentParser(prog="atelier.py", description="사내 아뜰리에로 보고를 짓고 고친다 — 머리말이 계약이다")
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("designs", help="디자인 목록 — slug · 어울림 · 설명 한 줄씩")
    q.set_defaults(fn=cmd_designs)
    q = sub.add_parser("docs", help="내 문서함 — 문서를 주면 그 문서의 판 줄")
    q.set_defaults(fn=cmd_docs)
    q.add_argument("doc", nargs="?", default="", help="판 줄을 볼 문서 이름")
    q = sub.add_parser("about", help="맡기기 전 안내 — 화면이 자체점검 · 알아서 고치기 · 원문구조의 단마다 단 설명(모델 없음)")
    q.set_defaults(fn=cmd_about)
    q = sub.add_parser("make", help="새 문서를 짓는다 — 추천 또는 짚은 디자인 → 렌더 → 자체 점검 → 받기")
    q.set_defaults(fn=cmd_make)
    origin = q.add_mutually_exclusive_group(required=True)
    origin.add_argument("--source-file",
                        help="보고 글(UTF-8) — 그림은 ![캡션](경로) 줄로 그 자리에 적는다. .html 이면 갈아입히기(옷만 새 디자인으로)")
    origin.add_argument("--from-doc", help="이 서버의 문서 — 그 판을 원문으로 새 문서를 다시 짓는다(디자인만 바꾸기 · 갈아입히기)")
    q.add_argument("--from-version", type=int, default=None, metavar="N",
                   help="--from-doc 의 판 번호(docs <문서> 의 판 줄) — 안 주면 최신")
    q.add_argument("--design", default="", help="디자인 slug(designs 의 첫 칸) — 안 주면 서버의 추천이 고른다")
    q.add_argument("--mode", default=resolve.DEFAULT_MODE, choices=(*resolve.ADVICE_PAGE.values(), resolve.AUTO_MODE),
                   help="mail 은 문서형태(메일 본문 지면) · web 은 웹페이지(브라우저로 여는 판) · deck 은 장표형태(A4 가로 장을 "
                        "한 장씩 넘기는 판 — PDF 로 받아 첨부한다) · auto 는 추천이 고른 지면")
    q.add_argument("--dial", default="", help="원문을 얼마나 바꿔도 되나 — 서버의 다이얼 낱말(none 없음 · shape 모양만 · summary 요약까지)")
    q.add_argument("--extra", default="", help="어떻게 정리할지 아뜰리에에 건네는 요청 한 줄")
    q.add_argument("--attach", action="append", default=[], metavar="파일",
                   help="원문 첨부(엑셀 · PPT · PDF · 그림) — 여럿이면 되풀이한다. 갈래는 서버가 매긴다")
    q.add_argument("--no-emoji", action="store_true", help="이모지 층을 싣지 않는다")
    q = sub.add_parser("fix", help="다시 짓지 않고 다음 판을 낸다 — 그림 손질(모델 없음) · 말로 고치기")
    q.set_defaults(fn=cmd_fix)
    q.add_argument("doc", help="고칠 문서 이름")
    q.add_argument("--figure", action="append", default=[], metavar="N:손질",
                   help="그림 손질 — 2:width=600 · 2:width=150%% · 2:height=300 · 2:remove · 2:after=<그 블록에만 든 글자>. "
                        "한 그림은 쉼표로 묶고(after 는 맨 끝), 그림마다 되풀이한다")
    q.add_argument("--ask", default="", help="고칠 것을 말로 — 디자인 · 배치 · 지면 짜임, 원문이 바뀐 것 · 표 · 그림을 넣고 빼는 것. "
                                              "바뀐 원문 · 그림은 --attach 로 함께 싣는다")
    q.add_argument("--attach", action="append", default=[], metavar="파일[@after=글자]",
                   help="--ask 에 실을 바뀐 원문(글 · 엑셀 · PPT · PDF)이나 그림 — 여럿이면 되풀이한다. 그림은 파일@after=<그 판의 블록 하나에만 든 글자> "
                        "로 그 블록 뒤에 앉히고, 자리를 안 주면 서버가 정한다")
    q = sub.add_parser("autofix", help="알아서 고치기 — 행방 판정 → 지면 그림 → 고치기를 서버가 한 흐름으로 돌린다")
    q.set_defaults(fn=cmd_autofix)
    q.add_argument("doc", help="고칠 문서 이름")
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
    q = sub.add_parser("discard", help="서버에서 문서를 지운다 — 열쇠 없이는 미리 보기와 열쇠만 낸다")
    q.set_defaults(fn=cmd_discard)
    q.add_argument("doc", help="문서 이름")
    q.add_argument("--key", default="", help="미리 보기가 낸 열쇠 — 사람이 「지워」 한 뒤에만 준다")
    return p


def cmd_designs(args, door: doors.Door) -> None:
    """디자인 목록 손 — 서버의 디자인 줄을 slug · 어울림 · 설명 앞머리 한 줄씩."""
    rows = door.designs()
    for d in rows:
        about = " ".join(str(d.get("description") or "").split())
        print(f"{d.get('slug')} — 어울림: {d.get('fits') or '-'} · {about[:DESIGN_LINE]}"
              + ("…" if len(about) > DESIGN_LINE else ""))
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
              f"판 {len(r.get('versions') or [])} · {str(r.get('created') or '')[:16]}")
    print(f"다음: 문서 하나의 판 줄은 docs <문서> · 받기는 fetch <문서> [--version N]"
          f"(내 문서 {len(own)} 개 · 남의 문서 {others} 개는 안 싣는다)")


def say_versions(row: dict) -> None:
    """문서 하나의 판 줄 — 번호 · 시각 · 무엇을 고친 판인가(걷힌 판은 그렇다고)."""
    print(f"문서 {row.get('id')} — {row.get('title') or '(제목 없음)'} · {row.get('design')} · {row.get('mode')}")
    for v in row.get("versions") or []:
        what = "걷혔다" if v.get("removed") else (v.get("note") or v.get("patch_note") or "지은 판")
        print(f"  v{v.get('n')} · {str(v.get('created') or '')[:16]} · {' '.join(str(what).split())[:DESIGN_LINE]}")
    print(f"다음: 판 하나를 받으려면 fetch \"{row.get('id')}\" --version <N>")


def cmd_about(args, door: doors.Door) -> None:
    """맡기기 전 안내 손 — 화면이 만든 뒤 다듬기 둘과 원문구조의 단마다 단 이름과 설명을 그대로 낸다. 짓는 사이 사람과 미리 말을
    맞추는 재료다."""
    tips = door.tips()
    for name, tip in tips:
        print(f"{name} — {tip}")
    if not tips:
        print("화면에서 자체점검 · 알아서 고치기의 설명을 못 읽었다 — 이름만 말한다")
    label, steps = door.dial_tips()
    print(f"{label[0]} — {label[1]}" if label else "원문구조 — 화면에서 설명을 못 읽었다")
    for key, name, tip in steps:
        print(f"  {name}(--dial {key}) — {tip or '화면에서 설명을 못 읽었다'}")
    print("다음: 원문의 성격으로 원문구조의 단을 고르고(SKILL.md 3) make --dial <열쇠> 를 배경으로 띄우며 사람에게 한 번에 말한다 — "
          "몇 분 걸린다 · 자체점검까지 해서 준다 · 알아서 고치기도 이어 돌릴까 · 고른 단과 그 까닭(바꿀 수 있다) · "
          "말이 없으면 다 되는 대로 아뜰리에 화면에 띄울 테니 보고 거기서 고치면 된다 — 설명은 위 말 그대로")


def cmd_make(args, door: doors.Door) -> None:
    """새 문서 손 — 원문 → 디자인 → 렌더 → 자체 점검 → 받기 → 다음 줄을 엮는다."""
    src = make_source(args, door)
    files = source.attachments(args.attach)
    door.heads()   # 갈래를 먼저 잰다 — 아래 줄이 고른 모델을 찍는다
    design, page = pick_design(args.design, src, door)
    mode, how = resolve.page_mode(args.mode, page, advised=not args.design)
    dial = resolve.dial_word(args.dial, door.dial_words()) if args.dial else ""
    extra = args.extra.strip()
    print(f"2/3 렌더 — 모드 {mode}{PAGE_WORDS[how]}" + (" · 갈아입히기" if src.redress else "")
          + (f" · 다이얼 {dial}" if dial else "") + (" · 이모지 끔" if args.no_emoji else "")
          + (f" · 그림 {len(src.images)} 장({', '.join(src.images)})" if src.images else "")
          + (f" · 첨부 {len(files)} 개" if files else "") + (f" · 요청 「{extra}」" if extra else ""), flush=True)
    landed = door.render(src.text, design, mode, extra=extra, emoji=not args.no_emoji,
                         redress=src.redress, dial=dial, files=files)
    doc, version = landed.doc, landed.version
    print("3/3 자체 점검", flush=True)
    try:
        version = door.selfcheck(doc) or version
    except Stop as exc:
        print(f"   자체 점검을 건너뛰었다 — {exc}", flush=True)
    kept = keep_version(door, doc, version, mode)
    print(f"지었다: 문서 {doc} · 판 {version}")
    say_landed(door, doc, version, kept, lost=resolve.lost_figures(len(src.images), kept.raw))


def make_source(args, door: doors.Door) -> source.Source:
    """렌더에 실을 원문 — 원문 파일이면 그 파일, ``--from-doc`` 이면 그 문서의 판(``--from-version`` · 없으면 최신)을 갈아입히기 원문으로."""
    if args.source_file:
        if args.from_version is not None:
            raise Stop(EXIT_CONFIG, "--from-version 은 --from-doc 과만 쓴다", "판을 고르려면 --from-doc <문서> 를 함께 준다")
        return source.read_source(args.source_file)
    version = resolve.version_of(resolve.doc_row(door.docs(), args.from_doc), args.from_version)
    print(f"0/3 원문 — 문서 {args.from_doc} 의 v{version}", flush=True)
    return source.html_source(door.page(args.from_doc, version).decode("utf-8"))


def pick_design(word: str, src: source.Source, door: doors.Door) -> tuple[str, str]:
    """(디자인, 지면) — 짚은 slug 는 목록에 대어 세우고(지면 없음), 안 짚었으면 추천을 받아 고른다."""
    designs = door.designs()
    if word:
        design = resolve.design_slug(word, designs)
        print(f"1/3 디자인 — {design}(짚었다) · {door.base} · {door.provider} · {door.model}", flush=True)
        return design, ""
    print(f"1/3 추천 — {door.base} · {door.provider} · {door.model}", flush=True)
    design, page = resolve.advice_pick(door.advise(src.advise_on), designs)
    print(f"   디자인 {design}", flush=True)
    return design, page


class Kept(NamedTuple):
    """이 PC 에 받아 둔 판 하나 — HTML 경로 · 그 바이트, 장표 판이면 PDF 경로(못 받았으면 None 과 까닭)."""
    path: pathlib.Path
    raw: bytes
    deck: bool = False
    pdf: pathlib.Path | None = None
    pdf_why: str = ""


def keep_version(door: doors.Door, doc: str, version: int, mode: str) -> Kept:
    """판 하나를 서버에서 받아 이 PC 의 파일로 남긴다. 장표 판(``mode``)은 서버가 찍은 PDF 도 곁에 받는다 — 못 찍었으면
    HTML 만 남기고 까닭을 든다(장표 HTML 은 브라우저에서 한 장씩 넘겨 보인다)."""
    raw = door.page(doc, version)
    path = source.keep_html(doc, version, raw)
    if not resolve.is_deck(mode):
        return Kept(path, raw)
    try:
        return Kept(path, raw, True, source.keep_html(doc, version, door.pdf(doc, version), doors.PDF_SUFFIX))
    except Stop as exc:
        return Kept(path, raw, True, None, str(exc))


def say_kept(door: doors.Door, doc: str, version: int, kept: Kept) -> None:
    """받은 판의 자리 줄 — HTML · 화면, 장표 판이면 PDF(못 받았으면 그 까닭)."""
    print(f"HTML: {kept.path}")
    print(f"화면: {door.base}{door.page_path(doc, version)}")
    if kept.pdf:
        print(f"PDF: {kept.pdf}")
    elif kept.deck:
        print(f"PDF 를 못 받았다 — {kept.pdf_why}")


def say_landed(door: doors.Door, doc: str, version: int, kept: Kept, lost: int = 0) -> None:
    """받은 판의 자리 줄과 다음 줄 — 지면에 안 선 그림이 있으면 그 말과 고칠 길, 없으면 확인 · 고칠지를 묻는 줄."""
    say_kept(door, doc, version, kept)
    if lost > 0:
        print(f"그림 {lost} 장이 지면에 안 섰다")
        print(f"다음: 사람에게 그림이 빠졌다고 말하고 fix \"{doc}\" 로 그림 형편을 본 뒤 --figure 로 놓거나, open \"{doc}\" 으로 화면에서 놓게 한다")
        return
    print(f"다음: 사람이 알아서 고치기를 이어 돌리라 했으면 autofix \"{doc}\" · 아니면 open \"{doc}\" 으로 이 판을 화면에 띄우고 "
          f"거기서 고치라고 말한다 · 말로 고칠 것을 주면 fix \"{doc}\" · 그대로 보내자면 {mail_next(kept)}")


def mail_next(kept: Kept) -> str:
    """받은 판을 건네는 말 — 회사 밖이면 그 경로를 사람에게, 아니면 곁의 메일 손의 임시저장 명령. 문서 · 웹 판은 셋(새 메일 본문 ·
    첨부 · 선 임시메일의 본문 갈기), 장표 판은 첨부 하나다 — 장을 넘기는 지면이라 메일 본문에 못 싣고, PDF 가 있으면 그것을 붙인다."""
    html_file = kept.path.resolve().as_posix()
    file = kept.pdf.resolve().as_posix() if kept.pdf else html_file
    if source.outside():
        return f"회사 메일이 없는 자리다 — 이 {'PDF' if kept.pdf else 'HTML'} 경로와 화면 주소를 사람에게 건넨다: {file}"
    call = f'python -X utf8 -I "{source.mail_hand().as_posix()}" draft'
    head = f'{call} new --subject "<제목>" --to-file "<임시 폴더>/to.txt"'
    if kept.deck:
        return f'장표는 메일 본문에 못 싣는다 — 첨부로 {head} --body-file "<글 파일>" --attach "{file}"'
    return (f'새 메일 본문으로 {head} --html-file "{html_file}" · 첨부로 {head} --body-file "<글 파일>" --attach "{html_file}" · '
            f'임시메일이 이미 섰으면 본문만 갈아 {call} draft <unid> --html-file "{html_file}"')


def cmd_fix(args, door: doors.Door) -> None:
    """다음 판 손 — 그림 손질은 판을 읽어 그림 문으로(모델 없음) 먼저, 말로 고치기는 그 판 위에서(바뀐 원문 · 그림을 실어). 둘 다 없으면 그림 형편을 보인다."""
    if args.attach and not args.ask.strip():
        raise Stop(EXIT_CONFIG, "--attach 는 --ask 와 함께만 간다 — 서버가 첨부를 요청과 함께 받는다",
                   "무엇이 바뀌었고 무엇을 넣고 빼는지를 --ask 「요청」 로 함께 준다")
    row = resolve.doc_row(door.docs(), args.doc)
    version = resolve.version_of(row, None)
    if not args.figure and not args.ask.strip():
        raise Stop(EXIT_CONFIG, f"고칠 것을 안 줬다 — v{version} 판 · " + figure_words(door.fix_page(args.doc, version)),
                   "그림이면 --figure 「N:손질」, 디자인 · 배치 · 지면 짜임이면 --ask 「요청」 을 준다 — 글자 고침은 SKILL.md 「확인 · 고치기」")
    start = version
    if args.figure:
        ops = resolve.fig_ops(args.figure, door.fix_page(args.doc, version))
        landed = door.fix_figures(args.doc, version, ops)
        moved = "바뀐 것이 없어 판을 안 구웠다" if landed.unchanged else f"v{version} → v{landed.version}"
        print(f"그림 손질 — {moved}", flush=True)
        version = landed.version
    if args.ask.strip():
        picked = [resolve.split_seat(word) for word in args.attach]
        files = source.attachments([path for path, _ in picked])
        if any(snippet for _, snippet in picked):
            resolve.seat_files(files, [snippet for _, snippet in picked], door.fix_page(args.doc, version))
        print(f"말로 고치기 — v{version} · {door.provider} · {door.model} · 「{args.ask.strip()}」"
              + (f" · 첨부 {len(files)} 개" + (f"(자리 {sum('at' in f for f in files)})" if any('at' in f for f in files) else "") if files else ""),
              flush=True)
        landed = door.patch(args.doc, args.ask.strip(), version, files)
        print(f"   v{version} → v{landed.version}" + (f" · {landed.note}" if landed.note else "")
              + (" · 상한에 걸려 잘렸다" if landed.cut else ""), flush=True)
        version = landed.version
    kept = keep_version(door, args.doc, version, row.get("mode", ""))
    print(f"고쳤다: 문서 {args.doc} · 판 {version}" if version != start else f"안 바뀌었다: 문서 {args.doc} · 판 {version} 그대로")
    say_landed(door, args.doc, version, kept)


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
        print(f'다음: 그 말을 사람에게 전하고 open "{args.doc}" 으로 이 판을 화면에 띄우고 거기서 고치라고 말한다')
        return
    kept = keep_version(door, args.doc, got.version, row.get("mode", ""))
    print(f"고쳤다: 문서 {args.doc} · v{start} → v{got.version}" + (f" · {got.note}" if got.note else "")
          + (" · 상한에 걸려 잘렸다" if got.cut else ""))
    say_kept(door, args.doc, got.version, kept)
    print(f'다음: open "{args.doc}" 으로 이 판을 화면에 띄우고 거기서 고치라고 말한다 · 그대로 보내자면 {mail_next(kept)}')


def cmd_fetch(args, door: doors.Door) -> None:
    """판 받기 손 — 판 번호(안 주면 최신)를 골라 받고, 시키면 브라우저로 띄우고, 메일 손으로 넘기는 줄을 낸다.
    모델을 안 부르고 내 것도 안 가른다 — 목록 · 판 · PDF 를 다 키 없이 받는다."""
    row = resolve.doc_row(door.docs(owned=False), args.doc)
    version = resolve.version_of(row, args.version)
    kept = keep_version(door, args.doc, version, row.get("mode", ""))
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
    url, ttl = door.handoff(args.doc)
    opened = webbrowser.open(url)
    print((f"고치기 화면: 문서 {args.doc}" if args.doc else "첫 화면") + f" · {door.provider} · {door.model}" + ("" if opened else " — 브라우저를 못 띄웠다"))
    if not opened:
        print(f"이 주소를 {ttl} 초 안에 브라우저로 연다(한 번만 열린다): {url}")
    if args.doc:
        print(f"다음: 사람이 화면에서 고치고 「다 고쳤다」고 하면 fetch \"{args.doc}\" 로 최신 판을 받는다")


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
