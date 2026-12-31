// 두고 쓰는 프로필의 Edge 를 접어 띄워 웹 Teams 한 화면을 열고, 받은 일을 그 화면에 돌린 뒤 Edge 를 닫는다 — 웹 Teams 를 다루는 손
// (teams_web.js · teams_web_meeting.js · teams_web_fix.js · teams_web_transcript.js · teams_web_options.js · teams_web_login.js · 스킬 company-teams-agent 의 agent_face_web.js)이 함께 쓰는 바탕이다. 사람의 Edge · 앞 창 · 키보드를 안 건드린다.
//
// 내주는 것: say(o) 표준 출력에 JSON 한 줄 · stopWith(why) 사람에게 할 말을 든 오류 · until(초, 물음) · openRoom(화면 함수) ·
//   ready(page, 초) 방 목록이 서기를 기다린다 — 계정 고르기 화면이면 하나뿐인 계정을 누른다 · unready(page, 말) 안 선 까닭의 오류 · press(page, 도우미 이름, 인자, 부를 이름) 진짜 마우스로 누른다 · sleep(밀리초) · session(초, helpers, work) 표준 입력의 일로 한 판을 돈다 · finish(돌림, 실패를 답으로)
// 화면에서 잰 것은 references/SOURCES.md 「지우기 — 웹 Teams」 가 든다.
'use strict';
const net = require('net');
const { execFileSync } = require('child_process');
const { sleep, waitFor, edgeLine } = require('../../ep-login/scripts/edge_cdp.js');
const { findEdge, version, waitPort, startEdge } = require('../../ep-login/scripts/edge_process.js');

const READY_SECONDS = 60;          // 로그인과 방 목록이 서기까지
const CLOSE_SECONDS = 5;
const ACCOUNT = '.table[data-test-id*="@"]';      // 계정 고르기 화면의 계정 칸
const LET_IN = '대화창에서 「웹 Teams 로그인 이어 줘」라고 하시면 로그인 창이 뜹니다';

const say = o => process.stdout.write(JSON.stringify(o) + '\n');
process.stdout.on('error', () => {});   // 부른 쪽이 먼저 끝나도 Edge 는 닫고 끝난다

const stopWith = why => Object.assign(new Error(why), { said: true });

// 화면이 바뀌는 사이에는 식이 깨질 수 있다 — 기다리는 물음만 그것을 「아직」으로 읽는다
const until = (seconds, probe) => waitFor(seconds, () => probe().catch(() => false));

// 방 목록에서 그 방 하나를 누른다 — 방 열쇠를 든 줄이 먼저, 없으면 이름만 든 칸이 있는 줄. 줄의 글에 이름이 섞인 것(단체방 제목 · 마지막 글)은
// 안 친다. 딱 하나로 안 가려지면 안 누르고 걸린 줄 수를 낸다
function openRoom(_, room, names, self) {
  const rows = [...document.querySelectorAll('[role="treeitem"]')].filter(e => !e.querySelector('[role="treeitem"]'));
  const tidy = s => (s || '').replace(/\s+/g, ' ').trim();
  const label = e => tidy(e.getAttribute('aria-label')) + ' ' + tidy(e.textContent);
  const titled = e => [e, ...e.querySelectorAll('*')].some(x => names.includes(tidy(x.textContent)));
  const keyed = rows.filter(e => e.outerHTML.includes(room));
  const named = rows.filter(e => self ? /\((나|You)\)/.test(label(e)) : titled(e));
  const hits = keyed.length ? keyed : named;
  if (hits.length !== 1) return hits.length;
  hits[0].click();
  return 1;
}

const freePort = () => new Promise((ok, no) => {
  const s = net.createServer();
  s.on('error', no);
  s.listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); });
});

// 창 하나에 웹 Teams 를 연다 — 화면 안에서 함수를 돌리는 손 · 다시 싣기 · 그 화면에 CDP 를 부르는 손을 낸다. shown 이면 사람이 볼 창이고, 아니면 접은 창이다
// run(f, ...args) 은 화면 안에서 f(helpers(), ...args) 로 부른다 — f 의 첫 인자는 helpers 다(openRoom 의 `_`). tile(계정 칸)은 어느 helpers 에나 든다
async function openPage(cdp, url, helpers, shown) {
  // ⚠ 처음부터 접어서 만든다 — 만든 뒤에 접거나 자리(left · top)를 함께 주면 보통 창이 사람 화면에 잠깐 선다. 숨긴 화면(hidden)은 그리기가 안 돌아 못 쓴다
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank', newWindow: true, ...(shown ? {} : { background: true, windowState: 'minimized' }) });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  await cdp.send('Page.enable', {}, sessionId);
  // 접은 창은 그리기가 멎어 넘기기 · 늦게 싣기가 안 돈다 — 화면에만 「보고 있다」로 알리고, 진짜 포커스는 안 옮긴다
  await cdp.send('Emulation.setFocusEmulationEnabled', { enabled: true }, sessionId);
  await cdp.send('Page.navigate', { url }, sessionId, READY_SECONDS);
  const tile = `() => [...document.querySelectorAll('${ACCOUNT}')].filter(e => e.getClientRects().length > 0)`;
  const evaluate = async expression => {
    const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, sessionId);
    if (r.exceptionDetails) throw new Error(`화면에서 식이 깨졌다: ${r.exceptionDetails.exception?.description || r.exceptionDetails.text}`);
    return r.result.value;
  };
  return {
    run: (f, ...args) => evaluate(`(${f})({ tile: ${tile}, ...(${helpers})() }, ...${JSON.stringify(args)})`),
    reload: () => cdp.send('Page.reload', {}, sessionId, READY_SECONDS),
    send: (method, params) => cdp.send(method, params, sessionId),
  };
}

