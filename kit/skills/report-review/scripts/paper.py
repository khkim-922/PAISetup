"""지은 검토서에서 고쳐 쓸 데를 짚고, 다 됐으면 한 장으로 앉힐 글을 내주고, 앉힌 한 장을 「검토서 읽기」로 여는 자리에 두며 보고한 분께 물으실 말을 알려 주는 명령이다 — 검토서나 자료 파일이 없으면 멈추고, 화면에는 띄우라고 할 때만 띄운다.

    paper.py <검토서.md> [--mat <자료.md>] [--light] [--laid <앉힌 PDF> | --ours] [--open]
                                               고칠 데를 낸다. 없으면 아뜰리에가 앉힐 글의 자리를 낸다. `--mat` 을 주면 그 자료 묶음에 검토서를
                                               함께 두고(같은 보고로 여는 대화가 이미 따진 것을 안다) 두 눈의 글과 맞춰 본다. `--light` 는 눈을 안 세운
                                               가벼운 검토다 — 눈의 글을 찾지 않는다. `--laid` 는 아뜰리에가 앉힌 판을, `--ours` 는 우리 양식으로 그린
                                               한 장을 곁에 같은 이름으로 두고 카드에 옮길 물음과 그 자리를 낸다. `--open` 은 둔 것을 화면에 띄운다

회사에 닿지 않는다.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "daily-brief" / "scripts"), str(HERE)]   # 한 장의 겉을 내주는 스킬(싣는 이름은 그 `handout.py` 가 든다) · 곁의 모듈 — `-I` 로 돌아도 싣는다
import cli
import store
from brief_const import PAPER_TAIL
from paper_draft import Review, bare, named, questions, read, to_lay
from paper_gaps import lost, shape_gaps
from paper_points import draw
from paper_text import framed
from show_page import FORMS, keep
from show_page import show as put_up

KEPT_AS, TEXTS = "검토서.md", "글"               # 자료 묶음의 「글」 폴더에 두는 이름
ONE_PAGE = HERE.parents[1] / "atelier-report" / "assets" / "one-page.md"   # 다 쓴 글을 한 장으로 앉히는 차례


def title_of(r: Review, name: str) -> str:
    """브라우저 탭에 설 이름 — 보고 이름, 없으면 파일 이름."""
    brief = named(r)[0]
    return f"{bare(brief)} 검토서" if brief else name


def handed(name: str, text: str) -> list[str]:
    """아뜰리에가 앉힐 글을 임시 폴더에 두고 할 말 — 그 자리와 길이, 다음에 읽을 글."""
    out, laid = pathlib.Path(tempfile.gettempdir()) / f"{name} 앉힐 글.md", to_lay(text)
    store.replace(out, laid.encode("utf-8"))
    return [f"앉힐 글: {out.as_posix()} — 빈칸 빼고 {len(''.join(laid.split()))}자", f"다음: `{ONE_PAGE.as_posix()}` 를 읽고 그대로 한 장으로 앉힌다"]


def told(r: Review, out: pathlib.Path, show: bool) -> list[str]:
    """한 장을 두고 나서 할 말 — 물으실 말과 그 자리."""
    found = questions(r)
    return [f"결론: {bare(r.title)}", *(f"가장 먼저 물으실 것: {q}" for q in found[:1]), *(f"물으실 말 {n}: {q}" for n, q in enumerate(found, 1)),
            put_up(out) if show else f"검토서: {out.as_posix()}"]


def parser() -> argparse.ArgumentParser:
    """명령의 꼴."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    p.add_argument("md", type=pathlib.Path, help="검토서 마크다운")
    p.add_argument("--mat", action=cli.Once, type=pathlib.Path, help="카드의 「자료」가 가리킨 글")
    p.add_argument("--light", action="store_true", help="눈을 안 세운 가벼운 검토")
    p.add_argument("--open", action="store_true", help="둔 한 장을 화면에 띄운다")
    form = p.add_mutually_exclusive_group()
    form.add_argument("--laid", action=cli.Once, type=pathlib.Path, metavar="PDF", help="아뜰리에가 앉힌 판을 검토서로 둔다")
    form.add_argument("--ours", action="store_true", help="아뜰리에가 못 지었을 때 — 우리 양식으로 그린다")
    return p


def main(argv: list[str] | None = None) -> int:
    """인자를 읽어 글을 점검하고, 한 장을 두고 자리를 말한다."""
    a = parser().parse_args(argv)
    if not a.md.is_file():
        print(f"검토서가 없다 — {a.md}")
        return 1
    if a.mat is not None and not a.mat.is_file():
        print(f"자료가 없다 — {a.mat}. 카드의 「자료」 값을 그대로 준다")
        return 1
    if a.laid is not None and not (a.laid.is_file() and a.laid.suffix == FORMS[1]):
        print(f"앉힌 PDF 가 없다 — {a.laid}")
        return 1
    text = a.md.read_text(encoding="utf-8-sig")
    r = read(text)
    if a.mat is not None:
        store.replace(a.mat.parent / TEXTS / KEPT_AS, text.encode("utf-8"))
    gaps = shape_gaps(r) + (lost(text, a.mat.parent / TEXTS) if a.mat is not None and not a.light else [])
    md = a.md.resolve()
    name = md.stem.removesuffix(PAPER_TAIL) + PAPER_TAIL
    if gaps:
        cli.say([*(f"고칠 것: {x}" for x in gaps), "다음: 고쳐 쓰고 이 명령을 다시 돌린다 — 아직 한 장이 안 섰다"])
    elif a.laid is None and not a.ours:
        cli.say(handed(name, text))
    else:
        page, form = (a.laid.read_bytes(), a.laid.suffix) if a.laid else (framed(title_of(r, md.stem), draw(r)).encode("utf-8"), FORMS[0])
        cli.say(told(r, keep(md.with_name(name + form), page, form), a.open))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
