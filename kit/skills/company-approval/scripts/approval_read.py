"""양식 목록 · 양식 틀 · 결재함의 줄 · 문서 한 건을 어떤 칸으로 보이나를 정한다 — 상태의 말, 결재선과 의견 · 참조 · 배포 · 관련 문서, 첨부는 이름과 크기까지(받지 않는다), 감춘 글을 걷은 본문을 한 번에 몇 글자까지 싣나가 여기 있고, 휴가는
`approval_leave` 가 뽑는다. 결재 앱에 묻기만 하고 아무것도 바꾸지 않는다.

부르는 꼴 — 입구(approval.py)가 ``run(app, args, start)`` 하나를 부른다: app 은 세션을 쥔 ``iams.App``, args 는 입구의 argparse 값,
start 는 읽기라 None. 답은 dict(JSON 하나로 찍힌다). 멈출 때는 ``ep_command.Stop``.

짜임 — 명령마다 손 하나(``forms`` · ``form`` · ``box`` · ``read``)가 손가락을 엮기만 한다. 손가락은 일 하나씩이고 아래로만 부른다:
앱에 묻는 것은 ``iams.App`` 의 ``tx`` · ``page`` 뿐이고, 줄 꼴 · 본문 풀기 · 답 맞추기는 앱을 모른다.

- 결재함 — 손은 하나다. 함마다 다른 것(거래 · PROG_KIND · NO_WAIT · 기간 칸 · 줄의 요청자 · 때 칸)은 표 ``approval_table.BOXES`` 가 든다
- 문서 열쇠 — 앱의 문서는 ``APPR_DOC_ID`` 와 판 셋(OVN · AVN · APVN)으로 선다. 답의 ``id`` 는 그 넷을 「.」 로 이은 글자다 — 꼴의 주인은
  바탕 ``iams``(``key_of`` · ``doc_of``)이고, read · open · 쓰기의 --from · --draft · --link 가 그대로 받는다. 열쇠 칸이 빠진 줄은 id 를 안 싣는다
- 결재함의 기간 · 조회 칸도 바탕 ``iams``(``period`` · ``box_query``)가 든다 — 창 손이 같은 꼴로 함을 본다
- 본문 — 문서 화면의 ``FORM_TYPE`` 이 가른다. HTML · MIME 은 ``selectApprDetails`` 의 ``contents`` 가 본문 HTML 이라 형제 스킬
  company-mail 의 ``visible`` 이 글자로 푼다(숨긴 글은 걷고 그 수를 ``hidden`` 에). AI(SR 같은 시스템 연계 문서)는 ``contents`` 가 XML 자료라
  칸마다 「이름: 값」 한 줄로 푼다 — 앱의 AI 보기 화면은 글을 스크립트로 그려, 받은 HTML 에는 글이 없다
- 첨부는 이름 · 크기까지 — 받지 않는다. 첨부가 있으면 답의 ``next`` 가 창에서 여는 길을 댄다
- 의견 · 자료의 칸 — 남이 쓴 값의 꺾쇠는 HTML 태그일 때만 푼다. 「<kim@posco.com>」 같은 꺾쇠 글은 글이다(``words_kept``)
- 내는 것 — 답 하나가 ``OUT_BYTES`` 를 안 넘는다. 넘으면 줄 · 본문을 덜고 ``more`` 가 이어 읽는 인자를 댄다
"""

from __future__ import annotations

import dataclasses
import json
import pathlib
import re
from datetime import date
from html.parser import HTMLParser

import ep_command  # 입구가 ep-login 의 자리를 sys.path 에 넣었다
from ep_command import EXIT_ARGS, OUT_BYTES, Stop

import approval_table as table   # 표(BOXES · GRADES · INDENT) — 입구를 싣지 않는다
import iams        # 바탕 — 앱 안의 주소 · 문서 열쇠 · 결재함의 기간 · 화면의 데이터셋. 묻기는 받은 app 으로

