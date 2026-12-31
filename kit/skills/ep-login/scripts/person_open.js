// 사람에게 사내 주소 하나를 띄운다 — 세션이 별도 Edge 창에 살면 그 Edge 의 새 창에, 평소 Edge 의 로그인으로 섰거나 별도 창이 없으면 평소 Edge 에 열고, 열기만 하고 아무것도 안 누른다. 다른 스킬의 손(결재 문서 창 띄우기)이
// ep_session.open_for_person 을 거쳐 부른다. 세션 파일이 평소 Edge 의 로그인으로 섰으면(포트 칸이 없다) 포트 Edge 를 안 보고 평소 Edge 에 연다. 포트 Edge 가 떠 있나는 Edge 줄(edge_cdp.js 의
// devtools)이 가린다 — 이 문은 그 답(noEdge)을 받아 주소 하나만 띄우는 손의 몫대로 평소 Edge 로 물러난다(포트 Edge 가 먼저인 까닭과 두 몫은 그 함수의 머리말). 평소 Edge 는 바탕 ordinary_logon.js 의
// openOrdinary 로 연다(입구가 EP 포털을 여는 길과 같다 · 떠 있는 평소 Edge 의 새 탭 · 없으면 평소 프로필로 뜬다). 아무것도 안 누르고 탭 · 쿠키를 안 읽는다.
//
// 부르는 꼴:
//     node person_open.js <주소>
//     node person_open.js --ordinary <주소>
//     node person_open.js ecm | portal
//   --ordinary — 포트 Edge 를 안 보고 평소 Edge 에 연다. 사내 세션이 평소 Edge 에 산다는 것을 부르는 쪽이 안 때(로그인을 돌려준 뒤 포트 Edge 의
//     세션이 끊겼다) — 포트 Edge 에 열면 로그인 화면에 떨어진다.
//   ecm · portal — 주소 대신 화면의 이름. 쓰던 로그인을 그 화면으로 한 번 더 지나게 하는 부름이다: 세션 파일이 가리키는, 그 로그인이 사는 Edge 에만 연다. 그 Edge 를
//     못 찾으면 평소 Edge 로 물러나지 않고 종료 1 이다 — 로그인이 없는 Edge 에 열면 통합 인증이 스스로 새로 로그인해 쓰던 로그인을 끊는다.
// 내는 것 — 열었으면 표준 출력에 한 줄 「opened session」(포트 Edge) 또는 「opened ordinary」(평소 Edge) · 종료 0. 못 열었으면(Edge 가 없다 · 주소가
// http(s) 가 아니다 · 띄우기가 졌다) 종료 1 과 표준 오류의 까닭.
// 환경변수 — 입구와 같다(EDGE_DEBUG_PORT · EP_ORDINARY_PROFILE — 검사가 버리는 프로필 · 닫힌 포트를 준다).
'use strict';
const fs = require('fs');
const { findEdge } = require('./edge_process.js');
const { ordinaryProfile, openOrdinary } = require('./ordinary_logon.js');
const { edgeLine } = require('./edge_cdp.js');
const { sessionPath, recordedPort } = require('./session_file.js');
const { settings } = require('./ep_places.js');
const { ecmStart } = require('./edge_session.js');

const NO_PORT = 'no_port';   // 포트 Edge 가 없다는 표지 — 평소 Edge 로 물러날 까닭이고 오류가 아니다

// 포트 Edge 에 새 창으로 연다 — 열었으면 참. 포트에 아무도 안 들으면 거짓(물러난다). 포트 Edge 가 답했는데 창을 못 열면 그 까닭을 던진다 —
// 세션이 사는 곳에서 진 것을 평소 Edge 로 덮으면 다시 로그인 화면에 떨어진다
async function openInSession(url) {
  const { devtools, connect } = edgeLine({ fail: 'fail', noEdge: NO_PORT });
  let version;
  try { version = await devtools('/json/version'); } catch (e) { if (e.code === NO_PORT) return false; throw e; }
  const cdp = await connect(version.webSocketDebuggerUrl);
  try {
    await cdp.send('Target.createTarget', { url, newWindow: true });
    return true;
  } finally { cdp.close(); }
}

// 평소 Edge 에 연다 — 띄운 자식이 섰다(spawn) · 졌다(error) 가운데 먼저 온 것으로 끝을 낸다. spawn 은 실패를 던지지 않고 뒤의 사건으로 알린다
function openOrdinaryEdge(url) {
  const exe = findEdge();
  if (!exe) { console.error('이 PC 에서 Edge(msedge.exe)를 못 찾았다'); return Promise.resolve(1); }
  return new Promise(resolve => {
    let child;
    try { child = openOrdinary(exe, ordinaryProfile(), url); } catch (e) { console.error(`Edge 를 못 띄웠다(${e.code || e.message})`); resolve(1); return; }
    child.once('error', e => { console.error(`Edge 를 못 띄웠다(${e.code || e.message})`); resolve(1); });
    child.once('spawn', () => { console.log('opened ordinary'); resolve(0); });
  });
}

const ORDINARY = '--ordinary';
// 이름으로 여는 화면 — 문서함은 SSO 넘김을 거쳐 그 첫 화면에, EP 는 포털에 선다
const SCREENS = { ecm: ecmStart, portal: cfg => cfg.portal };

// 세션 파일이 평소 Edge 의 로그인으로 섰나 — 파일이 있고 포트 칸이 없다(받는 손이 포트 Edge 에서 받은 판에만 그 칸을 적는다). 파일이 없으면 모른다(거짓)
function ordinaryStood() {
  const file = sessionPath();
  if (!fs.existsSync(file)) return false;
  return recordedPort(file) === null;
}

async function main(argv) {
  const ordinary = argv[0] === ORDINARY;
  const screen = !ordinary && Object.hasOwn(SCREENS, argv[0] || '') ? SCREENS[argv[0]] : null;
  const url = screen ? screen(settings()) : ordinary ? argv[1] : argv[0];
  if (!/^https?:\/\//i.test(url || '')) { console.error(`http(s) 주소가 아니다: ${url || '(없음)'}`); return 1; }
  if (ordinary) return openOrdinaryEdge(url);
  // 세션 파일이 평소 Edge 의 로그인으로 섰다(포트 칸이 없다) — 그 세션은 평소 Edge 에 산다. 떠 있는 포트 창의 세션은 끊겼을 수 있다
  if (ordinaryStood()) return openOrdinaryEdge(url);
  try {
    if (await openInSession(url)) { console.log('opened session'); return 0; }
  } catch (e) { console.error(`세션이 사는 Edge 에 창을 못 열었다(${e.message})`); return 1; }
  if (screen) { console.error('쓰던 로그인이 사는 Edge 가 떠 있지 않다'); return 1; }
  return openOrdinaryEdge(url);
}

if (require.main === module) main(process.argv.slice(2)).then(code => process.exit(code));
