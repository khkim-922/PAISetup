"""임시메일을 무엇에서 출발해 무엇을 바꿔 지을 수 있나의 표다 — 출발(새 메일 · 답장 · 전달 · 재사용 …)과 바꿀 것(제목 · 글 · 받는 사람 · 첨부 …)의 말, 어느 출발에 무엇이 서나, 회사 화면에서 아직 안 재 본 것의 표지. `draft --help` 의 지도가 여기서 선다."""

from __future__ import annotations

import argparse
import dataclasses

import ep_command as EP_COMMAND
from ep_command import Change
from mail_facts import JSON_FLAG
from people_words import DIRECTORY_FIND
from screen_hand import SCREEN_HAND_STARTS


@dataclasses.dataclass(frozen=True)
class Start:
    """임시메일 짓기의 출발 하나 — 웹메일의 화면 하나다."""
    word: str        # 사람 말
    screen: str      # 그 화면이 무엇을 채우나 — --help 의 지도
    takes: str       # 받는 unid 의 말 — 빈 글자면 unid 를 안 받는다
    unmeasured: str = ""     # 이 출발에서 회사 화면으로 아직 안 돌려 본 몫 — 그 출발로 지은 판이 「회사에서 안 쟀다」 로 낸다


# 임시메일 짓기의 손가락 — 출발 하나 × 바꿀 것 아무 조합 → 임시저장. 손가락을 더하거나 빼는 일은 이 두 표의 줄과 그 일을 하는 손 하나다
# (new 는 inbox.save_draft, 나머지는 draft_send.js 의 STARTS · rebody). 인자의 거르기와 --help 의 지도가 다 이 표에서 선다.
# 회사에서 잰 사실 없이 지은 몫은 unmeasured 칸에 적는다 — 잴 것은 references/SOURCES.md 「회사에서 잴 것」 이 든다
DRAFT_STARTS = {
    "new": Start("새 메일", "쓰기 화면의 [임시저장]과 같은 요청 — 웹메일 설정의 서명이 글 아래 붙는다. 제목 · 받는 사람 · 글을 꼭 준다", ""),
    "reply": Start("답장", "[답장] 화면 — 받는 사람(보낸 분) · Re: · 서명 · 인용을 화면이 채운다", "받은 · 보낸 메일"),
    "all": Start("전체답장", "[전체답장] 화면 — 보낸 분 · 받은 분 · 참조 전원과 Re: · 서명 · 인용을 화면이 채운다", "받은 · 보낸 메일"),
    "forward": Start("전달", "[전달] 화면 — 받는 사람을 비워 열고 Fwd: · 서명 · 인용 · 원래 첨부를 화면이 채운다", "받은 · 보낸 메일"),
    "reuse": Start("재사용", "[재사용] 화면 — 원래 메일의 받는 사람 · 참조 · 숨은참조 · 제목(머리 없이) · 본문(서명까지) · 첨부를 그대로"
                   " 옮긴다. 인용 · 서명을 더 안 붙인다", "보낸 메일", unmeasured="옮긴 본문의 서식(<style>)을 지켜 저장하는 것"),
    "draft": Start("임시메일", "임시보관함 메일의 편집 화면 — 사람이 그 메일을 열어 두었으면 그 화면에서 고친다", "임시메일"),
}
ON_SCREEN = tuple(k for k in DRAFT_STARTS if k in SCREEN_HAND_STARTS)


def _flags(*dests: str) -> tuple:
    """바꿀 것의 인자 줄 — ``ep_command.Change.flags`` 의 꼴((깃발, 덧값), …)로. 인자의 꼴(여러 번 · 짝)은 ``draft_args`` 가 들어 덧값은 비운다."""
    return tuple(("--" + d.replace("_", "-"), {}) for d in dests)