HERE = pathlib.Path(__file__).resolve().parent
MAIL_SCRIPTS = HERE.parents[1] / "company-mail" / "scripts"     # 형제 스킬 — 본문 HTML 을 푸는 손(``visible``)이 사는 자리
JOBS = "/iams/commonSearch/documentsDAO/selectNewDocPopupJobList.ex"    # 새 문서 창의 업무 목록
FORMS = "/iams/commonSearch/documentsDAO/selectNewDocPopupFormList.ex"  # 업무 하나의 양식 목록
FORM_ID = re.compile(r"[0-9A-Za-z_]+")                         # 양식 id 의 꼴 — 주소 · 파일 이름에 그대로 들어간다
READ_FIRST = 6000                  # read 가 한 번에 싣는 본문 글자 수의 위 — 한글 본문은 OUT_BYTES 가 먼저 끊는다
HIDDEN_XML = ("_IP",)              # AI 자료에서 안 내는 칸 이름의 끝 — 사람 PC 의 주소
AI_TYPE = "AI"                     # 시스템 연계 문서의 양식 꼴 — contents 가 XML 자료
HTML_VALUE = re.compile(r"<(?:[a-zA-Z]|!--)[^>]*>")   # 남이 쓴 값이 HTML 조각인가
# HTML 의 태그 이름 — 이 밖의 이름을 단 꺾쇠(메일 주소 · 낱말)는 글이다. 이름에 앞가지가 붙은 것은 오피스가 다는 태그다
HTML_TAGS = frozenset("""a abbr acronym address applet area article aside audio b base basefont bdi bdo bgsound big blink blockquote body br button
    canvas caption center cite code col colgroup data datalist dd del details dfn dialog dir div dl dt em embed fieldset figcaption figure font
    footer form frame frameset h1 h2 h3 h4 h5 h6 head header hgroup hr html i iframe image img input ins isindex kbd keygen label layer legend li
    link listing main map mark marquee math menu menuitem meta meter nav nobr noembed noframes noscript object ol optgroup option output p param
    picture plaintext portal pre progress q rb rp rt rtc ruby s samp script search section select slot small source span strike strong style sub
    summary sup svg table tbody td template textarea tfoot th thead time title tr track tt u ul var video wbr xml xmp""".split())
OFFICE_TAG = re.compile(r"(?:o|v|w|m|x|st1):[a-z]\w*")
HIDING = frozenset({"style", "hidden", "bgcolor"})   # 이 속성을 단 꺾쇠는 이름을 몰라도 태그다 — 글로 두면 브라우저가 숨기는 글이 답에 선다
CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.S)
# 줄에 상태 말(RESULT_STATUS_NM)이 없는 함(결재완료함 · 기안 함)의 상태 코드 → 말 — 말을 싣는 함의 답이 든 짝 그대로. 표에 없는 코드는 그대로 낸다
STATE_WORD = {"APPROVED": "결재승인", "CANCELED": "결재취소", "RETURNED": "결재반려", "REMOVED": "폐기", "SAVED": "저장완료",
              "NONE": "새 문서"}


# ── 결재함 ───────────────────────────────────────────────────────────────
def first(row: dict, keys) -> str | None:
    """줄에서 ``keys`` 의 차례로 처음 찬 칸의 값."""
    return next((row[k] for k in keys if row.get(k) not in (None, "")), None)


def box_line(box: dict, row: dict) -> dict:
    """앱의 목록 줄 → 답의 줄 — 문서 열쇠 · 제목 · 요청자와 부서 · 때 · 상태 · 시스템과 업무 · 문서 번호. 빈 칸은 안 싣는다."""
    line = {"id": iams.key_of(row), "subject": row.get("SUBJECT"), "who": first(row, box["who"]),
            "dept": first(row, ("REQ_DEPT_NM_KR", "DEPT_NM_KR")), "when": first(row, box["when"]),
            "state": row.get("RESULT_STATUS_NM") or STATE_WORD.get(row.get("RESULT_STATUS"), row.get("RESULT_STATUS")),
            "system": row.get("LEGACY_NAME_KR"), "job": row.get("LEGACY_JOB_NAME_KR"), "no": row.get("APPR_DOC_NO")}
    if row.get("APPR_TYPE") in (box.get("by_type") or {}):
        line["as"] = row.get("APPR_TYPE_NM") or row["APPR_TYPE"]   # 결재하기 함의 참조 줄 — 창이 참조 의견 창으로 열린다
    return {k: v for k, v in line.items() if v not in (None, "")}


