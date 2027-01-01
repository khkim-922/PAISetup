"""답장 · 전달 · 재사용 · 임시메일 고치기와, 새 메일의 그림 넣기를 웹메일 편집 화면에서 저장한다 — 원래 메일이 그 출발에 맞나, 저장 뒤 임시보관함에 섰고 넣은 글이 들었나를 다시 보고, 사본이 섰으면 알린다."""

from __future__ import annotations

import json
import pathlib
import tempfile

import mail_picture
import mail_people
from draft_book import book_people, group_people
from draft_options import options_of, show_options, show_saved_options
from draft_state import SAVE_UNSURE_NEXT, saved_fields, show_draft_state
from draft_tables import DRAFT_STARTS, warn_unmeasured
from draft_text import SIGNATURE_TAIL, body_view, landed_text, not_landed, show_body
from mail_args import company_of
from mail_find import DEEP_PAGE, DRAFTS, SENT, draft_unids, drafts_box, find_mail, no_draft
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from mail_words import other_side, where_word
from people_words import show_people
from screen_hand import SHOWN, draft_hand, show_on_screen

# 바꿀 것이 하나도 없는 계획 — 새 메일의 그림 넣기가 이 위에 넣을 것만 얹는다
NOTHING = {"start": "draft", "mail": None, "before": None, "people": {}, "groups": {}, "chart": "", "options": {}, "subject": None, "html": None,
           "body": "", "is_html": False, "picture": None, "swaps": [], "inserts": [], "cuts": [], "replace": [], "attach": [], "detach": []}
SCREEN_PREVIEW_NEXT = "저장은 같은 인자에서 --preview 를 뺀다 — 저장한 판(화면이 채운 받는 사람까지)과 보내기 열쇠를 낸다."


def plan_on_screen(args, box, inbox) -> dict:
    """편집 화면에서 지을 임시메일 — 저장하지 않는다. 원래 메일 · 임시메일이 그 출발에 맞나(``screen_origin``) → 바꿀 것의 인자
    (``screen_changes``) → 받는 사람이 주소록에 서나(``book_people``) · 배포그룹(``group_people``)을 다 가린다."""
    unid = args.unid.strip().upper()
    mail, before = screen_origin(args, box, inbox, unid)
    changes = screen_changes(args)
    fields = {f: v for f, v in args.inputs.addresses.items() if v}
    people, chart = book_people(box, inbox, args, fields, "사람이 웹메일에서 직접 더한다") if fields else ({}, "")
    return {"groups": group_people(args, box, inbox), "start": args.start, "unid": unid, "mail": mail, "before": before,
            "people": people, "chart": chart, **changes}


def screen_origin(args, box, inbox, unid: str) -> tuple:
    """편집 화면 출발의 원래 것 — (원래 메일 · 임시메일 고치기면 None, 지금 임시보관함의 unid 들 · 답장 · 전달 · 재사용이면 None). 임시메일
    고치기는 그 unid 가 임시보관함에 있어야, 답장 · 전달 · 재사용은 원래 메일이 임시메일이 아니어야(재사용은 보낸 메일이어야) 한다 —
    아니면 Stop(2)."""
    if args.start == "draft":
        before = draft_unids(box)
        if unid not in before:
            raise no_draft(args.unid)
        return None, before
    mail = find_mail(box, inbox, unid, args.folder, args.scan)
    if mail.folder == DRAFTS:
        raise Stop(EXIT_CONFIG, f"임시보관함의 메일이다 — 답장 · 전달은 받은 · 보낸 메일에 한다. 이 메일을 고치려면 draft draft {unid}")
    if args.start == "reuse" and mail.folder != SENT:
        raise Stop(EXIT_CONFIG, "[재사용]은 보낸 메일에만 있는 단추다 — 받은 메일을 다시 보내려면 forward")
    return mail, None


def screen_changes(args) -> dict:
    """편집 화면에 얹을 바꿀 것의 인자 — 메일속성 · 제목 · 글(HTML · 평문) · 첫 그림 · 바꿀 조각 · 비울 칸 · 붙일 · 뺄 첨부. 받는 사람은 따로 잇는다."""
    html, body, is_html = args.inputs.body
    return {"options": options_of(args), "subject": None if args.subject is None else args.subject.strip(),
            "html": html, "body": body, "is_html": is_html, "picture": args.inputs.picture_html, "swaps": args.inputs.swaps, "inserts": args.inputs.inserts, "cuts": args.inputs.cuts, "replace": list(dict.fromkeys(args.replace or ())),
            "attach": args.inputs.attach, "detach": list(dict.fromkeys(args.detach or ()))}


