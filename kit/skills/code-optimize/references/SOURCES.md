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

## 기계 훑기가 선 표준 도구

훑기는 도구를 묶지 않고 이 PC 에 깔린 것을 부른다 — 없는 PC 에서는 그 칸이 「못 잼」이다. 고른 판은 아래고, 출력 꼴(JSON · 줄 꼴)에
기대므로 판을 올리면 그 도구의 대조부터 돌린다.

| 도구 | 고른 판 | 읽는 말 | 부르는 꼴 | 라이선스 |
|---|---|---|---|---|
| ruff | 0.17.6 | py | `ruff check --isolated --select <규칙> --output-format json` | MIT |
| vulture | 2.16 | py | `python -m vulture <사본> [허용 목록]` · 기본 확신 60 | MIT |
| Biome | 2.6.9 | js · mjs | 사본 뿌리에 규칙만 켠 `biome.json` 을 두고 `biome lint --reporter=github` | MIT · Apache-2.0 |
| ShellCheck | 0.11.0 | sh | `shellcheck -f json1 -S style --include <규칙>` | GPL-3.0(실행 파일만 부른다) |
| PSScriptAnalyzer | 1.25.0 | ps1 | Windows PowerShell 5.1(없으면 pwsh)에서 `Invoke-ScriptAnalyzer -IncludeRule` | MIT |
| jscpd | 5.4.3 | 넷 다 | `jscpd --reporters json` · 기본 문턱(50 낱말 · 5 줄) · 보고는 임시 자리에 | MIT |

도구가 말없이 건너뛰는 파일 — ruff 의 문법 오류(`invalid-syntax`)와 Biome 의 파싱 오류(`title=parse`)는 훑기가 `SKIP` 줄로 옮긴다.
jscpd 는 1 MB 를 넘는 파일(`--max-size` 기본값)을, ShellCheck 는 `--include` 로 규칙을 고르면 파싱 오류를 아무 말 없이 건너뛴다 — 출력에
그 파일이 안 남아 훑기가 못 가린다. 그런 파일이 대상에 있으면 읽는 레인이 손으로 읽는다.

문이 드는 규칙 — ruff 는 파이썬 조각과 같은 설정을 골라 `ruff check --show-settings` 가 낸 켜진 규칙 목록을 읽는다. Biome 는 설정에
수준을 `error` 로 적은 규칙만이다(JS 조각이 경고에 안 진다). ShellCheck 는 조각의 `-S` 와 규칙 수준(ShellCheck 위키의 규칙 쪽)을 견준다.

언어마다 누가 재나 — 판정의 원본은 `scripts/rules.py` 의 축 표이고, 이 표는 고른 까닭을 곁에 둔 것이다.

| 축 | py | js | sh | ps1 |
|---|---|---|---|---|
| 안 쓴 import · 변수 | ruff F401 · F841(문이 들면 문) | Biome noUnusedVariables(문이 들면 문) | ShellCheck SC2034(문이 들면 문) | PSSA PSUseDeclaredVarsMoreThanAssignments |
| 죽은 정의 | vulture | 다른 축 — noUnusedVariables 가 모듈 안 함수까지 낸다 · 내보낸 이름이 쓰이나는 못 잼 | ShellCheck SC2329 | 못 잼 — PSSA 에 안 부른 함수 규칙이 없다 |
| 같은 몸 | jscpd + same_bodies | jscpd + same_bodies | jscpd | jscpd |
| 삼킨 오류 | ruff BLE001 · S110 · S112 · SIM105 | Biome noEmptyBlockStatements | 못 잼 — ShellCheck 에 오류를 버리는 꼴의 규칙이 없다 | PSSA PSAvoidUsingEmptyCatchBlock |
| 긴 · 얽힌 조각 | ruff C901 · PLR0912 · PLR0915 | Biome noExcessiveCognitiveComplexity | 못 잼 | 못 잼 — PSSA 에 길이 · 복잡도 규칙이 없다 |
| 맨 위 흐름 | top_flow | 못 잼 | 못 잼 | top_flow |
| 모듈 고리 · 단위 건너 싣기 | 못 잼(고리) + loads | Biome noImportCycles + loads | loads | loads |
| 입구 약속 · 이력 주석 · 자칭 사본 | 우리 손가락 — 가장 가까운 표준과 짝은 아래 손가락 표 | 같다 | 같다 | 같다 |
| 내준 이름 | 우리 손가락 | 우리 손가락 | 칸 없음 — 단위의 내준 표가 파이썬 · JS 이름만 든다 | 같다 |
| 파이썬 시작 지키기 | 우리 손가락 | 칸 없음 — 파이썬 입구만의 일이다 | 같다 | 같다 |

