// 포트 창(디버깅 포트를 연 ep-login 의 Edge)에 사람의 평소 Edge 로그인을 빌려 준다 — 평소 Edge 가 디스크에 남긴 회사 쿠키가 메일에 서면 그
// 쿠키를 포트 창에 넣고, 포트 창이 없으면 로그인 없이 창 없이 띄운 뒤 넣는다(창은 붙는 손이 제 것을 연다). 화면을 움직이는 손(메일 보내기 · 게시판 글쓰기)과 보고 창이
// 새 로그인 없이 사람의 세션 위에서 돈다 — 평소 Edge 와 포트 창이 같은 쿠키를 함께 써도 사람의 메일은 산다(SOURCES 「잰 것」).
// 평소 Edge 에는 아무것도 되쓰지 않고, 포트 창이 스스로 로그인하지 않는다.
//
// 부르는 꼴
//   const { lend } = require('./port_window.js');  const got = await lend();   // { port, launched } · 못 빌렸으면 { why }
//   node port_window.js                                                       // 파이썬 손(일일 보고)이 부른다
//     종료 0 — 표준 출력의 끝 줄이 포트 창의 포트 · 2 — 못 빌렸다(평소 쿠키가 안 선다 · Edge 가 없다 · 포트가 안 열렸다), 까닭은 표준 오류 한 줄 · 1 도구 고장
//
// 못 빌린 판의 포트 창은 그대로다 — 평소 쿠키를 못 읽는 PC 에서 포트 창이 제 로그인으로 산다면 그 세션을 덮지 않는다.
// 포트 · 프로필 — 세션 파일이 적어 둔 포트(edge_process.js 의 sessionPort · 화면 손의 Edge 줄과 같은 자) · 입구와 같은 프로필(PORT_PROFILE)
'use strict';
const { settings } = require('./ep_places.js');
const { version, findEdge, startEdge, waitPort, sessionPort } = require('./edge_process.js');
const { sessionPath, recordedPort } = require('./session_file.js');
const { PORT_PROFILE } = require('./ordinary_logon.js');
const LEND_APPS = ['domino'];        // 빌려 줄 만한가를 가르는 앱 — 메일이 서면 그 사람의 SSO 가 산다(문서함 넘김까지는 안 치른다)
const LENT = { OK: 0, TOOL: 1, NOT_LENT: 2 };

// 빌려 준다 — 포트 창이 떠 있고 그 쿠키로 메일이 서면 그대로 둔다(빌려 준 뒤 다시 부른 판 · 평소 쿠키를 다시 안 떠낸다). 아니면 평소 Edge 의
// 쿠키가 메일에 서는지 보고, 서면 포트 창(없으면 띄운다)에 넣는다. 내는 것: { port, launched, lent } · 못 빌렸으면 { why }(사람이 읽는 한 줄 —
// 포트 창은 그대로다). 도구 고장(CDP 가 오류로 답했다)은 던진다
async function lend(cfg = settings()) {
  // 받는 손을 늦게 싣는다 — 받는 손 · Edge 줄이 이 파일을 부르는 쪽이라 맨 위에서 실으면 서로를 반쯤 실린 채 받는다
  const { ordinaryStanding, jarStands, dropStaleEcm, fromCdp, toCdp } = require('./edge_session.js');
  const port = await sessionPort(cfg, recordedPort(sessionPath()));
  let answer = await version(port);
  if (answer && !answer.webSocketDebuggerUrl) return { why: `포트 ${port} 가 브라우저 자리를 안 낸다 — 빌리기 전의 길로 간다` };
  if (answer && await portStands(cfg, answer.webSocketDebuggerUrl, jarStands, fromCdp)) return { port, launched: false, lent: false };
  const got = await ordinaryStanding(cfg, LEND_APPS);
  if (!got.jar) return { why: `평소 Edge 의 로그인을 못 빌렸다 — ${got.why}` };
  let launched = false;
  if (!answer) {
    const exe = findEdge();
    if (!exe) return { why: 'Edge 를 못 찾았다' };
    startEdge(exe, PORT_PROFILE, port, { windowless: true });
    if (!await waitPort(port)) return { why: `포트 창을 띄웠는데 포트 ${port} 가 안 열린다 — 그 프로필의 Edge 가 포트 없이 떠 있거나 회사 정책이 막는다` };
    answer = await version(port);
    launched = true;
  }
  if (!answer || !answer.webSocketDebuggerUrl) return { why: `포트 ${port} 가 브라우저 자리를 안 낸다 — 빌리기 전의 길로 간다` };
  dropStaleEcm(cfg, got.jar);     // 사람의 Edge 에 남은 문서함 세션 쿠키는 서버가 버린 것일 수 있다 — 실으면 그 창의 SSO 넘김이 logout 으로 튕긴다
  await browserCall(answer.webSocketDebuggerUrl, 'Storage.setCookies', { cookies: got.jar.map(toCdp) });
  return { port, launched, lent: true };
}

// 포트 창의 쿠키로 메일이 서나 — 그 창이 바빠 쿠키를 못 내면 안 선 것으로 본다(빌려 주기로 간다)
async function portStands(cfg, wsUrl, jarStands, fromCdp) {
  let cookies;
  try { cookies = (await browserCall(wsUrl, 'Storage.getCookies')).cookies; } catch { return false; }
  return jarStands(cfg, cookies.map(fromCdp), LEND_APPS);
}

// 브라우저 자리에 부름 하나를 보내고 답의 result 를 낸다 — 한 번 묻고 닫는다. Edge 가 오류로 답하거나 · 시한 · 줄이 끊기면 던진다
const CALL_MS = 15000;
function browserCall(wsUrl, method, params = {}) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    const timer = setTimeout(() => end(() => reject(new Error(`${method}: ${CALL_MS / 1000} 초 안에 답이 없다`))), CALL_MS);
    function end(f) { clearTimeout(timer); try { ws.close(); } catch {} f(); }
    ws.onopen = () => ws.send(JSON.stringify({ id: 1, method, params }));
    ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id === 1) end(() => m.error ? reject(new Error(`${method}: ${m.error.message}`)) : resolve(m.result)); };
    ws.onerror = () => end(() => reject(new Error('포트 창의 디버깅 줄이 끊겼다')));
  });
}

if (require.main === module) {
  lend().then(got => {
    if (got.why) { console.error(got.why); process.exit(LENT.NOT_LENT); }
    console.log(!got.lent ? '포트 창의 세션이 산다 — 그대로 둔다' : got.launched ? '포트 창을 띄워 평소 Edge 의 로그인을 넣었다' : '포트 창에 평소 Edge 의 로그인을 넣었다');
    console.log(String(got.port));
    process.exit(LENT.OK);
  }, error => { console.error(error.message); process.exit(LENT.TOOL); });
}

module.exports = { lend };
