<#
    오피스 씨앗 — 오피스를 COM 으로 띄우고 · 지키고 · 끝내고 · 읽는 조각(office-job · office-launch · office-stall · office-open · office-end ·
    office-tidy · office-clipboard · office-ppt-table)이 함께 쓰는 값. 계산 아닌 값이고 바깥에 안 닿는다. 받는 쪽의 값 자리가 조각보다 먼저 점 소싱한다 — 받는 쪽이 실은
    뒤 앱 이름의 표($PROCESS_OF)를 바꿔 끼우면(검사의 대역) 조각이 그 이름으로 가른다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-com-values.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-com-values.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-com-values.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

# 앱 이름 → 그 앱의 프로세스 이름 — 띄운 번호가 아직 그 앱인가를 이 이름으로 가른다
$PROCESS_OF = @{ 'Word' = 'WINWORD'; 'Excel' = 'EXCEL'; 'PPT' = 'POWERPNT' }

$XL_NO_LINK_UPDATE = 0             # 엑셀 열기 — 바깥 연결을 새로 고치지 않는다
$OLE_MAGIC = 'D0-CF-11-E0-A1-B1-1A-E1'   # OLE 복합 문서의 첫 8 바이트
$PPT_NO_PASSWORD = ':: :: '        # 파워포인트가 경로 뒤에서 받는 「::문서 암호::쓰기 암호」 — 둘 다 빈칸 하나라 암호 걸린 덱이 곧 진다

# 오피스 사용자 설정의 뿌리 — 아래에 판(16.0 따위)마다 앱의 옵션 · 복구 기록이 산다
$OFFICE_USER_ROOT = 'HKCU:\Software\Microsoft\Office'

# 앱마다의 COM 이름 — 띄우기(Start-OfficeComApp)와 떠 있는 앱 찾기(Get-RunningOfficeApps)가 함께 쓴다
$OFFICE_COM_NAME = @{ 'Word' = 'Word.Application'; 'Excel' = 'Excel.Application'; 'PPT' = 'PowerPoint.Application' }

# 앱이 파일을 못 열었다는 예외의 표지(Exception.Data 열쇠) — 읽기 전용 열기가 달고 글자 입구가 실패 줄의 다음 걸음을 고른다
$OPEN_FAILED_KEY = 'DrmRead.OpenFailed'

# 띄운 워드 · 엑셀에 거는 값 — msoAutomationSecurityForceDisable. 자동화로 띄운 앱은 매크로를 다 켜는 것이 기본이라, 안 걸면 여는
# 순간 도는 매크로(AutoOpen · Workbook_Open)가 사람 확인 없이 돈다
$MSO_AUTOMATION_FORCE_DISABLE = 3

# 띄운 앱에 거는 값 — 앱 → 속성 → 값(Set-OfficeLaunch). 무인으로 열게 경고창(워드 wdAlertsNone · 파워포인트 ppAlertsNone — 모달 하나가 멈춤이
# 된다) · 매크로 · 엑셀의 이벤트를 끈다. 걸기 전의 값을 읽어 두어 앱을 살려 두는 판에 되돌린다(Exit-OfficeApp)
# ⚠ 앱이 꺼진 뒤에도 남는 사용자 옵션은 넣지 않는다 — 이 판이 띄운 앱은 끄기 앞에 값을 안 되돌려, 엑셀 AskToUpdateLinks 같은 옵션은
#   사람의 설정으로 바뀐 채 남는다. 엑셀의 연결 물음은 읽기 전용 열기의 인자(UpdateLinks=0)가 막는다
$OFFICE_QUIET = @{
    'Word'  = [ordered]@{ DisplayAlerts = 0; AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE }
    'Excel' = [ordered]@{ DisplayAlerts = $false; AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE; EnableEvents = $false }
    'PPT'   = [ordered]@{ DisplayAlerts = 1 }
}

$PROTECTED_VIEWS_UNSEEN = '보호된 보기 창 — 못 셌다'   # 남은 사람 문서의 이름들에 다는 줄(Get-PersonDocumentNames)

