# 먼저 볼 후보 — 한국 업무 환경으로 거른 판정

참고용 판정이다. 마켓 판 `7c79abd1` 의 플러그인 123개를 「우리 스킬과 겹치나 · 미국 서비스가 몸통인가 · 기준을 한국 것으로 바꿔야
하나」로 걸렀다 — 플러그인 설명과 스킬 이름으로 가른 것이다. engineering · pdf-viewer · productivity ·
cowork-plugin-management · enterprise-search 는 판 `c71b6f30` 의 스킬 설명과 커넥터 선언(.mcp.json)까지 보고 가렸다. 그 영역이 지금 일인가는 표가 아니라 그 자리에서 가른다. 여기 없는
플러그인은 SKILL.md 의 원칙으로 거른다. 표가 겹친다고 든 우리 스킬이 이 대화의 스킬 목록에 없으면(사내 스킬은 사외 PC 에 안
깔린다) 그 겹침은 서지 않는다 — SKILL.md 2 절로 다시 가른다.

협력사 플러그인(마켓 저장소 밖에 몸통을 둔 것)은 그 회사 서비스에 붙는 통로라 다 뺐다 — 그 서비스를 쓰는 자리에서만 따로 본다.

| 판정 | 플러그인 | 쓸 자리 · 조건 |
|---|---|---|
| 들였다 | data · finance 의 variance-analysis | 스킬 data-analysis 안에 원본으로 들었다 — 이 표로 다시 거르지 않는다. 조회는 bi-matrix-data 가 든다 |
| 그대로 맞음 | operations | 공정 문서 · 위험 평가 · 생산 능력 계획 · 변경 요청 · 협력사 평가 · 런북. status-report 는 report-plan 으로 |
| 그대로 맞음 | product-management | 기획서 · 로드맵 · 조사 종합 · 스프린트 계획 |
| 그대로 맞음 | design | UX 검토 · 접근성 검토 · 화면 글 · 디자인 시스템 |
| 그대로 맞음 | brand-voice | 문서에서 브랜드 말투를 찾아 지침으로 세우고 지키기 |
| 그대로 맞음 | bio-research | 생명과학 연구 도구 · 단일세포 분석 · 파이프라인 — 그 분야에서만 |
| 기준 바꿔 | finance(variance-analysis 밖) | 결산 · 분개 · 대사 · 재무제표. US GAAP → K-IFRS, SOX → 내부회계관리제도 |
| 기준 바꿔 | legal | 계약 검토 · NDA · 법적 위험. 관할 설정 파일에 한국 법령과 사규(company-regulation)를 적는다 |
| 기준 바꿔 | human-resources | 면접 · 평가 · 온보딩 · 보상. 노무 판단은 근로기준법 |
| 기준 바꿔 | marketing | 콘텐츠 · 캠페인 · 성과 보고. 검색 최적화는 구글 기준이라 네이버 검색 환경으로 바꿔 댄다 |
| 도구 몫 뺌 | customer-support | 응대 초안 · 지식 글 · 에스컬레이션은 쓰고, 헬프데스크 서비스에 붙는 몫은 안 쓴다 |
| 깔지 않음 · 골라 읽음 | engineering | architecture · code-review · system-design · tech-debt · testing-strategy · documentation 은 우리 스킬(adr-and-source-together · /code-review · build-design · code-optimize · check-design · repo-docs)과 이름째 다퉈 깔지 않는다. incident-response(장애 대응 · 포스트모템) · standup · deploy-checklist · debug 는 맡는 스킬이 없어 그 일이 오면 스킬 글을 읽어 따른다 |
| 쓸 자리 좁음 | pdf-viewer | PDF 를 화면에 띄워 주석 · 도장 · 양식 · 서명을 함께 다는 뷰어다 — 합치기 · 쪼개기 · 글자 뽑기는 report-plan 의 PDF 안내가 든다. 커넥터는 이 PC 의 로컬 서버라 밖으로 안 보낸다. DRM 이 감싼 파일은 일반 파서처럼 못 열고(drm-office-read), 사내 서명 · 도장은 전자결재 몫이라 사외 PDF 에 주석 · 서명을 달 때만 본다 |
| 뺌 · 겹침 | productivity · cowork-plugin-management | 할 일 · 업무 맥락은 company-work · daily-brief, 기억은 메모리 체계가 든다. cowork-plugin-management 는 Cowork 앱의 플러그인 폴더를 전제해 Claude Code 에서 안 돈다 — 한국판은 skill-from-standard 로 짓는다 |
| 뺌 · 미국 서비스 몸통 | sales · small-business · slack-by-salesforce · apollo · common-room · zoom-plugin · enterprise-search | HubSpot · Salesforce · QuickBooks · Slack · Zoom · Notion · Guru 에 기댄다. enterprise-search 의 digest 몫은 daily-brief 가 든다 |