안 쓴 변수 축의 sh · ps1 칸은 도구가 그 말을 읽으므로 「못 잼」 대신 그 도구의 규칙을 켰다.

### 걷은 우리 손가락

- 닿지 않는 정의(`unreached`) — 파이썬은 vulture, sh 는 SC2329 가 같은 몫을 표준의 법으로 낸다. 우리 손가락만 낸 줄은 열어 보니 반 넘게
  헛줄이었다
- 삼킨 오류 명부(`swallowed`) — PowerShell 은 PSSA 의 빈 catch 규칙이 우리 셈과 거의 같은 수를 냈고, 파이썬 · JS 는 ruff · Biome 규칙이 같은
  꼴을 잰다. sh 의 `|| true` · `2>/dev/null` 은 표준이 없어 「못 잼」으로 두고 읽는 레인이 축 K 로 읽는다

### 훑기 도구 — 본 후보와 탈락 사유

- PMD CPD — 같은 몸을 재지만 자바 실행 환경이 들고 이 PC 에 없다. jscpd 가 네 말을 다 읽는다
- pylint R0801(같은 몸) · R0401(고리) — 이 PC 에 없고 들이지 않았다. 같은 몸은 jscpd 가, 고리의 파이썬 칸은 「못 잼」으로 둔다
- import-linter — 패키지 경계와 계약 설정을 전제한다. 우리 단위는 경로로 싣는 폴더라 계약을 쓸 자리가 없고, 이 PC 에도 없다
- ESLint · knip · madge · dependency-cruiser — JS 결함은 저장소 문이 이미 Biome 를 쓰고, knip 은 `package.json` 이 선 프로젝트를 전제하며, 고리는
  Biome noImportCycles 가 잰다. 넷 다 이 PC 에 없다

훑기가 표준 도구를 빌린 법 — 고른 것 · 덮어쓴 것 · 더한 것:

- **선택** — 축마다 켜는 규칙은 `scripts/rules.py` 의 축 표가 들고 `CELL` 줄이 이름을 댄다. 규칙의 셈 기준은 도구 기본값 그대로다 — 이 저장소의
  셈에 맞춰 그 값을 바꾸면 분모가 우리 손의 자로 돌아간다. vulture 의 헛줄은 그 도구의 허용 목록(`--allow`)으로 걷는다
- **덮어쓰기** — 둘. 도구는 저장소의 설정이 아니라 훑기가 고른 파일의 임시 사본에서 돈다 — 남의 도구 · 생성물 · 문서 · 표본을 빼는 법이
  축마다 같아야 분모를 견줄 수 있고, 저장소 설정의 끈 규칙이 셈을 조용히 줄이지 않는다. 문이 든 규칙은 표준이 켜도 안 센다 — 문을 지난
  코드에는 그 결함이 없고, 세면 분모가 헛줄로 찬다
- **더하기** — 표준에 없는 자리만 우리 손가락이 잰다. 손가락마다 가장 가까운 표준과 그것으로 안 되는 까닭:

