// 사내 세션을 세우고 사람의 로그인을 돌려주는 명령이다 — 빌려 쓸 로그인이 없을 때 어느 Edge 에 무엇을 열지, 사람에게 언제 묻고 몇 초까지 기다리다 물러나나, 어느 확인 창을 누르고 끝난 EP 탭을 어디까지 닫나, 경과와 「다음」의 말이 여기
// 있고, 쿠키를 받아 파일로 쓰는 것은 `edge_session.js` 가 한다. 띄운 창 · 연 탭은 사람이 그대로 쓴다.
//
// 부르는 꼴:
//     node ep_login.js [세션 파일] [domino] [ecm] [--profile <폴더>] [--ordinary-done | --ordinary-not-yet] [--login-window] [--trace]
//     node ep_login.js --give-back [--dry-run]
//   세션 파일 · domino · ecm — 받는 손에 그대로 넘긴다(뜻은 그 머리말). 받는 손이 ECM 넘김만 화면 없이 못 따라가면(그 손의 4) 탭을
//     잠깐 여는 갈래(--ecm-tab)로 한 번 더 받는다 — 그 탭을 띄우기 전 알림에 함께 싣는다. 산 것이 평소 Edge 의 로그인이면 그 로그인을 포트
//     창에 빌려 준 뒤(port_window.js 의 lend — 새로 로그인하지 않는다) 그 창에서 연다. 빌려 준 창에서 넘김이 로그인 화면에 닿으면 탭을 안 연다.
//   --profile — 띄우는 창의 프로필 폴더. 안 주면 PROFILE_DIR(LOCALAPPDATA 아래)이다.
//   --ordinary-done · --ordinary-not-yet — 평소 Edge 를 못 읽어 4 로 물은 뒤, 사용자의 답(오늘 평소 Edge 에서 EP 에 이미 로그인했다 ·
//     아직이다)을 싣고 다시 부르는 꼴. 답은 이 윈도 로그온의 표(「해 봤다」 · 「했다」면 「섰다」 기록도)로 남아 그 로그온에는 다시 안 묻는다.
//   --login-window — 이 손이 로그인 창을 스스로 안 띄우고 멈춘 두 판(메일 서버가 답이 없어 로그인이 끊겼는지 모른다 · 평소 Edge 의 로그인은 섰는데
//     ECM 만 못 받았다)에서도 로그인 창을 연다. 사람이 고른 뒤에만 준다 — 평소 Edge 의 로그인이 살아 있었으면 끊긴다. 받아서 바로 서면 창을 안 연다.
//   --give-back — 사람의 평소 EP 로그인을 돌려준다: 평소 걸음 하나를 하고 쓸모가 끝난 EP 탭을 닫고 끝난다. 포털 탭이 있든 「섰다」 기록이 있든
//     평소 Edge 에 로그인을 열고 포트 창은 다시 받지 않는다 — 그 로그인이 AI 쪽(포트 창)의 메일 · 일정 세션을 끊는다. 그 뒤 포트 창의 EP 포털 ·
//     로그인 화면 · 메일 목록 탭(보던 한 통 · 쓰는 화면은 뺀다)을 닫고 — 그것이 다면 창째 닫힌다 — 평소 Edge 에서는 끊긴 EP 탭(입구가 앞서 연 것 ·
//     사람이 연 것)을 닫는다 — 연 곧 뒤, 확인 창을 누르는 틈 앞에(이번에 연 탭 · EP 아닌 탭은 남는다 · 입구가 연 탭의 기록은 LOCALAPPDATA\ep-login\opened-tabs.json).
//   --dry-run — --give-back 과만. 아무것도 안 열고 안 닫고 닫을 수를 낸다(아래 「프로그램이 부르는 문」의 끝 줄).
//   --trace — 로그인 탭이 이 PC 의 프로그램(파수 · ECM 에이전트)에 무엇을 보내고 무엇이 막히나를 「trace …」 줄로 남긴다. 세션이
//     살아 있어도 로그인 탭을 열어 로그인 화면과 넘어간 화면을 지켜본다 — 평소 Edge 의 로그인을 빌려 산 세션이면 그 로그인이 끊긴다. 주소는 호스트 · 경로와 칸 이름까지만 남긴다(값은 없다).
//   환경변수 — 포트 · 주소 · 로그인 화면 호스트 · 시한은 회사 자리 값(ep_places.js 의 settings) 한 자리가 이름 · 기본값 · 뜻을 든다. 로그인 화면과
//   받을 확인 창도 거기의 onLoginScreen · epConfirm 이 가린다 — 받는 손과 같은 자다. EP_ORDINARY_PROFILE 은 평소 Edge 대신 볼 프로필 폴더를(받는 손이 쿠키를 떠낼
//   프로필은 EP_ORDINARY_JAR 가 따로 가리킬 수 있다 — ordinary_jar.js),
//   EP_LOGON_KEY 는 이 윈도 로그온의 열쇠(logonKey)를 그 값으로 둔다(ordinary_logon.js) — 가짜 SSO 로 재는 검사(설정 저장소
//   _check/skills/ep-login/check_session.js)가 사람의 Edge 대신 버리는 프로필을 보고, 로그온마다의 차례를 탐색기가 없는 자리(CI 러너)에서도 같은 열쇠로 잰다.
//
// 프로그램이 부르는 문 — 대화의 모델은 안 부른다:
//     node ep_login.js domino --unattended
//   --unattended — 사람이 없는 부름(예약 실행 — 다른 스킬이 프로세스로 부른다). 입력 없이 넘는 통합 인증으로만 세운다 — 사람이 쳐야
//     하는 자리(SSO 가 안 서는 로그온 · 통합 인증이 안 선 로그인 화면)에서는 띄우거나 기다리지 않고 4 로 끝난다. 띄운 창은 그대로 둔다(사람이 와서 쓴다).
//     부르는 쪽은 종료 값(0 · 4 · 1)과 종료 0 의 표준 출력 한 줄(세션 파일 경로)을 읽는다.
//     node ep_login.js --give-back --unattended [--dry-run]
//   돌려주는 문의 사람 없는 꼴(보고 뒤 시계 · 보고 창 단추 뒤 — 다른 스킬이 프로세스로 부른다). 사람 있는 꼴과 같은 걸음이다 — SSO 가 안 서는
//     로그온도 평소 Edge 에 EP 포털을 열어 두고(사람이 돌아와 친다) 쓸모가 끝난 EP 탭을 닫는다. 종료 0 의 표준 출력은 한 줄이다:
//       given-back closed=<N> port-closed=<N> port-left=<N> ordinary-closed=<N> ordinary-kept=<N>
//     closed 는 실제로 닫은 EP 탭의 합(포트 창 + 평소 Edge)이고 늘 수다. 포트 창의 탭 목록을 못 읽은 판(창이 떠 있는데 시한 안에 답이 없다 · 꼴
//     아닌 답)은 port-closed · port-left 가 unread 이고(그 창은 세지도 닫지도 않았다 — closed 에는 평소 Edge 의 것만 든다) 그 까닭은 표준
//     오류다. 그 판도 종료 0 이다 — 돌려주기의 일(평소 Edge 에 로그인을 연다)은 섰고, 0 이 아니면 부르는 쪽이 평소 Edge 에 로그인을 다시 연다.
//     포트에 창이 없으면(연결 거절) 0 이다.
//     --dry-run 이면(종료 0 — 아무것도 안 하니):
//       dry-run port-closable=<N> port-left=<N> ordinary-closable=<N> ordinary-recorded=<N>
//     포트 창의 탭 목록을 못 읽은 판은 port-closable · port-left 가 unread 다.
//     종료 1 은 Edge 를 못 찾음 · 인자다. 경과는 표준 오류다.
//
// ⚠ 평소 Edge 에는 포트를 열지 않고, 끝내지도 쿠키를 읽지도 않는다 — 사람의 다른 탭의 주소 · 제목은 눈(ordinary_edge.ps1) 밖으로 안 나온다.
// 차례 · 로그인 탭을 지켜보는 법 · 왜 따로 사는 프로필로 띄우나 · 왜 평소 Edge 가 먼저인가는 references/DESIGN.md 「입구」가 든다.
//
// 짜임 — 세우는 손 main 이 차례를 엮는다: 받기(receive*) → 평소 Edge 손(ordinaryFirst) → 로그인 자리(loginPlace) → 로그인 탭 손(watchPlace ·
// watchLogin · 지켜보며 로그인 화면의 제목을 배운다) → 다시 받기(receiveUntil) → 뒤치레(tidyUp) → 끝(finish). 평소 Edge 손은 상태(ordinaryState)를 한 번 셈하고, 로그인 탭 손은 탭의
// 상태(tabState)를 한 번 셈한다. 셈과 말은 갈라 둔다 — 말은 상태만 받는다(say* · SAID_* · 끝의 말).
//
// 내는 것 — 종료 값은 닫힌 셋이다. 표준 출력은 종료 0 일 때 세션 파일의 절대 경로 한 줄뿐이고(돌려주는 문은 위의 끝 줄), 경과와 「다음: …」 은 표준 오류다.
// 표준 오류의 끝은 종료 4 · 1 이면 그 까닭이다:
//   0 세션이 섰다
//   이 판의 로그인 창 · 넘김 탭이 EP 로그인을 새로 세운 사람 있는 판(0 · ECM 만 못 받은 4)은 표준 오류에 마칠 때 돌려주기를 묻는 「다음」 한 줄을 더 낸다
//   4 로그인 시한 안에 세션이 안 섰다 · ECM 을 탭으로도 못 받았다 · 사람 없는 부름이 사람이 쳐야 하는 자리에 닿았다(돌려주는 문도) · 평소 로그인을
//     사용자에게 물어야 한다(SSO 가 안 서는 로그온의 평소 Edge 를 열어 둔 뒤도) · 로그인은 섰고 문서함 서버만 답이 없다 — 「다음」 대로 간다
//   1 그 밖 — Edge 를 못 찾음 · 인자 · 띄웠는데 포트가 안 열림 · 받는 손의 1 · 메일 서버가 잠깐 다시 받아 봐도(cfg.answerMs) 답하지 않았다
//     (로그인 창을 스스로 안 띄운다 — 끝의 「다음」이 사람이 고를 길을 댄다)
//
// ⚠ 포트는 이 PC 의 다른 프로그램도 쓸 수 있어 그 Edge 의 세션을 다 다룬다 — 127.0.0.1 에만 연다.
// ⚠ 로그인 탭에는 그 탭의 페이지 자리로만 붙는다 — 브라우저 자리에 자동 붙기를 걸면 SSO 가 여는 팝업(ssoframe)이 디버거를 기다리며
//   멈추고 EP 가 빈 화면에 선다.

'use strict';
const path = require('path');
const { spawn } = require('child_process');

const UNATTENDED_MS = 60000;          // 사람 없는 부름이 로그인을 기다리는 시한(ms) — 입력 없이 넘는 로그인은 몇 초면 선다
const UNATTENDED = '--unattended';
const TRACE_AFTER_MS = 20000;         // 로그인 탭이 넘어간 뒤에도 이만큼 더 듣는다 — 넘어간 화면이 PC 의 프로그램에 붙는 것은 그 뒤다
const TRACE_TEXT = 160;               // trace 줄에 옮기는 글 하나의 길이
const LOOPBACK = /^(127\.\d+\.\d+\.\d+|localhost|\[::1\])$/i;
const BROWSER_SCHEMES = /^(about|data|blob|javascript|chrome|edge|devtools|chrome-extension|extension):$/i;
const RETRY_MS = 3000;                // 로그인 뒤 세션 받기를 되풀이하는 사이(ms)
const POLL_MS = 500;                  // 로그인 탭과 띄운 창을 다시 보는 사이(ms)
const BLANK_SETTLE_MS = 4000;         // 로그인 뒤 띄운 창의 빈 탭을 다시 보는 시한 — 늦게 열리는 새 탭을 기다린다
const CALL_MS = 5000;                 // CDP 부름 하나의 시한
const HAND = path.join(__dirname, 'edge_session.js');
const ORDINARY_DONE = '--ordinary-done', ORDINARY_NOT_YET = '--ordinary-not-yet';
const GIVE_BACK = '--give-back';      // 평소 걸음을 하고 끝내는 문 — 사람의 평소 로그인을 돌려주고 쓸모가 끝난 EP 탭을 닫는다
const LOGIN_WINDOW = '--login-window';     // 스스로 안 띄우고 멈춘 판에서도 로그인 창을 연다 — 사람이 고른 뒤에만
const DRY_RUN = '--dry-run';          // 돌려주는 문과만 — 아무것도 안 열고 안 닫고, 닫을 탭의 수만 낸다
const SKIP_ORDINARY = '--skip-ordinary';   // 받는 손에 주면 평소 Edge 의 쿠키를 안 떠낸다
const ORDINARY_AGAIN_MS = 20000;      // 받기를 되풀이하는 동안 평소 Edge 의 쿠키를 다시 떠내는 사이 — 떠 있는 Edge 면 한 번이 디스크 스냅샷 하나다
const FLUSH_SHORT_MS = 15000;         // 언제 선지 모르는 평소 로그인(EP 포털 탭이 이미 있다 · 사람 없는 부름의 표)의 쿠키를 기다리는 시한 — cfg.flushMs 를 안 넘는다
const FLUSH_GAP_MS = 10000;           // 평소 Edge 의 로그인이 막 선 뒤 그 쿠키를 다시 떠내는 사이
const NOTE_MS = 5000;                 // 평소 Edge 에 주소를 연 뒤 그 탭이 탭 줄에 서기를 보는 시한 — 연 탭의 열쇠를 남긴다(noteOpened)
const NEW_TAB = 'edge://newtab/';     // 띄운 Edge 가 제 시작 쪽으로 함께 여는 새 탭 — 로그인 뒤 남은 빈 탭으로 닫는다(closeOwnBlanks)
const ENTRY_EXIT = { OK: 0, TOOL: 1, ASK: 4 };   // 입구의 종료 값 — 닫힌 셋(뜻은 머리말 「내는 것」). 받는 손의 값(RECEIVED)과 따로다

