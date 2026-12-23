<#
    drm-office-read 입히는 손(change_doc.ps1)의 값 파일 putback.json 을 한 번 읽어 싣는다 — 종료 값 · 창 상태 낱말 · 입힐 확장자의 앱 · 바꿀 것 표.
    스킬 company-ecm 이 같은 파일에서 읽어 손의 답을 가르고 --help 의 「--ops 의 바꿀 것」을 뽑는다(내주는 것은 handout.py). 못 읽거나 빠지면
    그 자리에서 던진다(깨진 설치). 확장자의 앱은 읽는 손과 같은 표(handler.json — 값 자리의 $HANDLER_FILE)에서 받는다.
    내는 것: $EXIT_* · $WINDOW_* · $PUT_BACK_APP(확장자 → 앱) · $PUT_BACK_OPS — 줄 하나가 (바꿀 것, 그것을 받는 앱들) 하나다. 칸(값 파일의 열쇠):
      Op · JsonKeys(op · keys)  ops JSON 의 열쇠 — 첫째가 바꿀 것, 나머지는 그 짝(after · drop_pivots). 열쇠 하나라도 비지 않았으면 그 줄이 「든」 것이다
      Apps(apps)       그 줄의 파일이 받는 앱. 바꿀 것이 받는 앱은 그 바꿀 것의 줄들에서 뽑는다 — 「X 만 받는다」 말도
      File(files)      그 줄이 든 판에 입구가 실을 파일들(입구 곁)
      Read(read)       ops JSON(ConvertFrom-Json 의 개체) → 그 바꿀 것의 칸들(해시). 입구가 든 줄의 칸을 한 해시로 모아 Check · Hand 에 넘긴다 —
                 칸 이름은 줄끼리 안 겹치게 짓는다
      Check(check)     ($Ops, $Kind) → 문서 없이 가린 못 할 까닭(글자) · 없으면 $null. 그 바꿀 것의 짝 · 꼴 · 평문 파일까지 본다
      Hand(hand)       ($Application, $Document, $Ops, $Run) → 문서를 연 뒤에야 아는 못 할 까닭(글자) · 없으면 빈 글자. 고친 것은 $Run.Applied,
                 이미 든 것은 $Run.Already 에 그때그때 더하고(멈춰 던져도 거기까지가 결과 줄에 선다), 문서를 건드리기 전에 $Run.State
                 (reached — 어디까지 갔나의 글 · window — 창의 상태 $WINDOW_*)를 세운다 — 멈춘 판의 결과 줄 state 가 그것이다. 저장은 안
                 한다. 같은 손을 가리키는 줄들은 한 부름에 함께 올 수 있다. 되돌릴 수 있는 고침의 차례 — 자리와 못 할 까닭을 가리고, 이미 들었으면
                 New-AlreadyAnswer 로 답하고, 되돌리는 걸음과 짝지어 고치고(Invoke-MeasuredEdit — 고친 뒤 재어 거절도 한다 · 재지 않으면
                 Invoke-WithUndo), 답을 Add-HandAnswer 로 싣는다 — 되돌림과 그 뒤의 창 상태 · 저장된 판 표시는 그 두 손가락이 든다
      Alone(alone)     다른 손의 바꿀 것과 함께 오면 거절하는 말 — 이유를 대야 하는 바꿀 것(그 파일이 문서 전체 · 다음 걸음이 따로 있다)의 그 앱 줄에만
                 둔다(입구는 이 앱의 줄만 본다). 없으면 입구의 일반 말 — 손이 다른 바꿀 것은 어느 줄이든 함께 못 온다
      Word(word)       무엇을 하나 한 줄 — -ListOps 와 문서함의 --help 가 싣는다
    새 바꿀 것은 제 파일과 값 파일 표의 제 앱 덩이(엑셀 · 파워포인트 · 워드) 끝 한 줄이다 — 앱마다 꼴이나 손이 다르면 앱마다 줄을 따로 둔다. 덩이 차례가 거절 말의 차례다.
#>

$PUT_BACK_OPS_FILE = Join-Path $PSScriptRoot 'putback.json'
$putBack = Get-Content -LiteralPath $PUT_BACK_OPS_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$EXIT_DONE, $EXIT_STOPPED, $EXIT_NOT_FOUND, $EXIT_REFUSED = $putBack.exit.done, $putBack.exit.stopped, $putBack.exit.not_found,
    $putBack.exit.refused
$WINDOW_UNTOUCHED, $WINDOW_TOUCHED, $WINDOW_RESTORED, $WINDOW_REBUILT = $putBack.window.untouched, $putBack.window.touched,
    $putBack.window.restored, $putBack.window.rebuilt
$handler = (Get-Content -LiteralPath $HANDLER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$HANDLER_KEY
$PUT_BACK_APP = @{}
foreach ($ext in @($putBack.edit_ext)) { if ($handler.$ext) { $PUT_BACK_APP[$ext] = [string]$handler.$ext } }
if ($PUT_BACK_APP.Count -ne @($putBack.edit_ext).Count) { throw "입힐 확장자의 앱이 읽는 표에 없다: $PUT_BACK_OPS_FILE · $HANDLER_FILE — 스킬 drm-office-read 를 다시 깐다" }
if ($null -eq $EXIT_REFUSED -or -not $WINDOW_REBUILT -or -not $PUT_BACK_APP.Count) { throw "입히기 값이 다 안 섰다: $PUT_BACK_OPS_FILE — 스킬 drm-office-read 를 다시 깐다" }
$PUT_BACK_OPS = @(foreach ($putBackRow in @($putBack.ops)) {
    @{ Op = [string]$putBackRow.op; JsonKeys = @($putBackRow.keys); Apps = @($putBackRow.apps); File = @($putBackRow.files)
       Read = [string]$putBackRow.read; Check = [string]$putBackRow.check; Hand = [string]$putBackRow.hand; Alone = [string]$putBackRow.alone
       Word = [string]$putBackRow.word }
})
if (-not $PUT_BACK_OPS.Count) { throw "바꿀 것 표가 비었다: $PUT_BACK_OPS_FILE — 스킬 drm-office-read 를 다시 깐다" }
Remove-Variable putBack, handler, ext, putBackRow -ErrorAction SilentlyContinue
