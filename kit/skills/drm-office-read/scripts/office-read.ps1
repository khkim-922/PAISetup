<#
    drm-office-read 의 읽는 부품을 싣는 싣개 — 조각 파일을 차례로 점 소싱한다. 읽는 손(read-drm.ps1)과 손으로 짠 스크립트가 이 파일 하나를 싣는다 — 그림 뜨는 입구 둘은 안 싣는다(필요한 조각만 제 머리에서 고른다).
    점 소싱으로 싣는다 — 세션 규칙이 먼저다(Open-OwnedDocument · Assert-* 를 조각이 부른다):
        . (Join-Path $PSScriptRoot 'office-session.ps1')
        . (Join-Path $PSScriptRoot 'office-read.ps1')
    실으면 바탕(office-base.ps1)이 곁의 값 파일 handler.json · answer.json 을 읽고(못 읽으면 던진다) C# 형 둘을 한 번 짓는 것 말고는
    아무것도 돌지 않으며 표준 출력에 아무것도 안 낸다 — 진단은 Write-Warning 이다. 값 격자의 JSON 고리 · 클립보드의 C# 형은 처음 부를 때,
    스캔본 판독의 창 · 그림 형과 판독 엔진은 판독을 부를 때 짓는다.
    조각은 모듈이 아니라 점 소싱이다 — 실은 쪽의 범위에 기대는 것이 하나다(검사의 $PROCESS_OF 바꿔치기). 조각은 이 파일 곁에 나란히 둔다 — 조각 안의 $PSScriptRoot 로 값 파일을 찾는다.
    함수마다의 계약은 그 함수 머리가 든다. 왜 이 길인가 · 고칠 때 깨지기 쉬운 자리는 `references/DESIGN.md` 가 든다.
#>

. (Join-Path $PSScriptRoot 'office-values.ps1')
. (Join-Path $PSScriptRoot 'read-values.ps1')
. (Join-Path $PSScriptRoot 'office-base.ps1')
. (Join-Path $PSScriptRoot 'office-keep.ps1')
. (Join-Path $PSScriptRoot 'shape-text.ps1')
. (Join-Path $PSScriptRoot 'read-word.ps1')
. (Join-Path $PSScriptRoot 'excel-extent.ps1')
. (Join-Path $PSScriptRoot 'read-ppt.ps1')
. (Join-Path $PSScriptRoot 'strip.ps1')
. (Join-Path $PSScriptRoot 'ocr-image.ps1')
. (Join-Path $PSScriptRoot 'acrobat-pages.ps1')
. (Join-Path $PSScriptRoot 'read-scan.ps1')
