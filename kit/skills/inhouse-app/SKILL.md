---
name: inhouse-app
description: 사내 시스템에 붙는 코드를 짜기 전, 개발 길을 고를 때 부른다 — ① 스킬로 끝낸다 ② 내 PC 도구 ③ 회사 방식 배포(SR → 회사 GitLab → CI/CD). 사내 LLM 게이트웨이(P-GPT) · SSO · 배포 · DB · 사내망 인증서. 게이트웨이에서 지금 쓸 수 있는 모델이 바뀌었나 · 우리가 쓰는 모델 이름이 아직 있나 · 새 판이 섰나를 볼 때도 부른다. 「회사 게이트웨이로 LLM 붙이자」 · 「SSO 붙여줘」 · 「회사 방식으로 배포하자」 · 「회사 API 모델 바뀐 거 있나」. DRM 문서 읽기는 drm-office-read 가 맡는다.
metadata:
  work-kinds: 회사 · 코드
---

# 사내 시스템에 붙는 코드 — 길을 고른다

길이 셋이다. 고르고 나면 그 길의 사실을 든 자리로 곧장 간다 — 이 스킬은 사실을 옮겨 적지 않고 **가리킨다.** 어느 길인지 모르면
묻는다(사용자만 안다).

| 길 | 이럴 때 | 사실은 여기서 읽는다 |
|---|---|---|
| ① 스킬로 끝낸다 | 대화 안에서 사람이 그 자리에서 고르며 끝나는 일. 앱이 필요해지는 신호는 사람 없이 돌아야 하거나(주기 · 상시) 여러 사람이 써야 할 때 | 그 일의 회사 손 스킬(company-mail · company-calendar · company-ecm …) — 사람 없이 돌릴 코드가 메일 손을 불러 쓰면 company-mail 의 `scripts/README.md` 「앱에서 쓰기」 |
| ② 내 PC 에서 도는 도구 | 사내 PC · 사내망에서 사람 손으로 띄우는 스크립트 · 도구. 회사 인프라(SR · 회사 GitLab · SSO · 발급 DB)를 안 쓴다 | 게이트웨이를 부르면 씨앗 `~/.claude/seeds/gateway/README.md` 와 사내 환경 문서 `~/.claude/posco/ENV-posco.md` 「## 우리가 잰 것」. 인증서 · 메일은 아래 「② 의 사내망 길잡이」 |
| ③ 회사 방식 배포 | 운영팀 SR → 회사 GitLab → CI/CD 로 띄우는 앱 | 아래 「③ 을 고르기 전에」를 먼저 짚고, **코드를 짜거나 답하기 전에 `references/company-deploy.md` 를 연다** — 회사 기준을 받는 법과, 그 기준대로 하면 틀리는 자리(LLM 호출 · 메일 · SSO · 패키지)가 거기 있다. 안 열고 회사 예제를 따르면 첫 발송 · 로그인이 진다 |

## ③ 을 고르기 전에

- **이중 관리** — 회사 GitLab 에 올리면 GitHub 등 다른 곳의 같은 코드와 두 벌을 함께 맞춰야 한다. 어느 쪽이 원본이고 누가 맞추나를 먼저 정한다.
- **권리** — 회사 밖에서 제 돈과 시간으로 지은 코드를 회사 저장소에 올리면 회사 자산으로 다뤄질 수 있다. 올리기 전에 직무발명 · 지식재산
  규정을 확인한다 — 스킬 company-regulation 이 규정을 찾는다. 이 스킬은 법률 판단을 하지 않는다.
- **우리 규범과 갈리는 자리** — 회사 저장소 안에서는 브랜치와 커밋 꼴을 운영팀 안내대로 따른다(「main 에 바로」는 거기서 안 선다). 회사
  규약과 부딪히는 요청은 실행을 막지 않고 **먼저 알린 뒤 사용자가 정한다.**

## 게이트웨이 모델 — 바뀐 것이 있나

목록의 원본은 게이트웨이의 `GET /v1/models` 하나다 — 사내 문서의 「지원 모델」 표도 우리 문서도 뒤처진다. 묻고 견주는 일은 한 명령이 한다:

```sh
python -X utf8 ~/.claude/skills/inhouse-app/scripts/gateway_models.py          # 우리가 보내는 이름마다 있나 · 같은 계열의 새 판 후보 · 나머지
python -X utf8 ~/.claude/skills/inhouse-app/scripts/gateway_models.py --raw    # 이름만 — 두 판을 찍어 diff 하면 빠진 것이 보인다
```

