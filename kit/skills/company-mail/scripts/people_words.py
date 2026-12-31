"""받는 사람 한 칸을 어떤 줄로 보이고 앞 몇 명 뒤에 무슨 말로 끊나를 정한다 — 배포그룹의 표지, 남은 인원의 말, 사람을 찾는 다른 스킬의 명령을 가리키는 말. 칸의 이름 · 보이는 사람 수 · 조직의 표지는 `mail_people` 이 든다."""

from __future__ import annotations

import mail_people

DIRECTORY_FIND = "스킬 company-directory 의 find"   # 사람 · 부서 · 명단을 찾는 명령 — 이 손은 주소록을 싣지 않고 그 명령을 가리킨다
LAST_FIND = DIRECTORY_FIND + " --last {unid}"        # 지난 메일의 받는 사람 모두를 명단으로 받는 그 명령의 꼴
GROUP_WORD = "(배포그룹)"      # 받는 사람이 배포그룹 하나일 때 이름 뒤에 붙이는 표지


def rest_of_people(rows) -> None:
    """받는 사람 한 칸이 mail_people.SHOWN 을 넘으면 남은 인원을 댄다."""
    if len(rows) > mail_people.SHOWN:
        print(f"  … 외 {len(rows) - mail_people.SHOWN} 명 — 명단 전체는 저장한 뒤 띄우는 편집 화면에서 본다")


def show_people(word: str, rows) -> None:
    """받는 사람 한 칸을 이름 · 주소로 한 줄씩 보인다 — mail_people.SHOWN 명까지, 넘으면 남은 인원을 댄다."""
    print(f"{word} {len(rows)} 명" + (":" if rows else " — 없음"))
    for i, line in enumerate(people_lines(rows), 1):
        print(f"  {i}. {line}")
    rest_of_people(rows)


def people_lines(rows) -> list[str]:
    """받는 사람 한 칸의 앞 mail_people.SHOWN 명을 사람마다 한 줄로."""
    return [f"{p.name}{GROUP_WORD} · 보내는 순간의 구성원에게 간다" if p.group else f"{p.name}{mail_people.DEPT_WORD if p.dept else ''} · {p.email}"
            for p in rows[:mail_people.SHOWN]]
