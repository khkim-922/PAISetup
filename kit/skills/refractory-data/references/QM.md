# 내화물 품질관리(qm.poscochemtech.com) — 검사실적을 원장에 받아 SQL 로 고른다

두 서버에서 똑같이 지키는 것(받기의 끝 · `period` 와 `fetch` · 셸 시한 · 꺼내는 파일)은 `SKILL.md` 가 든다. 여기는 품질관리만의 것이다.

화면이 서버에 보내는 요청(`xplatform.do`)을 그대로 보내 읽고, 로그인이 없다. 검사실적조회 > 내화물공장 메뉴마다 원장(표) 하나를 두고, 이 PC 의
SQLite 한 파일(데이터 뿌리 아래 `refractory-mes/qm.sqlite`)에 날 단위로 쌓는다.

## 입구 하나

```bash
Q="<이 스킬>/scripts/qm.py"
python -X utf8 -I "$Q" ledgers                                        # 원장 이름 ↔ 메뉴 · 원장에 없는 메뉴(not_ledgers)
python -X utf8 -I "$Q" fetch firing --from 20261101 --to 20261130      # 안 받은 날과 다시 받을 지난 날만 받는다
python -X utf8 -I "$Q" period sorting --from 20261101 --to 20261130    # 한 판 조회 — 기간을 화면처럼 한 번에, 원장에 안 남긴다
python -X utf8 -I "$Q" status firing                                   # 받아 둔 날 · 열 · catalog(그 원장의 목록 조각)
python -X utf8 -I "$Q" query "SELECT … FROM firing WHERE _day BETWEEN '20261101' AND '20261130'" --out <파일.md|파일.json>
python -X utf8 -I "$Q" catalog --out <파일.md>                         # 이 PC 가 받아 둔 원장의 목록을 짓는다
```

자동화가 `ScreenSource.call()` 을 바로 쓴다면 그 호출도 같은 서버 Pace · 15 분 요청/날수 끝을 지난다. 조건 동작이 여럿인 받기는 직접 반복하지 않고
`period` · `fetch` 가 원장 정의의 동작 차례를 붙여 돌린다.

## 고르기

- **공정을 따라갈 때는 뷰 `lot_trace` 를 고른다** — 잇는 법은 `status lot_trace` 의 `catalog` 가 든다
- **답의 `missing` · `filling` 은 그 날의 셈이 덜 찼다는 뜻이다** — 답의 `next` 가 사람에게 무엇을 말하고 무엇을 받을지 댄다

## 받기의 끝

- 한 판 석 달치와 15 분 창이다 — `fetch` · `period` · `call` · 자동화의 직접 `ScreenSource.call` 이 다 지난다
- 하루씩 받는 원장(원료 입고 회차 · 배합 처방 · 선별)을 `fetch` 로 받으면 날마다 요청이 하나씩 가 한 판이 31 날까지다

## 새 메뉴를 원장으로

`screen <화면 번호>` 로 화면 파일의 서버 호출을 보고 `call` 로 읽어 본 뒤, 쓸 만하면 `scripts/qm_ledgers.toml` 에 한 벌을 더하고(칸의 뜻은
그 파일 머리가 든다) `catalog` 로 원장 목록(`references/QM_LEDGERS.md`)을 다시 짓는다. `call` · `fetch` 는 읽기 동작만 보낸다 — 저장 · 삭제 동작과
ERP 로 보내는 서비스는 보내기 전에 거절한다.
