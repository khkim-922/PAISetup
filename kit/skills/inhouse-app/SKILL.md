---
name: inhouse-app
description: 사내 시스템에 붙는 코드를 짜기 전, 개발 길을 고를 때 부른다 — ① 스킬로 끝낸다 ② 내 PC 도구 ③ 회사 방식 배포(SR → 회사 GitLab → CI/CD). 사내 LLM 게이트웨이(P-GPT) · SSO · 배포 · DB · 사내망 인증서. 「회사 게이트웨이로 LLM 붙이자」 · 「SSO 붙여줘」 · 「회사 방식으로 배포하자」. DRM 문서 읽기는 drm-office-read 가 맡는다.
---

# 사내 시스템에 붙는 코드 — 길을 고른다

길이 셋이다. 사람과 일에 따라 스킬로 끝날 일일 수도, 내 PC 도구로 끝날 일일 수도, 회사 방식으로 배포할 일일 수도 있다. 고르고
나면 그 길의 사실을 든 자리로 곧장 간다 — 이 스킬은 사실을 옮겨 적지 않고 **가리킨다.** 어느 길인지 모르면 묻는다(사용자만 안다).

| 길 | 이럴 때 | 사실은 여기서 읽는다 |
|---|---|---|
| ① 스킬로 끝낸다 | 대화 안에서 사람이 그 자리에서 고르며 끝나는 일. 앱이 필요해지는 신호는 사람 없이 돌아야 하거나(주기 · 상시) 여러 사람이 써야 할 때 | 그 일의 회사 손 스킬(company-mail · company-calendar · company-ecm …) — 사람 없이 돌릴 코드가 메일 손을 불러 쓰면 company-mail 의 `scripts/README.md` 「앱에서 쓰기」 |
| ② 내 PC 에서 도는 도구 | 사내 PC · 사내망에서 사람 손으로 띄우는 스크립트 · 도구. 회사 인프라(SR · 회사 GitLab · SSO · 발급 DB)를 안 쓴다 | 게이트웨이를 부르면 씨앗 `~/.claude/seeds/gateway/README.md` 와 사내 환경 문서 `~/.claude/posco/ENV-posco.md` 「## 우리가 잰 것」. 인증서 · 메일은 아래 「② 의 사내망 길잡이」 |
| ③ 회사 방식 배포 | 운영팀 SR → 회사 GitLab → CI/CD 로 띄우는 앱 | 회사 기준 — 원본 GitLab 에서 받아 연다(`scripts/standard.sh` · 아래 「③ 의 덮어쓰기」 첫머리) — 틀리는 자리는 아래 「③ 의 덮어쓰기」 |

## ③ 을 고르기 전에 — 줄 둘

- **이중 관리** — 회사 GitLab 에 올리면 GitHub 등 다른 곳의 같은 코드와 두 벌을 함께 맞춰야 한다. 어느 쪽이 원본이고 누가 맞추나를 먼저 정한다.
- **권리** — 회사 밖에서 제 돈과 시간으로 지은 코드를 회사 저장소에 올리면 회사 자산으로 다뤄질 수 있다. 올리기 전에 직무발명 · 지식재산
  규정을 확인한다 — 스킬 company-regulation 이 규정을 찾는다. 이 스킬은 법률 판단을 하지 않는다.

## ② 의 사내망 길잡이

게이트웨이를 부르는 코드는 **설계를 가르기 전에** 씨앗 README 와 `ENV-posco.md` 를 연다 — 값은 매번 거기서 읽는다(게이트웨이는 예고 없이
바뀐다). 명세와 실측이 갈리면 실측을 따른다. 문제가 난 쪽에서 들어올 때는 증상으로 짚는다(파일 이름 곁의 「」 는 그 줄에 선 글자라
`grep -n -F` 로 짚는다):