// 회사 주소 · 포트 · 로그인 화면 호스트 · 시한 · 로그인 화면과 받을 창의 가림 · Edge 찾기 · 받는 손의 종료 값(RECEIVED)은 받는 손과 함께
// 쓰는 바탕이다 — 두 손이 같은 자로 가린다. 평소 Edge 의 물음 창도 같은 자(epConfirm)로 가린다
const { settings, onLoginScreen, epConfirm } = require('./ep_places.js');
const { findEdge, version, openPort, scanPorts, debugPorts, tabList, newTab, closeTarget, startEdge, waitPort, BLANK } = require('./edge_process.js');
const { sleep, edgeLine } = require('./edge_cdp.js');
const { Exit, EXIT: RECEIVED, SAID: HAND_SAID, needNode } = require('./ep_exit.js');
const { ORDINARY_FELL, jarStands } = require('./edge_session.js');   // 받는 손이 평소 Edge 쿠키로 못 선 까닭 줄의 머리 · 쿠키 통으로 앱이 서나
const { lend } = require('./port_window.js');             // 평소 Edge 의 로그인을 포트 창에 빌려 준다
// 세션 파일의 자리와 받는 손이 적어 둔 메일 파일의 서버 — 돌려줄 때 그 사람의 메일 화면을 알아본다
const { sessionPath, recordedHome, recordedPort } = require('./session_file.js');
// 평소 Edge 의 로그인을 읽는 바탕 — 로그온 열쇠 · 두 기록 · 눈과 그 가름. 문서함 손이 빌리는 답(ordinary_status.js)도 같은 바탕을 쓴다
const { EP_HOME, PORT_PROFILE, SAVED, LOOK, EYE, EYE_GAP_MS, STEADY, logonKey, readMark, writeMark, readStood, writeStood, readNoSso, writeNoSso, readOpened, writeOpened, writeTitle,
  ordinaryProfile, openOrdinary, hostOf, edgeEye, eyeSelect, lookOnce, lookForPortal, committedState } = require('./ordinary_logon.js');
const PROFILE_DIR = PORT_PROFILE;   // --profile 을 안 준 판의 프로필 — 뜻은 ordinary_logon.js 의 PORT_PROFILE
const TAB_LINE = edgeLine({ fail: RECEIVED.TOOL, noEdge: RECEIVED.TOOL, seconds: CALL_MS / 1000 });   // 로그인 탭의 CDP 한 줄
const cfg = settings();
const say = line => console.error(line);

// ── SSO 가 서나 ───────────────────────────────────────────────────────────
// 입구가 가르는 것은 자리(VDI · 데스크톱)가 아니라 이 로그온에 SSO(통합 인증)가 서나다 — 미리 어림하지 않고 회사 SSO 주소를 연 탭에서 잰다
// (로그인 탭의 watchLogin · 평소 걸음의 untilPortal). 안 선 것을 보면 이 로그온의 기록(NO_SSO)으로 남기고, 그 뒤로는 처음부터 사람이 치는
// 화면을 연다. 이 부름이 방금 본 것은 열쇠가 없어 기록을 못 남겨도 이 부름 안에서는 듣는다. 로그온 열쇠는 한 번만 읽는다(PowerShell 한 번)
const sso = { key: undefined, down: false };
const theKey = () => sso.key === undefined ? (sso.key = logonKey()) : sso.key;
const ssoDown = () => sso.down || Boolean(theKey() && readNoSso() === theKey());

// SSO 가 안 선 것을 본 때 — 알리고, 이 부름에 두고, 이 로그온의 기록으로 남긴다(열쇠가 없으면 이 부름에만)
function markNoSso(why) {
  if (sso.down) return;
  sso.down = true;
  say(`SSO(통합 인증)가 안 선다 — ${why}. 이 로그온에는 처음부터 사람이 치는 EP 로그인 화면을 연다`);
  const key = theKey();
  if (!key) return;
  const saved = writeNoSso(key);
  if (saved.state === SAVED.FAILED) say(`SSO 가 안 선다는 기록을 못 남겼다(${saved.why}) — 다음 부름이 회사 SSO 주소로 한 번 더 잰다`);
}

// ── 받기 ─────────────────────────────────────────────────────────────────

// 받는 손 프로세스를 한 번 돌린다(env 는 더할 환경값) — 내는 것: { code, out, err, jar 그 손이 IPC 로 넘긴 쿠키 통(없으면 null) } · 띄우지 못했으면
// { failed: 그 까닭 }
function runHand(args, env) {
  return new Promise(resolve => {
    const child = spawn(process.execPath, [HAND, ...args], { windowsHide: true, env: { ...process.env, ...env }, stdio: ['pipe', 'pipe', 'pipe', 'ipc'] });
    let out = '', err = '', jar = null;
    child.on('message', m => { jar = m.jar || null; });
    child.stdout.on('data', d => out += d);
    child.stderr.on('data', d => err += d);
    child.on('error', e => resolve({ failed: e.message }));
    child.on('close', code => resolve({ code, out, err, jar }));
  });
}

// 받는 손의 표준 출력을 가른다 — 종료 0 의 끝 줄(세션 파일)과 사람에게 넘길 경과 줄. 남은 파일의 경로 줄은 경과가 아니다
function handLines(code, out) {
  const lines = out.split(/\r?\n/).filter(Boolean);
  const file = code === RECEIVED.OK && lines.length ? lines.pop() : '';
  return { file, progress: lines.filter(line => !path.isAbsolute(line)) };
}