def show_screen_plan(args, plan: dict) -> None:
    """편집 화면에서 지을 것을 다 보인다 — 화면이 채울 것과 이 부름이 바꿀 것."""
    s = DRAFT_STARTS[plan["start"]]
    print(f"{s.word} — 임시보관함에 저장할 것 · 아직 저장도 안 했다 · 저장해도 안 나간다")
    show_screen_origin(plan)
    print(f"화면: {s.screen}")
    warn_unmeasured(args)
    show_screen_people(plan)
    show_options(plan["options"], fresh=False)
    show_screen_pieces(plan)
    if plan["html"] is not None:
        show_body(plan, {"draft": "넣은 글 자리에 갈 글", "reuse": "옮긴 본문 맨 앞에 넣을 글"}.get(plan["start"], "서명 · 인용 위에 넣을 글"))
    print("---")


def show_screen_origin(plan: dict) -> None:
    """어느 메일에서 짓나 — 원래 메일과 화면이 채울 받는 사람, 임시메일 고치기면 그 번호."""
    if plan["mail"]:
        e = plan["mail"]
        print(f"원래 메일: {e.subject} · {other_side(e)} · {e.date} · {where_word(e)}")
        if plan["start"] == "reuse":
            print("받는 사람: 원래 메일의 받는 사람 · 참조 · 숨은참조를 화면이 그대로 옮긴다 — 저장한 판으로 꼭 확인한다")
        elif e.folder == SENT and plan["start"] != "forward":
            print("받는 사람: 제가 보낸 메일이라 화면이 그 받는 분들을 채운다 — 저장한 판으로 꼭 확인한다")
    else:
        print(f"임시메일: {plan['unid']}")


def show_screen_people(plan: dict) -> None:
    """받는 사람 칸마다 비우고 더할 것."""
    if plan["chart"]:
        print(f"더할 사람은 받아 둔 조직도({plan['chart']} 판)에서 이었다")
    for field, word in mail_people.FIELD_WORDS.items():
        if field in plan["replace"]:
            print(f"{word} 칸을 비운다" + (" — 아래 사람들로" if plan["people"].get(field) or plan["groups"].get(field) else ""))
        if plan["people"].get(field) or plan["groups"].get(field):
            show_people(f"더할 {word}", plan["people"].get(field, []) + plan["groups"].get(field, []))


def show_screen_pieces(plan: dict) -> None:
    """제목 · 본문 조각 · 첫 그림 · 첨부에 바꿀 것을 한 줄씩."""
    if plan["subject"] is not None:
        print(f"제목을 간다: {plan['subject']}")
    for old, new in plan["swaps"]:
        print(f"조각을 바꾼다: 「{old}」 → 「{new}」")
    nth = lambda n: f" ({n} 번째)" if n else ""
    for anchor, piece, n in plan["inserts"]:
        print(f"「{anchor}」{nth(n)} 이 든 문단 뒤에 끼운다: {body_view(piece).text[:SIGNATURE_TAIL]}")
    for first, last, n in plan["cuts"]:
        print(f"「{first}」{nth(n)} 이 든 문단부터 「{last}」 이 든 문단까지 뺀다")
    if plan["picture"] is not None:
        print("첫 그림을 글 아래 세운다 — 선 그림이 있으면 그것을 간다" if plan["picture"] else "글 아래 세운 첫 그림을 걷는다")
    for name in plan["detach"]:
        print(f"첨부를 뺀다: {name}")
    for path in plan["attach"]:
        print(f"첨부를 붙인다: {pathlib.Path(path).name}")


def land_on_screen(args, box, inbox, plan: dict) -> tuple[dict, str, list]:
    """편집 화면에서 짓고 [임시저장]해, 임시보관함에 섰고 넣은 글이 들었나까지 본다 — 일감(``screen_ops``)을 화면 손에 한 번에 넘기고
    (``screen_save``) 선 자리(``refuse_unsaved``)와 글(``refuse_unlanded``)을 본다. 저장한 말은 안 낸다. 내는 것 — (손의 답, 임시메일의
    unid, 임시보관함의 줄들)."""
    answer = screen_save(args, plan["start"], plan["unid"], screen_ops(plan))
    unid = str(answer.get("unid") or "").upper()
    try:
        rows = drafts_box(box, DEEP_PAGE, 1)
    except inbox.MailboxError as exc:   # 끊긴 세션도 — 같은 명령을 다시 부르라는 걸음(종료 3)이 서면 임시메일이 하나 더 선다
        raise Stop(EXIT_FAIL, f"웹메일은 저장했다고 했는데({unid or '열쇠 없음'}) 임시보관함을 못 봤다: {exc}\n{SAVE_UNSURE_NEXT}", stepped=True) from exc
    refuse_unsaved(unid, {e.unid.upper() for e in rows})
    refuse_unlanded(box, inbox, unid, plan)
    return answer, unid, rows


