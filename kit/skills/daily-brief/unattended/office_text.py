"""첨부로 온 엑셀 · 워드 · 파워포인트를 AI 가 읽을 글로 푼다 — 엑셀은 칸 주소와 화면에 보이는 숫자 꼴 · 식까지, 워드는 문단과 표, 파워포인트는 장마다의 글과 발표자 메모를 내고, 큰 시트는 앞만 풀며, 그림 · 차트 · 칸이나 글에 단 메모는 몇 개인지만 댄다. 준 파일
하나만 읽고 아무것도 안 쓴다.

    text = read(path)        # 받는 꼴이 아니거나 감긴(DRM) 파일이면 `CannotRead` — 부르는 쪽이 감긴 문서를 읽는 손으로 넘긴다

엑셀의 숫자는 그 칸이 화면에 보이는 꼴(천 단위 · 소수 자리 · 백분율 · 날짜)로 낸다 — 사람이 보고서에서 보는 숫자와 같은 글자라야 짚은 자리를 사람이 찾는다. 셈이
든 칸은 「{=식}」을 달아, 손으로 친 합계와 셈한 합계를 읽는 쪽이 가른다. 그림 · 차트 · 메모에만 있는 것은 못 푼다 — 몇 개가 남았는지 머리에 댄다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
import posixpath
import re
import zipfile
import zlib
from xml.etree import ElementTree as ET

READS = (".xlsx", ".xlsm", ".docx", ".pptx")
ZIP_HEAD = b"PK"                               # 감긴 파일은 이 머리로 안 시작한다
ENTRY_MOST = 64 * 1024 * 1024                  # zip 속 한 조각이 풀려 이만큼을 넘으면 안 읽는다 — 부푸는 zip 을 막는다
CELLS_MOST = 40_000                            # 한 시트에서 푸는 칸 — 원장 같은 큰 시트는 앞만 풀고 그렇다고 댄다
FORMULA_MOST = 60                              # 칸에 다는 식의 길이
EPOCH = dt.datetime(1899, 12, 30)              # 엑셀 날짜 숫자의 처음
DATE_IDS = {*range(14, 23), *range(27, 37), *range(45, 48), *range(50, 59)}   # 엑셀이 미리 정한 날짜 · 시각 꼴의 번호
DATE_END = 2958466                               # 엑셀이 아는 마지막 날(9999-12-31)의 다음 — 그 밖의 수는 날짜 꼴이어도 화면에 날짜로 안 선다
FILLED = "이어 채운 식"                              # 채우기로 늘린 식은 첫 칸에만 글이 남는다 — 그래도 셈한 칸이다
PERCENT_IDS = {9: "0%", 10: "0.00%"}
PLAIN_IDS = {1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 37: "#,##0", 38: "#,##0", 39: "#,##0.00", 40: "#,##0.00"}


class CannotRead(Exception):
    """이 손이 못 푸는 파일 — 받는 꼴이 아니거나, 감겼거나, 깨졌다."""


def read(path: pathlib.Path) -> str:
    """파일 하나 → 자리가 든 글. 못 풀면 `CannotRead`."""
    how = {".xlsx": sheets_text, ".xlsm": sheets_text, ".docx": word_text, ".pptx": slides_text}.get(path.suffix.lower())
    if how is None:
        raise CannotRead(f"{path.suffix or '확장자 없는'} 파일은 이 손이 못 푼다")
    try:
        with path.open("rb") as f:
            if f.read(2) != ZIP_HEAD:
                raise CannotRead("감긴 문서이거나 옛 꼴이다")
        with zipfile.ZipFile(path) as z:
            return how(z)
    except (OSError, zipfile.BadZipFile, zlib.error, ET.ParseError, LookupError, ValueError, ArithmeticError, AttributeError, RuntimeError) as exc:
        raise CannotRead(f"파일을 못 풀었다({type(exc).__name__})") from exc


def part(z: zipfile.ZipFile, name: str) -> ET.Element | None:
    """zip 속 XML 한 조각 — 없으면 None, 너무 크면 `CannotRead`."""
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > ENTRY_MOST:
        raise CannotRead(f"속 조각이 너무 크다({name})")
    return ET.fromstring(z.read(info))


def tag(el: ET.Element) -> str:
    """이름공간을 뗀 태그 이름."""
    return el.tag.rsplit("}", 1)[-1]


def kids(el: ET.Element | None, name: str) -> list[ET.Element]:
    """바로 아래 그 이름의 자식들."""
    return [] if el is None else [k for k in el if tag(k) == name]


def deep(el: ET.Element | None, name: str) -> list[ET.Element]:
    """깊이 안 가리고 그 이름의 것들 — 문서 차례대로."""
    return [] if el is None else [k for k in el.iter() if tag(k) == name]


def relation(el: ET.Element) -> str:
    """관계 번호(`r:id`) — 이름공간 없는 `id`(장의 번호)와 가른다."""
    return next((v for k, v in el.attrib.items() if k.startswith("{") and k.endswith("}id")), "")


def links_of(z: zipfile.ZipFile, name: str) -> dict[str, str]:
    """그 조각이 가리키는 다른 조각 — 관계 번호 → zip 속 자리."""
    folder, _, base = name.rpartition("/")
    return {r.get("Id") or "": posixpath.normpath(posixpath.join("/", folder, r.get("Target") or "")).lstrip("/")
            for r in kids(part(z, f"{folder}/_rels/{base}.rels"), "Relationship")}


def pictures(z: zipfile.ZipFile, root: str) -> str:
    """글로 못 옮긴 그림 · 차트 · 메모(칸이나 글 곁에 단 말)가 몇인가 한 줄 — 없으면 빈 글."""
    names = z.namelist()
    notes = sum(len(deep(part(z, n), "comment")) + len(deep(part(z, n), "cm")) for n in names if re.match(rf"{root}/comments[^/]*(/[^/]+)?\.xml$", n))
    shots = sum(n.startswith(f"{root}/media/") for n in names)
    charts = sum(bool(re.match(rf"{root}/charts/chart\d+\.xml$", n)) for n in names)
    said = " · ".join(filter(None, (f"그림 {shots}개" if shots else "", f"차트 {charts}개" if charts else "", f"메모 {notes}개" if notes else "")))
    return f"(글로 못 옮긴 것 — {said}. 거기에만 있는 말과 숫자는 이 글에 없다)\n" if said else ""


# ── 엑셀 ────────────────────────────────────────────────────────────────────

def sheets_text(z: zipfile.ZipFile) -> str:
    """통합 문서 → 시트마다 「## 시트 「이름」」과 빈 칸을 뺀 행들. 감춘 시트도 내고 감췄다고 댄다."""
    book, links = part(z, "xl/workbook.xml"), links_of(z, "xl/workbook.xml")
    shared = ["".join(t.text or "" for t in deep(si, "t")) for si in kids(part(z, "xl/sharedStrings.xml"), "si")]
    shapes = cell_shapes(part(z, "xl/styles.xml"))
    out = [pictures(z, "xl")]
    for s in deep(book, "sheet"):
        sheet = part(z, links.get(relation(s), ""))
        hidden = " (감춘 시트)" if s.get("state", "visible") != "visible" else ""
        out.append(f"## 시트 「{s.get('name')}」{hidden}\n" + (sheet_rows(sheet, shared, shapes) or "(빈 시트)"))
    return "\n\n".join(filter(None, out)) + "\n"


