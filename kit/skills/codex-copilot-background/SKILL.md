---
name: codex-copilot-background
description: "Codex 에게 일을 맡기고 거둘 때 부른다 — Claude 에서는 띄워 두고 대화를 잇다가 끝나면 알림으로, agy 에서는 끝날 때까지 기다려 답을 읽고, 자리 값이 허락하면 Codex 한도에서 Copilot 이 받는다. 긴 조사 · 큰 코드나 여러 파일 읽기 · 분석 · 리뷰 · 다른 모델 계열의 의견 · 웹 조사를 Claude 맥락 밖으로 넘길 때 부른다. 맡길 프롬프트는 agent-envelope 로 짓는다. 「코덱스한테 시켜」·「코파일럿으로 돌려」·「코덱스한테 리뷰 받아 보자」·「웹 조사 맡기자」."
disable-model-invocation: true
---

# Codex · Copilot 에게 맡긴다 — 기본은 읽기, 쓰기는 봉투의 소유 자리 안에서

권한은 부를 때 일에 맞춰 고르고(모드 · 리뷰 · 받는 차례는 `--help`). Codex 와 Copilot 고치기 레인은 모두 사용자 권한으로 실행하므로, 고치기 레인은 봉투가 소유권을 정한 격리 작업 자리에서만 고친다. 프롬프트가 레인에게 읽으라고 대는 파일(봉투의 종류 파일과 그것이 가리키는 파일)은 `--attach` 로도
준다 — 누구에게 그 글을 싣나는 agent-envelope `carriers.py` 의 울타리 줄이 찍는다. 윈도의 Codex 에게는 글 파일을 읽는 법도
러너가 일러 주니 봉투에 따로 적지 않는다.

## 부르는 꼴

프롬프트를 파일로 쓰고 래퍼 하나로 띄운다. 인자 · 모드 셋 · 누가 받나의 차례 · 자리 값 · 끝 줄의 칸 · 종료 값 · 이어 묻기는
`--help` 가 든다:

    python "<이 스킬 폴더>/scripts/codex_copilot_bg.py" --help

- **Claude 에서는** Bash 를 `run_in_background: true` 로 부르고 `pythonw` 로 띄운다 — 창 없이 돈다. 끝 알림 뒤 `--out` 을 읽는다.
  윈도 밖에서는 `python3`
- **agy 에서는** 콘솔 있는 `python` 으로 부르고 끝날 때까지 기다린다. 명령의 기다림(`WaitMsBeforeAsync`)은 `--timeout` 보다 길게
  주고, 뒤로 넘어가면 끝난 뒤 `--out` 을 읽는다. 승인 건너뛰기 없이 뜬 헤드리스 agy(`agy -p`)는 이 명령을 자동 거절한다 —
  권한 설정을 고쳐 뚫지 말고 거절됐다고 알리고 멈춘다

- **Copilot 에서는** 끝날 때까지 기다려 `--out` 을 읽는다(agy 와 같다)

## 맡기기 전에 가를 것

- **웹이 드는 조사** — 자리 값 `CC_BG_CODEX_WEB_SEARCH` 가 `disabled` 인 자리의 Codex 는 웹을 못 보니 Claude 서브에이전트나
  agy 에게. 판 번호 · 날짜처럼 시점에 매인 답은 끝 줄 `web=` 이 0 이면 기억이라 근거 URL 을 열어 맞춘 뒤 쓴다
- **고치기 레인은 Codex · Copilot 모두 검사 · 커밋 · 자체 리뷰를 직접 한다** — 부모가 격리 작업 자리와 봉투의 소유권을 정확히 줘야 한다(Copilot 고치기 레인은 `git push` 만 막혀 있다)
- 사내 게이트웨이는 답 하나를 요청부터 180초에 끊는다 — 긴 정리는 나눠 맡긴다
- 심부름(훑기 · 찾기 · 요약)은 `--model "$CC_BG_CODEX_MODEL"` 로 — 자리마다 어느 무게에 어느 모델인가는
  [`models.conf`](../agent-envelope/models.conf) 가 든다

## 사람만 하는 일

로그인 한 번 — Codex 는 `codex login`, Copilot 은 `gh auth login`. gh 로그인이 무효라 졌으면 끝 줄 바로 뒤의 말과 되살리는 명령을
사람에게 그대로 전한다. API 키로 붙는 자리는 로그인이 없다.
