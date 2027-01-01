// 사내 화면 하나를 쓰던 로그인으로 접어 둔 창에 열고, 그 화면이 이 PC 의 프로그램과 주고받는 말과 화면이 띄운 알림 글을 부른 쪽에 들려준 뒤 그 창만 닫는다 — 새로 로그인하지 않는다.
// 화면이 PC 프로그램에 시키는 일(문서함의 보기 링크가 에이전트에 받기를 시킨다)을 사람 없이 한 번 하게 하는 손이다. 다른 스킬은 ep_session.LinkWindow 로 부른다.
//
// 부르는 꼴
//     node link_window.js <주소> [<누를 것 JSON>]      누를 것 {"selector", "texts"} — 화면이 뜬 뒤 그 선택자에 걸리는 것 가운데 texts 의 글이 든 하나를 두 번 누른다.
//       글은 앞의 것부터 대 본다. 둘 이상에 걸리거나 시한 안에 안 서면 못 연 것이다
//   부르기 전에 받는 손(ep_session.attach)이 그 화면의 앱까지 세운 세션 파일이 있어야 한다. 표준 입력이 닫히면 창을 닫고 끝난다
// 내는 것 — 표준 출력에 한 줄마다 JSON 하나
//   {"opened": true} 창이 그 주소로 갔다(누를 것을 줬으면 눌렀다) · 늘 첫 줄이다 · {"sent": 글, "on": 줄} · {"heard": 글, "on": 줄} 화면이 이 PC 의 프로그램에 한 말과 받은 답 · {"said": 글} 화면이 띄운 알림 · 로그인 화면을 막은 일
//   종료 0 닫았다 · 1 못 열었다(까닭은 표준 오류 한 줄)
//   ⚠ sent 에는 그 화면이 넘기는 로그인 값이 들 수 있다 — 받는 쪽은 가르는 데만 쓰고 찍거나 남기지 않는다
//
// 로그인 — 세션 파일이 포트 Edge 에서 섰으면 그 Edge 에 연다. 평소 Edge 의 로그인으로 섰으면 그 쿠키를 포트 창에 빌려 준 뒤(port_window.js) 연다. 이 창에서는 통합
// 인증 화면(adfs_host)을 막는다 — 쿠키가 그 사이 끊겼을 때 화면이 스스로 새로 로그인하면 사람이 쓰던 로그인이 끊긴다.
'use strict';
const fs = require('fs');
const { PLACES, settings } = require('./ep_places.js');
const { edgeLine, framesOf, waitFor } = require('./edge_cdp.js');
const { version } = require('./edge_process.js');
const { sessionPath, recordedPort } = require('./session_file.js');
const { lend } = require('./port_window.js');
const { toCdp } = require('./edge_session.js');

const NAVIGATE_SECONDS = 60;                 // 서버가 화면을 내기 시작하기까지
const PRESS_SECONDS = 60;                    // 누를 것이 화면에 서기까지
const MOST_MS = 30 * 60 * 1000;              // 부른 쪽이 창을 안 닫고 사라져도 이만큼 뒤에는 닫는다
const HERE = /^wss?:\/\/(127\.0\.0\.1|localhost|\[::1\])(:|\/|$)/i;      // 이 PC 의 프로그램에 연 줄

// opened 를 내기 전에 들은 것은 모았다가 그 뒤에 낸다 — 부르는 쪽은 첫 줄로 창이 열렸나를 가린다
let held = [];
function tell(row) {
  if (held && !row.opened) { held.push(row); return; }
  for (const one of [row, ...(held || [])]) process.stdout.write(JSON.stringify(one) + '\n');
  held = null;
}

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