| 증상 · 물음 | 여는 자리 |
|---|---|
| 응답이 잘린다 · 빈 채 끊긴다 · 오래 걸리는 호출 | `ENV-posco.md` 「스트림 180초 컷」 · 씨앗 `app/gateway.py` 의 `WALL_MAX_TOKENS` |
| 큰 도구 인자가 비어 온다 | `ENV-posco.md` 「비스트리밍의 큰」 · 씨앗 README 「## 배관이 드는 것과 앱이 얹는 것」 |
| 새 파라미터가 먹지 않는다 · 있을 법한 모델이 없다 | `ENV-posco.md` 「모르는 것을 거절하지 않고 삼킨다」 · 모델 목록은 `GET /v1/models` 와 머리말의 「우리가 쓰는 모델」 |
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

## ③ 의 덮어쓰기 — 회사 기준을 그대로 따르면 틀리는 자리

회사 기준은 쉬운 원칙(시크릿 · 서버 쪽 호출 · 프롬프트 분리)에서는 옳다. 본문은 회사 GitLab 원본이 들고, 이 PC 에는 쓰는 순간 받아 둔다 — 장을 열기 전에 먼저
`sh "<이 스킬>/scripts/standard.sh"` 를 불러 폴더 경로(표준 출력 한 줄)를 받는다. 원본의 판이 받아 둔 판과 같으면 그대로 두고 다르면 다시 받는다
(판은 폴더 곁의 `.version`). 나가는 값 0 은 최신판, 3 은 원본에 못 닿아 받아 둔 판(낡았을 수 있다고 사용자에게 말한다), 2 는 닿지도 받아 둔 것도
없는 판(사내망에서 다시 부른다고 말하고 기준 없이 짓지 않는다). 그 폴더는 읽기만 한다. 하려는 일에 맞는 장을 **그때 연다**(아래 경로는 그 폴더 기준):

| 하려는 일 | 여는 장 |
|---|---|
| 시작 인터뷰 · 폴더 구조 | `docs/guides/futurem-fastapi-workflow.md` 와 공통 규약 `continue-rules/vibe-coding-standards.md` |
| SR · 배포 | `docs/guides/futurem-deploy.md` — 미리 신청할 것(저장소 · DB · CI 변수)부터 |
| SSO | `docs/guides/futurem-sso.md` |
| 앱 안 권한 | `docs/guides/futurem-role-management.md` · `docs/references/futurem-role-model.md` |
| 레이어별 규약 | `docs/references/futurem-routers.md` · `futurem-services.md` · `futurem-repositories.md` · `futurem-adapters.md` |
| 메일 · 문자 · DataBridge · UI | `docs/guides/` 의 `futurem-smtp.md` · `futurem-sms.md` · `futurem-databridge-rest.md` · `futurem-databridge-mcp.md` · `futurem-uxui-guide.md` |

**덮어쓴다:**