SISTERS = (("sent", "sent-done", "sent-stopped"), ("progress", "done", "stopped"))   # 한 문서가 옮겨 다니는 함들 — 내가 올린 것 · 내가 거친 것(결재할 차례인 함은 비면 정말 없는 것이라 안 든다)


def box(app, args) -> dict:
    """box — 함 하나의 줄. 표에서 함을 고르고 → 기간 · 조회 칸 → 거래 하나 → 줄 꼴 → 답 크기에 맞춘다."""
    one = table.BOXES[args.box]
    span = iams.period(one, args.since, args.until, date.today())
    rows = [box_line(one, r) for r in iams.box_rows(app, one, span, args.words)]
    out = {"box": args.box, "word": one["word"], "count": len(rows)}
    for word, day in zip(("since", "until"), span or ()):
        if day:
            out[word] = day.isoformat()
    if not rows and (hint := empty_next(args.box, span, args.words)):
        out["next"] = hint
    again = again_args(args.box, span, args.words)
    start = max(0, args.start or 0)
    return ep_command.fit_rows(out, "rows", rows, start, max(0, len(rows) - start), lambda end: f"다음: box {again} --from {end} 로 이어 본다",
                               OUT_BYTES, indent=table.INDENT)


def empty_next(name: str, span, words: str | None) -> str:
    """0 건일 때의 다음 걸음 — 건 것(제목 말 · 기간)과 같은 문서가 설 수 있는 곁 함만 든다. 거른 것이 없고 곁 함도 없으면 빈 글자."""
    steps = []
    if words:
        steps.append("제목은 글자가 맞아야 걸린다 — 더 짧은 말 · 다른 말로 바꾸거나 --subject 를 빼고 줄을 읽어 고른다")
    if span:
        lo, hi = span
        steps.append(f"본 기간은 {lo or '처음'} ~ {hi or '오늘'} 뿐이다 — --since · --until 로 앞 기간을 본다(한 번에 {iams.BOX_MONTHS} 달까지)")
    if sisters := next((g for g in SISTERS if name in g), ()):
        steps.append("같은 문서가 다른 함에 있을 수 있다 — " + " · ".join(f"{s}({table.BOXES[s]['word']})" for s in sisters if s != name))
    return "다음: 「없다」로 답하기 전에 — " + " · ".join(steps) if steps else ""


def again_args(name: str, span, words: str | None) -> str:
    """이어 보는 부름의 인자 — 같은 함 · 같은 기간(기본 기간도 그날로 박는다 — 날이 바뀌어도 같은 줄이 이어진다 · 안 준 쪽은 안 싣는다) · 같은 제목 말."""
    parts = [name]
    for flag, day in zip(("--since", "--until"), span or ()):
        if day:
            parts.append(f"{flag} {day.isoformat()}")
    if words:
        parts.append(f"--subject {json.dumps(words, ensure_ascii=False)}")
    return " ".join(parts)


# ── 양식 ─────────────────────────────────────────────────────────────────
def jobs(app) -> list[dict]:
    """새 문서 창의 업무들 — 「전체」(열쇠 없는 줄)는 뺀다."""
    return [j for j in app.tx(JOBS, {"paramMap": {}}).get("DS_RESULT") or [] if j.get("LEGACY_JOB_ID")]