def cell_shapes(styles: ET.Element | None) -> list[str]:
    """칸 꼴 번호 → 숫자 꼴 글. 날짜 꼴은 「date」."""
    own = {int(f.get("numFmtId") or 0): f.get("formatCode") or "" for f in deep(styles, "numFmt")}
    out = []
    for group in kids(styles, "cellXfs"):
        for xf in kids(group, "xf"):
            n = int(xf.get("numFmtId") or 0)
            code = own.get(n) or PERCENT_IDS.get(n) or PLAIN_IDS.get(n) or ""
            out.append("date" if n in DATE_IDS or is_date(code) else code)
    return out


def is_date(code: str) -> bool:
    """숫자 꼴 글이 날짜 · 시각 꼴인가 — 따옴표 · 대괄호 안의 글자를 걷고 본다."""
    bare = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", code)
    return bool(re.search(r"[yYdDhH]", bare)) and not re.search(r"[#0]", bare)


def sheet_rows(sheet: ET.Element | None, shared: list[str], shapes: list[str]) -> str:
    """시트의 행들 — 「A4 합계 | B4 1,950 {=SUM(B1:B3)}」. `CELLS_MOST` 를 넘으면 앞만 내고 그렇다고 댄다."""
    lines, count = [], 0
    for row in deep(sheet, "row"):
        cells = [said for c in kids(row, "c") if (said := cell_said(c, shared, shapes))]
        if cells:
            lines.append(" | ".join(cells))
            count += len(cells)
        if count > CELLS_MOST:
            lines.append(f"(칸이 많아 앞의 {count:,}칸까지만 풀었다 — 그 아래는 원본에 있다)")
            break
    return "\n".join(lines)


def cell_said(c: ET.Element, shared: list[str], shapes: list[str]) -> str:
    """칸 하나 — 「주소 값」에 식이 있으면 「{=식}」. 빈 칸은 빈 글."""
    value = next((v.text or "" for v in kids(c, "v")), "")
    kind = c.get("t") or "n"
    if kind == "s" and value:
        value = shared[int(value)]
    elif kind == "inlineStr":
        value = "".join(t.text or "" for t in deep(c, "t"))
    elif kind == "b":
        value = {"1": "TRUE", "0": "FALSE"}.get(value, value)
    elif kind == "n" and value:
        at = int(c.get("s") or 0)
        value = number_said(value, shapes[at] if at < len(shapes) else "")
    formula = next((f.text or FILLED for f in kids(c, "f")), "")
    value = " ".join(value.split())
    if not value and not formula:
        return ""
    return f"{c.get('r')} {value or '(셈한 값이 안 남았다)'}" + (f" {{={formula[:FORMULA_MOST]}}}" if formula else "")