// 창 하나를 접어 그 주소로 보내고(``press`` 가 있으면 누르고), 그 창과 거기서 뜬 창이 하는 말을 tell 로 낸다 — 내는 것: 그 창들을 닫는 손
async function open(cdp, url, press) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank', newWindow: true, background: true });
  const windows = new Set([targetId]);
  const close = async () => {
    await cdp.send('Target.setAutoAttach', { autoAttach: false, waitForDebuggerOnStart: false, flatten: true }).catch(() => {});
    const { targetInfos } = await cdp.send('Target.getTargets');
    for (const t of targetInfos.filter(t => windows.has(t.targetId) || windows.has(t.openerId))) await cdp.send('Target.closeTarget', { targetId: t.targetId }).catch(() => {});
  };
  try {
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    const ours = new Set();
    listen(cdp, ours);
    await ready(cdp, ours, targetId, sessionId);
    await hearOpened(cdp, ours, windows);
    const went = await cdp.send('Page.navigate', { url }, sessionId, NAVIGATE_SECONDS);
    if (went.errorText) throw new Error(`화면이 안 열렸다: ${went.errorText}`);
    if (press) await pressTwice(cdp, sessionId, press);
  } catch (error) {
    await close().catch(() => {});
    error.message = [error.message, ...(held || []).filter(row => row.said).map(row => `그 화면: ${row.said}`)].join(' · ');
    throw error;
  }
  tell({ opened: true });
  return close;
}

// 창 하나를 접고, 그 창의 말을 들을 채비를 한다
async function ready(cdp, ours, targetId, sessionId) {
  ours.add(sessionId);
  const { windowId } = await cdp.send('Browser.getWindowForTarget', { targetId }).catch(() => ({}));
  if (windowId) await cdp.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'minimized' } }).catch(() => {});   // 못 접어도 하는 일은 같다
  await cdp.send('Page.enable', {}, sessionId);
  await cdp.send('Network.enable', {}, sessionId);
  await cdp.send('Fetch.enable', { patterns: [{ urlPattern: `*://${PLACES.adfs_host}/*` }] }, sessionId);      // Network.setBlockedURLs 는 화면이 넘어가는 것을 안 막는다
}