| 회사 문서 | 이렇게 한다 | 까닭 |
|---|---|---|
| LLM 은 `llm_gateway.complete()` · `AI_GW_URL` · `AI_GW_TOKEN` | 이름은 따르되 속은 씨앗 `seeds/gateway/` 로 짓는다 — 씨앗이 두 이름을 읽는다(`README.md` 「## 회사 방식으로 배포할 때」). `AI_GW_URL` 은 회사 갈래 셋의 바닥 주소이고(`/v1` 이 붙어 와도 받는다), `AI_GW_TOKEN` 은 로그인을 선언한 앱(`LOGIN_REQUIRED = True`)에서만 쓴다. `complete()` 가 필요하면 씨앗 위에 얇게 짓는다 | 함수 파일이 묶음에 없다. 회사 꼴의 `complete()` 는 비스트리밍 한 방이라 씨앗의 스트리밍 · 이어 쓰기를 못 나른다 |
| 출력 스키마 강제 · JSON 모드 | 씨앗 위의 얇은 `complete()` 는 프롬프트로 JSON 을 청하고 Pydantic 으로 검증해, 어긋나면 다시 부른다. 도구 스키마로 받아야 하면 앱이 배관에 도구를 더하고 스트림으로 보낸다 | 명세상 JSON 모드는 chat/completions 에만 있는데 씨앗이 나르는 계약 셋에는 그 경로가 없다. 씨앗은 글자만 나르고 도구 루프는 앱 몫이며(씨앗 README 「## 배관이 드는 것과 앱이 얹는 것」), 비스트리밍으로 받으면 큰 도구 인자가 빈다 — `posco/vibecoding-report-doc-defects-2026-09-28.md` |
| 긴 LLM 출력을 SSE 로 브라우저에 흘린다 | 「② 의 사내망 길잡이」 첫 줄의 시한을 먼저 본다 | 스트림 시한에 신호 없이 잘린다 |
| 예제 `max_tokens` | 씨앗의 벽 안쪽 상한(`WALL_MAX_TOKENS`)으로 끊고 이어 쓴다 | 예제 값은 긴 출력에 작고, 모델 최대치로 두면 벽에서 신호 없이 잘린다 |
| 규약의 「`max_tokens` 와 `stop` 지정」 | `stop` 에 기대지 않는다 — 끝맺음은 출력을 받은 뒤 코드가 자른다 | 게이트웨이가 `stop` 을 따르는지는 재지 않았고, 이 게이트웨이는 모르는 필드를 오류 없이 삼킨다(`ENV-posco.md` 「모르는 것을 거절하지 않고 삼킨다」). 씨앗도 `stop` 을 안 보낸다 |
| 메일 가이드의 587 · STARTTLS · 인증 · 인증서 검증 | 릴레이 값(`ENV-posco.md` 「## 네트워크 접근」)으로 짓는다 | 가이드대로면 사내 릴레이에서 첫 발송이 진다 — 릴레이는 인증 없이 25 번에서 받고 STARTTLS 핸드셰이크를 끊는다 |
| SSO 가이드의 `SSO_SSL_VERIFY=false` 기본값 | 켠다. 사내 CA 는 표준 라이브러리 `ssl.create_default_context(cafile=…)` 로 믿게 하고, CA 파일은 저장소나 CI 변수 가운데 운영팀이 정한 쪽으로 싣는다 | 검증을 끈 기본값이다 — 회사 메일 가이드는 오히려 끄지 말라고 한다. 위 「인증서」의 `truststore` 는 승인 패키지 목록에 없고 `~/.claude/posco/corp-ca.pem` 은 배포한 서버에 없다. 게이트웨이 기본 주소는 `http://` 라 인증서가 걸리는 자리는 SSO 를 HTTPS 서비스 값(가이드 표의 sms.ssl)으로 붙일 때다 |
| SSO 콜백 경로 | 가이드(`/auth/sso/relay`)와 권한 예제(`/sso/callback`) 중 **하나로 맞추고** 미들웨어 예외 경로도 같이 | 섞으면 로그인이 무한 반복된다 |
| SSO 검증 주소를 요청의 `domainName` 으로 짓는 예제 | 서버 환경변수에서만 짓는다 | SSRF 다 — 회사 SSO 가이드 스스로 금지한다 |
| 권한 예제가 SSO 토큰을 세션에 저장 | 검증 뒤 버린다 | 회사 SSO 가이드와 어긋난다 |
| 세션 쿠키 `https_only=True` 와 HTTP 앱 주소 | 앱이 HTTPS 로 서는지 먼저 확인한다 | HTTP 에서는 Secure 쿠키가 안 실려 로그인이 돈다 |
| UI 가이드의 jQuery UI · 권한 예제의 Jinja | 공통 규약(순수 HTML · 프레임워크 금지)을 따른다 | 회사 문서끼리 어긋난다 |
| 고정된 requirements | 승인 패키지만 쓰고(규약 「미승인 패키지 사용 금지」), 고정 판이 규약의 파이썬 판에 실제로 깔리는지 먼저 돌려 본다. 빠진 패키지 · 판 올림은 승인부터 청한다 | 회사 예제가 쓰는 패키지 일부가 목록에 없고, 고정된 `pydantic==2.9.2` 가 묶는 `pydantic-core` 에는 파이썬 3.14 휠이 없어 소스 빌드로 떨어진다. 내 PC 도구의 「무료면 깐다」는 여기서 안 선다 |

**우리 규범과 갈리는 자리** — 회사 저장소 안에서는 브랜치와 커밋 꼴을 운영팀 안내대로 따른다(우리 저장소의 「main 에 바로」는 거기서 안
선다). 규약과 부딪히는 요청은 실행을 막지 않고 **먼저 알린 뒤 사용자가 정한다.**
