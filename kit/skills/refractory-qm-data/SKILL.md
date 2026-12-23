---
name: refractory-qm-data
description: "품질관리(qm.poscochemtech.com) 내화물 검사실적(원부재료 · 분쇄 · 혼련 · 성형 · 소성 · 선별 · 제품 · 출하 · CIP · 소싱품 · 기능성)을 기간으로 받아 SQL 로 고르거나 공정끼리 이어 보려는 순간 부른다 — 받아 둔 검사실적 원장을 고르거나, 품질관리의 새 메뉴를 원장으로 더하려 할 때도. 「지난달 소성 검사실적 뽑아 줘」 · 「이 로트 성형부터 선별까지 검사값 보여 줘」."
---

# 내화물 품질관리 검사실적은 원장에 받아 SQL 로 고른다

품질관리는 투비소프트 XPlatform 앱이다. 화면이 서버에 보내는 요청(`xplatform.do`)을 그대로 보내 읽고, 로그인이 없다. 검사실적조회 >
내화물공장 메뉴마다 원장(표) 하나를 두고, 이 PC 의 SQLite 한 파일(데이터 뿌리 아래 `refractory-mes/qm.sqlite`)에 날 단위로 쌓는다. 받은 날은
다시 서버에 안 가고 SQL 로 고른다.

## 입구 하나

```bash
Q="<이 스킬>/scripts/qm.py"
python -X utf8 -I "$Q" ledgers                                        # 원장 이름 ↔ 메뉴 · 원장에 없는 메뉴(not_ledgers)
python -X utf8 -I "$Q" catalog                                        # 받아 둔 원장에서 원장 목록(references/LEDGERS.md)을 다시 짓는다
python -X utf8 -I "$Q" fetch firing --from 20261101 --to 20261130      # 안 받은 날과 다시 받을 지난 날만 받는다
python -X utf8 -I "$Q" period sorting --from 20261101 --to 20261130    # 한 판 조회 — 기간을 화면처럼 한 번에, 원장에 안 남긴다
python -X utf8 -I "$Q" status firing                                   # 받아 둔 날 · 열 · catalog(그 원장의 목록 조각)
python -X utf8 -I "$Q" query "SELECT … FROM firing WHERE _day BETWEEN '20261101' AND '20261130'" --out <파일.md|파일.json>
```

명령마다의 인자 · 종료 값은 `--help` 가 든다. EP 로그인을 부르지 않는다 — 품질관리는 세션 없이 읽기를 받는다.
자동화가 `ScreenSource.call()` 을 바로 쓴다면 그 호출도 같은 서버 Pace · 15 분 요청/날수 끝을 지난다. 조건 동작이 여럿인 받기는 직접 반복하지 않고
`period` · `fetch` 가 원장 정의의 동작 차례를 붙여 돌린다.

## SQL 을 짜기 전에

- **`status <원장>` 의 `catalog` 를 읽는다** — 그 원장의 「한 줄」 키 · 「SQL 전에」 · 열마다 꼴 · 잇는 열을 든다(원장 전부는
  `references/LEDGERS.md`). 설치된 사본은 `catalog --out <파일.md>` 로 그 PC 의 목록을 짓는다
- **공정을 따라갈 때는 뷰 `lot_trace` 를 고른다** — 잇는 법은 `status lot_trace` 의 `catalog` 가 든다
- **답의 `missing` · `filling` 은 그 날의 셈이 덜 찼다는 뜻이다** — 답의 `next` 가 사람에게 무엇을 말하고 무엇을 받을지 댄다
- **꺼내는 파일은 `.md` · `.json` 이다** — `.csv` · `.txt` 는 DRM 이 감싸 다른 프로그램이 못 읽는다. 엑셀로 볼 표는 꺼낸 `.json` 으로 스킬 report-plan 의 엑셀 안내를 따라 짓는다

## 받기 — 운영 서버다

품질관리는 공장 사람들이 함께 쓰는 운영 서버다. 받기(`fetch` · `period` · `call` · 자동화의 직접 `ScreenSource.call`)에는 한 판의 끝(석 달치)과 15 분의 끝이 있고 넘는 길은 없다 — 넘으면 보내지 않고 다음 말을
낸다. 그 말대로 사람에게 말하고 기간을 쪼개 잇달아 받지 않는다 — 그보다 긴 기간은 그 화면에서 직접 받거나 전산실에 요청하라고 안내한다. 같은
서버를 읽는 에이전트를 여럿 띄우지 않는다. 기간 합계 · 평균을 묻는 물음은 `period` 로 한 번 받는다(달끼리 견주면 달마다 한 번씩, 앞의 답을 받은 뒤) — 하루씩 받는 원장(원료 입고 회차 · 배합
처방 · 선별)을 `fetch` 로 받으면 날마다 요청이 하나씩 가 한 판이 31 날까지다. 받기에는 셸 시한을 10 분으로 준다 — 요청 사이를 쉬어
하루씩 받는 한 달은 기본 2 분을 넘긴다. 그보다 걸릴 받기는 배경으로 돌린다.

## 새 메뉴를 원장으로

`screen <화면 번호>` 로 화면 파일의 서버 호출을 보고 `call` 로 읽어 본 뒤, 쓸 만하면 `scripts/qm_ledgers.toml` 에 한 벌을 더한다(칸의 뜻은
그 파일 머리가 든다). `call` · `fetch` 는 읽기 동작만 보낸다 — 저장 · 삭제 동작과 ERP 로 보내는 서비스는 보내기 전에 거절한다.