// 우리 창에서 뜬 창도 첫 말부터 듣는다 — 새 창을 멈춘 채 받아 채비한 뒤 풀어 준다. ⚠ 창 하나에 건 자동 붙기는 거기서 뜬 창을 안 잡아 브라우저에 건다.
// 그래서 사람이 그 사이 연 탭도 걸린다 — 곧바로 풀고 놓는다
async function hearOpened(cdp, ours, windows) {
  cdp.on(({ method, params }) => {
    if (method !== 'Target.attachedToTarget' || ours.has(params.sessionId)) return;
    const { sessionId, targetInfo } = params, mine = windows.has(targetInfo.openerId);
    if (mine) windows.add(targetInfo.targetId);
    (mine ? ready(cdp, ours, targetInfo.targetId, sessionId) : Promise.resolve()).catch(() => {})
      .then(() => cdp.send('Runtime.runIfWaitingForDebugger', {}, sessionId)).catch(() => {})
      .then(() => mine || cdp.send('Target.detachFromTarget', { sessionId })).catch(() => {});
  });
  await cdp.send('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: true, flatten: true, filter: [{ type: 'page' }] });
}

// 화면 안에서 도는 식 둘 — 누를 것을 찾기(걸린 수 · 그 자리)와 두 번 누르기(사람의 더블클릭이 내는 사건의 차례 그대로)
const FIND = ({ selector, texts }) => `(function(){
  if (document.readyState !== 'complete') return {seen: 0};
  var flat = function(s){ return String(s || '').normalize('NFC').replace(/\\s+/g, '').toLowerCase(); };
  var plain = function(s){ try { return decodeURIComponent(s); } catch (e) { return s; } };
  var all = Array.from(document.querySelectorAll(${JSON.stringify(selector)}), function(a){
    return [a.textContent].concat(Array.from(a.attributes, function(x){ return plain(x.value); })).map(flat).join('\\n'); });
  var texts = ${JSON.stringify(texts)};
  for (var i = 0; i < texts.length; i++) {
    var hits = all.map(function(w, n){ return w.indexOf(flat(texts[i])) >= 0 ? n : -1; }).filter(function(n){ return n >= 0; });
    if (hits.length) return {seen: all.length, hits: hits};
  }
  return {seen: all.length}; })()`;
const PRESS = (selector, n) => `(function(){
  var a = document.querySelectorAll(${JSON.stringify(selector)})[${n}];
  var fire = function(type, detail){ a.dispatchEvent(new MouseEvent(type, {bubbles: true, cancelable: true, view: window, button: 0, detail: detail})); };
  [1, 2].forEach(function(n){ fire('mousedown', n); fire('mouseup', n); fire('click', n); });
  fire('dblclick', 2); })()`;

// 누를 것이 어느 프레임에든 서기를 기다려 두 번 누른다 — 누르는 것은 한 번뿐이다
async function pressTwice(cdp, sessionId, press) {
  const run = async (frameId, expression) => {
    const { executionContextId } = await cdp.send('Page.createIsolatedWorld', { frameId, worldName: 'link-window' }, sessionId);
    const got = await cdp.send('Runtime.evaluate', { contextId: executionContextId, expression, returnByValue: true, userGesture: true }, sessionId);
    if (got.exceptionDetails) throw new Error(`화면의 식이 졌다: ${got.exceptionDetails.text}`);
    return got.result.value;
  };
  let seen = 0;
  const found = await waitFor(PRESS_SECONDS, async () => {
    const { frameTree } = await cdp.send('Page.getFrameTree', {}, sessionId);
    seen = 0;
    for (const { id } of framesOf(frameTree)) {
      const got = await run(id, FIND(press)).catch(() => ({ seen: 0 }));      // 프레임이 갈리는 동안은 식이 진다
      seen += got.seen;
      if (got.hits) return { id, hits: got.hits };
    }
  });
  if (!found) throw new Error(`화면에서 「${press.texts[0]}」 를 못 찾았다(그 자리에 선 것 ${seen} 개)`);
  if (found.hits.length > 1) throw new Error(`화면에 「${press.texts[0]}」 로 보이는 것이 ${found.hits.length} 개라 안 눌렀다`);
  await run(found.id, PRESS(press.selector, found.hits[0]));
}

function listen(cdp, ours) {
  const lines = new Set();
  cdp.on(({ sessionId: from, method, params }) => {
    if (!ours.has(from)) return;
    const on = `${from}:${params.requestId}`;
    if (method === 'Network.webSocketCreated' && HERE.test(params.url)) lines.add(on);
    if (method === 'Network.webSocketFrameSent' && lines.has(on)) tell({ sent: params.response.payloadData, on });
    if (method === 'Network.webSocketFrameReceived' && lines.has(on)) tell({ heard: params.response.payloadData, on });
    if (method === 'Fetch.requestPaused') {
      cdp.send('Fetch.failRequest', { requestId: params.requestId, errorReason: 'BlockedByClient' }, from).catch(() => {});
      tell({ said: '통합 인증 화면으로 넘어가려 해 막았다 — 빌린 로그인이 끊겼다' });
    }
    if (method === 'Page.javascriptDialogOpening') {
      tell({ said: params.message });
      cdp.send('Page.handleJavaScriptDialog', { accept: params.type === 'alert' }, from).catch(() => {});      // 물음에는 「아니요」다 — 무엇에 답하는지 모른다
    }
  });
}

async function main(url, press) {
  if (!/^https?:\/\//i.test(url || '')) throw new Error('http(s) 주소가 아니다');
  const over = new Promise(resolve => { process.stdin.on('end', resolve).on('error', resolve).resume(); setTimeout(resolve, MOST_MS); });
  const cdp = await edgeLine({ fail: 1, noEdge: 1 }).connect(await loggedIn(settings()));
  try {
    const close = await open(cdp, url, press && JSON.parse(press));
    await over;
    await close();
  } finally { cdp.close(); }
}

if (require.main === module) main(process.argv[2], process.argv[3]).then(() => process.exit(0), error => { console.error(error.message); process.exit(1); });