def job_forms(app, job: dict) -> list[dict]:
    """업무 하나의 양식 줄 — FORM_ID · 이름 · 비고."""
    rows = app.tx(FORMS, {"paramMap": {"LEGACY_JOB_ID": job["LEGACY_JOB_ID"]}}).get("DS_RESULT") or []
    return [{k: v for k, v in (("id", r.get("FORM_ID")), ("title", (r.get("TITLE") or "").strip()), ("note", r.get("REMARK"))) if v} for r in rows]


def forms(app, args) -> dict:
    """forms — 업무마다 양식. 업무 목록 → 업무마다 양식 목록(새 문서 창의 두 칸과 같은 차례)."""
    out = [{"job": j["LEGACY_JOB_ID"], "word": j.get("LEGACY_JOB_NAME_KR"), "forms": job_forms(app, j)} for j in jobs(app)]
    return {"jobs": out, "count": sum(len(j["forms"]) for j in out),
            "next": "다음: form <FORM_ID> 로 그 양식의 기본 결재선 · 기본값 · 본문 틀을 본다(결재자 여럿을 받나도 거기서)"}


def seed_of(page: str, what: str) -> dict:
    """화면에 박힌 문서 한 줄(``iams.doc_row``) — 없거나 양식(FORM_ID)이 비면 Stop(인자). ``what`` 은 무엇을 열었나(멈추는 말)."""
    row = iams.doc_row(page)
    if row is None or not row.get("FORM_ID"):
        raise Stop(EXIT_ARGS, "args", f"앱이 {what}을 안 냈다 — 없거나 이 사람이 못 여는 것이다. 다음: forms · box 의 id 를 다시 본다", stepped=True)
    return row


def person(row: dict, name_keys, comment_key: str, when_key: str) -> dict:
    """결재선 · 참조의 한 사람 — 이름 · 부서 · 직책 · 구분 · 상태 · 때 · 의견 · 퇴직. 빈 칸은 안 싣는다. 의견은 남이 쓴 글이라 ``plain_value`` 가
    푼다 — 걷은 숨긴 덩이는 ``hidden`` 칸이 세고, 걸린 링크는 ``links`` 가 든다."""
    said = plain_value(row.get(comment_key))
    one = {"name": first(row, name_keys), "dept": row.get("DEPT_NAME_KR"), "title": first(row, ("JOB_RSP_NM_KR", "JOB_POSITION_NM_KR")),
           "as": row.get("APPR_TYPE_NAME"), "state": row.get("APPR_STATUS_NAME"), "when": row.get(when_key), "opinion": said.text,
           "retired": True if row.get("RETIRE_AT") == "YES" else None, "hidden": said.hidden or None,
           "links": reader().link_rows(said.links) or None}
    return {k: v for k, v in one.items() if v not in (None, "")}


def line_of(got: dict) -> list[dict]:
    """결재선 — 차례(APPR_LINE_SEQ · 합의는 같은 차례의 APPR_LINE_ORDR)대로."""
    rows = sorted(got.get("apprLineList") or [], key=lambda r: (r.get("APPR_LINE_SEQ") or 0, r.get("APPR_LINE_ORDR") or 0))
    return [person(r, ("USER_NAME_KR", "APPR_USER_NAME"), "APPR_COMMENT", "APPR_DT") for r in rows]


def defaults_of(seed: dict) -> dict:
    """문서 줄의 보안 등급 · 공개 · 보존 기한 — 코드와 사람 말."""
    grade = seed.get("OPEN_GRADE")
    return {"grade": grade, "grade_word": seed.get("OPEN_GRADE_NM") or table.GRADES.get(grade), "private": seed.get("READNG_LIMIT_AT"),
            "keep": seed.get("PRSRV_PERIOD"), "keep_word": seed.get("PRSRV_PERIOD_NM")}


def template_path(form_id: str) -> pathlib.Path:
    """양식 틀을 남기는 파일 — 임시 폴더 아래 ``iams.WORK_DIR/form_<FORM_ID>.html``."""
    return iams.work_dir() / f"form_{form_id}.html"


