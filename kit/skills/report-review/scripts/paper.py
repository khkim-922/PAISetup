"""지은 검토서를 「검토서 읽기」로 여는 HTML 한 장으로 남기고, 고쳐 쓸 데와 보고한 분께 물으실 말을 알려 주는 명령이다 — 검토서나 자료 파일이 없으면 멈추고, 화면에는 띄우라고 할 때만 띄운다.

    paper.py <검토서.md> [--mat <자료.md>] [--light] [--open]
                                               곁에 같은 이름의 .html 을 두고, 고칠 데 · 카드에 옮길 물음 · 그 자리를 낸다. `--mat` 을 주면 그 자료
                                               묶음에 검토서를 함께 두고(같은 보고로 여는 대화가 이미 따진 것을 안다) 두 눈의 글과 맞춰 본다.
                                               `--light` 는 눈을 안 세운 가벼운 검토다 — 눈의 글을 찾지 않는다. `--open` 은 고칠 데가 없을 때 화면에 띄운다

회사에 닿지 않는다.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "daily-brief" / "scripts"), str(HERE)]   # 한 장의 겉을 내주는 스킬(싣는 이름은 그 `handout.py` 가 든다) · 곁의 모듈 — `-I` 로 돌아도 싣는다
import cli
import store
from brief_const import PAPER_TAIL
from paper_draft import Review, bare, named, questions, read
from paper_gaps import lost, shape_gaps
from paper_points import draw
from paper_text import framed
from show_page import show as put_up

KEPT_AS, TEXTS = "검토서.md", "글"               # 자료 묶음의 「글」 폴더에 두는 이름


def title_of(r: Review, name: str) -> str:
    """브라우저 탭에 설 이름 — 보고 이름, 없으면 파일 이름."""
    brief = named(r)[0]
    return f"{bare(brief)} 검토서" if brief else name


def make(md: pathlib.Path, r: Review, text: str, mat: pathlib.Path | None) -> pathlib.Path:
    """검토서 한 장을 짓고 그 자리를 낸다 — 자료를 주면 그 묶음에도 글을 둔다."""
    out = md.with_name(md.stem.removesuffix(PAPER_TAIL) + PAPER_TAIL + ".html")
    store.replace(out, framed(title_of(r, md.stem), draw(r)).encode("utf-8"))
    if mat is not None:
        store.replace(mat.parent / TEXTS / KEPT_AS, text.encode("utf-8"))
    return out


def told(r: Review, gaps: list[str], out: pathlib.Path, show: bool) -> list[str]:
    """짓고 나서 할 말 — 고칠 데가 있으면 그것, 다 됐으면 물으실 말과 한 장의 자리."""
    found = questions(r)
    asks = [f"물으실 말 {n}: {q}" for n, q in enumerate(found, 1)]
    if gaps:
        return [*(f"고칠 것: {x}" for x in gaps), *asks, f"다음: 고쳐 쓰고 이 명령을 다시 돌린다 — 지금 것은 {out.as_posix()}"]
    return [f"결론: {bare(r.title)}", *(f"가장 먼저 물으실 것: {q}" for q in found[:1]), *asks, put_up(out) if show else f"검토서: {out.as_posix()}"]


def parser() -> argparse.ArgumentParser:
    """명령의 꼴."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    p.add_argument("md", type=pathlib.Path, help="검토서 마크다운")
    p.add_argument("--mat", action=cli.Once, type=pathlib.Path, help="카드의 「자료」가 가리킨 글")
    p.add_argument("--light", action="store_true", help="눈을 안 세운 가벼운 검토")
    p.add_argument("--open", action="store_true", help="고칠 데가 없으면 화면에 띄운다")
    return p


def main(argv: list[str] | None = None) -> int:
    """인자를 읽어 한 장을 짓고 자리를 말한다."""
    a = parser().parse_args(argv)
    if not a.md.is_file():
        print(f"검토서가 없다 — {a.md}")
        return 1
    if a.mat is not None and not a.mat.is_file():
        print(f"자료가 없다 — {a.mat}. 카드의 「자료」 값을 그대로 준다")
        return 1
    text = a.md.read_text(encoding="utf-8-sig")
    r = read(text)
    out = make(a.md.resolve(), r, text, a.mat)
    gaps = shape_gaps(r) + (lost(text, a.mat.parent / TEXTS) if a.mat is not None and not a.light else [])
    cli.say(told(r, gaps, out, a.open))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