def save_on_screen(args, box, inbox, plan: dict) -> dict:
    """편집 화면에서 저장하고(``land_on_screen``) 저장한 줄 · 갈라짐(``word_screen_saved``) · 판 · 메일속성 · 띄운 창 · 다음 걸음
    (``word_screen_next``)을 낸다."""
    answer, unid, rows = land_on_screen(args, box, inbox, plan)
    for line in word_screen_saved(plan, answer, unid, {e.unid.upper() for e in rows}) + word_twins(rows, unid):
        print(line)
    warn_unmeasured(args)
    print("저장한 판 — 편집 화면이 든 그대로다(받는 사람은 화면이 채운 것까지)")
    fields = show_draft_state(answer["state"], inbox, company_of(args))
    if answer.get("options"):
        show_saved_options(answer["options"])
    if args.inputs.picture:
        mail_picture.say_landed(box, inbox, unid, args.inputs.picture)
    if shown := bool(answer.get("shown")):           # 손이 저장한 그 창을 이미 올려 두었다
        print(SHOWN.format(where=answer.get("where") or "창"))
    else:
        shown = show_on_screen(args, unid)
    for line in word_screen_next(answer, unid):
        print(line)
    return saved_fields(args, unid, shown, fields)


def screen_ops(plan: dict) -> dict:
    """화면 손(draft_send.js edit)에 넘길 일감 — 계획에서 바꿀 것만(빈 칸은 뺀다). 받는 사람은 주소, 부서는 주소 → 이름, 배포그룹은 열쇠 · 이름."""
    people = plan["people"]
    ops = {"subject": plan["subject"], "body": plan["html"], "picture": plan["picture"], "swaps": plan["swaps"], "inserts": plan["inserts"], "cuts": plan["cuts"], "replace": plan["replace"],
           "attach": plan["attach"], "detach": plan["detach"],
           "people": {f: [p.email for p in rows] for f, rows in people.items()},
           "depts": {p.email.casefold(): p.name for rows in people.values() for p in rows if p.dept},
           "groups": {f: [{"key": g.notes, "name": g.name} for g in rows] for f, rows in plan["groups"].items()},
           "options": plan["options"]}
    return {k: v for k, v in ops.items() if v not in (None, [], {})}


def screen_save(args, start: str, unid: str, ops: dict) -> dict:
    """일감을 임시 파일에 써서 화면 손의 edit 를 부른다(``draft_hand``) — 손의 답(JSON). 임시 파일은 부름이 끝나면 지운다."""
    with tempfile.TemporaryDirectory(prefix="company-mail-draft-") as work:
        page = pathlib.Path(work) / "ops.json"
        page.write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8")
        return draft_hand(args, "edit", "--start", start, "--ops", str(page), unid=unid)


def refuse_unsaved(unid: str, after: set) -> None:
    """화면 손이 저장했다고 한 unid 가 임시보관함(``after``)에 없으면 Stop(1) — 손의 말이 아니라 메일이 선 자리로 가린다."""
    if unid not in after:
        raise Stop(EXIT_FAIL, f"웹메일은 저장했다고 했는데 임시보관함에 그 메일이 없다({unid or '열쇠 없음'}) — 웹메일 임시보관함을 본다")


def refuse_unlanded(box, inbox, unid: str, plan: dict) -> None:
    """저장한 판(서버의 본문)에 이 부름이 넣은 글 — 바꾼 새 조각 · 끼운 덩이 · 넣은 글 — 이 다 들었나를 본다. 빠졌으면 Stop(1) — 저장
    답이 왔어도 다른 편집 화면이 그 판을 덮어썼거나 화면이 고친 것을 안 실은 것이다. 본문을 못 읽으면(끊긴 세션도) 그 말만 낸다(못 읽음은
    빠짐이 아니고, 저장은 이미 섰다). 뺀 덩이(``--cut``)는 안 본다 — 시작 조각이 본문 다른 자리에도 설 수 있다."""
    wants = [new for _, new in plan["swaps"]] + [piece for _, piece, _ in plan["inserts"]]
    wants += [plan["html"]] if plan["html"] is not None else []
    wants += plan.get("stood", [])                  # 이 부름이 안 바꿨지만 그대로 서 있어야 할 글(새 메일의 그림 넣기)
    wants = [w for w in dict.fromkeys(wants) if landed_text(w)]
    if not wants:
        return
    try:
        markup = box.body(unid)
    except inbox.MailboxError as exc:
        markup, why = None, str(exc)
    else:
        why = "본문이 없다"
    if markup is None:
        print(f"⚠ 저장한 판을 못 읽어 넣은 글이 들었나를 못 가렸다({why}) — 띄운 창에서 본다")
        return
    missing = not_landed(markup, wants)
    if missing:
        raise Stop(EXIT_FAIL, f"웹메일은 저장했다고 했는데 저장한 판에 넣은 글이 안 들었다: {' · '.join(f'「{m}」' for m in missing)} — "
                              "같은 메일을 든 다른 편집 창이 덮어썼을 수 있다. 사람에게 알리고 웹메일 임시보관함에서 그 메일을 열어 본다")