// 지금 어느 화면에 있나 — login 은 웹 Teams 가 아닌 https 화면(회사 로그인)에 가 있나다
const where = page => page.run(() => ({ host: location.host, login: location.protocol === 'https:' && !location.host.startsWith('teams.') }))
  .catch(() => ({ host: '?', login: false }));

// 기다린 것이 안 선 까닭의 오류 — 로그인을 묻는 화면에 서 있으면 그 말이고(login 참), 아니면 said 다
async function unready(page, said) {
  const { host, login } = await where(page);
  return Object.assign(stopWith(login ? `웹 Teams 가 회사 로그인을 묻고 있습니다(${host}) — ${LET_IN}` : `${said}(지금 화면 ${host})`), { login });
}

// 방 목록이 설 때까지 기다린다. 계정을 고르라는 화면은 로그인이 끊긴 것이 아니다 — 계정이 하나면 눌러 들어가고, 여럿이면 어느 것인지 몰라 안 누른다
async function ready(page, seconds = READY_SECONDS) {
  let chosen = false;
  const stood = await until(seconds, async () => {
    const at = await page.run(h => ({ rooms: document.querySelectorAll('[role="treeitem"]').length, accounts: h.tile().length }));
    if (at.accounts === 1 && !chosen) { await press(page, 'tile', '', '계정 고르기 화면의 내 계정'); chosen = true; }
    return at.rooms;
  });
  if (!stood) throw await unready(page, `웹 Teams 의 방 목록이 ${seconds} 초 안에 안 섰다`);
}

// 화면 안에서 — 도우미 h[what](arg) 가 낸 것의 가운데. 하나가 아니거나 다른 것이 덮었으면 자리를 안 낸다
function aim(h, what, arg) {
  const hits = h[what](arg);
  if (hits.length !== 1) return { hits: hits.length };
  hits[0].scrollIntoView({ block: 'center', inline: 'center' });
  const r = hits[0].getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  return hits[0].contains(document.elementFromPoint(x, y)) ? { hits: 1, x, y } : { hits: 1 };
}

// 도우미의 what(arg) 이 낸 하나를 진짜 마우스로 누른다 — click() 에는 안 열리고 마우스 사건에만 열리는 것(일정 화면의 카드)이 있다. called 는 못 가렸을 때 사람에게
// 부를 이름, sure 는 자리를 가린 뒤 누르기 바로 앞에 부르는 함수다
async function press(page, what, arg, called, sure = () => {}) {
  const at = await page.run(aim, what, arg);
  if (at.hits !== 1) throw stopWith(`${called} 하나를 못 가렸다(${at.hits} 개)`);
  if (at.x === undefined) throw stopWith(`${called} 위를 다른 것이 덮고 있다`);
  const mouse = (type, more) => page.send('Input.dispatchMouseEvent', { type, x: at.x, y: at.y, ...more });
  sure();
  await mouse('mouseMoved');
  await mouse('mousePressed', { button: 'left', clickCount: 1 });
  await mouse('mouseReleased', { button: 'left', clickCount: 1 });
}

// 표준 입력의 일 하나로 한 판을 돈다 — Edge 를 띄워 화면을 열고 work(page, job) 의 답을 낸다. 화면이 열리면 {open: true} 를 낸다 — 그 줄이 없는 판은
// 아무것도 안 눌렀다. seconds(수 또는 일에서 셈하는 함수)를 넘기면
// 멈추고, 어느 쪽이든 Edge 를 닫는다. 일의 shown 이 참이면 사람이 볼 창으로 연다
async function session(seconds, helpers, work) {
  let raw = '';
  for await (const part of process.stdin.setEncoding('utf8')) raw += part;
  const job = JSON.parse(raw);
  const limit = typeof seconds === 'function' ? seconds(job) : seconds;
  const exe = findEdge();
  if (!exe) throw stopWith('이 PC 에서 Edge 를 못 찾았다');
  const port = await freePort();
  const pid = startEdge(exe, job.profile, port, { windowless: true });
  say({ edge: pid });
  let cdp;
  try {
    if (!await waitPort(port)) throw stopWith('띄운 Edge 가 답하지 않는다');
    cdp = await edgeLine({ fail: 1, noEdge: 1 }).connect((await version(port)).webSocketDebuggerUrl, READY_SECONDS);
    const late = sleep(limit * 1000).then(() => { throw stopWith(`${limit} 초 안에 안 끝났다`); });
    return await Promise.race([openPage(cdp, job.url, helpers, job.shown).then(page => { say({ open: true }); return work(page, job); }), late]);
  } finally {
    if (cdp) await cdp.send('Browser.close', {}, undefined, CLOSE_SECONDS).catch(() => {});
    if (!await waitFor(CLOSE_SECONDS, () => { try { process.kill(pid, 0); return false; } catch { return true; } })) {
      try { execFileSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch { /* 그 사이 닫혔다 */ }
    }
  }
}

// 한 판의 끝 — 실패도 답 한 줄로 바꿔 내고 끝낸다. 회사 로그인을 묻는 화면에 멈췄으면 그 줄의 login 이 참이다
const finish = (running, failed) => running.catch(e => ({ ...failed(e), login: !!e.login }))
  .then(out => { say(out); process.exitCode = 0; setTimeout(() => process.exit(0), 200); });

module.exports = { READY_SECONDS, say, stopWith, until, sleep, openRoom, ready, unready, press, session, finish };
