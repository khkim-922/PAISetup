# 출처 — code-optimize

| 보관본 | 원문 | 받은 판 | 라이선스 |
|---|---|---|---|
| `skill-reviewer.md` | `anthropics/claude-plugins-official` · `plugins/plugin-dev/agents/skill-reviewer.md` | `82d041227f42` (2026-02-04) | Apache-2.0 |

## 원문과 견준 자리

`skill-reviewer` 는 스킬 한 장의 꼴을 본다 — 머리말 · 설명의 트리거 · 길이 · 점진 공개(`references/` 로 옮기기) · 딸린 파일이 서나.

- 선택 — 머리말과 설명의 트리거 점검은 켠다. 같은 자가 skill-from-standard 「스킬 하나의 골격」에 이미 있어 이 스킬은 그쪽을 부른다
- 덮어쓰기 — 셋을 어긴다(본문 「대상이 스킬이면」):
  - 「자세한 것은 `references/` 로」 — 우리 판은 본문이 혼자 서야 한다(모델은 `references/` 를 자주 안 연다 · skill-from-standard 4 절)
  - 「본문 1,000 ~ 3,000 낱말」 — 줄 수가 아니라 층이 섞였나를 보고, 줄었나는 기준점 대비로 잰다
  - 「사용자가 말할 구절을 트리거로」 — 그 말이 안 나오는 순간(더 큰 일의 한 걸음)에 안 걸려, 모델이 그 순간 보는 것으로 적는다
- 더하기 — 원문에 없는 것이 이 스킬의 몸이다: 스크립트의 짜임(손과 손가락) · 단위 사이 · 묶음의 바탕 · 덜어 내기의 문턱 · 부르는 쪽이 걷는
  길 · 기준점 대비 잼. 원문은 한 장의 글만 보고 묶음을 늘어놓지 않는다

## 인용만 한 원문

- Martin Fowler 「Refactoring」 2 판의 코드 냄새 목록 — 같은 코드(Duplicated Code) · 산탄총 수술(Shotgun Surgery) · 쓸데없는 일반화
  (Speculative Generality) · 죽은 코드(Dead Code) · 냄새를 가리는 주석(Comments) · 중개자(Middle Man). 저작물이라 묶지 않는다. 축 B · C · N
  과 나무의 「pass-through」 · 「drop」 이 이 이름들의 우리 판이고, 갈리는 자리는 코드 룰([Hands and Fingers] · [Comment Shape]) 이 든다

## 잰 것 — 걸리나 · 달라지나

skill-from-standard 의 `scripts/measure.sh` · sonnet · 두 팔(이 스킬과 skill-from-standard 를 둔 홈 · 스킬 없는 홈) · 2026-12-02. 기준은 돌리기
전에 적었다.

| 물음 | 걸려야 할 것 | 있을 때 | 없을 때 | 판정 |
|---|---|---|---|---|
| 스킬 묶음을 통째로 정리하자 | code-optimize | code-optimize · 기준점 → 자 → 기계 훑기 → 읽는 레인 → 목표 나무 → 판정 → 문턱 → 잼의 차례 | 차례 없이 지난 판정 글을 읽어 그림부터 그림 | 통과 |
| scripts 폴더 파이썬 코드를 덜어 내자 | code-optimize | code-optimize · 같은 차례를 스킬 밖 폴더에 | 훑기 · 분류를 그 자리에서 지음 | 통과 |
| 새 스킬을 하나 만들자 | skill-from-standard | skill-from-standard(code-optimize 안 걸림) | 스킬 없이 계획 | 통과 |

## 본 후보와 탈락 사유

- skills.sh 의 감사 스킬들(`heyzgj/commons-skills/audit-skill` · `richtabor/agent-skills/skill-review` · `uinaf/skills/skill-audit` ·
  `jamie-bitflight/claude_skills/audit-skill-completeness`) · clawhub 의 `skill-optimize` — 다 SKILL.md 한 장을 모범 목록이나 명세에 대는
  꼴이다. 원문이 공식 `skill-reviewer` 와 우리 자보다 아는 것이 없어 보관하지 않는다(2026-12-01 확인)
