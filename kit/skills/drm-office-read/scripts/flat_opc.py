"""워드 Flat OPC 되감기 — 워드가 `Document.WordOpenXML` 로 내는 한 장짜리 XML 패키지를 `.docx`(zip) 바이트로 되감는다.
판단이 없는 규격 변환이라 산출이 입력에만 달린다. 앱 설정을 안 읽는다.
⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/flat_opc.py`(같은 저장소 · 같은 판)이고,
  고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

⚠ **진본은 claude-config `seeds/office/flat_opc.py` 한 자리다** — 되감기의 규격과 난간은 거기서 자란다. 받는 쪽은 둘이다: 스킬
  drm-office-read `scripts/flat_opc.py`(같은 저장소의 빌린 사본 — 짓는 손 `plain_build.py` 가 싣는다) · 아뜰리에 `app/flat_opc.py`(곁말 든 사본 —
  `app/office_com.py` 가 싣는다). 둘 다 `borrowed_check` 가 낡음을 잰다. 실패는 이 파일의 예외 하나(`FlatOpcFailed`)로만 나가고,
  받는 쪽이 제 낱말로 싼다(`BuildFailed` · `ComFailed`) — 여기서 앱 모듈을 import 하면 한 벌이 두 자리에서 못 선다.

무는 검사 — claude-config `_check/skills/drm-office-read/check_strip.py` 「워드 되감기」(스킬 사본을 싣는다 · 워드가 실제로
낸 Flat OPC 셋이 입력이다) · 아뜰리에 `_check/pack_check.py` §11(평범한 검체를 규격대로 폈다 되감는다).
"""
import base64
import io
import zipfile
from xml.dom import minidom

# Flat OPC — 워드가 `Document.WordOpenXML` 로 내는 **한 장짜리 XML 패키지**(MS-OI29500 부록).
# 파트마다 이름과 콘텐츠 형식이 붙어 있고 본문은 XML 이면 `pkg:xmlData`, 이진이면
# `pkg:binaryData`(base64) 에 든다. zip 으로 되감는 데 필요한 것이 그 셋뿐이다.
PKG_NS = "http://schemas.microsoft.com/office/2006/xmlPackage"
# OPC 의 `[Content_Types].xml` 이름공간. **Flat OPC 에는 그 파일이 없다** — 콘텐츠 형식이
# 파트마다 붙어 오므로 되감는 쪽이 그걸로 세운다.
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
# 되감은 패키지가 진짜 워드 문서인가를 가르는 자리 — 규격이 정한 본문 파트 이름이다.
MAIN_PART = "word/document.xml"
# zip 항목에 박는 고정 시각 — 같은 입력이 늘 같은 바이트를 내게 한다(아뜰리에 #370 ③). 값보다 고정이라는
# 것이 요점이다.
ZIP_EPOCH = (2026, 1, 1, 0, 0, 0)


class FlatOpcFailed(Exception):
    """되감기가 진 까닭 한 줄 — 받는 쪽이 제 예외로 싼다."""


def _pkg_children(node, local):
    """`pkg:` 이름공간의 **바로 아래** 자식만 — 깊이 훑으면 본문 속 같은 이름을 주울 수 있다."""
    return [n for n in node.childNodes
            if n.nodeType == n.ELEMENT_NODE and n.namespaceURI == PKG_NS
            and n.localName == local]


def _ext_of(name):
    """파트 이름의 확장자(소문자) — 없으면 빈 글자. `[Content_Types].xml` 의 Default 가 이걸로 선다."""
    tail = name.rsplit("/", 1)[-1]
    return tail.rsplit(".", 1)[-1].lower() if "." in tail else ""


def _write(z, name, data):
    """zip 항목 하나 — 시각은 `ZIP_EPOCH` 고정이라 산출이 입력에만 달린다."""
    info = zipfile.ZipInfo(name, date_time=ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, data)


