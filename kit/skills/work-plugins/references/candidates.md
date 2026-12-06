# 먼저 볼 후보 — 한국 업무 환경으로 거른 판정

참고용 판정이다. 마켓 판 `7c79abd1` 의 플러그인 123개를 「우리 스킬과 겹치나 · 미국 서비스가 몸통인가 · 기준을 한국 것으로 바꿔야
하나」로 걸렀다 — 플러그인 설명과 스킬 이름으로 가른 것이다. 그 영역이 지금 일인가는 표가 아니라 그 자리에서 가른다. 여기 없는
플러그인은 SKILL.md 의 원칙으로 거른다.

협력사 플러그인(마켓 저장소 밖에 몸통을 둔 것)은 그 회사 서비스에 붙는 통로라 다 뺐다 — 그 서비스를 쓰는 자리에서만 따로 본다.

| 판정 | 플러그인 | 쓸 자리 · 조건 |
|---|---|---|
| 들였다 | data | 스킬 data-analysis 안에 원본으로 들었다 — 이 표로 다시 거르지 않는다. 조회는 bi-matrix-data 가 든다 |
| 그대로 맞음 | operations | 공정 문서 · 위험 평가 · 생산 능력 계획 · 변경 요청 · 협력사 평가 · 런북. status-report 는 report-plan 으로 |
| 그대로 맞음 | product-management | 기획서 · 로드맵 · 조사 종합 · 스프린트 계획 |
| 그대로 맞음 | design | UX 검토 · 접근성 검토 · 화면 글 · 디자인 시스템 |
| 그대로 맞음 | brand-voice | 문서에서 브랜드 말투를 찾아 지침으로 세우고 지키기 |
| 그대로 맞음 | bio-research | 생명과학 연구 도구 · 단일세포 분석 · 파이프라인 — 그 분야에서만 |
| 기준 바꿔 | finance | 차이 분석 · 결산 · 대사. US GAAP → K-IFRS, SOX → 내부회계관리제도 |
| 기준 바꿔 | legal | 계약 검토 · NDA · 법적 위험. 관할 설정 파일에 한국 법령과 사규(company-regulation)를 적는다 |
| 기준 바꿔 | human-resources | 면접 · 평가 · 온보딩 · 보상. 노무 판단은 근로기준법 |
| 기준 바꿔 | marketing | 콘텐츠 · 캠페인 · 성과 보고. 검색 최적화는 구글 기준이라 네이버 검색 환경으로 바꿔 댄다 |
| 도구 몫 뺌 | customer-support | 응대 초안 · 지식 글 · 에스컬레이션은 쓰고, 헬프데스크 서비스에 붙는 몫은 안 쓴다 |
| 뺌 · 겹침 | productivity · enterprise-search · engineering · cowork-plugin-management · pdf-viewer | daily-brief · 회사 스킬 · 코드 스킬 · skill-from-standard · report-plan 이 맡는다 |
| 뺌 · 미국 서비스 몸통 | sales · small-business · slack-by-salesforce · apollo · common-room · zoom-plugin | HubSpot · Salesforce · QuickBooks · Slack · Zoom 에 기댄다 |
