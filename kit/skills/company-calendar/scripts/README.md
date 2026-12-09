# 일정 손

**회사 PC 의 스크립트가 사내 일정 앱의 내 일정함을 읽고 · 찾고, 한 건을 넣고 · 고치고 · 지우는 파일이다.**

손의 지도와 막는 까닭은 `../references/DESIGN.md` 가, 회사에서 잰 꼴은 `../references/SOURCES.md` 가 든다.

대화에서 쓰는 절차는 스킬 `company-calendar` 가 든다. 다른 스킬(아침 보고)은 이 명령을 부르고 답의 칸을 읽는다 — 하위 명령 ·
깃발 · 답의 칸 · 종료 값을 바꾸면 그 쪽이 깨진다. 바꿀 때는 아래 「돌려 보기」를 돌고 부르는 쪽을 같은 판에 고친다.

## 돌려 보기

```bash
python -X utf8 -I _check/skills/company-calendar/check_agenda.py            # 이 스킬의 agenda.py 를 잰다 — 127.0.0.1 밖으로 안 나간다
python -X utf8 -I _check/skills/company-calendar/check_agenda.py <폴더>     # 다른 폴더의 사본을 잰다
```

검사는 설정 저장소에 있다 — 깔린 스킬 폴더에는 없다. 설정 저장소 루트에서 돌린다. 끝 줄이 「통과 N/N」이면 선 것이다. 가짜 일정 앱이라 못 재는 길이 있다 — 사내 SSO 를 넘는 길과 회사에서 안 잰 꼴(`check_agenda.py`
머리말 「여기서 못 재는 것」). 바꾸는 손을 고쳤으면 회사 PC 에서 참석자 없는 시험 일정 하나를 넣고 · 고치고 · 지워 잰다.