def number_said(raw: str, code: str) -> str:
    """숫자 칸의 값 → 그 칸이 화면에 보이는 글자. 모르는 꼴은 군더더기 없는 숫자로."""
    x = float(raw)
    if code == "date" and 0 <= x < DATE_END:
        at = EPOCH + dt.timedelta(days=x)
        return f"{at:%Y-%m-%d}" if x == int(x) else f"{at:%H:%M}" if x < 1 else f"{at:%Y-%m-%d %H:%M}"
    main = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.|_.|\*.', "", code.split(";")[0])
    if not re.search(r"[#0]", main):
        return f"{x:,.10g}" if abs(x) < 1e10 else f"{x:,.0f}"
    digits = re.search(r"\.([0#]+)", main)
    places = len(digits.group(1)) if digits else 0
    if "%" in main:
        return f"{x * 100:,.{places}f}%"
    scale = len(re.search(r"[0#](,*)[^0#,]*$", main).group(1))
    return f"{x / 1000 ** scale:,.{places}f}"


# ── 워드 ────────────────────────────────────────────────────────────────────

def word_text(z: zipfile.ZipFile) -> str:
    """워드 문서 → 문단과 표를 문서 차례대로. 표는 「[표 N]」 아래 행마다 「1행: 칸 | 칸」. 지운 글(변경 추적)은 안 싣는다."""
    body = next(iter(kids(part(z, "word/document.xml"), "body")), None)
    if body is None:
        raise CannotRead("워드 본문이 없다")
    out, tables = [pictures(z, "word")], 0
    for el in blocks(body):
        if tag(el) == "p":
            out.append(para_text(el))
        else:
            tables += 1
            out.append(f"[표 {tables}]\n" + "\n".join(table_rows(el)))
    return "\n".join(x for x in out if x.strip()) + "\n"


def blocks(body: ET.Element) -> list[ET.Element]:
    """본문의 문단 · 표를 차례대로 — 내용 컨트롤(sdt) 안의 것도 편다."""
    out = []
    for el in body:
        if tag(el) in ("p", "tbl"):
            out.append(el)
        elif tag(el) == "sdt":
            out += [b for c in kids(el, "sdtContent") for b in blocks(c)]
    return out


def para_text(p: ET.Element) -> str:
    """문단 하나의 글 — 탭 · 줄 나눔은 빈칸."""
    return "".join((e.text or "") if tag(e) == "t" else " " if tag(e) in ("tab", "br") else "" for e in p.iter()).strip()


def table_rows(tbl: ET.Element) -> list[str]:
    """표의 행들 — 「N행: 칸 | 칸」. 워드 · 파워포인트의 표가 같은 짜임이다(tr · tc · p)."""
    return [f"{n}행: " + " | ".join(" ".join(filter(None, map(para_text, deep(tc, "p")))) for tc in kids(tr, "tc"))
            for n, tr in enumerate(kids(tbl, "tr"), start=1)]


# ── 파워포인트 ─────────────────────────────────────────────────────────────

def slides_text(z: zipfile.ZipFile) -> str:
    """슬라이드 묶음 → 장마다 「## N장」과 글 상자 · 표 · 발표자 메모."""
    links = links_of(z, "ppt/presentation.xml")
    out = [pictures(z, "ppt")]
    for n, sid in enumerate(deep(part(z, "ppt/presentation.xml"), "sldId"), start=1):
        name = links.get(relation(sid), "")
        out.append(f"## {n}장\n" + "\n".join([*shape_lines(part(z, name)), *note_lines(z, name)]))
    return "\n\n".join(filter(None, out)) + "\n"


def shape_lines(slide: ET.Element | None) -> list[str]:
    """장 하나의 글 줄 — 표는 행으로, 나머지는 문단으로. 표 안의 문단은 다시 안 낸다."""
    out: list[str] = []
    tables = deep(slide, "tbl")
    inside = {id(p) for t in tables for p in deep(t, "p")}
    for el in ([] if slide is None else slide.iter()):
        if tag(el) == "tbl":
            out += [f"[표 {tables.index(el) + 1}]", *table_rows(el)]
        elif tag(el) == "p" and id(el) not in inside and (text := para_text(el)):
            out.append(text)
    return out


def note_lines(z: zipfile.ZipFile, name: str) -> list[str]:
    """그 장의 발표자 메모 — 없으면 빈 것."""
    note = next((to for to in links_of(z, name).values() if "/notesSlides/" in to), "")
    lines = [t for p in deep(part(z, note), "p") if (t := para_text(p)) and not t.isdigit()] if note else []
    return ["(발표자 메모)", *lines] if lines else []
