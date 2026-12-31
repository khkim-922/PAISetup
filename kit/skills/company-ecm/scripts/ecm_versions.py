"""문서 열쇠가 지난 판의 것인지 가려 지금 판으로 옮기고, 판 이력을 보인다 — 판이 오르면 문서 열쇠가 바뀐다.

부르는 명령 — ``versions`` · ``latest``. 읽기와 열기는 지금 판으로 옮기고(``current_of``), 잠그는 일은 지난 판의 열쇠를 받지 않는다(``refuse_older_edit``) — 지난 판을
고쳐 올리면 그 뒤의 판을 덮는다."""

from __future__ import annotations

from dataclasses import dataclass

from ecm_base import ArgsError, CHECKOUT_FOLDER, EXIT_OK, EcmError, HISTORY_PER_PAGE_MAX, SessionExpired, SessionMissing, THIS_VERSION_FLAG, Version
from ecm_server import Ecm


CURRENT_WORD = ("받은 열쇠 {given}(판 {was})는 지난 판이다 — 지금 판 {now}(판 {version})을 {did}. 지난 판을 일부러 {want} {cmd} {given} "
                + THIS_VERSION_FLAG)
CURRENT_READ = {"did": "읽었다", "want": "읽으려면", "cmd": "read"}     # CURRENT_WORD · CURRENT_UNSURE_WORD 의 낱말 — 명령마다 하나
CURRENT_OPEN = {"did": "띄운다", "want": "띄우려면", "cmd": "open"}

CURRENT_UNSURE_WORD = "⚠ 지금 판인지 못 가려({why}) 받은 열쇠 {given} 의 판을 그대로 {did} — 지금 판이 따로 있을 수 있다. latest {given} 로 본다"


def older_key(given: str, now: str) -> bool:
    """준 열쇠가 지금 판의 열쇠(``current_key`` 의 답)와 다른가 — 다르면 준 열쇠는 지난 판이다. 대소문자 · 앞뒤 빈칸은 안 가린다."""
    return now.lower() != given.strip().lower()


def superseded(ecm: Ecm, object_id: str) -> tuple[str, str]:
    """준 열쇠가 지난 판이면 지금 판의 열쇠 — (지금 판의 열쇠 · 지금 판이면 빈 글자, 못 가렸으면 그 까닭). ``current_key`` 는 받기 첫
    걸음과 같은 서비스라 등급 문 앞에 부르지 않는다(읽기 앞의 물음은 ``read_key``). 읽기 · 올리기가 끝난 뒤에 붙는 물음이라 세션이 끊겨도
    올리지 않고 까닭으로 낸다 — 올리면 이미 받은 글자 · 이미 올린 판이 「실패」로 읽힌다."""
    try:
        now = ecm.current_key(object_id)
    except EcmError as exc:
        return "", f"지금 판인지 못 가렸다({exc}) — latest {object_id} 로 다시 본다"
    return (now if older_key(object_id, now) else ""), ""


def refuse_older_edit(ecm: Ecm, object_id: str) -> None:
    """준 열쇠가 지난 판이면 잠그기 전에 지금 판의 열쇠를 대며 ``ArgsError`` — 지난 판을 받아 고쳐 올리면 그 뒤 판에서 고친 것이 다음
    판에서 사라진다. 속성 화면은 옛 열쇠에도 지금 판을 내서 미리 보기로는 안 드러난다. 지금 판 물음(``current_key``)이 지면 판 이력의 지금
    판 줄(``current_in_history``)로 한 번 더 가리고, 그래도 못 가리면 잠그지 않고 두 까닭과 사람의 길을 댄다. 볼 권한이 없다는 거절처럼 제
    걸음을 든 말(``stepped``)은 그대로 올린다."""
    try:
        now = ecm.current_key(object_id)
    except (SessionMissing, SessionExpired, ArgsError):
        raise
    except EcmError as exc:
        if exc.stepped:
            raise
        why = "지금 판이라 한 줄을 하나로 못 찾았다"
        try:
            now = ecm.current_in_history(object_id)
        except (SessionMissing, SessionExpired):
            raise
        except EcmError as missed:
            now, why = "", str(missed)
        if not now:
            raise EcmError(f"이 열쇠가 지금 판인지 못 가려 편집으로 열지 않았다 — 잠그지 않았다. 지금 판 물음: {exc} · 판 이력: {why}. 한 번 다시 "
                           "불러 같으면 사람이 ECM 화면에서 그 문서를 「편집」으로 연다 — 이어 고치려면 그렇게 받은 파일"
                           f"(…\\{CHECKOUT_FOLDER}\\…)과 그 이름에 든 문서 열쇠로 change 를 부른다", stepped=True) from exc
    if older_key(object_id, now):
        raise ArgsError(f"준 열쇠 {object_id} 는 지난 판이다 — 고치기는 지금 판만 받는다. 잠그지 않았다. 지금 판의 열쇠는 {now} 다 — read {now} "
                        "로 지금 판을 보고 사람에게 고칠 자리를 확인한 뒤 그 열쇠로 연다")


@dataclass(frozen=True)
class ReadKey:
    """read 가 읽을 열쇠 — 받은 열쇠가 지난 판이면 지금 판의 열쇠(``read_key``). ``head`` 는 답 머리의 한 줄(지난 판을 지금 판으로 옮겼다 ·
    못 가렸다 — 지금 판을 그대로 받았으면 빈 글자)이고, ``gated`` 는 받은 열쇠다 — 등급 문 뒤에 부른 판(``read_key``)에서는 이미 문을 지난 열쇠라, 같은 열쇠의 문을 두 번 안 묻는다."""
    key: str
    head: str
    gated: str


