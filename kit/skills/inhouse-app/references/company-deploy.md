# 회사 방식 배포 — 회사 기준을 받아 열고, 그대로 따르면 틀리는 자리를 덮어쓴다

회사 기준은 쉬운 원칙(시크릿 · 서버 쪽 호출 · 프롬프트 분리)에서는 옳다. 본문은 회사 GitLab 원본이 든다. **장을 열기 전에
`sh "<이 스킬>/scripts/standard.sh"` 를 불러 폴더 경로(표준 출력 한 줄)를 받는다** — 표준 오류로 말이 오면 그대로 따른다. 그 폴더는 읽기만
하고, 하려는 일에 맞는 장을 그때 연다(경로는 그 폴더 기준):

| 하려는 일 | 여는 장 |
|---|---|
| 시작 인터뷰 · 폴더 구조 | `docs/guides/futurem-fastapi-workflow.md` 와 공통 규약 `continue-rules/vibe-coding-standards.md` |
| SR · 배포 | `docs/guides/futurem-deploy.md` — 미리 신청할 것(저장소 · DB · CI 변수)부터 |
| SSO | `docs/guides/futurem-sso.md` |
| 앱 안 권한 | `docs/guides/futurem-role-management.md` · `docs/references/futurem-role-model.md` |
| 레이어별 규약 | `docs/references/futurem-routers.md` · `futurem-services.md` · `futurem-repositories.md` · `futurem-adapters.md` |
| 메일 · 문자 · DataBridge · UI | `docs/guides/` 의 `futurem-smtp.md` · `futurem-sms.md` · `futurem-databridge-rest.md` · `futurem-databridge-mcp.md` · `futurem-uxui-guide.md` |

## 덮어쓴다

| 회사 문서 | 이렇게 한다 | 까닭 |
|---|---|---|
| LLM 은 `llm_gateway.complete()` · `AI_GW_URL` · `AI_GW_TOKEN` | 이름은 따르되 속은 씨앗 `seeds/gateway/` 로 짓는다 — 씨앗이 두 이름을 읽는다(`README.md` 「## 회사 방식으로 배포할 때」). `AI_GW_TOKEN` 은 로그인을 선언한 앱(`LOGIN_REQUIRED = True`)에서만 쓴다. `complete()` 가 필요하면 씨앗 위에 얇게 짓는다 | 함수 파일이 묶음에 없다. 회사 꼴은 비스트리밍 한 방이라 씨앗의 스트리밍 · 이어 쓰기를 못 나른다 |
| 출력 스키마 강제 · JSON 모드 | 프롬프트로 JSON 을 청하고 Pydantic 으로 검증해, 어긋나면 다시 부른다. 도구 스키마로 받아야 하면 앱이 배관에 도구를 더하고 스트림으로 보낸다 | JSON 모드는 chat/completions 에만 있는데 씨앗에 그 경로가 없다. 도구 루프는 앱 몫이고(씨앗 README 「## 배관이 드는 것과 앱이 얹는 것」), 비스트리밍으로 받으면 큰 도구 인자가 빈다 — `posco/vibecoding-report-doc-defects-2026-09-28.md` |
| 긴 LLM 출력을 SSE 로 흘린다 · 예제 `max_tokens` | 씨앗의 벽 안쪽 상한(`WALL_MAX_TOKENS`)으로 끊고 이어 쓴다. 시한은 SKILL.md 「② 의 사내망 길잡이」 표의 첫 줄이 가리킨다 | 예제 값은 긴 출력에 작고, 모델 최대치로 두면 스트림 시한에 신호 없이 잘린다 |
| 규약의 「`max_tokens` 와 `stop` 지정」 | `stop` 에 기대지 않는다 — 끝맺음은 출력을 받은 뒤 코드가 자른다 | 게이트웨이가 `stop` 을 따르는지 재지 않았고, 모르는 필드는 오류 없이 삼킨다 |
| 메일 가이드의 587 · STARTTLS · 인증 · 인증서 검증 | 릴레이 값(`ENV-posco.md` 「## 네트워크 접근」)으로 짓는다 | 릴레이는 인증 없이 25 번에서 받고 STARTTLS 핸드셰이크를 끊는다 — 가이드대로면 첫 발송이 진다 |
| SSO 가이드의 `SSO_SSL_VERIFY=false` 기본값 | 켠다. 사내 CA 는 표준 라이브러리 `ssl.create_default_context(cafile=…)` 로 믿게 하고, CA 파일은 저장소나 CI 변수 가운데 운영팀이 정한 쪽으로 싣는다 | `truststore` 는 승인 패키지 목록에 없고 `~/.claude/posco/corp-ca.pem` 은 배포한 서버에 없다. 게이트웨이 기본 주소는 `http://` 라 인증서가 걸리는 자리는 SSO 를 HTTPS 서비스 값(가이드 표의 sms.ssl)으로 붙일 때다 |
| SSO 콜백 경로 | 가이드(`/auth/sso/relay`)와 권한 예제(`/sso/callback`) 중 **하나로 맞추고** 미들웨어 예외 경로도 같이 | 섞으면 로그인이 무한 반복된다 |
| SSO 검증 주소를 요청의 `domainName` 으로 짓는 예제 | 서버 환경변수에서만 짓는다 | SSRF 다 — 회사 SSO 가이드 스스로 금지한다 |
| 권한 예제가 SSO 토큰을 세션에 저장 | 검증 뒤 버린다 | 회사 SSO 가이드와 어긋난다 |
| 세션 쿠키 `https_only=True` 와 HTTP 앱 주소 | 앱이 HTTPS 로 서는지 먼저 확인한다 | HTTP 에서는 Secure 쿠키가 안 실려 로그인이 돈다 |
| UI 가이드의 jQuery UI · 권한 예제의 Jinja | 공통 규약(순수 HTML · 프레임워크 금지)을 따른다 | 회사 문서끼리 어긋난다 |
| 고정된 requirements | 승인 패키지만 쓰고(규약 「미승인 패키지 사용 금지」), 고정 판이 규약의 파이썬 판에 실제로 깔리는지 먼저 돌려 본다. 빠진 패키지 · 판 올림은 승인부터 청한다 | 예제가 쓰는 패키지 일부가 목록에 없고, 고정된 `pydantic==2.9.2` 가 묶는 `pydantic-core` 에는 파이썬 3.14 휠이 없다. 내 PC 도구의 「무료면 깐다」는 여기서 안 선다 |