DRAFT_CHANGES = {
    "subject": Change(_flags("subject"), tuple(DRAFT_STARTS), "제목 — 이 글로 간다. 화면이 붙인 Re: · Fwd: 까지 갈린다"),
    "body": Change(_flags("body_file", "html_file"), tuple(DRAFT_STARTS),
                   "글 — UTF-8 평문(줄바꿈만 살린다)이나 HTML(그대로). 답장 셋은 서명 · 인용 위에, 재사용은 옮긴 본문 맨 앞에 넣고, "
                   "임시메일은 넣은 글의 자리를 통째로 간다"),
    "picture": Change(_flags("picture"), tuple(DRAFT_STARTS),
                      "첫 그림 — 아뜰리에 웹페이지 · 장표의 첫 화면을 찍어 글 바로 아래 세운다. 파일은 --attach 로 함께 붙인다. 임시메일은 그림만 줘도 되고 "
                      "글이 그대로 남는다 — 글만 갈면 선 그림이 남는다",
                      unmeasured=tuple(DRAFT_STARTS)),
    "no_picture": Change(_flags("no_picture"), ("draft",), "첫 그림 걷기 — 글 아래 세운 그림을 뺀다",
                         "세운 그림이 없는 출발이다 — --picture 를 안 주면 그림이 안 선다", unmeasured=("draft",)),
    "swap": Change(_flags("swap", "swap_file"), ON_SCREEN,
                   "글 일부 — 본문에 보이는 글자 그대로 꼭 한 번 나오는 조각만 바꾼다. 조각이 길거나 따옴표가 들면 UTF-8 파일 둘로",
                   "새 메일은 글 전체를 --body-file · --html-file 로 준다"),
    "insert": Change(_flags("insert_after"), ON_SCREEN,
                     "끼우기 — 조각이 든 문단 바로 뒤에 HTML 을 넣는다. 조각이 여러 번 나오면 몇째를 준다. 같은 자리에 다시 끼우면 앞서 끼운 "
                     "덩이를 간다",
                     "새 메일은 글 전체를 --body-file · --html-file 로 준다", unmeasured=("reply", "all", "forward", "reuse")),
    "cut": Change(_flags("cut"), ON_SCREEN,
                  "빼기 — 시작 조각이 든 문단부터 그 뒤 처음 나오는 끝 조각이 든 문단까지",
                  "새 메일은 글 전체를 --body-file · --html-file 로 준다", unmeasured=("reply", "all", "forward", "reuse")),
    "people": Change(_flags("to", "to_file", "cc", "cc_file", "bcc", "bcc_file"), tuple(DRAFT_STARTS),
                     "받는 사람 — 그 칸에 더한다(쉼표로 여럿 · 파일은 한 줄에 하나). 사내 주소록의 사람과 조직도의 부서 주소만 든다"),
    "replace": Change(_flags("replace"), ON_SCREEN, "칸 갈기 — 그 칸을 먼저 비우고 준 사람들로. 사람을 안 주면 비우기만 한다",
                      "새 메일의 칸은 처음부터 비어 있다 — 사람만 준다"),
    "attach": Change(_flags("attach"), tuple(DRAFT_STARTS), "첨부 — 20MB 까지",
                     unmeasured=("all", "forward", "reuse")),
    "attach_zip": Change(_flags("attach_zip"), tuple(DRAFT_STARTS),
                         "폴더 압축 첨부 — zip 으로 묶어 붙인다. 캐시 · 버전 관리 · 비밀일 수 있는 이름은 빼고 뺀 것을 낸다", unmeasured=("all", "forward", "reuse")),
    "attach_ecm": Change(_flags("attach_ecm"), tuple(DRAFT_STARTS),
                         "문서함(ECM) 첨부 — 문서 열쇠(16 자리)로 웹메일 「컨텐츠 첨부」 와 같은 쪽지를 붙인다. 지난 판 열쇠를 줘도 지금 판이 "
                         "간다 — 지난 메일의 쪽지를 다시 쓰거나 PC 로 받아 --attach 하면 옛 판 · 문서함 밖 사본이 간다",
                         unmeasured=("reply", "all", "forward", "reuse", "draft")),
    "detach": Change(_flags("detach"), ON_SCREEN, "첨부 빼기 — 저장된 판의 첨부 이름 그대로(그 이름이 꼭 하나일 때만)",
                     "새 메일에는 뺄 첨부가 없다 — 붙일 것만 --attach 로 준다", unmeasured=("reply", "all", "forward", "reuse")),
    "group": Change(_flags("to_group", "cc_group", "bcc_group"), tuple(DRAFT_STARTS),
                    "배포그룹 — 직책 · 직급 · 지역 그룹 하나를 그룹째 넣는다(보내는 순간의 구성원에게 간다). 갈래가 겹치면 「직책:팀장」 꼴 · "
                    "구성원을 사람으로 풀어 거르려면 " + DIRECTORY_FIND + " --group"),
    "options": Change(_flags("urgent", "no_forward", "one_by_one", "send_at"), tuple(DRAFT_STARTS),
                      "메일속성 — 긴급메일 · 전달불가 · 한명씩 발송 · 예약발송([보내기] 뒤 그 시각에 나간다 · 분은 화면의 분 눈금 · off 면 "
                      "푼다). 끄려면 --no-urgent · --forward-ok · --all-at-once. 사람이 말할 때만 준다 — 안 준 칸은 화면 그대로다"),
}
# 고른 출발에 없는 손가락의 걸음 — 저장만 된 메일을 부탁받은 메일인 양 대신 보내지 않게 한다
OTHER_WAY_NEXT = ("다음: 그 길로 다시 짓는다. 부탁받은 메일과 달라지는 것(인용 · 받는 사람 · 첨부)이 있으면 저장한 판과 함께 말한다 — "
                  "그것을 대신 보내는 것은 사람이 시킬 때만이다")