// 받는 손의 표준 오류에서 까닭만 — 그 손의 「다음: …」 은 떼고(다음 걸음은 이 명령이 고른다), node 가 제 경고로 내는 두 줄은 거른다
const NODE_WARNING = /^\((node:\d+\) |Use `node )/;
const handSaid = err => err.split(/\r?\n/).filter(line => line && !/^다음:/.test(line) && !NODE_WARNING.test(line)).join(' ').replace(/\s*다음:.*$/, '').replace(/[.\s]+$/, '');

// 받는 손을 한 번 돌려 (종료 값 · 세션 파일 · 까닭)으로 접는다 — 그 손의 경과 줄과, 평소 Edge 쿠키로 못 선 까닭 줄은 그대로 넘긴다(왜 로그인 창이
// 뜨나를 사람이 읽는다). 내는 것: { code, file, said, silent 서버가 답이 없었나, borrowed 평소 Edge 의 로그인은 섰는데 ECM 만 못 받았나,
// jar 그 로그인의 쿠키 통, ecmSilent 남은 파일로 메일은 섰는데 문서함 서버만 답이 없나, unread 평소 Edge 의 쿠키를 못 읽었나 }.
// 서버가 답이 없던 판은 남은 파일이 있어(2) 도 이 손이 멈춘 것(TOOL)으로 접는다 — 로그인이 끊겼는지 모르는데 창을 띄우면 산 로그인을 끊는다
async function receive(args, env = {}) {
  const ran = await runHand(args, env);
  if (ran.failed !== undefined) return { code: RECEIVED.TOOL, file: '', said: ran.failed };
  const lines = handLines(ran.code, ran.out);
  for (const line of lines.progress) say(line);
  const fell = ran.err.split(/\r?\n/).find(line => line.startsWith(ORDINARY_FELL));
  if (fell) say(fell);
  const said = handSaid(ran.err.replace(fell || '', '')), silent = said.includes(HAND_SAID.UNANSWERED);
  return { code: silent ? RECEIVED.TOOL : ran.code ?? RECEIVED.TOOL, file: lines.file, said, silent, borrowed: said.includes(HAND_SAID.BORROWED), jar: ran.jar,
    ecmSilent: said.includes(HAND_SAID.ECM_SILENT),    unread: Boolean(fell && fell.includes(HAND_SAID.UNREAD)) };
}

const SAID_ECM_TAB = 'ECM 넘김을 화면 없이 못 따라갔다 — Edge 에 탭 하나를 잠깐 열어 넘긴다';

// 받고, ECM 만 못 받았으면 탭을 잠깐 여는 갈래로 한 번 더 받는다. 산 것이 평소 Edge 의 로그인이면(borrowed) 그 Edge 에는 포트가 없어, 그 로그인을
// 포트 창에 빌려 준 뒤(앞 받기가 새로 받은 토큰까지 든 통 jar 를 넣는다) 그 창에서 연다. 그 판의 답은 서면 lent 를 달고(평소 Edge 의 로그인 위에 섰다),
// 못 서면 borrowed 인 채다(탭까지 돌았으면 tabbed · 넘김이 로그인 화면에 닿아 탭을 안 열었으면 refused) — 로그인은 산 것이라 로그인 전으로 안 낸다.
// 그래도 탭이 새로 로그인해 빌려 준 로그인이 끊겼으면 그 받기의 답에 cut 을 단다. 문서함 서버만 답이 없는 판(ecmSilent)은 탭을 열 Edge 도 까닭도 없다
async function receiveAll(args) {
  const got = await receive(args);
  if (got.code !== RECEIVED.ECM_HANDOFF || got.ecmSilent) return got;
  if (!got.borrowed) {
    say(SAID_ECM_TAB);
    return receive([...args, '--ecm-tab']);
  }
  const lent = await lend(undefined, got.jar).catch(error => ({ why: error.message }));
  if (lent.why) { say(`평소 Edge 의 로그인을 포트 창에 못 빌려 줬다 — ${lent.why}`); return got; }
  say(`평소 Edge 의 로그인을 포트 창(127.0.0.1:${lent.port})에 빌려 줬다 — 새로 로그인하지 않는다. ${SAID_ECM_TAB}`);
  const tab = await receive([...args, SKIP_ORDINARY, '--ecm-tab', '--lent'], { EDGE_DEBUG_PORT: String(lent.port) });
  if (got.jar && await jarStands(cfg, got.jar, ['domino']) === false) { say(SAID_TAB_CUT); return { ...tab, cut: true }; }
  if (tab.code === RECEIVED.OK) return { ...tab, lent: true };
  return { ...got, ...(tab.code === RECEIVED.NOT_LOGGED_IN ? { refused: true } : { tabbed: true }) };
}

// 빌려 준 통으로 서던 메일이 넘김 탭 뒤에 안 선다 — 회사 SSO 는 로그인 하나만 살린다
const SAID_TAB_CUT = '넘김 탭이 포트 창에서 새로 로그인했다(통합 인증) — 빌려 준 평소 Edge 의 로그인이 끊겼다';

const SAID_SILENT = (ms, ecm) => `${ecm ? '로그인은 섰고 문서함 서버만 답하지 않는다' : '메일 서버가 답하지 않는다'} — 로그인 창을 안 띄운 채 ${Math.round(ms / 1000)}초까지 다시 받아 본다`;

// 받되, 서버가 답이 없으면 창을 안 띄운 채 cfg.answerMs 까지 몇 번 다시 받는다 — 막 붙은 VPN · 느린 첫 답은 곧 풀리고, 사람 없는 부름은 다시 부를
// 사람이 없다. 사이를 곱절로 벌린다 — 한 번마다 평소 Edge 의 쿠키를 떠낸다(디스크 스냅샷)
async function receiveSteady(args) {
  let got = await receiveAll(args);
  const silent = () => got.silent || got.ecmSilent;
  if (!silent()) return got;
  say(SAID_SILENT(cfg.answerMs, got.ecmSilent));
  const until = Date.now() + cfg.answerMs;
  for (let gap = RETRY_MS; silent() && Date.now() < until; gap *= 2) {
    await sleep(Math.min(gap, until - Date.now()));
    got = await receiveAll(args);
  }
  return got;
}

const SAID_FLUSH = '평소 Edge 에 선 로그인의 쿠키가 아직 디스크에 없을 수 있다 — 내려오기를 기다려 빌린다';

// 평소 Edge 의 로그인이 선 것을 본(들은) 곧 뒤의 받기(take) — 그 쿠키가 디스크에 내려오기까지 ms 를 기다려 빌린다. 안 기다리고 포트 창에 로그인을
// 띄우면 방금 사람이 한 로그인을 끊고 두 번 치게 한다. 평소 쿠키를 못 읽는 PC 는 기다려도 못 빌리니 한 번만 받는다. got 은 이미 받아 본 답이다 — 주면
// 그것으로 먼저 가려, 기다릴 까닭이 없는 판(섰다 · 못 읽었다)은 다시 안 받는다
async function receiveFlushed(args, take, ms, got = null) {
  const until = Date.now() + ms;
  for (let said = false; ; said = true) {
    got = got && !said ? got : await take(args);
    if (![RECEIVED.NO_EDGE, RECEIVED.NOT_LOGGED_IN].includes(got.code) || got.unread || Date.now() >= until) return got;
    if (!said) say(SAID_FLUSH);
    await sleep(Math.min(FLUSH_GAP_MS, Math.max(0, until - Date.now())));
  }
}

// 로그인 시한까지 받기를 되풀이한다 — 로그인 탭이 넘어간 뒤에도 사내 앱의 세션이 서기까지 틈이 있고, 서버가 잠깐 답이 없을 수 있다. 평소 Edge 의
// 쿠키는 첫 판과 그 뒤 ORDINARY_AGAIN_MS 마다만 본다 — 로그인 탭을 못 연 판에서 사람이 평소 Edge 로 로그인한 것도 받되, 되풀이마다 떠내지 않는다
async function receiveUntil(args, deadline) {
  let looked = -Infinity;
  for (;;) {
    const look = Date.now() - looked >= ORDINARY_AGAIN_MS;
    if (look) looked = Date.now();
    const got = await receiveAll(look ? args : [...args, SKIP_ORDINARY]);
    if ((got.code !== RECEIVED.NOT_LOGGED_IN && !got.silent) || Date.now() + RETRY_MS > deadline) return got;
    await sleep(RETRY_MS);
  }
}

// ── 로그인 탭 ─────────────────────────────────────────────────────────────

// 탭 하나의 페이지 자리에 붙는다 — 브라우저 자리의 자동 붙기를 안 써서 다른 탭 · 팝업은 멈추지 않는다. call 은 진 답 · 시한을 던지지 않고
// {error} 로 낸다 — 확인 창 귀 · 자격 증명 귀는 답을 안 기다려, 던지면 아무도 안 받는 거절로 입구가 죽는다. 못 붙으면 null
async function attachPage(wsUrl) {
  const cdp = await TAB_LINE.connect(wsUrl).catch(() => null);
  if (!cdp) return null;
  const call = (method, params) => cdp.send(method, params).then(result => ({ result }), e => ({ error: { message: e.message } }));
  return { call, on: cdp.on, close: () => { try { cdp.close(); } catch {} } };
}

// 빈 로그인 탭 — 로그인 주소는 붙은 뒤에 연다. 데스크톱 SSO 는 통합 인증이 입력 없이 넘어 「EP 접속 정보」 창을 화면이 서자마자 띄우고,
// 붙기 전에 떠 있던 창은 붙은 뒤의 Page.enable 이 다시 알리지 않아 받을 손이 없다. 띄운 창은 시작 주소의 빈 탭을, 떠 있던 Edge 는 새 빈
// 탭을 쓴다(앞쪽 탭 — 사람이 볼 자리다)
async function blankTab(port, launched) {
  if (launched) {
    const blank = ((await tabList(port)) || []).find(t => t.type === 'page' && t.webSocketDebuggerUrl && t.url === BLANK);   // 못 읽었으면 새 빈 탭을 연다
    if (blank) return blank;
  }
  return newTab(port, BLANK);
}

// 로그인 걸음이 끝난 뒤(세션을 받았거나 접었거나) 이 부름이 띄운 창에 남은 빈 탭을 닫는다 — 띄운 Edge 는 시작 주소의 빈 탭 말고도 제
// 시작 쪽 새 탭을 함께 열 수 있다(SOURCES 「잰 것」). 닫는 것은 빈 탭(about:blank)과 새 탭(edge://newtab)뿐이고, 로그인 탭(붙은 탭)과 그
// Edge 의 마지막 탭은 둔다 — 마지막 탭을 닫으면 창이 사라진다. 떠 있던 Edge 는 사람의 것이라 안 본다(이 부름이 만든 탭은 붙은 그 탭뿐이다).
// 한 번 훑고 끝내지 않는다 — Edge 는 제 새 탭을 늦게 열기도 해(바쁜 PC), 빈 탭이 두 번 잇달아 안 보일 때까지 BLANK_SETTLE_MS 안에서 다시 본다.
// 탭 목록을 못 읽은 판은 「빈 탭이 안 보였다」로 세지 않는다 — 시한까지 다시 본다. 내는 것: 닫은 탭의 수
async function closeOwnBlanks(port, tab) {
  let closed = 0, quiet = 0;
  const until = Date.now() + BLANK_SETTLE_MS;
  while (quiet < 2 && Date.now() < until) {
    const listed = await tabList(port);
    if (!listed) { await sleep(POLL_MS); continue; }
    const pages = listed.filter(t => t.type === 'page');
    const mine = pages.filter(t => (t.url === BLANK || t.url === NEW_TAB) && !(tab && t.id === tab.id));
    let left = pages.length, last = false;
    for (const t of mine) {
      if (left <= 1) { last = true; break; }         // 남은 것이 이 빈 탭 하나뿐이다 — 그것이 창을 쥔다
      if (await closeTarget(port, t.id)) { left--; closed++; }
    }
    if (last) break;
    quiet = mine.length ? 0 : quiet + 1;
    await sleep(POLL_MS);
  }
  return closed;
}

// 띄운 창에서 닫은 빈 탭을 알린다 — 닫은 것이 없으면 말이 없다
function sayClosedBlanks(closed) {
  if (closed > 0) say(`띄운 창에 남은 빈 탭 ${closed} 개를 닫았다`);
}

// 탭의 상태 — 닫힌 넷
const TAB = {
  PASSED: 'passed',        // 로그인 화면을 벗어나 http(s) 화면에 섰다 — 넘어갔다
  TYPING: 'typing',        // 로그인 화면의 입력 칸(암호 · 메일)에 머문다 — 통합 인증이 안 섰을 수 있다
  LOGIN: 'login',          // 로그인 화면이다(입력 칸은 안 보인다 — 넘어가는 중)
  UNKNOWN: 'unknown',      // 아직 모른다(주소가 없거나 빈 탭 · 브라우저 화면)
};

// 탭의 지금을 읽는다 — 주소 · 입력 칸이 있나 · 제목. 읽은 주소는 seen.url 에 남긴다(확인 창 귀가 창의 주소가 비었을 때 쓴다).
// 못 읽으면 앞서 본 주소(창이 넘어갈 때 귀가 남긴 것)로 낸다
async function readTab(page, seen) {
  const now = await page.call('Runtime.evaluate', {
    expression: '[location.href, !!document.querySelector("input[type=password],input[type=email]"), document.title]', returnByValue: true });
  const value = now.result && now.result.result && now.result.result.value;
  if (!Array.isArray(value)) return { url: seen.url, typing: false, title: '' };
  seen.url = value[0];
  return { url: value[0], typing: Boolean(value[1]), title: value[2] || '' };
}

// 탭의 상태를 한 번 셈한다
function tabState(now) {
  if (Boolean(now.url) && onLoginScreen(now.url, cfg)) return now.typing ? TAB.TYPING : TAB.LOGIN;
  return now.url && /^https?:/i.test(now.url) ? TAB.PASSED : TAB.UNKNOWN;
}

// 지켜보며 본 화면의 제목을 그 자리에서 배운다 — 로그인 화면의 제목은 아이디 · 비밀번호 칸이 선 화면에서만 배운다. SSO 가 지나는 중간 화면은
// 같은 호스트에 서면서 제목이 찰나마다 달라, 그것을 배우면 포털 제목과 겹치나를 가리는 눈이 거짓 위에 선다. 포털 제목은 넘어간 뒤 선 탭이
// 든다(learnPortalTitle). 읽을 때마다 부른다 — 이미 배운 제목이면 learnTitle 이 아무것도 안 한다
function learnSeenTitle(state, title) {
  if (state === TAB.TYPING && title) learnTitle(TITLE_OF.LOGIN, title);
}

// 통합 인증이 안 섰을 때의 걸음 — 닫힌 셋
const STALL = { WAIT: 'wait', LEAVE: 'leave', FALL_BACK: 'fall-back' };

// 통합 인증이 안 섰을 때 무엇을 하나 — 사람 없는 부름은 물러나고(칠 사람이 없다), 넘길 곳이 남았으면 한 번 넘기고, 아니면 기다린다
function stallStep(stuck, unattended, fellBack) {
  if (stuck && unattended) return STALL.LEAVE;
  return stuck && !fellBack ? STALL.FALL_BACK : STALL.WAIT;
}

// 넘어간 화면의 자리(호스트:포트) — 알림에 싣는다
const passedHost = url => new URL(url).host;

// 로그인 탭에서 확인 창을 받았나 — 닫힌 둘
const CONFIRM = { ACCEPTED: 'accepted', NONE: 'none' };

// 확인 창을 받았나 — CONFIRM.*
const confirmState = seen => seen.accepted ? CONFIRM.ACCEPTED : CONFIRM.NONE;

// 통합 인증이 안 섰나를 재는 시계 — 입력 칸 있는 로그인 화면에 cfg.fallbackMs 넘게 잇달아 머물면 참
function stallClock() {
  let since = 0;
  return state => {
    since = state === TAB.TYPING ? since || Date.now() : 0;
    return Boolean(since) && Date.now() - since > cfg.fallbackMs;
  };
}

// 탭이 넘어간 주소를 따라 seen.url 에 남긴다 — 바깥 틀의 넘어감만
function followUrl(page, seen) {
  page.on(m => { if (m.method === 'Page.frameNavigated' && !m.params.frame.parentId) seen.url = m.params.frame.url; });
}

// 확인 창 귀 — 로그인 화면의 「EP 접속 정보」 창(epConfirm)만 「확인」으로 받고 seen.accepted 를 센다. 다른 물음은 사람의 것이라 둔다
function acceptConfirms(page, seen) {
  page.on(m => {
    if (m.method === 'Page.javascriptDialogOpening' && epConfirm(m.params.type, m.params.message, m.params.url || seen.url, cfg)) {
      seen.accepted++;
      page.call('Page.handleJavaScriptDialog', { accept: true });
    }
  });
}

// 자격 증명 창 귀 — 로그인 화면 호스트의 요청이 아이디 · 비밀번호를 물으면(통합 인증이 못 답한 401) Edge 가 띄울 자격 증명 창을 안 띄우고
// 거절하고 seen.authAsked 를 센다 — SSO 가 안 선다는 증거다. 그 호스트의 요청은 멈춰 세워지므로 그대로 잇게 한다
function refuseAuth(page, seen) {
  page.on(m => {
    if (m.method === 'Fetch.requestPaused') page.call('Fetch.continueRequest', { requestId: m.params.requestId });
    if (m.method === 'Fetch.authRequired') {
      seen.authAsked++;
      page.call('Fetch.continueWithAuth', { requestId: m.params.requestId, authChallengeResponse: { response: 'CancelAuth' } });
    }
  });
}

// 자격 증명 창을 볼 요청의 자 — 로그인 화면 호스트(포트는 안 가린다)
const authPatterns = () => cfg.loginHosts.map(host => ({ urlPattern: `*://${host}*` }));

// 회사 SSO 주소에서 SSO 가 안 섰다고 볼 까닭 — 없으면 ''. 자격 증명을 물었다 · 입력 칸 화면에 머문다 · 시한 안에 못 넘었다
function ssoStuck(typing, seen, since) {
  if (seen.authAsked) return 'Edge 가 로그인 화면에서 아이디 · 비밀번호를 물었다(자격 증명 창 — 띄우지 않고 거절했다)';
  if (typing) return `로그인 화면에 입력 칸이 선 채 ${cfg.fallbackMs / 1000}초 넘게 머문다`;
  if (Date.now() - since > cfg.ssoMs) return `${cfg.ssoMs / 1000}초 안에 로그인 화면을 못 넘었다`;
  return '';
}

// 로그인 탭이 넘어갔다고 알린다 — 확인 창을 받았으면 그 값(다른 자리에서 연 메일의 세션이 끊긴다)도
const sayPassed = (host, confirmed) =>
  say(`로그인 탭이 넘어갔다 — ${host}${confirmed === CONFIRM.ACCEPTED ? ' · 「EP 접속 정보」 창을 「확인」으로 받았다(다른 자리에서 연 메일의 세션이 끊긴다)' : ''}`);
const SAID_NO_TAB = '로그인 탭에 못 붙었다 — 주소만 열고 받기를 되풀이한다. 「EP 접속 정보」 창이 뜨면 사람이 「확인」을 누른다';
const SAID_STALL_ALONE = '사람이 없어 로그인 화면에서 기다리지 않는다';
const SAID_FALL_BACK = '같은 탭을 평소 EP 로그인 화면으로 넘긴다. 사람이 그 창에서 평소 아이디로 로그인한다';

// 로그인 탭을 지켜본다 — 빈 탭에 붙어 창 알림 · 자격 증명 창 귀를 켠 뒤 로그인 주소로 넘기고, 탭의 상태를 시한까지 본다. 넘어가면 끝,
// 회사 SSO 주소에서 SSO 가 안 서면(ssoStuck) 그것을 이 로그온에 남기고 평소 EP 로그인 화면으로 한 번 넘기고(사람 없는 부름은 넘기지 않고
// 떨어진다 — 칠 사람이 없다), 시한이 지나면 떨어진다. fallback 이 없으면(처음부터 사람이 치는 화면) 재지 않고 기다린다.
// 지켜보는 동안 입력 칸이 선 로그인 화면의 제목을 그 자리에서 배운다(learnSeenTitle). 내는 것: { passed: 넘어갔나 }
async function watchLogin(port, tab, start, deadline, fallback, unattended, trace) {
  const page = await attachPage(tab.webSocketDebuggerUrl);
  if (!page) {
    say(SAID_NO_TAB);
    await newTab(port, start);
    return { passed: false };
  }
  const tracing = trace ? tracer(page) : null;
  try {
    const seen = { url: start, accepted: 0, authAsked: 0 };
    followUrl(page, seen);
    acceptConfirms(page, seen);
    refuseAuth(page, seen);
    await page.call('Page.enable');
    await page.call('Fetch.enable', { handleAuthRequests: true, patterns: authPatterns() });
    if (tracing) await tracing.start();
    await page.call('Page.navigate', { url: start });
    const stalled = stallClock();
    const since = Date.now();
    let fellBack = !fallback;
    while (Date.now() < deadline) {
      const now = await readTab(page, seen);
      const state = tabState(now);
      learnSeenTitle(state, now.title);
      if (state === TAB.PASSED) {
        sayPassed(passedHost(now.url), confirmState(seen));
        if (tracing) await tracing.after();
        return { passed: true };
      }
      const why = fellBack ? '' : ssoStuck(stalled(state), seen, since);
      const step = stallStep(Boolean(why), unattended, fellBack);
      if (why) markNoSso(why);
      if (step === STALL.LEAVE) {
        say(SAID_STALL_ALONE);
        return { passed: false };
      }
      if (step === STALL.FALL_BACK) {
        fellBack = true;
        say(SAID_FALL_BACK);
        await page.call('Page.navigate', { url: fallback });
      }
      await sleep(POLL_MS);
    }
    return { passed: false };
  } finally {
    if (tracing) tracing.done();
    page.close();                                    // 탭 자리의 연결만 끊는다 — 탭과 창은 사람이 쓴다
  }
}

// ── 평소 Edge(포트 없음) ─────────────────────────────────────────────────
// 사람의 평소 Edge 에서 먼저 로그인한다 — 그 로그인만 이 PC 의 프로그램(파수 · ECM 에이전트) 로그인까지 한다(references/SOURCES.md
// 「잰 것」). 포트가 없어 탭에 못 붙으니, 주소는 사람이 여는 것처럼 Edge 에 넘겨 열고 물음 창은 윈도 UI 자동화로 본다

const many = x => [].concat(x || []);
// 물음 창의 꼴 — 입력 칸이 있으면 prompt, 단추 하나면 alert, 둘이면 confirm(CDP 의 Page.javascriptDialogOpening 이 주는 type 과 같은 말)
const dialogType = d => d.edit ? 'prompt' : d.buttons === 1 ? 'alert' : d.buttons === 2 ? 'confirm' : 'other';
// 물음 창 제목의 앞머리가 그 물음을 띄운 화면의 호스트다(「<호스트>의 메시지」 · 「<호스트> says」) — epConfirm 은 주소를 받는다
const dialogUrl = title => { const m = /^([a-z0-9.-]+(?::\d+)?)/i.exec(String(title || '')); return m ? `http://${m[1]}/` : ''; };

// 확인 창 하나를 누른 끝 — 닫힌 둘
const PRESS = { PRESSED: 'pressed', MISSED: 'missed' };

// 눈의 누름 답을 끝으로 가른다 — 그 창을 눌렀나(누른 단추) · 못 눌렀나(까닭)
const pressOutcome = (d, got) => got.pressed === d.i ? { state: PRESS.PRESSED, button: got.button || '확인' } : { state: PRESS.MISSED, why: got.why || '?' };

// 확인 창 하나를 누른 끝을 알린다
function sayPress(outcome) {
  if (outcome.state === PRESS.PRESSED) say(`평소 Edge 의 「EP 접속 정보」 창을 바깥에서(UI 자동화) 「${outcome.button}」으로 눌렀다`);
  else say(`평소 Edge 의 「EP 접속 정보」 창을 못 눌렀다 — ${outcome.why}. 다음 보기에서 다시 누른다`);
}

// 눈이 한 번 본 물음 창 가운데 받을 창(epConfirm)만 누른다 — 다른 물음은 사람의 것이라 둔다. 내는 것: { pressed: 누른 수, others: 화면이 띄운
// 다른 물음의 수(제목에 띄운 화면의 호스트가 든 창 — 그 탭은 사람의 물음에 막혀 있다) } · 눈이 죽었으면 null
async function pressConfirms(eye, now) {
  let pressed = 0, others = 0;
  for (const d of many(now.dialogs)) {
    if (!epConfirm(dialogType(d), d.message, dialogUrl(d.title), cfg)) {
      if (dialogUrl(d.title)) others++;
      continue;
    }
    const got = await eye.press(d.i);
    if (!got) return null;
    const outcome = pressOutcome(d, got);
    if (outcome.state === PRESS.PRESSED) pressed++;
    sayPress(outcome);
  }
  return { pressed, others };
}

// 배우는 제목의 자리 — 제목 파일의 칸 이름이다
const TITLE_OF = { PORTAL: 'portal', LOGIN: 'login' };

// 배울 만한 제목 — 앞뒤 빈칸을 뗀 것. 비었거나 주소 꼴이면 ''(제목 없는 화면은 Edge 가 주소를 제목 자리에 둔다 — 그것은 안 배운다)
function cleanTitle(title) {
  const clean = String(title || '').trim();
  return !clean || /^[a-z]+:\/\//i.test(clean) || clean.includes('/') ? '' : clean;
}

// 제목을 남긴 끝을 알린다 — 이미 배운 제목이면 말이 없다
function sayTitle(which, saved) {
  if (saved.state === SAVED.WRITTEN) say(`EP ${which === TITLE_OF.PORTAL ? '포털' : '로그인 화면'}의 탭 제목을 배웠다 — 다음 부름부터 평소 Edge 의 뒤쪽 탭도 그 제목으로 알아본다`);
  if (saved.state === SAVED.FAILED) say(`EP 탭 제목을 못 남겼다(${saved.why}) — 평소 Edge 는 앞 탭의 주소로만 본다`);
}

// 탭 제목 하나를 배운다 — 고르고 · 남기고 · 알린다
function learnTitle(which, title) {
  const clean = cleanTitle(title);
  if (clean) sayTitle(which, writeTitle(which, clean));
}

// 포트 창의 탭 가운데 EP 포털 주소의 탭에서 포털의 제목을 배운다 — 평소 Edge 의 포털 탭도 같은 화면이라 같은 제목이다. 다른 탭은 안 본다
async function learnPortalTitle(port) {
  if (!port) return;
  const pages = await tabList(port);
  if (!pages) return;                              // 배우기는 곁일이다 — 못 읽었으면 안 배우고, 받은 세션을 이 일로 접지 않는다
  const portal = pages.find(t => t.type === 'page' && hostOf(t.url) === hostOf(cfg.portal) && !onLoginScreen(t.url, cfg));
  if (portal) learnTitle(TITLE_OF.PORTAL, portal.title);
}

// 평소 Edge 의 걸음 한 판 — 눈을 먼저 세우고(PowerShell 이 뜨는 틈을 확인 창이 뜨기 앞에 치른다) 포털을 연 뒤, 틈(plan.ms)까지 받을 확인
// 창(epConfirm)만 누르거나(plan.press — 다른 물음은 사람의 것) 앞 탭이 EP 포털로 STEADY 번 잇달아 서는 것을 보고 곧 끝낸다(plan.watch).
// 사람이 Edge 의 자격 증명 창에 치는 동안(눈의 credential)은 틈을 다시 재어 plan.typingMs 까지 기다린다 — 치는 도중에 SSO 가 안 선다고 접지 않는다.
// plan.committed 면 포털 주소만으로는 안 서고 그 탭에 화면이 섰다는 증거까지 든다(committedState).
// 눈이 안 서도(회사 정책이 스크립트를 막는 따위) 포털은 열고 기다림은 그대로 둔다 — 확인 창만 못 누른다. 로그인을 접지는 않는다.
// 내는 것: { confirmed: 포털이 섰나, eye: 눈이 한 일(stepEye), pressed: 누른 수, why: 눈이 안 섰으면 그 말, stuck: 틈이 지났는데 마지막 읽기의
// 앞 탭이 로그인 화면 호스트였고 걸음 동안 사람의 물음 창을 한 번도 안 봤나 — SSO 가 안 선다는 증거 }
// afterPress — 첫 누르기 판(확인 창이 이미 떴으면 그것부터 누른다) 뒤에 한 번 부른다 · 틈은 그동안도 흐른다
async function ordinaryStep(eye, exe, plan, opened = async () => {}, afterPress = async () => {}) {
  let seeing = Boolean(await eye.look());
  openOrdinary(exe, ordinaryProfile(), plan.url);
  await opened();                                    // 연 탭의 열쇠는 기다림 앞에 남긴다 — 그 사이 사람이 연 탭이 섞이지 않게
  const openedAt = Date.now();
  let until = openedAt + plan.ms;                   // 틈은 포털을 연 때부터다 — 눈이 뜨는 틈이 그 틈을 먹으면 확인 창을 누를 틈이 없다
  let pressed = 0, steady = 0, last = null, asked = false, done = false;
  while (Date.now() < until) {
    await sleep(EYE_GAP_MS);
    if (!seeing) continue;
    if (plan.press) {
      const got = await pressRound(eye);
      if (!got) { seeing = false; continue; }
      pressed += got.pressed;
      asked = asked || got.others > 0;               // 한 번이라도 본 사람의 물음은 남긴다 — 바쁜 PC 의 눈은 떠 있는 창을 한 읽기에서 놓친다
    }
    if (!done) { done = true; await afterPress(); }
    if (plan.watch) {
      const seen = await lookOnce(eye);
      if (seen.tabs) last = seen.tabs;
      if (seen.tabs && seen.tabs.credential > 0) until = Math.max(until, Math.min(Date.now() + plan.ms, openedAt + (plan.typingMs || 0)));
      steady = (plan.committed ? committedState(seen.tabs) : seen.state) === LOOK.PORTAL ? steady + 1 : 0;
      if (steady >= STEADY) return { confirmed: true, eye: stepEye(true, pressed), pressed, why: '', stuck: false };
    }
  }
  if (!done) await afterPress();                     // 눈이 못 본 판도 — 포트 창의 탭은 눈 없이 닫는다
  const stuck = Boolean(seeing && last && last.login > 0 && !last.portal && !asked);
  return { confirmed: false, eye: stepEye(seeing, pressed), pressed, why: seeing ? '' : eye.why(), stuck };
}

// 걸음 한 판에 눈이 한 일 — 닫힌 셋
const STEP_EYE = { BLIND: 'blind', PRESSED: 'pressed', UNSEEN: 'unseen' };

// 걸음 한 판에 눈이 한 일을 가른다 — 눈이 안 섰다 · 확인 창을 눌렀다 · 못 봤다
const stepEye = (seeing, pressed) => !seeing ? STEP_EYE.BLIND : pressed ? STEP_EYE.PRESSED : STEP_EYE.UNSEEN;

// 확인 창 한 번 — 눈이 지금 본 물음 창 가운데 받을 창만 누른다. 내는 것: pressConfirms 의 답 · 눈이 죽었으면 null
async function pressRound(eye) {
  const now = await eye.look();
  return now ? pressConfirms(eye, now) : null;
}

const SAID_UNNEEDED = '포트 창의 메일 · 일정 세션이 살아 있고 문서함(ecm)은 안 받는 부름이다 — 평소 Edge 는 보지도 열지도 않는다';
const SAID_STOOD_BEFORE = '이 로그온에 평소 EP 로그인이 앞서 섰다 — 평소 Edge 는 다시 보지도 열지도 않는다';

// 「섰다」 기록을 못 남겼으면 알린다 — 문서함 손이 평소 Edge 를 다시 볼 수 있다
function sayStood(saved) {
  if (saved.state === SAVED.FAILED) say(`평소 EP 로그인이 섰다는 기록을 못 남겼다(${saved.why}) — 문서함 명령이 평소 Edge 를 다시 볼 수 있다`);
}

// 표를 못 남겼으면 알린다 — 다음 부름이 걸음을 한 번 더 한다
function sayMark(saved) {
  if (saved.state === SAVED.FAILED) say(`평소 Edge 로그인의 표를 못 남겼다(${saved.why}) — 다음 부름이 평소 Edge 의 걸음을 한 번 더 한다`);
}

// 평소 로그인의 상태 — 닫힌 열하나. 눈으로 보기 전(seen 없음)에는 앞의 다섯 가운데 하나를, 본 뒤에는 뒤의 여섯 가운데 하나를 낸다
const ORD = {
  SKIP: 'skip',            // 사람 없는 부름 · SSO 가 안 서는 로그온 — 칠 사람이 없어 보지도 열지도 않는다
  UNNEEDED: 'unneeded',    // 사람 있는 부름이 ecm 을 안 받고 포트 창의 세션이 산다 — 메일 · 일정 일이라 보지도 열지도 않는다(문서함 손이 그때 묻는다)
  ANSWERED: 'answered',    // 사용자가 오늘 평소 Edge 에서 이미 로그인했다고 답했다 — 사용자의 말이 눈 위에 선다(사람이 치기를 기다린 시한이 지난 뒤의 답도)
  STOOD_BEFORE: 'stood-before',   // 이 로그온에 평소 로그인이 앞서 섰다(「섰다」 기록) — 탭이나 Edge 를 닫았어도 다시 보지도 열지도 않는다
  LOOK: 'look',            // 눈으로 봐야 가른다
  PORTAL: 'portal',        // 평소 Edge 에 EP 포털 탭이 있다 — 평소 로그인이 섰다
  ABSENT: 'absent',        // 평소 Edge 에 EP 포털 탭이 없다 — 포털을 열고 그 탭이 포털로 넘어가기를 본다
  DECIDED: 'decided',      // 못 읽었는데 이 로그온의 평소 로그인은 앞서 정해졌다(표)
  ASK: 'ask',              // 못 읽었고 정해지지 않았다 — 사람 있는 부름은 사용자에게 묻는다
  FIXED: 'fixed',          // 못 읽었고 사용자가 「아직」 이라 답했다 — 정한 틈의 걸음을 한다
  ALONE: 'alone',          // 못 읽었고 사람 없는 부름이라 물을 사람이 없다 — 정한 틈의 걸음을 한다
};

// 사람 없는 부름이 SSO 가 안 서는 로그온에 닿았나 — 칠 사람이 없어 평소 Edge 도 로그인 창도 안 연다
const aloneTyped = (typed, opts) => Boolean(typed && opts.unattended);

// 메일 · 일정만 쓰는 사람 있는 부름이 산 세션 위에 섰나 — 그 일에는 평소 로그인을 안 쓴다. 사람 없는 아침 부름(인자는 domino 다)은 빼고,
// 세션이 죽은 부름은 지금 차례(평소 Edge → 포트 창)대로 간다
const unneeded = (opts, got) => !opts.unattended && got.code === RECEIVED.OK && !opts.pass.includes('ecm');

// 평소 로그인의 상태를 받은 증거로 한 번 셈한다 — opts 부름의 선택 · got 첫 받기 · key 로그온 열쇠 · typed SSO 가 안 서는 로그온인가 · stood
// 「섰다」 기록 · seen 눈이 본 것(lookForPortal) · mark 「해 봤다」 표. 증거는 차례로 모인다 — key 가 없으면(undefined) 열쇠 없이 가를 수 있는
// 데까지만 가른다
function ordinaryState({ opts, got, key, typed, stood, seen, mark }) {
  if (opts.ordinary === ORDINARY_DONE) return ORD.ANSWERED;   // 사용자의 답은 기록으로 남긴다 — 메일 부름에 실려 와도
  if (unneeded(opts, got)) return ORD.UNNEEDED;
  if (key === undefined) return ORD.LOOK;
  if (aloneTyped(typed, opts)) return ORD.SKIP;
  if (key && stood === key) return ORD.STOOD_BEFORE;
  if (!seen) return ORD.LOOK;
  if (seen.state === LOOK.PORTAL) return ORD.PORTAL;
  if (seen.state === LOOK.ABSENT) return ORD.ABSENT;
  if (key && mark === key) return ORD.DECIDED;
  if (!opts.ordinary && !opts.unattended) return ORD.ASK;
  if (opts.unattended) return ORD.ALONE;
  return ORD.FIXED;
}

// 포털을 여는 판의 갈래 — 닫힌 넷
const PLAN = {
  WATCH_TYPED: 'watch-typed',  // 없다 · SSO 가 안 서는 로그온 — EP 포털을 열고 사용자가 치는 동안 포털이 서기를 본다
  WATCH: 'watch',              // 없다 · SSO 를 잰다 — 회사 SSO 주소를 열고 확인 창을 누르며 포털이 서기를 본다
  PRESS: 'press',              // 못 읽는 자리 · SSO 가 안 섰다는 기록이 없다 — 회사 SSO 주소를 열고 정한 틈 동안 확인 창을 누른다
  OPEN_TYPED: 'open-typed',    // 못 읽는 자리 · SSO 가 안 서는 로그온 — EP 포털만 연다
};

// 포털을 열고 기다리는 판의 꼴 — 평소 로그인의 상태와 이 로그온의 SSO(typed — 안 선다는 기록 · 이 부름이 본 것)로 정한다. kind 판의 갈래 · ms
// 기다릴 틈 · press 확인 창을 누르나 · watch 포털이 서기를 보나 · step 눈과 함께 걷나(아니면 포털만 연다) · committed 포털 주소에 더해 그 탭에
// 화면이 섰다는 증거를 드나 · typingMs 자격 증명 창에 치는 사람을 기다리는 끝(사람 없는 부름은 0 — 칠 사람이 없다). SSO 를 재는 판은 회사 SSO
// 주소를 열어 확인 창을 누르며 ordinaryMs 까지 — 붙은 창 로그인으로 메일 · 일정은 서야 한다. SSO 가 안 서는 로그온은 사람이 자판 앞에서 제 물음
// 창까지 누르니 누르지 않는다 — 없으면 사용자가 치는 동안 loginMs 까지 보고, 못 읽는 자리면 포털만 연다. 그쪽만 증거를 드는 까닭 — EP 포털
// 주소를 열어 막 연 탭도 주소창이 포털이고, 회사 SSO 주소는 로그인 화면 호스트라 막 연 탭이 포털로 안 읽힌다
function portalPlan(state, typed, unattended = false) {
  if (![ORD.ABSENT, ORD.FIXED, ORD.ALONE].includes(state)) return null;   // 여는 상태가 아니다 — 평소 Edge 는 안 연다
  const url = ordinaryUrl(typed);
  if (state === ORD.ABSENT) return typed ? { kind: PLAN.WATCH_TYPED, url, ms: cfg.loginMs, press: false, watch: true, step: true, committed: true }
    : { kind: PLAN.WATCH, url, ms: cfg.ordinaryMs, typingMs: unattended ? 0 : cfg.loginMs, press: true, watch: true, step: true };
  return typed ? { kind: PLAN.OPEN_TYPED, url, ms: 0, press: false, watch: false, step: false }
    : { kind: PLAN.PRESS, url, ms: cfg.ordinaryMs, press: true, watch: false, step: true };
}

// 평소 Edge 에 여는 주소 — SSO 를 재는 판은 로그인 탭이 여는 주소(회사 SSO — 통합 인증에 맡긴다)와 한 자리(loginUrls)에서, SSO 가 안 서는
// 로그온은 EP 포털(사람이 거기서 친다). 평소 Edge 에는 포트가 없어 연 탭을 다른 주소로 넘기지 못한다 — SSO 가 안 서면 새 탭에 EP 포털을 연다
const ordinaryUrl = typed => typed ? cfg.portal : loginUrls(false).start;

// 포털을 열고 기다린 판의 끝 — 닫힌 여섯
const PORTAL_END = {
  STOOD: 'stood',              // 그 탭이 EP 포털로 넘어갔다 — 평소 로그인이 섰다
  LATE: 'late',                // SSO 를 잰 판 · 틈 안에 안 넘어갔다 — 알리고 포트 창으로 잇는다
  NO_SSO: 'no-sso',            // SSO 를 잰 판 · 틈이 지나도 그 탭이 로그인 화면에 머문다 — SSO 가 안 선다(기록)
  TYPED_LATE: 'typed-late',    // SSO 가 안 서는 로그온 · 사용자가 치는 동안 안 넘어갔다 — 4 로 사용자에게 묻는다. 표는 안 남긴다(사용자의 답이 다음 부름을 정한다)
  OPENED: 'opened',            // 못 읽는 자리 · 정한 틈을 다 뒀다 — 넘었나는 못 본다
  TYPED_OPENED: 'typed-opened',  // 못 읽는 자리 · SSO 가 안 서는 로그온 · 포털만 열었다 — 4 로 사용자가 로그인한 뒤 다시 부르게 한다
};

// 그 끝이 이 로그온의 표를 남기나 — 사람의 로그인을 못 기다린 판만 안 남긴다(사용자의 답이 다음 부름을 정한다)
const endMarks = end => end !== PORTAL_END.TYPED_LATE;

// 포털을 열고 기다린 판의 끝을 셈한다
function portalEnd(plan, step) {
  if (plan.kind === PLAN.OPEN_TYPED) return PORTAL_END.TYPED_OPENED;
  if (plan.kind === PLAN.PRESS) return PORTAL_END.OPENED;
  if (step.confirmed) return PORTAL_END.STOOD;
  if (plan.kind === PLAN.WATCH_TYPED) return PORTAL_END.TYPED_LATE;
  return step.stuck ? PORTAL_END.NO_SSO : PORTAL_END.LATE;
}

// 평소 Edge 에 포털을 연다 — 첫 줄을 알리고 연 앞의 탭 열쇠를 읽은 뒤, 걸음(plan.step — 확인 창 · 포털을 보며 기다린다)이나 포털만 열기. 연 탭의
// 열쇠는 기다림 앞에 남기고(noteOpened), afterOpen 은 연 곧 뒤에 한 번 부른다. Edge 가 없으면 Exit(TOOL). 내는 것: 걸음의 답 · 포털만 열었으면 null
async function openPortal(eye, plan, key, afterOpen) {
  const exe = needEdge();
  sayPortalOpen(plan);
  const before = await eye.ids();                    // 연 탭을 가리려는 앞의 탭 열쇠 — 눈을 세우는 틈도 여기서 치른다
  const note = () => noteOpened(eye, before, key);
  if (plan.step) return ordinaryStep(eye, exe, plan, note, afterOpen);
  openOrdinary(exe, ordinaryProfile(), plan.url);
  await note();
  await afterOpen();
  return null;
}

// 평소 Edge 에 포털을 열고 기다린다 — 연 판(openPortal)의 끝을 알리고 표를 남긴 뒤, 사람이 칠 판의 끝이면 4 로 멈춘다. SSO 를 잰 판이
// SSO 가 안 서는 것을 보면 그것을 남기고, 사람 있는 부름은 같은 평소 Edge 에 EP 포털을 열어 사람이 치는 판으로 잇는다(로그인 화면에 머문 앞
// 탭은 사람의 것이라 둔다). afterOpen 이 지면 알리고 잇는다. 내는 것: 그 판의 끝(PORTAL_END — 열었다 · 부른 쪽이 세션을 다시 받는다)
async function untilPortal(eye, plan, key, opts, afterOpen = async () => {}) {
  const step = await openPortal(eye, plan, key, () => afterOpen().catch(error => say(`끊긴 EP 탭을 못 닫았다(${error.message}) — 로그인은 이어 간다`)));
  if (plan.press) sayStep(step);
  const end = portalEnd(plan, step);
  sayPortalEnd(end, plan);
  if (end === PORTAL_END.NO_SSO) {
    markNoSso(`평소 Edge 에 연 회사 SSO 주소가 ${plan.ms / 1000}초 지나도 로그인 화면에 머문다`);
    if (!opts.unattended) return untilPortal(eye, portalPlan(ORD.ABSENT, true), key, opts);
  }
  if (endMarks(end) && key) sayMark(writeMark(key));
  if (end === PORTAL_END.STOOD && key) sayStood(writeStood(key));
  if (end === PORTAL_END.TYPED_LATE) throw new Exit(ENTRY_EXIT.ASK, TYPED_NOT_YET(plan.ms));
  if (end === PORTAL_END.TYPED_OPENED) throw new Exit(ENTRY_EXIT.ASK, TYPED_ORDINARY);
  return end;
}

// 평소 Edge 의 걸음 — 사용자의 평소 Edge 를 보고 고른다(references/DESIGN.md 「평소 Edge 를 먼저」). 이 로그온의 표(ORDINARY_MARK)는 평소 Edge 를 못 읽는 자리에서 이 로그온의
// 평소 로그인이 정해졌다는 기록이다 — 정한 틈의 걸음을 했거나 사용자가 답했다. 내는 것: 평소 Edge 를 열고 기다린 끝(PORTAL_END — 부른 쪽이 세션을 다시
// 받는다 · 평소 로그인이 포트 창의 메일을 끊는다) · 안 열었으면 본 상태(ORD — 부른 쪽이 그 로그인의 쿠키를 기다릴지 가린다). 사람에게 물어야 하거나 사람이 칠 판에서 사람의 로그인을 못 기다렸으면 Exit(ASK)
async function ordinaryFirst(opts, got) {
  const before = ordinaryState({ opts, got });
  if (before === ORD.UNNEEDED) {
    sayOrdinary(before);
    return before;
  }
  const key = theKey();
  if (before === ORD.ANSWERED) {
    sayOrdinary(before);
    if (key) sayMark(writeMark(key));
    if (key) sayStood(writeStood(key));
    return before;
  }
  const typed = ssoDown();
  const stood = readStood();
  const known = ordinaryState({ opts, got, key, typed, stood });
  if (known === ORD.SKIP || known === ORD.STOOD_BEFORE) {
    sayOrdinary(known);
    return known;
  }
  const eye = edgeEye(eyeSelect());
  try {
    const seen = await lookForPortal(eye);
    const state = ordinaryState({ opts, got, key, typed, stood, seen, mark: key ? readMark() : '' });
    sayOrdinary(state, seen);
    if (state === ORD.PORTAL && key) sayStood(writeStood(key));
    if (state === ORD.ASK) throw new Exit(ENTRY_EXIT.ASK, ASK_PERSON);
    const plan = portalPlan(state, typed, opts.unattended);
    if (!plan) return state;
    return await untilPortal(eye, plan, key, opts);                   // await — 안 기다리면 finally 가 눈을 먼저 닫는다
  } finally {
    eye.close();
  }
}

// ── 평소 Edge 의 말 ───────────────────────────────────────────────────────

// SSO 가 안 서는 로그온의 정한 틈 걸음이 끝내는 말 — 평소 Edge 를 못 읽는 자리에서 사용자가 「아직」 이라 했다. 사용자가 평소 Edge 에서
// 로그인한 뒤에 같은 명령을 다시 불러야 ep-login 창이 그 뒤에 로그인한다
const TYPED_ORDINARY = 'SSO 가 안 서는 로그온이다 — 사용자의 평소 Edge 에 EP 포털을 열었다(포트 없이 — 사람이 연 것과 같다). 문서함의 DRM 문서는 평소 Edge 의 로그인이 ' +
  '먼저 있어야 열린다. 다음: 사용자에게 방금 열린 평소 Edge 의 EP 탭에서 평소 아이디로 로그인해 달라고 하고(「다른 PC에서 EP 접속 정보」 창이 뜨면 ' +
  '「확인」), 됐다고 하면 같은 명령을 다시 부른다 — 그 로그인을 빌려 선다(평소 Edge 의 쿠키를 못 읽는 PC 만 EP 로그인용 Edge 창이 떠 거기서 한 번 더 로그인한다)';
// 평소 Edge 를 못 읽었을 때 사람 있는 부름이 끝내는 말 — 사용자만 아는 것을 한 번 묻는다
const ASK_PERSON = '사용자의 평소 Edge 를 읽지 못해 평소 EP 로그인이 있는지 모르고, 아무것도 안 열었다(까닭은 위 줄). 다음: 사용자에게 한 번 묻는다 — ' +
  `「오늘 평소 쓰시는 Edge 에서 EP 에 이미 로그인하셨나요?」. 했다면 같은 명령에 ${ORDINARY_DONE} 를, 아직이면 ${ORDINARY_NOT_YET} 를 붙여 다시 부른다 ` +
  '(답은 이 윈도 로그온 동안 남아 다시 안 묻는다)';
// SSO 가 안 서는 로그온에서 평소 Edge 를 열고 기다린 시한이 지났을 때 끝내는 말
const TYPED_NOT_YET = ms => `SSO 가 안 서는 로그온이다 — 사용자의 평소 Edge 에 EP 포털을 열고 ${Math.round(ms / 1000)}초 기다렸는데 그 탭이 EP 포털로 넘어가지 않았다. ` +
  `다음: 사용자에게 그 EP 탭에서 평소 아이디로 로그인을 마쳤는지 묻는다 — 마쳤다면 같은 명령에 ${ORDINARY_DONE} 를 붙여 다시 부르고, 아직이면 ` +
  '로그인한 뒤 그대로 다시 부른다';

// 평소 Edge 를 보는 눈이 안 선 까닭의 말
const eyeDown = why => `평소 Edge 를 보는 눈(${path.basename(EYE)} · 윈도 UI 자동화)이 안 선다 — ${why}`;

// 평소 Edge 를 못 읽은 까닭의 말 — 눈이 안 섰나(EYE_DOWN), 창의 탭 줄 · 주소창이 안 읽혔나(UNREAD)
const unreadWhy = seen => seen.state === LOOK.EYE_DOWN ? eyeDown(seen.eyeWhy)
  : `평소 Edge 창 ${seen.windows} 개 가운데 ${seen.unread} 개의 탭 줄 · 주소창이 안 읽힌다(창이 브라우저 칸을 UI 자동화에 안 내놓는다)`;

// 평소 로그인의 상태를 경과 줄로 알린다 — 그 상태에 이른 까닭부터
function sayOrdinary(state, seen) {
  if (state === ORD.SKIP) return;                    // 사람 없는 부름 · SSO 가 안 서는 로그온 — 끝의 4 가 든다
  if (state === ORD.UNNEEDED) return say(SAID_UNNEEDED);
  if (state === ORD.STOOD_BEFORE) return say(SAID_STOOD_BEFORE);
  if (state === ORD.ANSWERED) return say('사용자가 오늘 평소 Edge 에서 EP 에 이미 로그인했다고 답했다 — 평소 Edge 는 안 연다');
  if (state === ORD.PORTAL) return say('사용자의 평소 Edge 에 EP 포털 탭이 이미 있다 — 평소 EP 로그인이 서 있어 평소 Edge 는 안 연다');
  if (state === ORD.ABSENT) return say('사용자의 평소 Edge 에 EP 포털 탭이 없다(평소 Edge 가 안 떠 있거나, 떠 있는데 EP 탭이 없거나 로그인 화면에 있다)');
  say(`사용자의 평소 Edge 를 읽지 못했다 — ${unreadWhy(seen)}`);
  if (state === ORD.DECIDED) say('이 로그온의 평소 로그인은 앞서 정해졌다(평소 Edge 걸음을 했거나 사용자가 답했다) — 평소 Edge 는 안 연다');
  if (state === ORD.ALONE) say('사람 없는 부름이라 물을 사람이 없다 — 정한 틈의 평소 Edge 걸음을 한다');
  if (state === ORD.FIXED) say('사용자가 아직이라고 답했다 — 평소 Edge 걸음부터 한다');
}

// 포털을 여는 판의 첫 줄 — 못 읽는 자리의 SSO 가 안 서는 로그온은 말 없이 연다(끝의 4 가 다음을 든다)
function sayPortalOpen(plan) {
  if (plan.kind === PLAN.WATCH_TYPED) {
    say(`SSO 가 안 서는 로그온이다 — 사용자의 평소 Edge 에 EP 포털을 연다(포트 없이). 사용자가 거기서 평소 아이디로 로그인하면 이어 간다 — 그 탭이 EP 포털로 넘어가기를 최대 ${Math.round(plan.ms / 1000)}초 본다`);
  } else if (plan.kind === PLAN.WATCH) {
    say(`사용자의 평소 Edge 에 EP 로그인(회사 SSO)을 연다(포트 없이 — 사람이 연 것과 같다) — 「EP 접속 정보」 창이 뜨면 누르며, 그 탭이 EP 포털로 넘어가기를 최대 ${plan.ms / 1000}초 본다. ${SAID_CREDENTIAL}`);
  } else if (plan.kind === PLAN.PRESS) {
    say(`사용자의 평소 Edge 에 EP 로그인(회사 SSO)을 연다(포트 없이 — 사람이 연 것과 같다) — ${plan.ms / 1000}초 동안 「EP 접속 정보」 창이 뜨면 누른다. ${SAID_CREDENTIAL}`);
  }
}

// 회사 SSO 주소를 평소 Edge 에 연 판에 사람에게 할 말 — SSO 가 안 서는 PC 에서는 Edge 가 그 자리에 자격 증명 창을 띄운다
const SAID_CREDENTIAL = 'Edge 가 작은 창으로 아이디 · 비밀번호를 물으면 회사 메일 주소와 비밀번호를 넣는다';

// 평소 Edge 걸음의 눈이 한 일을 알린다
function sayStep(step) {
  if (step.eye === STEP_EYE.BLIND) say(`${eyeDown(step.why)}. 평소 Edge 에 EP 포털은 열었다 — 거기 「EP 접속 정보」 창이 떠 있으면 사용자가 누른다`);
  else say(`평소 Edge 에 EP 포털을 열었다 — 「EP 접속 정보」 창을 ${step.eye === STEP_EYE.PRESSED ? `눌렀다(${step.pressed}번)` : '못 봤다'}`);
}

// 포털을 열고 기다린 판의 끝을 알린다 — 4 로 끝나는 판의 말은 그 멈춤이 든다
function sayPortalEnd(end, plan) {
  if (end === PORTAL_END.STOOD) say(`평소 Edge 의 EP 탭이 EP 포털로 넘어갔다 — 평소 EP 로그인이 섰다. 그 로그인을 빌려 잇는다`);
  if (end === PORTAL_END.LATE) {
    say(`${plan.ms / 1000}초 안에 평소 Edge 의 EP 탭이 EP 포털로 넘어가지 않았다 — 평소 로그인이 안 넘었을 수 있다. EP 로그인용 창으로 이어 메일 · 일정은 ` +
      '세운다. DRM 문서가 안 열리면 사용자가 평소 Edge 에서 EP 에 로그인한 뒤 이 명령을 다시 부른다');
  }
}

// ── 기록(--trace) ────────────────────────────────────────────────────────

// 주소에서 호스트 · 경로와 칸 이름만 — 칸의 값(토큰일 수 있다)은 안 남긴다
function traceUrl(raw) {
  try {
    const u = new URL(raw);
    const keys = [...new Set(u.searchParams.keys())];
    return `${u.protocol}//${u.host}${u.pathname}${keys.length ? `?${keys.join('&')}` : ''}`.slice(0, TRACE_TEXT);
  } catch { return String(raw).split('?')[0].slice(0, TRACE_TEXT); }
}

// 이 PC 로 가는 주소(루프백)이거나, 브라우저 밖의 프로그램을 여는 주소(http · ws 가 아닌 스킴)인가
function towardThisPc(raw) {
  try {
    const u = new URL(raw);
    return /^(https?|wss?):$/i.test(u.protocol) ? LOOPBACK.test(u.hostname) : !BROWSER_SCHEMES.test(u.protocol);
  } catch { return false; }
}

// 기록하는 사건의 갈래 — 닫힌 여덟
const TRACE = { SENT: 'sent', ANSWER: 'answer', BLOCKED: 'blocked', SOCKET: 'socket', SOCKET_ANSWER: 'socket-answer', SOCKET_BLOCKED: 'socket-blocked',
  HANDOFF: 'handoff', ERROR: 'error' };

// 기록할 사건 하나를 가른다 — 이 PC 로 가는 요청 · 웹소켓과 그 답 · 막힘, 다른 프로그램을 여는 넘김, 화면의 오류 줄. 기록할 것이 아니면 null.
// seen 은 이 PC 로 간 요청 · 웹소켓의 id → 주소다(읽기만 한다 — 새로 볼 것은 track 으로 낸다). count 는 그 사건이 늘릴 수의 이름이다
function traceEvent(m, seen) {
  const p = m.params || {};
  if (m.method === 'Network.requestWillBeSent' && towardThisPc(p.request.url)) {
    return { kind: TRACE.SENT, track: [p.requestId, traceUrl(p.request.url)], count: 'sent', method: p.request.method, url: traceUrl(p.request.url), from: traceUrl(p.documentURL || '') };
  }
  if (m.method === 'Network.responseReceived' && seen.has(p.requestId)) return { kind: TRACE.ANSWER, status: p.response.status, url: seen.get(p.requestId) };
  if (m.method === 'Network.loadingFailed' && seen.has(p.requestId)) {
    return { kind: TRACE.BLOCKED, count: 'blocked', url: seen.get(p.requestId), why: `${p.errorText || ''}${p.blockedReason ? ` · ${p.blockedReason}` : ''}` +
      `${p.corsErrorStatus ? ` · ${p.corsErrorStatus.corsError}` : ''}` };
  }
  if (m.method === 'Network.webSocketCreated' && towardThisPc(p.url)) return { kind: TRACE.SOCKET, track: [p.requestId, traceUrl(p.url)], count: 'sockets', url: traceUrl(p.url) };
  if (m.method === 'Network.webSocketHandshakeResponseReceived' && seen.has(p.requestId)) return { kind: TRACE.SOCKET_ANSWER, status: p.response.status, url: seen.get(p.requestId) };
  if (m.method === 'Network.webSocketFrameError' && seen.has(p.requestId)) {
    return { kind: TRACE.SOCKET_BLOCKED, count: 'blocked', url: seen.get(p.requestId), why: String(p.errorMessage || '').slice(0, TRACE_TEXT) };
  }
  if (m.method === 'Page.frameRequestedNavigation' && towardThisPc(p.url)) return { kind: TRACE.HANDOFF, count: 'handoffs', url: traceUrl(p.url), why: p.reason || '' };
  if (m.method === 'Log.entryAdded' && p.entry && p.entry.level === 'error') {
    return { kind: TRACE.ERROR, count: 'errors', why: String(p.entry.text || '').replace(/\s+/g, ' ').slice(0, TRACE_TEXT) };
  }
  return null;
}

// 기록한 사건 하나를 「trace …」 줄로 알린다
function sayTrace(ev) {
  if (ev.kind === TRACE.SENT) say(`trace 요청 ${ev.method} ${ev.url} ← ${ev.from}`);
  if (ev.kind === TRACE.ANSWER) say(`trace 답 ${ev.status} ${ev.url}`);
  if (ev.kind === TRACE.BLOCKED) say(`trace 막힘 ${ev.url} — ${ev.why}`);
  if (ev.kind === TRACE.SOCKET) say(`trace 웹소켓 ${ev.url}`);
  if (ev.kind === TRACE.SOCKET_ANSWER) say(`trace 웹소켓 답 ${ev.status} ${ev.url}`);
  if (ev.kind === TRACE.SOCKET_BLOCKED) say(`trace 웹소켓 막힘 ${ev.url} — ${ev.why}`);
  if (ev.kind === TRACE.HANDOFF) say(`trace 넘김 ${ev.url} (${ev.why})`);
  if (ev.kind === TRACE.ERROR) say(`trace 화면 오류 ${ev.why}`);
}

// 기록을 맺는 줄
const sayTraceDone = count => say(`trace — 이 PC 로 간 요청 ${count.sent} · 웹소켓 ${count.sockets} · 막힌 것 ${count.blocked} · 이 PC · 다른 프로그램으로 가는 넘김 ` +
  `${count.handoffs} · 화면 오류 ${count.errors}. 탭 안의 다른 사이트 틀(따로 도는 프로세스)은 못 듣는다`);
const SAID_TRACE_AFTER = `trace — 넘어간 화면을 ${TRACE_AFTER_MS / 1000}초 더 듣는다`;

// 로그인 탭의 연결을 듣는다 — 사건마다 가르고(traceEvent) · 새 요청을 적고 · 세고 · 알린다(sayTrace)
function tracer(page) {
  const seen = new Map();
  const count = { sent: 0, sockets: 0, blocked: 0, handoffs: 0, errors: 0 };
  page.on(m => {
    const ev = traceEvent(m, seen);
    if (!ev) return;
    if (ev.track) seen.set(...ev.track);
    if (ev.count) count[ev.count]++;
    sayTrace(ev);
  });
  return {
    start: async () => { await page.call('Network.enable'); await page.call('Log.enable'); },
    // 넘어간 화면을 더 듣는다 — 넘어간 화면이 PC 의 프로그램에 붙는 것은 그 뒤다
    after: async () => { say(SAID_TRACE_AFTER); await sleep(TRACE_AFTER_MS); },
    done: () => sayTraceDone(count),
  };
}

// ── 띄우기 · 로그인 자리 ────────────────────────────────────────────────────

const sayLaunched = (pid, dir) => say(`Edge 창을 띄웠다 — pid ${pid} · 프로필 ${dir}`);
const sayPortOpen = (port, browser) => say(`포트가 열렸다 — 127.0.0.1:${port} · ${browser}`);
const PORT_NOT_OPEN = (dir, port) => `띄웠는데 포트가 안 열린다 — 그 프로필(${dir})의 Edge 가 이미 포트 없이 떠 있거나, 포트 ${port} 를 다른 프로그램이 ` +
  '쓰거나, 회사 정책이 막는다. 다음: 멈추고 이 말을 사람에게 그대로 전한다';

// ep-login 프로필의 Edge 창 하나를 띄우고 포트가 열리기를 본다 — 내는 것: 열린 포트 · 못 열었으면 Exit(TOOL)
async function launch(exe, profile) {
  const dir = path.resolve(profile);
  sayLaunched(startEdge(exe, dir, cfg.port), dir);
  const browser = await waitPort(cfg.port);
  if (!browser) throw new Exit(ENTRY_EXIT.TOOL, PORT_NOT_OPEN(dir, cfg.port));
  sayPortOpen(cfg.port, browser);
  return cfg.port;
}

// 깔린 Edge 의 경로 — 못 찾으면 Exit(TOOL)
function needEdge() {
  const exe = findEdge();
  if (!exe) throw new Exit(ENTRY_EXIT.TOOL, NO_EDGE);
  return exe;
}

// 로그인 탭을 여는 까닭 — 닫힌 둘
const TAB_WHY = { LOST: 'lost', ASKED: 'asked' };

// 사람의 로그인을 돌려준다(--give-back) — 평소 걸음 하나를 하고, 쓸모가 끝난 EP 탭을 닫고 끝낸다. 포털 탭이 있든 「섰다」 기록이 있든 평소 Edge 에
// 로그인을 연다 — 사람이 쓰던 죽은 포털 탭도 포털로 읽혀 새 로그인을 못 가린다. 포트 창은 다시 받지 않는다(다시 받으면 포트 창이 다시 로그인해
// 사람의 로그인을 곧장 도로 가져간다). 회사 SSO 주소를 열어 정한 틈 동안 확인 창을 누르고(PRESS), SSO 가 안 서는 로그온은 EP 포털을 열고
// 끝낸다(사람이 거기서 친다 — 사람 없는 부름이면 사람이 돌아와 친다). 두 갈래는 같은 걸음이고 사람이 친다는 것만 다르다.
// 연 곧 뒤 — 확인 창을 누르는 틈 앞에 — 닫는다(shutDead · shutPortEp): 닫을 탭은 연 순간 이미 죽었고, 옛 탭만 든 창은 창째 닫힌다. 포트 창의 EP 포털 · 로그인 화면 · 메일 목록 탭(그 로그인이 포트 창의 세션을 끊어 다 죽었다 · 보던 한 통과 쓰는 화면은 남긴다)과, 평소 Edge 에서 입구가 앞서
// 연 EP 탭(이번에 연 탭은 남긴다). --dry-run 은 아무것도 안 열고 안 닫고 닫을 수만 낸다. 내는 것: 0
async function giveBack(opts) {
  const typed = ssoDown();
  const key = theKey();
  const eye = edgeEye(eyeSelect());
  try {
    const now = await eye.ids();                     // 기록은 지금 뜬 평소 Edge 의 것만 — 다시 뜬 Edge 의 탭에 열쇠가 다시 붙을 수 있다
    const old = now ? readOpened(key, now.pids) : [];
    if (opts.dryRun) return await dryRun(eye, old);
    const plan = portalPlan(ORD.FIXED, typed);
    // 포트 창은 읽은 뒤에만 수가 선다 — 닫기 걸음이 앞에서 지거나 안 돌았으면 끝 줄의 포트 칸은 unread 다(거짓 0 을 안 낸다)
    let ordinary = { closed: 0, kept: 0 }, port = { closed: null, left: null };
    const shut = async () => {
      const fresh = readOpened(key).filter(id => !old.includes(id));   // 이번에 연 로그인 탭 — 못 가렸으면 사람의 탭은 안 본다(연 탭을 닫을 수 있다)
      ordinary = await shutDead(eye, key, old, fresh.length ? fresh : null, '끊긴 EP 탭');
      port = await shutPortEp();
    };
    if (typed) await openPortal(eye, plan, key, shut);
    else await untilPortal(eye, plan, key, opts, shut);
    say(SAID_GIVEN_BACK);
    console.log(`given-back closed=${(port.closed || 0) + ordinary.closed} port-closed=${portCount(port.closed)} port-left=${portCount(port.left)} ` +
      `ordinary-closed=${ordinary.closed} ordinary-kept=${ordinary.kept}`);
    return ENTRY_EXIT.OK;
  } finally {
    eye.close();
  }
}

// 평소 Edge 에 주소를 연 곧 뒤 새로 선 EP 탭 하나의 열쇠를 이 로그온의 기록에 더한다 — 연 앞(before)에 없던 탭 가운데 눈이 EP 탭이라 한 첫 것만
// (연 것은 주소 하나다 · 기다림 앞이라 사람이 연 탭이 섞일 틈이 짧다). 그 Edge 의 브라우저 프로세스도 함께 남긴다 — Edge 가 다시 뜨면 열쇠가 남의
// 탭에 다시 붙을 수 있어, 닫을 때 프로세스가 다르면 기록을 버린다. 눈이 못 보면(before 가 없다 · 시한) 아무것도 안 남긴다 — 남이 연 탭을 잘못
// 남기느니 안 닫는 편이 낫다
async function noteOpened(eye, before, key) {
  if (!key || !before || !Array.isArray(before.tabs)) return;
  const had = new Set(before.tabs.map(String));
  const until = Date.now() + NOTE_MS;
  for (;;) {
    const now = await eye.ids();
    if (!now || !Array.isArray(now.tabs)) return;
    const fresh = [];
    for (const id of now.tabs.map(String).filter(id => !had.has(id))) {
      const got = await eye.peek(id);
      if (got && (got.state === 'closable')) { fresh.push(id); break; }
    }
    if (fresh.length) {
      const saved = writeOpened(key, [...readOpened(key, now.pids), ...fresh], now.pids);   // 앞 기록이 다른 Edge 의 것이면 버리고 새로 쓴다
      if (saved.state === SAVED.FAILED) say(`평소 Edge 에 연 EP 탭의 기록을 못 남겼다(${saved.why}) — 돌려줄 때 그 탭을 안 닫는다`);
      return;
    }
    if (Date.now() + EYE_GAP_MS > until) return;
    await sleep(EYE_GAP_MS);
  }
}

// 탭 하나를 닫은 끝 — 눈의 답(state)을 셋으로 접는다: 닫았다 · 이제 없다(사람이 닫았다 — 기록에서 뺀다) · 남겼다(EP 화면으로 안 보인다 · 눈이 못
// 닫았다 — 기록에 두고 다음에 다시 본다. 뒤쪽 탭은 배운 제목으로만 EP 로 알아보니, 제목을 못 배운 화면은 앞에 설 때 닫힌다)
const SHUT = { CLOSED: 'closed', DROPPED: 'dropped', KEPT: 'kept' };
const shutOutcome = got => !got ? SHUT.KEPT : got.state === 'closed' ? SHUT.CLOSED : got.state === 'gone' ? SHUT.DROPPED : SHUT.KEPT;

// 평소 Edge 의 EP 탭(ids — 입구가 연 기록의 열쇠와 눈이 지금 EP 로 본 탭)을 닫는다. 눈이 닫기 직전에 그 탭이 지금도 EP 탭인가를 다시 본다(사람이 그 탭을 다른 화면으로
// 옮겼으면 안 닫는다) · 창의 마지막 탭이면 창째 닫힌다. 기록은 남은 것으로 고쳐 쓴다. 알리는 말은 부르는 쪽이 낸다. 내는 것: { closed, kept }
async function shutOld(eye, ids, key) {
  const gone = new Set();
  let closed = 0, kept = 0;
  for (const id of ids) {
    const got = await eye.shut(id);
    const end = shutOutcome(got);
    if (end === SHUT.KEPT) { kept++; say(`평소 Edge 의 탭 하나(${id})를 남겼다 — ${got ? `${got.state}${got.why ? ` · ${got.why}` : ''}` : eye.why()}`); continue; }
    if (end === SHUT.CLOSED) closed++;
    gone.add(id);
  }
  // 쓰기 바로 앞에 다시 읽는다 — 그 사이 다른 부름이 더한 열쇠를 안 지운다
  if (key && gone.size) writeOpened(key, readOpened(key).filter(id => !gone.has(id)));
  return { closed, kept };
}

// 평소 Edge 에서 닫은 탭을 알린다 — what 은 닫은 탭이 무엇이었나. 닫을 것이 없었으면 말이 없다
function sayShut({ closed, kept }, what) {
  if (closed) say(`평소 Edge 에서 ${what} ${closed} 개를 닫았다`);
  if (kept) say(`평소 Edge 에서 EP 탭 ${kept} 개는 남겼다(지금 EP 화면으로 안 보이거나 · 눈이 못 닫았다 — 돌려줄 때 다시 본다)`);
}

// 포트 창의 로그인이 선 곧 뒤 — 그 로그인이 평소 Edge 의 EP 세션을 끊어, 평소 Edge 의 EP 탭은 입구가 열었든 사람이 열었든 다 죽었다. 그 탭들을
// 닫는다(EP 화면으로 안 보이는 탭은 남고, EP 탭만 든 창은 창째 닫힌다 — 남은 기록의 탭은 돌려줄 때 다시 본다)
async function shutDeadOrdinary() {
  const key = theKey();
  const eye = edgeEye(eyeSelect());
  try {
    const now = await eye.ids();
    if (now) await shutDead(eye, key, readOpened(key, now.pids), [], '포트 창 로그인이 끊은 EP 탭');
  } finally {
    eye.close();
  }
}

// 평소 Edge 의 끊긴 EP 탭을 닫고 알린다 — 이 로그온이 연 기록의 탭(old)과, skip 을 주면 지금 EP 로 보이는 다른 탭(old 와 skip 의 탭은 뺀다 —
// 부르는 쪽이 방금 연 탭을 준다). skip 이 null 이면 사람의 탭은 안 본다. what 은 알릴 때 그 탭이 무엇이었나. 내는 것: { closed, kept }
async function shutDead(eye, key, old, skip, what) {
  const others = skip ? await epTabsNow(eye, new Set([...old, ...skip])) : [];
  const got = await shutOld(eye, [...old, ...others], key);
  sayShut(got, what);
  return got;
}

// 지금 평소 Edge 에서 닫을 수 있는 EP 탭(눈의 peek 이 closable — 지금 EP 화면이다)의 열쇠 — except 의 탭은 뺀다. 눈이 못 보면 []
async function epTabsNow(eye, except) {
  const now = await eye.ids();
  const got = [];
  for (const id of ((now || {}).tabs || []).map(String)) {
    if (except.has(id)) continue;
    const seen = await eye.peek(id);
    if (seen && seen.state === 'closable') got.push(id);
  }
  return got;
}

// 포트 창의 쓸모가 끝난 EP 탭인가 — EP 포털 · 로그인 화면 호스트 · 메일 서버(mail — 호스트의 모음)의 화면. 돌려준 로그인이 그 세션을 끊어 다 죽었다.
// 메일 서버에서 사람이 보던 한 통(OpenDocument — 보고 창에서 연 메일)과 쓰는 화면(EditDocument · OpenForm · CreateDocument — 쓰던 글이 든다)은 세션이
// 죽어도 글이 화면에 남아 안 닫고, 그 밖의 탭(보고 창 · 결재 창 · 문서함 따위)도 안 닫는다
const WRITING = /[?&!](OpenDocument|EditDocument|OpenForm|CreateDocument|OpenElement)\b|\/\$FILE\/|\/[0-9a-f]{32}(?:[/?!#]|$)/i;
function portEp(url, mail) {
  const host = hostOf(url);
  if (!host) return false;
  if (host === hostOf(cfg.portal) || cfg.loginHosts.includes(host)) return true;
  return mail.has(host) && !WRITING.test(url);
}

// 메일 서버의 호스트 — 설정한 메일 서버와, 세션 파일이 적어 둔 그 사람의 메일 파일 서버(받는 손이 첫 화면에서 받았을 때). 메일 파일이 클러스터의
// 다른 서버에 사는 사람의 웹메일 화면은 그 서버에 서고, 첫 화면을 연 탭도 그리로 넘어간다
const mailHosts = () => {
  const home = recordedHome(sessionPath());
  return new Set([hostOf(cfg.domino), home ? hostOf(`http://${home}`) : ''].filter(Boolean));
};

// 포트 창(입구의 포트)의 쓸모가 끝난 EP 탭을 고른다 — 포트에 창이 없으면 비었다. 내는 것: { ep: 그 탭들, pages: 그 창의 탭 수 } · 탭 목록을
// 못 읽었으면 null(창이 있을 수 있다 — 빈 것으로 세면 닫을 탭을 0 으로 낸다)
async function portEpPick() {
  const listed = await tabList(cfg.port);
  if (!listed) return null;
  const pages = listed.filter(t => t.type === 'page');
  const mail = mailHosts();
  return { ep: pages.filter(t => portEp(t.url, mail)), pages: pages.length };
}

// 포트 창의 탭 목록을 못 읽은 판의 말과 끝 줄의 칸 값 — 그 창의 수는 세지 않았다
const PORT_UNREAD = 'unread';
const SAID_PORT_UNREAD = port => `포트 창(127.0.0.1:${port})의 탭 목록을 못 읽었다(시한 안에 답이 없었거나 꼴 아닌 답) — 그 창의 EP 탭은 세지도 닫지도 ` +
  '않았다. 남은 EP 탭은 다음 돌려주기가 닫거나 사람이 닫는다';
const portCount = n => (n === null ? PORT_UNREAD : n);

// 포트 창의 EP 탭을 닫고 알린다 — 그것이 그 창의 탭을 다 차지하면 창째 닫힌다: 남는 쿠키는 프로필에 그대로 살고, 세션은 돌려준 로그인이 이미
// 끊었으며, 다음 회사 일이 입구를 부르면 창을 다시 띄운다. 내는 것: { closed, left } · 탭 목록을 못 읽었으면 둘 다 null
async function shutPortEp() {
  const pick = await portEpPick();
  if (!pick) { say(SAID_PORT_UNREAD(cfg.port)); return { closed: null, left: null }; }
  const { ep, pages } = pick;
  let closed = 0;
  for (const t of ep) if (await closeTarget(cfg.port, t.id)) closed++;
  const left = pages - closed;
  if (closed) say(`포트 창(127.0.0.1:${cfg.port})의 EP 탭 ${closed} 개를 닫았다${left ? ` — 다른 탭 ${left} 개는 남겼다` : ' — 남은 탭이 없어 그 창도 닫혔다(다음 회사 일이 다시 띄운다)'}`);
  return { closed, left };
}

// 돌려주는 문의 미리 보기(--dry-run) — 아무것도 안 열고 안 닫고, 닫을 수를 낸다. 평소 Edge 는 기록된 탭마다 눈이 닫을 수 있나만 본다(peek)
async function dryRun(eye, old) {
  let closable = 0, kept = 0;
  for (const id of old) {
    const got = await eye.peek(id);
    if (got && got.state === 'closable') closable++;
    else if (!got || got.state !== 'gone') kept++;
  }
  const now = await eye.tabs();
  const port = await portEpPick();
  if (!port) say(SAID_PORT_UNREAD(cfg.port));
  const portSaid = port ? `탭 ${port.pages} 개 가운데 EP 탭 ${port.ep.length} 개를 닫는다` : '탭 목록을 못 읽어 닫을 수를 모른다';
  say(`미리 보기 — 아무것도 안 열고 안 닫았다. 포트 창: ${portSaid}. 평소 Edge: 입구가 연 기록 ${old.length} 개 가운데 ` +
    `${closable} 개를 닫는다(${kept} 개는 남긴다 · 나머지는 이미 없다) — 지금 EP 로 보이는 탭 ${now ? (now.portal || 0) + (now.titled || 0) : '?'} 개(앞 탭 포털 + 제목 맞음 · 겹칠 수 있다)`);
  console.log(`dry-run port-closable=${portCount(port && port.ep.length)} port-left=${portCount(port && port.pages - port.ep.length)} ` +
    `ordinary-closable=${closable} ordinary-recorded=${old.length}`);
  return ENTRY_EXIT.OK;
}

const SAID_GIVEN_BACK = '사람의 평소 Edge 에 EP 로그인을 열었다 — 그 로그인이 서면 평소 Edge 의 EP 포털에서 앱(ERP · MES 따위)을 다시 띄울 수 ' +
  '있고, AI 쪽(포트 창)의 메일 · 일정 세션은 끊긴다(다음 회사 일은 그 로그인을 빌려 창 없이 잇는다 — 평소 Edge 의 쿠키를 못 읽는 PC 만 포트 창이 다시 로그인한다). 서지 않았으면 사람이 그 탭에서 로그인한다';

// 로그인 자리를 고른다 — 포트를 연 Edge 가 있으면(로그인이 끊겼거나 · 기록하는 부름이거나 · 사람이 로그인 창을 고른 부름) 그 Edge 의 새 빈 탭, 붙을 Edge 가 없으면 ep-login 프로필의
// 창 하나를 띄워 그 시작 탭. 사람의 평소 Edge 는 떠 있어도 안 건드린다. 내는 것: { port, tab(못 열었으면 null), launched }
async function loginPlace(got, opts) {
  const lost = got.code === RECEIVED.NOT_LOGGED_IN;
  const open = lost || opts.trace || opts.loginWindow ? await openPort(cfg) : null;
  if (lost && !open) throw new Exit(ENTRY_EXIT.TOOL, NO_OPEN_PORT);
  if (open) {
    sayLoginTab(open, lost ? TAB_WHY.LOST : TAB_WHY.ASKED);
    return { port: open, tab: await blankTab(open, false), launched: false };
  }
  const port = await launch(needEdge(), opts.profile);
  return { port, tab: await blankTab(port, true), launched: true };
}

const NO_EDGE = 'Edge 를 못 찾았다';
const NO_OPEN_PORT = '받는 손은 붙었다는데 포트를 연 Edge 를 못 찾았다';
const SAID_WATCH_TYPED = 'SSO 가 안 서는 로그온이다 — 그 창의 EP 로그인 화면에서 사람이 평소 아이디로 로그인한다. 이쪽은 로그인이 끝나기를 기다린다';
const SAID_WATCH = '로그인 탭을 지켜본다 — 통합 인증이면 입력 없이 넘는다';
const SAID_NO_LOGIN_TAB = '로그인 탭을 못 열었다 — 받기만 되풀이한다';

// 포트 창에 로그인 탭을 연다고 알린다 — TAB_WHY.LOST 로그인이 끊겼다 · ASKED 기록하는 부름이거나 사람이 로그인 창을 골랐다
const sayLoginTab = (port, why) => say(`Edge(127.0.0.1:${port})에 ${why === TAB_WHY.LOST ? '로그인이 안 됐다 — ' : ''}로그인 탭을 연다`);

// 로그인 시한 — 사람 없는 부름은 통합 인증이 설 만큼만 기다린다
const loginDeadline = opts => Date.now() + (opts.unattended ? Math.min(cfg.loginMs, UNATTENDED_MS) : cfg.loginMs);

// 고른 자리의 로그인 탭을 지켜본다 — SSO 가 안 서는 로그온은 사람이 치는 것을, 아니면 통합 인증이 넘는 것을(넘지 못하면 SSO 가 안 선다고
// 남기고 사람이 치는 화면으로 넘긴다). 내는 것: watchLogin 의 답
async function watchPlace(place, deadline, opts) {
  const typed = ssoDown();
  say(typed ? SAID_WATCH_TYPED : SAID_WATCH);
  if (!place.tab) {
    say(SAID_NO_LOGIN_TAB);
    return { passed: false };
  }
  const urls = loginUrls(typed);
  return watchLogin(place.port, place.tab, urls.start, deadline, urls.fallback, opts.unattended, opts.trace);
}

// 로그인 탭이 여는 주소와 SSO 가 안 설 때 넘길 주소 — SSO 가 안 서는 로그온은 처음부터 평소 EP 로그인 화면이라 넘길 곳이 없다
const loginUrls = typed => typed ? { start: cfg.epLogin, fallback: '' } : { start: cfg.companyLogin, fallback: cfg.epLogin };

// 로그인 뒤 다시 받기의 시한 — 사람 없는 부름은 안 넘어간 로그인을 시한까지 기다리지 않는다(한 번 받아 보고 끝낸다)
const receiveDeadline = (opts, watched, deadline) => opts.unattended && !watched.passed ? Date.now() : deadline;

// 로그인 걸음의 뒤치레 — 띄운 창의 빈 탭을 닫고, 포트 창의 포털 제목을 배운다
async function tidyUp(place) {
  if (place.launched) sayClosedBlanks(await closeOwnBlanks(place.port, place.tab));
  await learnPortalTitle(place.port);
}

// ── 갈래 ─────────────────────────────────────────────────────────────────

function parseArgs(argv) {
  const opts = { pass: [], profile: PROFILE_DIR };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--profile') { opts.profile = argv[++i] || ''; if (!opts.profile) throw new Exit(ENTRY_EXIT.TOOL, '--profile 뒤에 폴더를 준다'); }
    else if (argv[i] === UNATTENDED) opts.unattended = true;
    else if (argv[i] === '--trace') opts.trace = true;
    else if (argv[i] === LOGIN_WINDOW) opts.loginWindow = true;
    else if (argv[i] === GIVE_BACK) opts.giveBack = true;
    else if (argv[i] === DRY_RUN) opts.dryRun = true;
    else if (argv[i] === ORDINARY_DONE || argv[i] === ORDINARY_NOT_YET) {
      if (opts.ordinary && opts.ordinary !== argv[i]) throw new Exit(ENTRY_EXIT.TOOL, `${ORDINARY_DONE} 와 ${ORDINARY_NOT_YET} 는 하나만 준다`);
      opts.ordinary = argv[i];
    }
    else if (argv[i].startsWith('--')) throw new Exit(ENTRY_EXIT.TOOL, `모르는 선택: ${argv[i]}`);
    else opts.pass.push(argv[i]);                    // 세션 파일 · domino · ecm — 받는 손이 가린다
  }
  if (opts.dryRun && !opts.giveBack) throw new Exit(ENTRY_EXIT.TOOL, `${DRY_RUN} 는 ${GIVE_BACK} 와만 받는다`);
  if (opts.loginWindow && opts.unattended) throw new Exit(ENTRY_EXIT.TOOL, `${LOGIN_WINDOW} 는 사람이 고르는 것이라 ${UNATTENDED} 와 함께 안 준다`);
  return opts;
}

// 세션을 세운다 — 받기 → 평소 로그인 → (섰으면 끝) → 로그인 자리 → 지켜보기 → 다시 받기 → 뒤치레 → 끝
async function main(argv) {
  needNode();
  const opts = parseArgs(argv);
  if (opts.giveBack) return giveBack(opts);
  fixPorts();
  const take = opts.loginWindow ? receiveAll : receiveSteady;   // 사람이 창을 고른 부름은 앞 부름이 이미 기다려 봤다
  let got = await take(opts.pass);
  // 받는 손이 평소 Edge 의 쿠키로 섰으면 그 로그인이 이미 섰다 — 「섰다」를 남기고 끝낸다. 평소 Edge 도 포트 창도 안 열고, 아무것도 안 끊었으니
  // 돌려줄 것도 없다. 기록하는 부름은 로그인 탭을 열어야 해 이 길로 안 간다
  if (fromOrdinary(got) && !opts.trace) return stoodOrdinary(got);
  // 평소 Edge 의 로그인이 먼저다 — 포트 창의 세션이 살았든 아니든 평소 Edge 를 보고 고른다(그 로그인만 이 PC 의 프로그램 로그인까지 한다).
  // 받는 손이 스스로 멈춘 부름(인자 따위)은 열 일이 아니다. 걸음 뒤에는 다시 받는다 — 평소 로그인이 포트 창의 메일을 끊는다.
  // 평소 Edge 의 로그인이 산 판(borrowed) · 남은 파일로 로그인이 산 판(ecmSilent) · 넘김 탭이 방금 로그인한 판도 열 것이 없다
  if ((!(handStopped(got) || got.ecmSilent) || windowAsked(got, opts)) && !got.borrowed && !tabLoggedIn(got)) {
    const end = await ordinaryFirst(opts, got);
    if (Object.values(PORTAL_END).includes(end)) got = await (end === PORTAL_END.STOOD ? receiveFlushed(opts.pass, take, cfg.flushMs) : take(opts.pass));
    else if (flushWait(end, opts)) got = await receiveFlushed(opts.pass, take, flushWait(end, opts), got);
  }
  if (fromOrdinary(got) && !opts.trace) return stoodOrdinary(got);   // 평소 걸음이 세운 로그인을 받는 손이 빌렸다
  if (tabLoggedIn(got) && !opts.trace) return afterPortLogin(got, opts, !opts.unattended);
  if (settled(got, opts) && !windowAsked(got, opts)) return finish(got, opts);
  if (aloneTyped(ssoDown(), opts)) throw new Exit(ENTRY_EXIT.ASK, UNATTENDED_TYPED);
  // 기록하는 부름만 산 세션으로 여기 온다 — 포트 창의 세션이 살았던 판은 끊김을 새로 안 낸다. 평소 Edge 의 로그인을 빌려 선 판은 이 창의 로그인이
  // 그 로그인을 끊는다
  const aliveBefore = got.code === RECEIVED.OK && !fromOrdinary(got) && !got.cut;
  const deadline = loginDeadline(opts);
  const place = await loginPlace(got, opts);
  const watched = await watchPlace(place, deadline, opts);
  // 스스로 멈췄을 판에 사람이 고른 창이면 그 창의 세션만 본다 — 평소 Edge 의 쿠키를 보면 같은 까닭으로 또 멈춘다
  got = await receiveUntil(windowAsked(got, opts) ? [...opts.pass, SKIP_ORDINARY] : opts.pass, receiveDeadline(opts, watched, deadline));
  await tidyUp(place);
  return afterPortLogin(got, opts, cutOrdinary(got, opts, aliveBefore));
}

// 포트 창이 로그인한 판의 끝 — 끊긴 평소 Edge 의 EP 탭을 닫고, 그 로그인이 사람의 평소 EP 를 끊었으면(cut) 돌려주기의 말을 낸다
async function afterPortLogin(got, opts, cut) {
  // 평소 Edge 의 로그인으로 선 판은 그 로그인이 살아 있다 — 평소 Edge 의 EP 탭을 안 닫는다
  if (got.code === RECEIVED.OK && !fromOrdinary(got)) await shutDeadOrdinary().catch(error => say(`끊긴 평소 Edge 의 EP 탭을 못 닫았다(${error.message}) — 세션은 받았다`));
  if (cut) say(SAID_GIVE_BACK_LATER);
  return finish(got, opts, true);
}

// 빌려 준 창의 넘김 탭이 새로 로그인해 EP 로그인이 선 판인가 — 그 로그인 위에서 끝낸다(평소 Edge 를 다시 열면 그 로그인을 또 끊는다)
const tabLoggedIn = got => Boolean(got.cut) && (got.code === RECEIVED.OK || got.code === RECEIVED.ECM_HANDOFF);

// 평소 Edge 를 안 연 걸음 뒤 그 로그인의 쿠키를 기다릴 틈 — 사람이 방금 로그인하고 「됐다」 고 다시 부른 판(답 · 표)은 다, 언제 선지 모르는 판(포털 탭 ·
// 사람 없는 부름의 표)은 짧게, 그 밖은 0
const flushWait = (state, opts) => state === ORD.ANSWERED || (state === ORD.DECIDED && !opts.unattended) ? cfg.flushMs
  : state === ORD.PORTAL || state === ORD.DECIDED ? Math.min(cfg.flushMs, FLUSH_SHORT_MS) : 0;

// 볼 포트를 한 판에 한 번 찾는다 — 안 줬으면(EDGE_DEBUG_PORT) 이 PC 에서 찾은 포트를 이 프로세스의 환경에 두어, 되풀이하는 받는 손이 그대로
// 받는다(받기마다 PowerShell 을 안 띄운다). 그 뒤 사람이 새로 띄운 포트 Edge 는 이 판에서 안 본다 — 입구가 띄우는 창의 포트는 이미 든다.
// 찾기가 졌으면 두지 않는다 — 진 한 번으로 이 판을 입구의 포트에 묶지 않고, 받는 손마다 다시 찾는다
function fixPorts() {
  if (cfg.ports) return;
  const found = scanPorts();
  if (!found) return;
  cfg.ports = debugPorts(cfg, found);
  process.env.EDGE_DEBUG_PORT = cfg.ports.join(',');
}

function done(got) { console.log(got.file); return ENTRY_EXIT.OK; }

// 받는 손이 평소 Edge 의 로그인으로 섰나 — 선 세션 파일에 포트 칸이 없거나(그 세션이 사는 포트 Edge 가 없다 · session_file.js 의 sessionState), 그
// 로그인을 포트 창에 빌려 준 판(lent)이다
const fromOrdinary = got => got.code === RECEIVED.OK && Boolean(got.file) && (Boolean(got.lent) || recordedPort(got.file) === null);

// 평소 Edge 의 쿠키로 선 끝 — 이 로그온에 평소 로그인이 섰다고 남긴다(문서함 손이 그 기록으로 평소 Edge 를 다시 안 본다)
function stoodOrdinary(got) {
  const key = theKey();
  if (key) sayStood(writeStood(key));
  return done(got);
}

// 로그인 걸음 없이 이 명령의 끝이 섰나 — 섰다 · 받는 손이 멈췄다 · ECM 만 못 받았다. 로그인이 안 됐다 · Edge 가 없다는 다음 걸음이 있다.
// 기록하는 부름은 세션이 살아 있어도 로그인 탭을 연다 — 볼 것은 로그인 화면과 넘어간 화면이 이 PC 에 무엇을 보내나다
const settled = (got, opts) => (got.code === RECEIVED.OK || handStopped(got) || got.code === RECEIVED.ECM_HANDOFF) && !(opts.trace && got.code === RECEIVED.OK);

// 받는 손이 스스로 멈췄나(인자 · 설정 · 도구 · 서버가 답이 없다) — 열 일이 아니다
const handStopped = got => got.code === RECEIVED.TOOL;

// 스스로는 로그인 창을 안 띄우고 멈출 판(서버가 답이 없다 · 로그인이 산 채 ECM 만 못 받았다)인데 사람이 그 창을 골랐나
const windowAsked = (got, opts) => Boolean(opts.loginWindow && (got.silent || got.borrowed || got.ecmSilent));

// 이 판의 창이 로그인해 사람의 평소 EP 를 끊었나 — 로그인 걸음 뒤에 EP 로그인이 섰고(ECM 만 못 받은 4 도 EP 는 섰다) 앞서는 안 섰던 사람 있는 판
const cutOrdinary = (got, opts, aliveBefore) =>
  !opts.unattended && !aliveBefore && !fromOrdinary(got) && (got.code === RECEIVED.OK || got.code === RECEIVED.ECM_HANDOFF);

// 이 창의 로그인이 사람의 평소 EP 를 끊은 판의 끝 — 끊김은 로그인 창을 띄운 판에만 생기니, 마칠 때 물을 일은 그 판의 이 말 한 자리가 든다.
// 사람 없는 부름은 시계가 돌려준다
const SAID_GIVE_BACK_LATER = '다음: 이 창의 로그인이 사람의 평소 Edge 에 띄운 사내 메일 · 일정 화면과 EP 포털을 끊었다(EP 포털에서 ERP · MES 같은 ' +
  '앱을 새로 못 띄운다) — 대화가 세운 이 로그인은 아무도 저절로 돌려주지 않는다. 대화에서 맡은 회사 일을 다 마치면 사람에게 한 번 알리고(「EP 돌려줘」 ' +
  `하시거나 평소 Edge 에서 EP 에 다시 로그인하시면 된다) 지금 돌려 드릴지 묻는다. 「네」일 때만 bash "${path.join(__dirname, 'login.sh').replace(/\\/g, '/')}" ` +
  '--give-back 을 부른다 — 돌려주면 모델이 쓰는 메일 · 일정 세션이 끊기고, 다음 회사 일은 돌려준 평소 Edge 의 로그인을 빌려 잇는다(그 쿠키를 못 읽는 PC 만 다시 로그인한다)';
const UNATTENDED_TYPED = '이 로그온은 SSO 가 안 서 사람이 아이디를 쳐야 한다 — 사람 없는 부름은 로그인 창을 띄우지 않는다. 다음: 사람이 대화에서 EP 로그인을 한다';
const UNATTENDED_NOT_STOOD = '통합 인증으로 세션이 안 섰다 — 사람이 없어 더 기다리지 않았다. 다음: 사람이 그 Edge 창이나 대화에서 EP 로그인을 한다';
const NOT_STOOD = got => `로그인 시한(${Math.round(cfg.loginMs / 1000)}초) 안에 세션이 안 섰다${got.said ? ` — ${got.said}` : ''}. ` +
  '다음: 사람에게 그 Edge 창에서 EP 로그인을 마쳐 달라고 하고, 됐다고 하면 같은 명령을 다시 부른다(이번엔 받기만 하고 끝난다)';

// 끝난 받기를 이 명령의 종료로 바꾼다(windowed 는 이 판이 로그인 창을 열었나) — 0 · ECM 만 못 받았으면 4 · 로그인이 끝내 안 섰으면 4 · 그 밖은 1
function finish(got, opts, windowed = false) {
  if (got.code === RECEIVED.OK) return done(got);
  if (got.code === RECEIVED.ECM_HANDOFF) throw new Exit(ENTRY_EXIT.ASK, got.borrowed ? BORROWED_FAILED(got) : got.ecmSilent ? ECM_SILENT(got) : ECM_FAILED(got));
  if (got.code === RECEIVED.NOT_LOGGED_IN) throw new Exit(ENTRY_EXIT.ASK, opts.unattended ? UNATTENDED_NOT_STOOD : NOT_STOOD(got));
  throw new Exit(ENTRY_EXIT.TOOL, got.silent ? NO_ANSWER(got, opts, windowed) : HAND_STOPPED(got));
}

// 사람이 로그인 창을 고르면 무엇이 끊기나 — 스스로 안 띄운 두 끝의 「다음」이 함께 싣는다
const WINDOW_CUTS = '평소 Edge 의 로그인이 살아 있었으면 그 메일 · 일정 화면과 EP 포털이 끊긴다';

// 메일 서버가 끝내 답하지 않은 끝의 말 — 창을 스스로는 안 띄우고, 사람이 고를 길을 댄다. 사람 없는 부름 · 창까지 열어 본 부름은 고를 것이 없다
const NO_ANSWER = (got, opts, windowed) => `${got.said}. 다음: ` + (opts.unattended ? '이 PC 가 사내망에 붙은 뒤 사람이 대화에서 EP 로그인을 한다'
  : windowed ? '로그인 창을 열고도 메일 서버가 이 손에 답하지 않았다 — 사람에게 이 말을 전하고, 사내망(VPN)이나 메일 서버가 살아난 뒤 같은 명령을 다시 부른다'
    : `이 PC 가 사내망 안인지 사람에게 묻는다 — 밖이면 붙은 뒤 같은 명령을 다시 부른다. 안이면 잠시 뒤 다시 부르거나, 사람이 그래도 로그인하겠다고 하면 같은 명령에 ${LOGIN_WINDOW} 를 붙여 로그인 창을 연다(${WINDOW_CUTS})`);

// 받는 손이 스스로 멈춘 까닭 — 그 손의 말이 없으면 종료 값으로
const HAND_STOPPED = got => got.said || `받는 손이 ${got.code} 로 멈췄다`;

// 평소 Edge 의 로그인이 산 채 ECM 만 못 받은 끝의 말 — 그 로그인을 스스로는 안 끊고, 사람이 고를 길을 댄다
const BORROWED_FAILED = got => `${got.said}${got.tabbed ? '. 그 로그인을 포트 창에 빌려 주고 연 탭으로도 안 섰다'
  : got.refused ? '. 그 로그인을 포트 창에 빌려 줬더니 넘김이 로그인 화면에 닿아 탭은 안 열었다(그 탭이 새로 로그인하면 평소 Edge 의 로그인이 끊긴다)' : ''}. ` +
  `다음: 사람에게 이 말을 전하고 고르게 한다 — 잠시 뒤 같은 명령을 다시 부르거나, 새로 로그인해 받겠다고 하면 같은 명령에 ${LOGIN_WINDOW} 를 붙인다(${WINDOW_CUTS})`;

// 로그인은 섰고 문서함 서버만 끝내 답이 없는 끝의 말
const ECM_SILENT = got => `${got.said}. 다음: 사람에게 이 말을 전하고, 문서함이 살아난 뒤 같은 명령을 다시 부른다`;

// ECM 을 끝내 못 받은 끝의 말
const ECM_FAILED = got => `EP 로그인은 섰는데 ECM 세션을 탭으로도 못 받았다${got.said ? ` — ${got.said}` : ''}. 다음: 멈추고 이 말을 사람에게 그대로 전한다 — 다시 로그인할 일이 아니다`;

// 명령 한 번 — main 의 종료 값으로 프로세스를 끝낸다
function run(argv) {
  main(argv).then(code => process.exit(code), error => {
    console.error(error.message);
    process.exit(error instanceof Exit ? error.code : ENTRY_EXIT.TOOL);
  });
}

if (require.main === module) run(process.argv.slice(2));
