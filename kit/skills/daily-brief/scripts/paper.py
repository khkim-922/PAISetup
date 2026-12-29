"""지은 검토서를 「검토서 읽기」로 여는 HTML 한 장으로 남기고, 고쳐 쓸 데와 보고한 분께 물으실 말을 알려 주는 명령이다 — 검토서나 자료 파일이 없으면 멈추고, 창은 안 띄운다.

    paper.py <검토서.md> [--mat <자료.md>] [--light]
                                               곁에 같은 이름의 .html 을 두고, 고칠 데 · 카드에 옮길 물음 · 그 자리를 낸다. `--mat` 을 주면 그 자료
                                               묶음에 검토서를 함께 두고(같은 보고로 여는 대화가 이미 따진 것을 안다) 두 눈의 글과 맞춰 본다.
                                               `--light` 는 눈을 안 세운 가벼운 검토다 — 눈의 글을 찾지 않는다

창을 띄우지 않는다. 망에 닿지 않는다.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
import cli
import store
from brief_const import PAPER_TAIL
from paper_gaps import lost, shape_gaps
from paper_points import Review, bare, draw, named, questions, read
from paper_text import framed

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


def told(r: Review, text: str, mat: pathlib.Path | None, light: bool) -> list[str]:
    """짓고 나서 할 말 — 고칠 데와, 카드로 옮길 물음."""
    gaps = shape_gaps(r) + (lost(text, mat.parent / TEXTS) if mat is not None and not light else [])
    asks = [f"물으실 말 {n}: {q}" for n, q in enumerate(questions(r), 1)]
    return [f"고칠 것: {x}" for x in gaps] + (["고쳐 쓰고 이 명령을 다시 돌린다"] if gaps else []) + asks


def main(argv: list[str] | None = None) -> int:
    """인자를 읽어 한 장을 짓고 자리를 말한다."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    p.add_argument("md", type=pathlib.Path, help="검토서 마크다운")
    p.add_argument("--mat", action=cli.Once, type=pathlib.Path, help="카드의 「자료」가 가리킨 글")
    p.add_argument("--light", action="store_true", help="눈을 안 세운 가벼운 검토")
    a = p.parse_args(argv)
    if not a.md.is_file():
        print(f"검토서가 없다 — {a.md}")
        return 1
    if a.mat is not None and not a.mat.is_file():
        print(f"자료가 없다 — {a.mat}. 카드의 「자료」 값을 그대로 준다")
        return 1
    text = a.md.read_text(encoding="utf-8-sig")
    r = read(text)
    out = make(a.md.resolve(), r, text, a.mat)
    print("\n".join([*told(r, text, a.mat, a.light), f"다음: 결과의 「검토서」에 이 자리를 그대로 적는다 — {out.as_posix()}"]))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