def _zip_opc(parts):
    """(이름, 콘텐츠 형식, 바이트) 목록 → OPC zip 바이트 — `[Content_Types].xml` 을 세워 얹는다.

    규격이 정한 꼴 그대로다: 확장자마다 `Default` 하나, 그 기본과 다른 파트만 `Override`. 확장자 하나에
    형식이 여럿이면(`.xml` 이 늘 그렇다) 가장 많은 쪽이 기본이 되고 나머지가 Override 로 간다 — 어느
    쪽을 골라도 규격상 같은 패키지라, 고르는 자를 하나로 두어 같은 입력이 늘 같은 바이트를 낸다(같은
    수면 먼저 나온 것 · dict 가 차례를 든다).

    ⚠ **항목은 `_write` 로만 쓴다** — `writestr` 에 이름 글자를 주면 항목마다 지금 시각이 박혀 같은 입력이
    판마다 다른 바이트가 된다. 원본 시각은 쓸 수 없다 — Flat OPC 는 파트 시각을 안 싣는다.
    """
    counts = {}
    for name, ctype, _data in parts:
        ext = _ext_of(name)
        if ext:
            counts.setdefault(ext, {})
            counts[ext][ctype] = counts[ext].get(ctype, 0) + 1
    default = {ext: sorted(by.items(), key=lambda kv: -kv[1])[0][0]
               for ext, by in counts.items()}
    types = [XML_DECL, f'<Types xmlns="{CT_NS}">']
    types += [f'<Default Extension="{ext}" ContentType="{ct}"/>'
              for ext, ct in default.items()]
    types += [f'<Override PartName="/{name}" ContentType="{ctype}"/>'
              for name, ctype, _data in parts if default.get(_ext_of(name)) != ctype]
    types.append("</Types>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        # 규격은 `[Content_Types].xml` 을 패키지의 첫 항목으로 두라고 한다 — 읽개 태반은
        # 차례를 안 보지만, 안 지킬 까닭도 없다.
        _write(z, "[Content_Types].xml", "".join(types).encode("utf-8"))
        for name, _ctype, data in parts:
            _write(z, name, data)
    return buf.getvalue()


def flat_opc_to_docx(xml):
    """Flat OPC 패키지 글자 → `.docx`(zip) 바이트. 꼴이 아니거나(`<` 로 안 열거나 뿌리가 `pkg:package` 가
    아니다) 본문 파트(`MAIN_PART`)가 없으면 `FlatOpcFailed`.

    ⚠ **`minidom` 이라야 한다 — 접두사를 글자 그대로 지킨다.** `ElementTree` 는 파싱하면서 접두사를
    버리고 `ns0:` 로 다시 짓는데, OOXML 은 속성 값 안에 접두사를 글자로 적는다(`mc:Ignorable="w14 wp14"`
    · `w:val` 의 스타일 참조). 다시 지은 접두사 아래서 그 값들은 없는 이름공간을 가리키고, 읽개마다
    다르게 넘어진다. `minidom` 은 태그 이름을 적힌 대로 들고 있다가 `toxml()` 로 그대로 돌려준다.
    """
    # 앞의 BOM·공백을 걷는다 — 파워셸이 앞에 무엇을 흘려도 XML 은 `<` 로 열어야 한다.
    # 글자를 **이름으로** 적는다: 눈에 안 보이는 문자를 소스에 박으면 다음에 여는 사람이 지운다.
    text = (xml or "").lstrip("\N{ZERO WIDTH NO-BREAK SPACE} \t\r\n")
    if not text.startswith("<"):
        raise FlatOpcFailed("Flat OPC 가 아니다 — `<` 로 안 연다")
    try:
        dom = minidom.parseString(text.encode("utf-8"))
    except Exception as exc:
        raise FlatOpcFailed(f"Flat OPC 를 못 읽었다: {exc}") from None
    pkg = dom.documentElement
    if pkg.namespaceURI != PKG_NS or pkg.localName != "package":
        raise FlatOpcFailed(f"Flat OPC 가 아니다 — 뿌리가 {pkg.tagName!r} 이다")
    # 파트 뿌리가 제 이름공간을 다 적는 것이 이 규격의 꼴이지만, 뿌리에만 적힌 것이 있으면
    # 잘라내는 순간 접두사가 미아가 된다. **없는 것만** 옮겨 붙인다 — 안 쓰는 선언은 무해하다.
    # 워드가 실제로 내는 Flat OPC 가 이 꼴이다(뿌리에만 적는다 — 스킬 drm-office-read 의 검사 표본).
    inherited = [(a.name, a.value) for a in pkg.attributes.values()
                 if a.name == "xmlns" or a.name.startswith("xmlns:")]
    parts = []
    for part in _pkg_children(pkg, "part"):
        name = part.getAttributeNS(PKG_NS, "name").lstrip("/")
        ctype = part.getAttributeNS(PKG_NS, "contentType")
        if not name:
            continue
        data = None
        for node in _pkg_children(part, "xmlData"):
            roots = [n for n in node.childNodes if n.nodeType == n.ELEMENT_NODE]
            if not roots:
                continue
            for qname, value in inherited:
                if not roots[0].hasAttribute(qname):
                    roots[0].setAttribute(qname, value)
            data = (XML_DECL + roots[0].toxml()).encode("utf-8")
        for node in _pkg_children(part, "binaryData"):
            data = base64.b64decode("".join(
                n.data for n in node.childNodes
                if n.nodeType in (n.TEXT_NODE, n.CDATA_SECTION_NODE)))
        if data is not None:
            parts.append((name, ctype, data))
    if not any(name == MAIN_PART for name, _c, _d in parts):
        raise FlatOpcFailed(f"되감은 패키지에 `{MAIN_PART}` 이 없다 — 파트 {len(parts)}개")
    return _zip_opc(parts)
