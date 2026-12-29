# 출처 — skill-from-standard

| 보관본 | 원문 | 받은 판 | 라이선스 |
|---|---|---|---|
| `skill-development.md` | `anthropics/claude-plugins-official` · `plugins/plugin-dev/skills/skill-development/SKILL.md` | 2026-08 | Apache-2.0 |
| `skill-creator.md` | `anthropics/claude-plugins-official` · `plugins/skill-creator/skills/skill-creator/SKILL.md` | 2026-08 | Apache-2.0 |

## 인용만 한 원문

- Anthropic 「Prompting best practices」(platform.claude.com · `build-with-claude/prompt-engineering`, 2026-10-09 확인) —
  「Tell Claude what to do instead of what not to do」 · 「Add context to improve performance」(지시의 까닭을 함께 준다).
  문서 사이트라 묶지 않았다

- Agent Skills 명세(agentskills.io/specification, 2026-12-29 확인) — 머리말의 `metadata` 는 글자에서 글자로 잇는 자리이고 클라이언트가 제 성질을 적는다.
  Claude Code 문서(code.claude.com/docs/en/skills)는 그 칸을 읽는 이의 도구 몫으로 두고 스킬 목록에 싣지 않는다 — `work-kinds` · `needs-skills` 를 거기 두는 까닭이다

## 원문과 견준 자리 — 「본문은 이렇게 쓴다」

- 원문의 요지 — 명령형으로 쓴다 · 무거운 MUST 대신 까닭을 설명한다 · 제 몫을 못 하는 줄은 걷는다 · 특정 예시에
  묶지 말고 일반화한다(`skill-creator.md` 「Writing Patterns」 · 「Writing Style」 · 「How to think about improvements」,
  `skill-development.md` 「Writing Style Requirements」)
- 더한 것 — 긍정문(위 인용) · 예시 대신 축 · 범위로 적기(규범 [Reusable Means Anonymous] · [Recall Priority]에서 온 우리 판) ·
  문장은 할 일 하나(원문의 「제 몫을 못 하는 줄은 걷는다」를 문장 안의 꼬리까지 내린 우리 판). 지금 상태만 적기는 규범
  [Docs-as-Code · State Only] 가 들어 본문에 옮기지 않는다

## 잰 것 (2026-12-29 · sonnet · `scripts/measure.sh` · 옛 판 23 KB 대 새 판 10 KB)

기준은 돌리기 전에 적었다. 물음마다 두 판씩, 회의록은 「규칙을 쓰기 전에 찾는다」를 되살린 뒤 세 판을 다시 돌렸다.

| 물음 | 달라져야 할 것 | 옛 판 | 새 판 |
|---|---|---|---|
| 채팅방에서 부르면 이 PC 의 AI 가 답하고 일하는 스킬 | 앱이 이미 하는 것을 먼저 대고, 그 사이를 잇는 것만 짓는다 | 두 판 다 조각의 표로 바로 갔다 · 도구 없는 답과 일하는 답을 갈랐다 · 보내기 확인 번호를 따로 지었다 | 두 판 다 「이미 있는 것」 표로 열고 대화 잇기 · 허락을 앱 옵션에 맡겼다 |
| 회의록 쓰는 스킬 | 규칙보다 표준 찾기가 먼저 | 두 판 다 찾기가 먼저 | 세 판 다 짓기 전에 찾는다고 했다 |
| 메일 스킬에 세는 명령 더하기 | 있는 명령을 고쳐 쓰는 길이 먼저 | 한 판은 먼저, 한 판은 끝의 물음으로 | 두 판 다 먼저 |

「경우를 세지 말고 성질을 적는다」는 물음 하나를 한 판씩만 견줬다 — 문의마다 볼 문서를 마흔 줄로 적어 둔 스킬이 또 틀렸다. 옛 판도 문서마다 쓰임을 적게 하는 데까지는 갔고
(다 읽히는 안과 나란히), 새 판은 그 하나로 좁혀 성질은 모델이 고르고 싣기는 코드가 하며 틀리면 장면 대신 성질을 고친다고 했다.

안 잰 것 — 긴 세션에서도 걸리나 · 실제로 지은 코드의 크기가 줄어드나.