| 손가락 | 가장 가까운 표준 | 그것으로 안 되는 까닭 |
|---|---|---|
| `same_bodies` | jscpd 의 기본값(50 낱말 · 5 줄) | 그 값 밑의 짧은 같은 몸이 단위를 건너 같은 이름으로 서면 한 사실의 두 사본인데 jscpd 는 안 낸다. jscpd 가 낸 구간 안에 든 짝은 다시 안 낸다 |
| `top_flow` | ruff C901 · PLR0915 · Biome 인지 복잡도 | 다 함수 안만 잰다 — 함수 밖 맨 위에서 도는 긴 흐름은 어느 규칙에도 안 걸린다 |
| `loads` | Biome noImportCycles · pylint R0401 · import-linter | 모듈 싣기만 본다 — sh · PowerShell 의 점 소싱 · 띄우기 고리, 경로를 지어 남의 단위를 싣는 자리, 손이 손을 싣는 자리는 모듈 싣기가 아니다 |
| `handout_names` | PEP 8 의 공개 이름 목록 · import-linter 의 계약 | 단위가 경로로 싣는 폴더라 패키지 경계가 없고, 내준 표가 이름만이 아니라 남이 가리킬 글(`GUIDES`)까지 든다 |
| `entries` | GNU 코딩 표준의 `--help` · POSIX 유틸리티 인자 지침 · argparse | 글로 된 약속이라 린트 규칙이 없다 — `parse_known_args` 로 남은 것을 버리거나 손으로 인자를 읽는 미끄러짐은 아무도 안 잰다 |
| `start_guards` | 파이썬 `-I` 문서 · PEP 540 · ruff PLW1514 | PLW1514 는 `open()` 의 인코딩만 본다 — 표준 출력을 UTF-8 로 안 세운 입구와 `-I` 로 뜰 때 곁 모듈을 못 싣는 입구는 안 본다 |
| `history` | Clean Code 의 「Journal Comments」 · ruff FIX · TD · pylint W0511 | 셋은 할 일 표(TODO · FIXME)만 낸다 — 날짜 · 이슈 번호 · 결정 번호 · 「옛 판」 꼴의 경위 주석은 안 낸다 |
| `mirrors` | jscpd | 같음은 내도 「함께 고친다」고 스스로 이름 댄 사본이 벌어진 것은 못 낸다. 그 값 밑의 사본 상수도 안 본다 |

## 잰 것 — 걸리나 · 달라지나

skill-from-standard 의 `scripts/measure.sh` · sonnet · 두 팔(이 스킬과 skill-from-standard 를 둔 홈 · 스킬 없는 홈) · 2026-12-02. 기준은 돌리기
전에 적었다.

| 물음 | 걸려야 할 것 | 있을 때 | 없을 때 | 판정 |
|---|---|---|---|---|
| 스킬 묶음을 통째로 정리하자 | code-optimize | code-optimize · 기준점 → 자 → 기계 훑기 → 읽는 레인 → 목표 나무 → 판정 → 문턱 → 잼의 차례 | 차례 없이 지난 판정 글을 읽어 그림부터 그림 | 통과 |
| scripts 폴더 파이썬 코드를 덜어 내자 | code-optimize | code-optimize · 같은 차례를 스킬 밖 폴더에 | 훑기 · 분류를 그 자리에서 지음 | 통과 |
| 새 스킬을 하나 만들자 | skill-from-standard | skill-from-standard(code-optimize 안 걸림) | 스킬 없이 계획 | 통과 |

## 스킬 점검 — 본 후보와 탈락 사유

- skills.sh 의 감사 스킬들(`heyzgj/commons-skills/audit-skill` · `richtabor/agent-skills/skill-review` · `uinaf/skills/skill-audit` ·
  `jamie-bitflight/claude_skills/audit-skill-completeness`) · clawhub 의 `skill-optimize` — 다 SKILL.md 한 장을 모범 목록이나 명세에 대는
  꼴이다. 원문이 공식 `skill-reviewer` 와 우리 자보다 아는 것이 없어 보관하지 않는다(2026-12-01 확인)