UNMEASURED_WORD = "회사에서 안 쟀다"   # 회사 화면으로 아직 안 돌려 본 손가락의 표지 — 그 손가락을 쓴 판이 낸다


def flag_forms(q: argparse.ArgumentParser) -> dict[str, str]:
    """깃발 → 지도에 설 꼴(깃발 · 받는 값 · 여러 번이면 「…」) — ``q`` 에 단 인자 정의에서 읽는다."""
    forms = {}
    for a in q._actions:
        value = " ".join(f"<{m}>" for m in ((a.metavar,) if isinstance(a.metavar, str) else a.metavar or ()))
        for flag in a.option_strings:
            forms[flag] = f"{flag} {value}".rstrip() + (" …" if isinstance(a, argparse._AppendAction) else "")
    return forms


def draft_map(forms: dict[str, str]) -> str:
    """--help 의 지도 — 두 표와 인자의 꼴(``flag_forms``)에서 짓는다. 출발마다 받는 unid, 바꿀 것마다 인자와 안 받는 출발."""
    lines = ["출발 — 사람이 웹메일에서 누를 화면 하나다", *(f"  {k:<8} {s.word} · {s.screen}" + (f" — unid: {s.takes}" if s.takes else "")
                                              for k, s in DRAFT_STARTS.items()),
             "", "바꿀 것 — 한 번의 부름에 아무 조합이나 준다. 「…」 는 여러 번 줄 수 있다"]
    for c in DRAFT_CHANGES.values():
        lines.append(f"  {' · '.join(forms[f] for f, _ in c.flags)}")
        lines.append(f"      {c.word}" + (f" ({' · '.join(absent)} 에는 없다)" if (absent := [k for k in DRAFT_STARTS if k not in c.starts]) else ""))
    lines += ["", "그 밖", "  --preview  저장하지 않고 보이기만 — 사람이 저장 전에 보고 싶어 할 때만",
              "  --folder <경로>  원래 메일이 든 폴더 — 없으면 받은편지함 · 폴더 · 보낸편지함을 차례로 찾는다(--scan <줄 수> 로 첫 판을 늘린다)",
              f"  --company <회사 값>  주소록의 회사 · {JSON_FLAG}  코드가 읽을 꼴",
              "", "끝은 늘 임시저장이다 — 안 나간다. 보내기는 preview-send → send-draft 로 따로 한다"]
    return "\n".join(lines)


def given_changes(args) -> list[str]:
    """준 손가락 — 그 인자에 값이 하나라도 든 바꿀 것."""
    return [k for k, c in DRAFT_CHANGES.items() if any(getattr(args, EP_COMMAND.flag_dest(f), None) not in (None, []) for f, _ in c.flags)]


def unmeasured_used(args) -> list[str]:
    """이 부름이 쓴 손가락 가운데 이 출발에서 회사 화면으로 아직 안 돌려 본 것의 이름 — 출발 자신의 몫까지."""
    start = DRAFT_STARTS[args.start]
    used = [DRAFT_CHANGES[k].word.split(" — ")[0] for k in given_changes(args) if args.start in DRAFT_CHANGES[k].unmeasured]
    return ([start.unmeasured] if start.unmeasured else []) + used


def warn_unmeasured(args) -> None:
    """회사 화면으로 안 돌려 본 손가락을 썼으면 한 줄로 알린다 — 저장한 판을 사람에게 꼭 보이게."""
    if names := unmeasured_used(args):
        print(f"⚠ {UNMEASURED_WORD} — {' · '.join(names)}. 저장한 판이 바란 대로인지 사람에게 꼭 보이고, 다르면 웹메일에서 고친다")