# 워드가 문서를 못 알아보고 글자 파일로 주워 담았을 때의 SaveFormat(wdFormatText · TextLineBreaks · DOSText · DOSTextLineBreaks · EncodedText)
# — 오류 없이 바이트를 글자로 편다(감긴 봉투 · 변환 못 한 PDF). 막는 쪽을 글자 꼴 목록으로 둔다 — 문서 꼴을 허용 목록으로 두면 못 잰
# 꼴(PDF 변환본 따위)이 통째로 막힌다
$WD_TEXTISH_FORMATS = @(2, 3, 4, 5, 7)

# 워드의 PDF 변환 안내창을 끄는 사용자 값 — 오피스 사용자 뿌리 아래 판({0})마다의 워드 옵션 키에 산다. 사람이 그 창에서 「다시 표시 안
# 함」을 체크할 때 워드가 적는 것과 같은 자리 · 같은 값(1)이다
$WORD_OPTIONS_KEY = "$OFFICE_USER_ROOT\{0}\Word\Options"
$WORD_PDF_QUIET_NAME = 'DisableConvertPdfWarning'
$WORD_VERSION_FALLBACK = '16.0'    # 앱이 판을 안 줄 때 볼 판
# 안내창 값이 안 꺼진 PC 에서 PDF 를 안 열었다는 말 — {0} 그 키 · {1} 받는 쪽이 아는 고치는 길(없으면 빈 글 · 있으면 「아니면 」으로 끝낸다)
$WORD_PDF_LOUD = ('이 PC 는 워드의 PDF 변환 안내창이 안 꺼져 있다 — 숨은 워드가 그 창에 갇혀 멈추므로 열지 않았다. {1}' +
                  "{0} 의 $WORD_PDF_QUIET_NAME 을 1 로 두거나, 워드로 PDF 를 한 번 열어 「이 메시지를 다시 표시 안 함」을 체크한다.")

# ── 멈춤 지킴 — 앱(워드 · 엑셀 · 파워포인트)이 파일에서 멈추면 끊는다(Invoke-WithStallGuard) ─────────────────────────────
# 정해 둔 시한이 아니라 「나아가나」로 끊는다 — 큰 스캔본의 정상 변환은 몇 분이 들고, 멈춘 변환은 CPU 가 서 있다. 이 판이 띄운 앱 ·
# 그 판에 새로 뜬 PDF 변환 엔진 · 부르는 스레드의 CPU 시간을 합해, $OFFICE_STALL_SEC 동안 $OFFICE_STALL_MIN_CPU_MS 도 안 늘면 끊는다.
# 감긴 파일을 Fasoo 가 푸는 동안 앱이 쉬는 틈보다 넉넉히 길다(references/SOURCES.md 「회사에서 잰 것 — 벗기기 · 걷기」)
$OFFICE_STALL_SEC = 60
$OFFICE_STALL_MIN_CPU_MS = 1000
$OFFICE_STALL_POLL_MS = 1000
# 워드의 PDF 변환 엔진 — COM 이 따로 띄워 이 판의 Job 에 저절로 안 든다. 끊긴 워드 뒤에 남아 그 PDF 를 쥔다
$PDF_ENGINE_PROCESS = 'PDFREFLOW'
$PDF_ENGINE_HOST = 'Word'          # 그 엔진을 띄우는 앱 — 붙은 판의 지킴이 그 앱의 CPU 를 읽기만 한다
# 멈춰 끊었다는 예외의 표지(Exception.Data 열쇠) · 그 말({0} 초)
$STALL_KEY = 'DrmRead.Stalled'
$STALL_CUT = '앱이 {0} 초 동안 나아가지 않아(CPU 시간이 안 늘었다) 끊었다'
# 감시가 오류로 끝나 멈춤 지킴이 빠진 채 읽었다는 줄({0} 감시의 오류) — 읽기는 그대로 돌려주고 오류 줄로만 알린다
$STALL_WATCH_FAILED = '멈춤 지킴이 빠졌다 — 감시가 오류로 끝나 이 읽기는 멈춰도 안 끊겼다: {0}'
# 감시가 나아감을 잴 때마다 -ProgressTo 에 쓰는 줄 — 지킴을 밖에서 지키는 쪽이 이 줄로 「나아간다」를 받는다(줄 그대로 견준다)
$STALL_PROGRESS_MARK = 'STALL-WATCH PROGRESS'
# 띄운 판(앱 번호를 쥔 판 — 이 감시가 그 앱을 끊는 자리다)의 감시가 한 바퀴 돌 때마다 -ProgressTo 에 쓰는 줄 — 지킴을 밖에서 지키는
# 쪽이 이 줄로 「안쪽 지킴이 살아 판정을 쥐고 있다」를 받는다. 붙은 판은 사람의 앱을 안 끊으므로 안 쓴다
$STALL_ALIVE_MARK = 'STALL-WATCH ALIVE'
# 앱이 끝나 COM 이 끊긴 꼴(RPC_S_SERVER_UNAVAILABLE · RPC_S_CALL_FAILED · RPC_E_DISCONNECTED) — 표지 없이 이것이면 「앱이 끝났다」다
$RPC_GONE_HRESULTS = @(-2147023174, -2147023170, -2147417848)
# 지키던 앱이 본문 도중 끝났다는 예외의 표지(Exception.Data 열쇠) — 끝난 앱에 대고 부른 COM 은 위 셋 밖의 꼴로도 진다(0x80131501 따위 —
# .NET 의 일반 SystemException 꼴이라 목록에 더하면 산 앱의 다른 실패도 「앱이 끝났다」로 샌다). 그래서 꼴이 아니라 그 프로세스가 끝났나로 단다
$APP_GONE_KEY = 'DrmRead.AppGone'
# 오피스가 죽으며 남기는 복구 기록의 열쇠(앱마다 Resiliency 아래) — 문서 복구와, 다음 열기를 「그래도 여시겠습니까」 창에 묶는 시작 항목
$OFFICE_RECOVERY_KEYS = @('DocumentRecovery', 'StartupItems')