- 답의 「없음」은 곧 깨질 자리다 — 그 이름을 심은 자리(설치기 · 맡기기 표 · 그 스킬)에서 고친다. 종료 1
- 새 판 후보는 보고만 한다. 바꿀지는 사용자가 정하고, 바꾸기 전에 한 턴 보내 본다 — 목록에 있어도 안 도는 이름이 있다
- 우리 이름을 읽는 자리는 스크립트의 `SOURCES` 가 든다. 게이트웨이 이름을 박는 자리를 새로 지었으면 거기 한 줄을 더한다

## ② 의 사내망 길잡이

게이트웨이를 부르는 코드는 **설계를 가르기 전에** 씨앗 README 와 `ENV-posco.md` 를 연다 — 값은 매번 거기서 읽는다(게이트웨이는 예고 없이
바뀐다). 명세와 실측이 갈리면 실측을 따른다. 문제가 난 쪽에서 들어올 때는 증상으로 짚는다(파일 이름 곁의 「」 는 그 줄에 선 글자라
`grep -n -F` 로 짚는다):

| 증상 · 물음 | 여는 자리 |
|---|---|
| 응답이 잘린다 · 빈 채 끊긴다 · 오래 걸리는 호출 | `ENV-posco.md` 「스트림 180초 컷」 · 씨앗 `app/gateway.py` 의 `WALL_MAX_TOKENS` |
| 큰 도구 인자가 비어 온다 | `ENV-posco.md` 「비스트리밍의 큰」 · 씨앗 README 「## 배관이 드는 것과 앱이 얹는 것」 |
| 새 파라미터가 먹지 않는다 · 있을 법한 모델이 없다 | `ENV-posco.md` 「모르는 것을 거절하지 않고 삼킨다」 · 모델 목록은 위 「게이트웨이 모델」의 명령과 머리말의 「우리가 쓰는 모델」 |
| 오류를 어떻게 가르나 · HTML 본문 504 | `ENV-posco.md` 「오류 코드의 HTTP 상태」 · `~/.claude/posco/gateway-front-haproxy.md` 「## 오류 본문 대조표」 |
| 요청이 어느 층을 지나나 | `ENV-posco.md` 「요청이 지나는 층은 셋이고」 |

**인증서** — 검증을 켠 채 사내 CA 를 믿게 한다. 사내 PC 는 OS 저장소에 사내 CA 가 이미 있다(`~/.claude/posco/corp-ca.pem` 머리 주석).
파이썬은 진입점 맨 앞에서 OS 저장소를 보게 한다 — 그 뒤에 짓는 SSL 맥락이 다 따른다:

```python
import truststore
truststore.inject_into_ssl()  # 다른 import 보다 먼저 — 먼저 SSL 맥락을 쥔 모듈에는 안 먹는다
```

OS 저장소에 사내 CA 가 없는 자리에서는 파일을 더한 맥락을 지어 그것을 받는 클라이언트에 준다(httpx 는 `verify=ctx`):

```python
import os, ssl, truststore
ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ctx.load_verify_locations(os.path.expanduser("~/.claude/posco/corp-ca.pem"))  # OS 저장소에 더해 이 파일도 믿는다
```

Node 는 `NODE_EXTRA_CA_CERTS` 를 프로세스가 뜰 때 한 번만 읽으니 앱 코드 안에서 세우면 안 먹는다. 사내 PC 는 설치가 이미 걸어 두었으니(머리 주석
「install.ps1 이 Node 에 잇는다」) 그 값을 덮지 않고, 다른 자리에서는 띄울 때 준다:

```sh
NODE_EXTRA_CA_CERTS="$HOME/.claude/posco/corp-ca.pem" node app.js
```

**사내 메일** — 보내기와 받기는 스킬 company-mail 의 손을 깔린 자리에서 불러 쓴다(`scripts/README.md` 「앱에서 쓰기」) — 보내기는
`mailer`, 받기는 `inbox` 다. 받기는 쓰는 사람의 Edge 세션이 필요해 그 사람의 PC 에서 도는 스크립트만 선다. 그 스킬이 안 깔린
자리에서 보내면 값은 `ENV-posco.md` 「## 네트워크 접근」의 릴레이 줄이 든다(회사 메일 가이드의 값과 다르다).