def current_of(ecm: Ecm, object_id: str, words: dict) -> ReadKey:
    """받은 열쇠의 지금 판(``read_key`` 의 등급 문 뒤 걸음 · ``open`` 의 걸음) — 판이 같거나 못 가렸으면 받은 열쇠, 지난 판이면 지금 판의 열쇠와
    머리 줄(``words`` 는 그 명령의 낱말 — ``CURRENT_READ`` · ``CURRENT_OPEN``). 세션이 없거나 끊겼으면 그대로 올린다."""
    try:
        now = ecm.current_key(object_id)
    except (SessionMissing, SessionExpired):
        raise
    except EcmError as exc:
        return ReadKey(object_id, CURRENT_UNSURE_WORD.format(why=exc, given=object_id, **words), object_id)
    if not older_key(object_id, now):
        return ReadKey(object_id, "", object_id)
    was, version = version_labels(ecm, object_id, now)
    return ReadKey(now, CURRENT_WORD.format(given=object_id, was=was, now=now, version=version, **words), object_id)


def version_labels(ecm: Ecm, given: str, now: str) -> tuple[str, str]:
    """(받은 열쇠의 판, 지금 판) — 판 이력 한 쪽(새 판부터 ``HISTORY_PER_PAGE_MAX``)에서 열쇠로 찾는다. 옛 열쇠의 속성 화면은 지금 판의 것이라
    받은 판은 이력에서만 읽힌다. 못 읽으면(이력 밖 · 고장) 그 자리는 ?다 — 판 이름을 못 읽은 것이 읽기를 막지 않는다."""
    try:
        _, rows = ecm.history(now, per_page=HISTORY_PER_PAGE_MAX)
    except (EcmError, ValueError):   # 건수 칸이 수가 아닌 답도 판 이름만 못 읽은 것이다
        return "?", "?"
    label = {v.object_id.lower(): v.label for v in rows if v.label}
    return label.get(given.strip().lower(), "?"), label.get(now.lower(), "?")


def cmd_versions(args, ecm: Ecm) -> int:
    """판 이력 한 쪽을 말하고(준 열쇠가 지난 판이면 지금 판의 열쇠도), ``--more`` 면 보안등급 변경 이력 · 활용 건수까지 말한다."""
    now = ecm.current_key(args.object_id)
    older = older_key(args.object_id, now)
    key = ecm.doc_key(args.object_id)   # 한 번 받아 세 읽기에 같이 준다
    total, rows = ecm.history(args.object_id, page=args.page, per_page=args.per_page, doc_key=key)
    history_words(total, args.page, now if older else "", rows)
    if args.more:   # 판 이력을 말한 뒤 묻는다 — 뒤의 읽기에서 멈춰도 판 이력은 남는다
        security_log_words(ecm.security_log(args.object_id, key))
        use_count_words(ecm.use_counts(args.object_id, key))
    versions_tail_words()
    return EXIT_OK


def history_words(total: int, page: int, now: str, rows: list[Version]) -> None:
    """판 이력 한 쪽의 말 — 머리(판 수 · 쪽 · 준 열쇠가 지난 판이면 지금 판의 열쇠 ``now``)와 판마다 한 줄."""
    head = f"판 {total} 개 — 쪽 {page}"
    if now:
        head += f" · 준 열쇠는 지난 판이다 — 지금 판의 열쇠는 {now}"
    print(head)
    for v in rows:
        bits = [f"판 {v.label}" + (" (지금)" if v.current else ""), f"{v.creator} · {v.dept}" if v.creator else "", v.created,
                f"크기 {v.size}" if v.size else "", f"수정 내용 「{v.desc}」" if v.desc else "", f"id {v.object_id}"]
        print("  " + " · ".join(b for b in bits if b))


def security_log_words(log_rows: list) -> None:
    """보안등급 변경 이력의 말 — 몇 번과 줄마다 때 · 바꾼 이 · 앞 → 뒤."""
    print(f"보안등급 변경 {len(log_rows)} 번" + ("" if log_rows else " — 바뀐 적 없다"))
    for when, who, was, became in log_rows:
        print(f"  {when} · {who} · {was} → {became}")


def versions_tail_words() -> None:
    """판 이력의 끝 줄 — 지난 판을 여는 길."""
    print("지난 판은 그 줄의 id 에 --this-version 을 붙여 read · open 한다 — 고치기(edit)는 지금 판만 받는다")


def use_count_words(counts: dict) -> None:
    """활용 건수 한 줄."""
    print("활용 건수 — " + " · ".join(f"{k} {v}" for k, v in counts.items()))


def cmd_latest(args, ecm: Ecm) -> int:
    """옛 열쇠의 지금 판 열쇠(지난 판이면 그 판까지)를 읽어 말한다."""
    now = ecm.current_key(args.object_id)
    older = older_key(args.object_id, now)
    latest_words(now, (ecm.version(now) or "?") if older else "")
    return EXIT_OK


def latest_words(now: str, version: str) -> None:
    """지금 판의 열쇠의 말 — ``version`` 이 있으면 준 열쇠가 지난 판이었다."""
    if not version:
        print(f"이 열쇠가 지금 판이다 — id {now}")
    else:
        print(f"준 열쇠는 지난 판이다 — 지금 판의 열쇠는 {now} (판 {version})")
