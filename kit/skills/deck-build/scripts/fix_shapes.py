"""pptxgenjs 로 구운 .pptx 에서 파워포인트가 못 여는 도형 값을 그 자리에서 고친다.

pptxgenjs 는 `rectRadius` 를 어느 도형에나 `<a:gd name="adj">` 하나로 적는데, 모서리 값을 둘(`adj1` · `adj2`)로
받는 도형 다섯은 그 이름을 몰라 파워포인트가 파일을 통째로 거부한다 — `validate.py` 와 LibreOffice 는 통과시킨다.
그 다섯에서만 `adj` 를 `adj1`(값 그대로) · `adj2`(0)로 바꾼다. 값 하나를 받는 도형(`roundRect` 따위)은 안 건드린다.

  python -X utf8 fix_shapes.py deck.pptx [deck2.pptx ...]

고칠 것이 없으면 파일을 다시 쓰지 않는다. 끝 코드: 0 고침/고칠 것 없음 · 2 .pptx 로 못 읽음.
표준 라이브러리만 쓴다.
"""
import re
import sys
import zipfile
from pathlib import Path

# 모서리 값을 adj1 · adj2 로 받는데 pptxgenjs 가 rectRadius 를 adj 하나로 적는 도형 — 파워포인트로 열어 잰 다섯이다.
TWO_ADJ_SHAPES = ("round2SameRect", "round2DiagRect", "snip2SameRect", "snip2DiagRect", "snipRoundRect")
LONE_ADJ = re.compile(
    r'(<a:prstGeom prst="(?:' + "|".join(TWO_ADJ_SHAPES) + r')"\s*>\s*<a:avLst>\s*)'
    r'<a:gd name="adj" (fmla="[^"]*")\s*/>'
)


def fix_xml(text: str) -> tuple[str, int]:
    return LONE_ADJ.subn(r'\1<a:gd name="adj1" \2/><a:gd name="adj2" fmla="val 0"/>', text)


def fix_deck(path: Path) -> int:
    """고친 도형 수를 낸다. 고칠 것이 있을 때만 파일을 다시 쓴다(항목 차례 · 압축 방식 그대로)."""
    with zipfile.ZipFile(path) as zf:
        entries = [(zi, zf.read(zi)) for zi in zf.infolist()]
    total = 0
    out = []
    for zi, data in entries:
        if zi.filename.endswith(".xml") and b"<a:prstGeom" in data:
            text, n = fix_xml(data.decode("utf-8"))
            if n:
                data = text.encode("utf-8")
                total += n
        out.append((zi, data))
    if total:
        tmp = path.with_name(path.name + ".tmp")
        with zipfile.ZipFile(tmp, "w") as zf:
            for zi, data in out:
                zf.writestr(zi, data)
        tmp.replace(path)
    return total


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    code = 0
    for arg in argv:
        path = Path(arg)
        try:
            n = fix_deck(path)
        except (OSError, zipfile.BadZipFile) as e:
            print(f"{path}: .pptx 로 못 읽었다 — {e}", file=sys.stderr)
            code = 2
            continue
        print(f"{path}: 도형 {n}개 고침" if n else f"{path}: 고칠 것 없음")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