def save_template(form_id: str, html: str) -> str:
    """양식 틀 HTML 을 파일로 남기고 그 경로 — 쓰기 명령의 ``--body-file`` 은 이 파일을 고친 사본을 받는다."""
    path = template_path(form_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return str(path)


def form(app, args) -> dict:
    """form — 양식 하나의 틀. 새 문서 창(열어도 서버에 안 남는다) → 씨앗 · 다단 → 그 씨앗의 기본 결재선 · 본문 틀 → 틀을 파일로."""
    form_id = args.form_id.strip()
    if not FORM_ID.fullmatch(form_id):
        raise Stop(EXIT_ARGS, "args", f"양식 id 가 꼴이 아니다: {args.form_id!r}. 다음: forms 의 FORM_ID(IA011 꼴)를 그대로 준다", stepped=True)
    page = app.page(iams.NEW_DOC.format(form=form_id))
    seed = seed_of(page, f"양식 {form_id} 의 새 문서 창")
    got = iams.details(app, seed)
    cascade = iams.cascade_of(page)
    out = {"form": seed["FORM_ID"], "title": seed.get("SUBJECT"), "job": seed.get("LEGACY_JOB_ID"), "job_word": seed.get("LEGACY_JOB_NAME_KR"),
           "many_approvers": cascade, **defaults_of(seed), "line": line_of(got)}
    html = got.get("contents")
    if html and html.strip():
        out["template"] = save_template(seed["FORM_ID"], html)
        out["template_chars"] = len(html)
        out["template_text"] = fit_preview(reader().body(html).text)
    else:
        out["template"] = None
    out["next"] = ("다음: 본문은 template 파일을 고친 사본을 --body-file 로 준다(입력 칸이 없는 HTML 표다 — 본보기 글을 고쳐 쓴다)" if out["template"]
                   else "다음: 본문 틀이 없는 양식이다 — 본문 HTML 을 지어 --body-file 로 준다")
    if out["many_approvers"] is False:
        out["next"] += ". 이 업무는 결재자가 한 명이다 — 여럿이면 IA037 일반품의서로 쓴다"
    return {k: v for k, v in out.items() if v is not None or k in ("template", "many_approvers")}


TEMPLATE_TEXT = 1500               # form 답에 싣는 틀의 글자 — 무엇이 든 양식인지 보는 몫(통째는 template 파일)


def fit_preview(text: str) -> str:
    """틀의 글자 앞 ``TEMPLATE_TEXT`` 자 — 넘으면 줄임표를 단다."""
    return text if len(text) <= TEMPLATE_TEXT else text[:TEMPLATE_TEXT] + " …"


# ── 문서 읽기 ─────────────────────────────────────────────────────────────
def reader():
    """형제 스킬 company-mail 의 ``visible`` — 본문 HTML 을 글자로 푸는 한 손(숨긴 글 · 스크립트 · 보이지 않는 문자를 걷고 표는 한 행 한 줄)."""
    return ep_command.load("visible", MAIL_SCRIPTS)


def head_of(seed: dict) -> dict:
    """문서 화면의 문서 줄 → 답의 머리 — 열쇠 · 제목 · 상태 · 문서 번호 · 시스템과 업무 · 양식 · 보안 · 공개 · 보존."""
    one = {"id": iams.key_of(seed), "subject": seed.get("SUBJECT"), "state": seed.get("RESULT_STATUS"), "no": seed.get("APPR_DOC_NO"),
           "system": seed.get("LEGACY_NAME_KR"), "job": seed.get("LEGACY_JOB_NAME_KR"), "class": seed.get("APPR_CLASS_NAME_KR"),
           "form": seed.get("FORM_ID"), **defaults_of(seed)}
    return {k: v for k, v in one.items() if v not in (None, "")}


def ai_text(xml: str):
    """시스템 연계 문서의 XML 자료 → ``visible.Visible``(글은 「이름: 값」 줄). 값을 든 잎 칸마다 한 줄이고, 그 위 묶음(DS_…)이 바뀌면 머리 줄 하나 ·
    같은 묶음의 줄(row)마다 빈 줄로 가른다(깊이는 안 가린다). PC 주소 칸은 안 낸다. 값은 ``plain_value`` 가 푼다. XML 이 깨졌으면 CDATA 를
    벗긴 글을 통째로 ``visible`` 이 푼다 — HTML 풀이는 CDATA 안의 글을 버린다."""
    root = iams.xml_root(xml)
    if root is None:
        return reader().body(f'<div style="white-space:pre-line">{CDATA.sub(lambda m: m.group(1), xml)}</div>')   # 칸마다의 줄바꿈이 줄을 가른다
    lines, hidden, links, last_row, last_group = [], 0, (), None, None
    parents = {child: parent for parent in root.iter() for child in parent}
    for cell in root.iter():
        if len(cell) or cell is root:
            continue                                   # 값을 든 잎 칸만
        row = parents[cell]
        group = parents.get(row)
        if group is not None and group is not root and group is not last_group:
            lines += ["", f"[{group.tag}]"]
        elif row is not last_row and last_row is not None:
            lines.append("")
        last_row, last_group = row, group
        got = plain_value(cell.text)
        hidden += got.hidden
        if got.text and not cell.tag.endswith(HIDDEN_XML):
            lines.append(f"{cell.tag}: {got.text}")
            links += got.links
    return reader().Visible(reader().invisible("\n".join(lines).strip())[0], hidden, links=links)


class TagNames(HTMLParser):
    """값에 든 여는 꺾쇠의 이름 — 태그(``tags``)와 태그가 아닌 글(``words``). ``visible`` 과 같은 해석기라 이름을 같게 끊는다."""

    def __init__(self) -> None:
        super().__init__()
        self.tags, self.words = set(), set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        """여는 꺾쇠 하나 — 이름과 속성으로 태그인가 글인가를 가른다."""
        known = tag in HTML_TAGS or OFFICE_TAG.fullmatch(tag) or any(k in HIDING for k, _ in attrs)
        (self.tags if known else self.words).add(tag)


def words_kept(value: str) -> str:
    """태그가 아닌 꺾쇠(「<kim@posco.com>」)의 「<」 를 ``&lt;`` 로 바꾼 값 — HTML 풀이가 그 글을 안 버린다. ``<style>`` 이 든 값은 그대로 둔다 —
    아무 이름이나 숨길 수 있다."""
    seen = TagNames()
    seen.feed(value)
    seen.close()
    words = seen.words - seen.tags
    if not words or "style" in seen.tags:
        return value
    return re.sub(rf"<(?=/?(?:{'|'.join(map(re.escape, words))})[\s/>])", "&lt;", value, flags=re.I)


def plain_value(text: str | None):
    """남이 쓴 값 하나(XML 자료의 칸 · 결재 의견) → ``visible.Visible``(보이는 글 · 숨긴 덩이 수 · 링크). HTML 조각이면 ``visible`` 이 풀고, 아니면 보이지 않는 문자만 걷는다.
    태그가 아닌 꺾쇠 글은 어느 쪽에서도 남는다(``words_kept``)."""
    raw = (text or "").strip()
    value = words_kept(raw)
    if HTML_VALUE.search(value):
        got = reader().body(value)
        return dataclasses.replace(got, text=got.text.strip())
    return reader().Visible(reader().invisible(raw)[0].strip())


def body_of(form_type: str | None, contents: str | None):
    """본문 → ``visible.Visible``(글 · 숨긴 덩이 수 · 링크). HTML · MIME 은 ``visible`` 이 풀고, AI 는 XML 자료를 줄로 푼다."""
    if form_type == AI_TYPE or (contents or "").lstrip().startswith("<?xml"):
        return ai_text(contents or "")
    return reader().body(contents)


def attach_of(got: dict) -> list[dict]:
    """첨부 — 이름 · 확장자 · 크기만(받지 않는다)."""
    out = []
    for a in got.get("attachList") or []:
        one = {"name": iams.attach_name(a), "ext": a.get("FILE_EXT"), "size": a.get("FILE_SIZE"),
               "link": True if (a.get("ATTACH_TYPE") or "").upper() == "LINK" else None}
        out.append({k: v for k, v in one.items() if v not in (None, "")})
    return out


def refs_of(got: dict) -> list[dict]:
    """참조 — 사람마다 이름 · 부서 · 직책 · 상태 · 때 · 참조 의견."""
    return [person(r, ("REFRN_USER_NAME",), "REFRN_COMMENT", "REFRN_DT") for r in got.get("refrnList") or []]


def dist_of(got: dict) -> list[dict]:
    """배포 — 부서 · 사람의 이름과 꼴."""
    kinds = {"DEPARTMENT": "부서", "INDIVIDUAL": "사람"}
    return [{k: v for k, v in (("name", w.get("DISP_NAME")), ("kind", kinds.get(w.get("WDTB_TY"), w.get("WDTB_TY")))) if v}
            for w in got.get("wdtbList") or []]


def related_of(got: dict) -> list[dict]:
    """관련 문서 — 열쇠 · 제목 · 문서 번호 · 상태. 열쇠는 read · open 이 그대로 받는다."""
    out = []
    for r in got.get("refDocList") or []:
        one = {"id": iams.ref_key_of(r),               # 열쇠 칸이 빠진 줄은 id 를 안 짓는다 — 못 여는 열쇠를 안 낸다
               "subject": r.get("SUBJECT"), "no": r.get("APPR_DOC_NO"), "state": r.get("RESULT_STATUS")}
        out.append({k: v for k, v in one.items() if v not in (None, "")})
    return out


def read(app, args) -> dict:
    """read — 문서 하나. 보기 창 화면(_MENU_ACTION_ NONE — 단추를 안 세우는 보기)에서 머리 → 결재선 · 의견 · 참조 · 배포 · 첨부 · 관련 문서
    · 본문(거래 하나) → 본문을 글자로 → 답 크기에 맞춘다. ``--links`` 면 본문 자리(``body``)에 본문의 링크(``links``)가 선다."""
    key = iams.doc_of(args.doc)
    seed = seed_of(app.page(iams.at(iams.VIEW, key)), f"문서 {args.doc}")
    got = iams.details(app, seed)
    page = body_of(seed.get("FORM_TYPE"), got.get("contents"))
    out = {**head_of(seed), "line": line_of(got), "refs": refs_of(got), "dist": dist_of(got), "attach": attach_of(got),
           "related": related_of(got)}
    out = {k: v for k, v in out.items() if v != []}
    if got.get("retireInfo"):
        out["warn"] = " ".join(got["retireInfo"].split())          # 결재선에 퇴직자 · 미사용자가 섰다는 앱의 말
    if page.hidden:
        out["hidden"] = page.hidden
    if page.links and not args.links:
        out["links_note"] = reader().link_note(page.links)
    out["length"] = len(page.text)
    out["next"] = f"다음: 결재 · 반려 · 상신은 open {iams.key_of(key)} 로 그 문서 창을 띄워 사람이 누른다"
    if out.get("attach"):
        out["next"] += ". 첨부는 이름 · 크기까지만 읽었다 — 내용은 그 창에서 사람이 파일을 열어 본다"
    start = max(0, args.start or 0)
    key, text = ("links", "\n".join(reader().link_rows(page.links))) if args.links else ("body", page.text)
    more = f"read {args.doc}{' --links' if args.links else ''}"
    ep_command.fit_text(out, key, text, start, READ_FIRST, lambda end: f"다음: {more} --from {end} 로 이어 읽는다",
                        OUT_BYTES, indent=table.INDENT)
    return out


# ── 판 ───────────────────────────────────────────────────────────────────
HANDS = {"forms": forms, "form": form, "box": box, "read": read}


def run(app, args, start) -> dict:
    """명령 하나 — 그 명령의 손에 넘긴다(나눔만)."""
    return HANDS[args.command](app, args)
