// 메일 · 게시판 · Teams 의 화면을 움직이는 코드가 Edge 와 말을 주고받는 길을 댄다 — Edge 의 답 하나를 몇 초 기다리나, 화면이 서기를 얼마 사이로 다시 보나, 못 붙었거나 탭이 멈췄을 때의 말, 일을 시작하기 전에 평소 로그인을 빌리나가 여기서
// 정해진다. 여기는 Edge 와 말을 주고받는 자리만 든다.
//
// 부르는 꼴 — 형제 스킬의 손이 상대 경로로 싣는다(스킬 홈에 나란히 깔린다)
//   const { sleep, waitFor, framesOf, edgeLine } = require('../../ep-login/scripts/edge_cdp.js');
//   const { devtools, connect } = edgeLine({fail: EXIT.FAIL, noEdge: EXIT.NO_EDGE});
//   const cdp = await connect((await devtools('/json/version')).webSocketDebuggerUrl);
//   await cdp.send('Page.enable', {}, sessionId);
//
// 내는 것
//   sleep(ms) · waitFor(seconds, probe) · framesOf(frameTree)
//   edgeLine({fail, noEdge, seconds, lend}) — 손 하나의 줄 {devtools, connect}. ``fail`` · ``noEdge`` 는 그 손의 종료 값이다(손마다 표가
//     달라 손이 준다). 여기서 던지는 오류는 Error 에 ``code`` 로 그 값을 단다 — 손의 끝이 그 값으로 끝난다.
//     ``lend`` 를 참으로 준 줄은 처음 묻기 전에 포트 창에 사람의 평소 Edge 로그인을 빌려 준다(port_window.js 의 lend — 포트 창이 없으면 띄운다).
//     연 창에 붙어 일하는 손(메일 편집 창 · 게시판 글쓰기 창)이 준다 — 못 빌렸으면 그 까닭을 표준 오류 한 줄로 내고 빌리기 전의 길대로 묻는다
//   - devtools(path) — 사내 세션이 사는 Edge 의 디버깅 포트(127.0.0.1)에 물은 /json/… 답(JSON). 못 받으면 noEdge — 사람에게 사내 창을
//     띄우는 손이 그 Edge 를 받는 한 자리다. noEdge 를 받은 손이 무엇을 하나는 그 함수의 머리말이 든다
//   - connect(wsUrl, openSeconds) — CDP 한 줄 {send, on, off, close}. 못 열거나 openSeconds(주면) 안에 안 열리면 noEdge. 진 답을
//     답으로 넘길 손은 send 의 거절을 제가 받는다
//     send(method, params, sessionId, limit) 는 답의 result 를 낸다. Edge 가 오류로 답하면 fail 「method: Edge 의 말」, ``limit`` 초
//     (안 주면 줄의 시한 ``seconds``, 그것도 안 주면 REPLY_SECONDS) 안에 답이 없으면 fail 「method: N 초 안에 답이 없다 — 그 탭이 멈췄다」
//     on(f) 는 답이 아닌 글(사건)마다 f(글) 을 부르고, off(f) 는 그 귀를 뗀다
//
// 포트 — 세션 파일(session_file.js 의 sessionPath: MAILBOX_COOKIES · places.json)이 적어 둔 Edge 의 포트를 edge_process.js 의 sessionPort 가
//   가린다. 적힌 것이 없거나 그 Edge 가 닫혔으면 회사 자리 값의 포트(ep_places.js 의 settings().port — EDGE_DEBUG_PORT 의 첫 것, 안 주면 입구가 여는 기본 포트)
// 필요한 것: Node 22 이상(내장 WebSocket · fetch). npm 꾸러미는 안 든다.
'use strict';

const { settings } = require('./ep_places.js');
const { sessionPort } = require('./edge_process.js');
const { sessionPath, recordedPort } = require('./session_file.js');
const POLL_MS = 250;               // 화면 · 답을 기다리며 다시 보는 눈금
const REPLY_SECONDS = 15;          // Edge 의 답 하나를 기다리는 시한 — 붙기 · 식 하나는 곧 답해 넉넉한 값이다

const sleep = ms => new Promise(r => setTimeout(r, ms));

// ``probe`` 가 참을 낼 때까지 POLL_MS 눈금으로 다시 본다 — 그 값을 내고, ``seconds`` 가 지나도록 안 서면 undefined. probe 가 던지면 그대로 나간다
async function waitFor(seconds, probe) {
  const until = Date.now() + seconds * 1000;
  for (;;) {
    const got = await probe();
    if (got) return got;
    if (Date.now() >= until) return undefined;
    await sleep(POLL_MS);
  }
}

// Page.getFrameTree 의 답(frameTree)을 프레임의 목록으로 편다 — 바깥 프레임이 먼저다
function framesOf(frameTree) {
  const out = [];
  const walk = n => { out.push(n.frame); (n.childFrames || []).forEach(walk); };
  walk(frameTree);
  return out;
}