def word_twins(rows: list, unid: str) -> list[str]:
    """저장한 임시메일과 제목이 같은 다른 임시메일이 임시보관함에 있으면 그 경고 — 편집 창이 둘이던 때 고치기 전 판의 사본이 이렇게
    선다. 언제 섰든(앞 부름 · 부름 사이의 자동저장) 지금 임시보관함으로 가린다. 같은 제목의 다른 메일일 수도 있어 지우지는 않는다."""
    subject = next((e.subject for e in rows if e.unid.upper() == unid), None)
    twins = [e.unid.upper() for e in rows if subject and e.subject == subject and e.unid.upper() != unid]
    if not twins:
        return []
    return [f"⚠ 임시보관함에 제목이 같은 임시메일이 {len(twins)} 통 더 있다({', '.join(twins)}) — 고치기 전 판의 사본일 수 있다. 사람에게 "
            "알리고 list --drafts 로 보인 뒤 지울지는 사람이 정한다"]


def word_screen_saved(plan: dict, answer: dict, unid: str, after: set) -> list[str]:
    """편집 화면 저장의 첫 줄 — 무엇을 어디에 저장했나, 임시메일 고치기인데 임시보관함에 새 메일이 함께 섰으면 그 경고."""
    word = DRAFT_STARTS[plan["start"]].word
    lines = [f"{word} 임시보관함에 저장했다(안 나갔다 · {answer.get('where') or '화면'}): {answer['state']['subject']} · {unid}"]
    if plan["before"] is not None and (split := sorted(after - plan["before"])):
        lines.append(f"⚠ 임시보관함에 새 메일이 함께 섰다({', '.join(split)}) — 웹메일이 덮어쓰지 않고 갈랐을 수 있다. 사람에게 알리고 "
                     "list --drafts 로 어느 쪽이 고친 판인지 본다")
    return lines


def word_screen_next(answer: dict, unid: str) -> list[str]:
    """편집 화면 저장 뒤의 걸음 — 받는 사람이 없으면 못 보낸다는 경고와 더하는 길, 있으면 확인 열쇠와 보내기 · 고치기의 길."""
    if not answer["state"].get("to"):
        return ["⚠ 받는 사람이 없다(제가 저에게 보낸 메일에 답한 판 같은 것) — 이대로는 못 보낸다. 띄운 창에서 받는 사람을 넣거나 "
                f"draft draft {unid} --to <주소> 로 더한다"]
    if not answer.get("token"):
        return [f"확인 열쇠는 아직 없다(그림의 주소가 저장하며 바뀐다) — 사람이 이 판 그대로 보내자고 하면 preview-send {unid} 로 받아, 판이 위와 같으면 "
                f"다시 묻지 않고 send-draft 한다. 더 고칠 것은 draft draft {unid} … 로 같은 임시메일을 고친다"]
    return [f"확인 열쇠: {answer['token']}",
            f"사람이 이 판 그대로 보내자고 하면 send-draft {unid} --confirm <열쇠> 로 띄운 그 화면의 [보내기]를 누른다. 종료 4 면 저장 뒤 판이 "
            f"달라진 것이라(사람이 그 창에서 고쳤다) preview-send {unid} 로 지금 판을 다시 보이고 확인받는다. 더 고칠 것은 draft draft {unid} … 로 "
            "같은 임시메일을 고친다(새로 저장하면 하나 더 선다). 사람이 그 창에서 직접 보내도 된다."]


def pictures_only(unid: str, *, html: str | None, picture: str | None, stood: str) -> dict:
    """방금 저장한 임시메일(``unid``)에 그림만 넣는 편집 화면의 계획 — ``html`` 은 그림이 박힌 글 통째(없으면 None), ``picture`` 는 첫 그림 덩이,
    ``stood`` 는 저장한 판에 그대로 서 있어야 할 글이다."""
    return NOTHING | {"unid": unid, "html": html, "picture": picture, "stood": [stood]}


def draft_on_screen(args, box, inbox) -> dict | None:
    """편집 화면 출발의 길 — 계획을 짓고(``plan_on_screen``) ``--preview`` 면 보이기만, 아니면 화면에서 저장한다(``save_on_screen``)."""
    plan = plan_on_screen(args, box, inbox)
    if args.preview:
        show_screen_plan(args, plan)
        print(SCREEN_PREVIEW_NEXT)
        return None
    return save_on_screen(args, box, inbox, plan)
