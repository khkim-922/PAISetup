// 사내 화면 하나를 쓰던 로그인으로 접어 둔 창에 열고, 그 화면이 이 PC 의 프로그램과 주고받는 말과 화면이 띄운 알림 글을 부른 쪽에 들려준 뒤 그 창만 닫는다 — 새로 로그인하지 않는다.
// 화면이 PC 프로그램에 시키는 일(문서함의 보기 링크가 에이전트에 받기를 시킨다)을 사람 없이 한 번 하게 하는 손이다. 다른 스킬은 ep_session.LinkWindow 로 부른다.
//
// 부르는 꼴
//     node link_window.js <주소>
//   부르기 전에 받는 손(ep_session.attach)이 그 화면의 앱까지 세운 세션 파일이 있어야 한다. 표준 입력이 닫히면 창을 닫고 끝난다
// 내는 것 — 표준 출력에 한 줄마다 JSON 하나
//   {"opened": true} 창이 그 주소로 갔다 · {"sent": 글, "on": 줄} · {"heard": 글, "on": 줄} 화면이 이 PC 의 프로그램에 한 말과 받은 답 · {"said": 글} 화면이 띄운 알림 · 로그인 화면을 막은 일
//   종료 0 닫았다 · 1 못 열었다(까닭은 표준 오류 한 줄)
//   ⚠ sent 에는 그 화면이 넘기는 로그인 값이 들 수 있다 — 받는 쪽은 가르는 데만 쓰고 찍거나 남기지 않는다
//
// 로그인 — 세션 파일이 포트 Edge 에서 섰으면 그 Edge 에 연다. 평소 Edge 의 로그인으로 섰으면 그 쿠키를 포트 창에 빌려 준 뒤(port_window.js) 연다. 이 창에서는 통합
// 인증 화면(adfs_host)을 막는다 — 쿠키가 그 사이 끊겼을 때 화면이 스스로 새로 로그인하면 사람이 쓰던 로그인이 끊긴다.
'use strict';
const fs = require('fs');
const { PLACES, settings } = require('./ep_places.js');
const { edgeLine } = require('./edge_cdp.js');
const { version } = require('./edge_process.js');
const { sessionPath, recordedPort } = require('./session_file.js');
const { lend } = require('./port_window.js');
const { toCdp } = require('./edge_session.js');

const NAVIGATE_SECONDS = 60;                 // 서버가 화면을 내기 시작하기까지
const MOST_MS = 30 * 60 * 1000;              // 부른 쪽이 창을 안 닫고 사라져도 이만큼 뒤에는 닫는다
const HERE = /^wss?:\/\/(127\.0\.0\.1|localhost|\[::1\])(:|\/|$)/i;      // 이 PC 의 프로그램에 연 줄

const tell = row => process.stdout.write(JSON.stringify(row) + '\n');

// 쓰던 로그인이 든 포트 Edge 의 브라우저 줄 주소
async function loggedIn(cfg) {
  const file = sessionPath(), recorded = recordedPort(file);
  const live = recorded && await version(recorded);
  if (live && live.webSocketDebuggerUrl) return live.webSocketDebuggerUrl;
  const cookies = JSON.parse(fs.readFileSync(file, 'utf8')).cookies;
  const got = await lend(cfg, [...cookies]);
  if (got.why) throw new Error(got.why);
  const wsUrl = (await version(got.port)).webSocketDebuggerUrl;
  const cdp = await edgeLine({ fail: 1, noEdge: 1 }).connect(wsUrl);
  // lend 는 문서함의 세션 쿠키를 빼고 넣는다(남은 것은 서버가 버린 것일 수 있어서다). 이 파일의 것은 방금 선 것이라 도로 넣는다 — 화면이 로그인을 다시 안 거친다
  try { await cdp.send('Storage.setCookies', { cookies: cookies.map(toCdp) }); } finally { cdp.close(); }
  return wsUrl;
}

// 창 하나를 접어 그 주소로 보내고, 듣는 것을 tell 로 낸다 — 내는 것: 그 창과 그 창이 연 창을 닫는 손
async function open(cdp, url) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank', newWindow: true, background: true });
  const close = async () => {
    const { targetInfos } = await cdp.send('Target.getTargets');
    for (const t of targetInfos.filter(t => t.targetId === targetId || t.openerId === targetId)) await cdp.send('Target.closeTarget', { targetId: t.targetId }).catch(() => {});
  };
  try {
    const { windowId } = await cdp.send('Browser.getWindowForTarget', { targetId }).catch(() => ({}));
    if (windowId) await cdp.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'minimized' } }).catch(() => {});   // 못 접어도 하는 일은 같다
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    listen(cdp, sessionId);
    await cdp.send('Page.enable', {}, sessionId);
    await cdp.send('Network.enable', {}, sessionId);
    await cdp.send('Fetch.enable', { patterns: [{ urlPattern: `*://${PLACES.adfs_host}/*` }] }, sessionId);      // Network.setBlockedURLs 는 화면이 넘어가는 것을 안 막는다
    const went = await cdp.send('Page.navigate', { url }, sessionId, NAVIGATE_SECONDS);
    if (went.errorText) throw new Error(`화면이 안 열렸다: ${went.errorText}`);
  } catch (error) {
    await close().catch(() => {});
    throw error;
  }
  tell({ opened: true });
  return close;
}

function listen(cdp, sessionId) {
  const lines = new Set();
  cdp.on(({ sessionId: from, method, params }) => {
    if (from !== sessionId) return;
    if (method === 'Network.webSocketCreated' && HERE.test(params.url)) lines.add(params.requestId);
    if (method === 'Network.webSocketFrameSent' && lines.has(params.requestId)) tell({ sent: params.response.payloadData, on: params.requestId });
    if (method === 'Network.webSocketFrameReceived' && lines.has(params.requestId)) tell({ heard: params.response.payloadData, on: params.requestId });
    if (method === 'Fetch.requestPaused') {
      cdp.send('Fetch.failRequest', { requestId: params.requestId, errorReason: 'BlockedByClient' }, sessionId).catch(() => {});
      tell({ said: '통합 인증 화면으로 넘어가려 해 막았다 — 빌린 로그인이 끊겼다' });
    }
    if (method === 'Page.javascriptDialogOpening') {
      tell({ said: params.message });
      cdp.send('Page.handleJavaScriptDialog', { accept: params.type === 'alert' }, sessionId).catch(() => {});      // 물음에는 「아니요」다 — 무엇에 답하는지 모른다
    }
  });
}

async function main(url) {
  if (!/^https?:\/\//i.test(url || '')) throw new Error('http(s) 주소가 아니다');
  const over = new Promise(resolve => { process.stdin.on('end', resolve).on('error', resolve).resume(); setTimeout(resolve, MOST_MS); });
  const cdp = await edgeLine({ fail: 1, noEdge: 1 }).connect(await loggedIn(settings()));
  try {
    const close = await open(cdp, url);
    await over;
    await close();
  } finally { cdp.close(); }
}

if (require.main === module) main(process.argv[2]).then(() => process.exit(0), error => { console.error(error.message); process.exit(1); });