# 클립보드 한 판(Invoke-ClipboardPass)이 처음 비우기에서 진 말 — 다른 프로그램이 클립보드를 쥐고 있다
$CLIP_CLEAR_FAILED = '클립보드를 못 비웠다 — 다른 프로그램이 쥐고 있다. 잠시 뒤 다시 부른다'

# ── 덱 표 칸 받기(Get-PptTableCells) ─────────────────────────────────────────────
# 표 칸 두 개가 같은 합친 칸인지 가르는 자리 상자의 허용 차(pt) — 다른 칸은 칸 크기만큼 어긋난다
$PPT_CELL_SAME_PT = 0.5
# 파워포인트가 표 · 칸 글을 빈 값으로 준 진 자리의 까닭
$PPT_CELL_NULL = '파워포인트가 표 · 칸 글을 빈 값으로 줬다'

# Quit 한 앱이 스스로 끝나기를 기다리는 한도와 그 사이 다시 보는 틈(ms) — 한도를 넘겨 남은 프로세스만 강제로 끝낸다
$OFFICE_EXIT_WAIT_MS = 800
$OFFICE_EXIT_POLL_MS = 100

# Job 을 못 지었거나 끝내기 규칙을 못 걸었을 때의 경고 — 그때는 PID 로만 쫓는다
$JOB_CREATE_FAILED = 'Job 을 못 만들었다 — 끊기면 띄운 오피스가 남을 수 있다'
$JOB_KILL_FAILED = 'Job 에 끝내기 규칙을 못 걸었다 — 끊기면 띄운 오피스가 남을 수 있다'

# 띄우기 앞뒤의 새 프로세스가 여럿인데 앱의 창 손잡이를 못 물어 어느 것이 이 판의 것인지 못 가렸을 때의 경고 — {0} 은 앱 이름
$OFFICE_SPAWN_UNSURE = '{0} 를 띄우는 사이 같은 앱이 더 떴다 — 어느 것이 이 판의 것인지 못 가려 Job 에 안 넣는다(끊기면 띄운 앱이 남을 수 있다)'