function edgeLine({fail, noEdge, seconds = REPLY_SECONDS, lend = false}) {
  const stop = (code, message) => { const e = new Error(message); e.code = code; return e; };
  let port = null;                   // 이 줄이 묻는 포트(약속) — 처음 묻는 때 한 번 가리고 그 줄의 부름이 다 같이 쓴다
  const portOf = () => port || (port = lentFirst().then(() => sessionPort(settings(), recordedPort(sessionPath()))));
  // 빌려 주기는 줄 하나에 한 번이다 — 빌려 준 창의 포트를 그 뒤에 가린다(창을 띄웠으면 그 포트가 연다). 도구 고장은 그 손의 fail 이다
  async function lentFirst() {
    if (!lend) return;
    let got;
    try { got = await require('./port_window.js').lend(); } catch (error) { throw stop(fail, `평소 Edge 의 로그인을 포트 창에 못 넣었다 — ${error.message}`); }
    if (got.why) console.error(got.why);
  }

  // 사내 세션이 사는 Edge 에 /json/… 을 묻는 한 자리 — 그 Edge 의 포트(portOf)에 물어 답을 내고, 답이 없으면 noEdge 로 멈춘다.
  // 회사 SSO 는 로그인 하나만 살려, 세션 파일로 도는 손의 로그인은 받는 손이 세션을 거둔 그 Edge 에만 있다 — 사람에게 사내 창을 띄우는 손은
  // 다 여기 물어 그 Edge 에 연다. 다른 Edge(평소 Edge · 세션이 끊긴 포트 Edge)에 SSO 넘김 주소를 열면 손으로 치는 로그인 화면에 떨어진다.
  // noEdge 를 받은 손이 하는 일은 둘로 정해져 있다(그 값은 손이 준다):
  //   - 주소 하나만 띄우는 손(사람에게 주소를 띄우는 문 person_open.js — 결재 문서 창)은 평소 Edge 로 물러난다 — 창은 뜨고 로그인만 한 번 든다
  //   - 연 창에 붙어 일하는 손(메일 편집 창 · 게시판 글쓰기 창)은 그 손의 「Edge 없음」 종료로 멈춘다 — 물러나면 손이 붙을 창이 없다
  async function devtools(path) {
    const at = await portOf();
    try {
      return await (await fetch(`http://127.0.0.1:${at}${path}`)).json();
    } catch {
      throw stop(noEdge, `Edge 에 못 붙었다 — 127.0.0.1:${at} 에 디버깅 포트가 없다. 스킬 ep-login 으로 Edge 를 띄운다`);
    }
  }

  // CDP 한 줄 — 보내고 답을 기다린다. 사건은 on 으로 받고 off 로 그만 받는다. openSeconds 를 주면 그 안에 안 열린 줄은 닫고 noEdge 로 멈춘다
  function connect(wsUrl, openSeconds) {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(wsUrl);
      const opening = openSeconds && setTimeout(() => { try { ws.close(); } catch {} reject(stop(noEdge, 'Edge 의 디버깅 줄이 안 열렸다')); }, openSeconds * 1000);
      let id = 0;
      const wait = {}, handlers = [];
      const cdp = {
        // 답 하나에 시한을 둔다 — 멈춘 탭(남의 손이 잡은 탭 · 숨은 물음 상자)은 답을 영영 안 해, 시한 없이는 손이 통째로 선다.
        // 화면의 긴 일(주소록 묻기 · 저장)이 끝나야 답하는 부름은 부르는 쪽이 그 일의 시한을 ``limit`` 으로 준다
        send: (method, params = {}, sessionId, limit = seconds) => new Promise((ok, no) => {
          const i = ++id;
          const timer = setTimeout(() => { delete wait[i]; no(stop(fail, `${method}: ${limit} 초 안에 답이 없다 — 그 탭이 멈췄다`)); }, limit * 1000);
          wait[i] = m => { clearTimeout(timer); return m.error ? no(stop(fail, `${method}: ${m.error.message}`)) : ok(m.result); };
          ws.send(JSON.stringify(sessionId ? {id: i, method, params, sessionId} : {id: i, method, params}));
        }),
        on: f => handlers.push(f),
        off: f => { const i = handlers.indexOf(f); if (i >= 0) handlers.splice(i, 1); },
        close: () => ws.close(),
      };
      ws.onmessage = ev => {
        const m = JSON.parse(ev.data);
        if (m.id && wait[m.id]) { wait[m.id](m); delete wait[m.id]; return; }
        handlers.slice().forEach(f => f(m));   // 사본을 돈다 — 받는 귀가 도중에 저를 떼도(off) 그 사건이 다른 귀를 건너뛰지 않는다
      };
      ws.onopen = () => { clearTimeout(opening); resolve(cdp); };
      ws.onerror = () => { clearTimeout(opening); reject(stop(noEdge, 'Edge 의 디버깅 줄이 끊겼다')); };
    });
  }

  return {devtools, connect};
}

module.exports = { sleep, waitFor, framesOf, edgeLine };
