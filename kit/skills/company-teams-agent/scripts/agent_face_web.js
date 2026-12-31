// 웹 Teams 에서 에이전트 앱을 올려 방에 붙이고, 방에서 떼고, 깐 앱을 지운다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 화면을 안 건드린다.
// 부르는 쪽은 agent_face_web.py 하나다.
//
// 받는 것(표준 입력, JSON): url · profile · seconds(이 판의 시한) 는 부르는 쪽이 얹는다. 그 위에 할 일 하나
//   {do: "attach", zip 앱 꾸러미, name 에이전트 이름, rooms: [{conv, search 고르는 창의 검색말, row 고를 줄의 글, person 1:1 방인가, crowd 이름 없는 방의 사람들}]}
//   {do: "detach", name, rooms: [{conv, names 방을 알아볼 이름들}]}
//   {do: "uninstall", name}
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} · {open: true} · 방마다 {room, done: true | false | null, why} · 끝에 {end: true, why, unopened 방 목록이 안 서 아무것도 안 눌렀나}.
//   false 는 누르지 않았다, null 은 눌렀다 — 방에 붙었나 · 빠졌나는 부르는 쪽이 서버에 묻는다. 못 뗀 화면이면 marks 에 그 화면의 표지(data-tid)를 싣는다. 지우기는 room 대신
//   app 이름을 낸다
// 화면에서 잰 것과 안 잰 것은 references/SOURCES.md 「에이전트를 방에 붙이기 — 웹 Teams」 가 든다.
'use strict';
const { say, until, sleep, ready, openRoom, session, finish } = require('../../company-teams/scripts/teams_web_page.js');

const STEP_SECONDS = 20;           // 단추를 누른 뒤 다음 화면이 서기까지
const SEARCH_MS = 4000;            // 검색말을 넣고 줄이 바뀌기까지
const NO_HIT = 'zzqq';             // 앱 검색에 걸리는 것이 없어야 「스토어에서 검색」 단추가 선다

// ── 화면 안에서 도는 것 ─────────────────────────────────────────────────────

// 화면 안의 함수가 다 첫 인자로 받는 도우미
function helpers() {
  const seen = e => !!e && e.getClientRects().length > 0;
  const tidy = s => (s || '').replace(/\s+/g, ' ').trim();
  const all = sel => [...document.querySelectorAll(sel)].filter(seen);
  const tid = name => all(`[data-tid="${name}"]`);
  const press = name => { const b = tid(name); if (b.length !== 1) return false; b[0].click(); return true; };
  // React 가 받는 꼴로 칸에 글을 넣는다 — 값만 바꾸면 검색이 안 돈다
  const type = (input, text) => { input.focus(); input.select(); document.execCommand('insertText', false, text); };
  const dialog = () => all('[role="dialog"], [role="alertdialog"]').map(d => tidy(d.textContent).slice(0, 200)).pop() || '';
  const appSearch = () => all('input').find(i => i.placeholder === '앱 검색');
  return { seen, tidy, all, tid, press, type, dialog, appSearch };
}

// 켜질 때 · 지난 걸음에서 뜬 상자를 닫는다
function closeDialogs({ all }) {
  for (const b of all('[data-tid="close-dialog-btn"]')) b.click();
}

function pressStore({ all, tidy }) {
  const hits = all('button, a, [role="button"], [role="menuitem"]').filter(e => tidy(e.textContent) === '스토어에서 검색');
  if (hits.length !== 1) return false;
  hits[0].click();
  return true;
}

// 올린 뒤 선 화면 — 고르는 창 · 추가 단추 · 그 밖의 상자 글
function afterUpload({ tid, dialog }) {
  if (tid('contextless-config-picker-search-input').length) return { picker: true };
  if (tid('install-app-btn').length) return { install: true };
  return { said: dialog() };
}

// 고르는 창에서 글이 row 와 같은 줄 하나를 고른다 — 걸린 줄 수를 낸다. 사람의 줄은 온 이름 뒤에 직함 · 부서가 이어 설 수 있어, 같은 줄이 없으면 그 이름으로 시작하는 줄을 본다.
// 이름 뒤가 쉼표면 여러 사람의 방이다
// 이름 없는 방은 사람들의 이름이 줄지어 선다 — 줄의 이름이 저마다 그 방의 다른 사람이고 수까지 맞을 때만 그 방이다. 넘친 사람은 「+2」 · 「외 2명」 으로 선다
function pickRow({ all, tidy }, row, person, crowd) {
  const lines = all('[role="dialog"] li');
  const isCrowd = text => {
    const more = text.match(/[,\s]*(?:\+|외\s*)(\d+)\s*명?$/), left = [...crowd];
    const names = (more ? text.slice(0, more.index) : text).split(/\s*[,·]\s*/).filter(Boolean);
    const known = names.every(n => { const at = left.findIndex(x => x === n || x.split('(')[0].trim() === n.split('(')[0].trim()); return at >= 0 && left.splice(at, 1); });
    return known && names.length > 0 && left.length === (more ? Number(more[1]) : 0);
  };
  const same = lines.filter(l => crowd ? isCrowd(tidy(l.textContent)) : tidy(l.textContent) === row);
  const hits = same.length || !person ? same : lines.filter(l => tidy(l.textContent).startsWith(row) && !/^\s*[,·]/.test(tidy(l.textContent).slice(row.length)));
  if (hits.length === 1) (hits[0].querySelector('input') || hits[0]).click();
  return hits.length;
}

// 방의 참여자를 편다 — 머리의 참여자 단추, 없으면 「채팅 정보」 칸의 에이전트 탭. 에이전트의 줄을 볼 자리가 섰으면 참
function openBots({ all, tid, tidy }) {
  const head = [...tid('chat-header-participant-list'), ...tid('chat-header-participant-count')];      // Teams 판마다 머리 단추의 표지가 다르다
  if (head.length === 1) { head[0].click(); return true; }
  const tab = all('[role="tab"]').filter(e => tidy(e.textContent + ' ' + (e.getAttribute('aria-label') || '')).includes('에이전트 및 봇'));
  if (tab.length === 1) { tab[0].click(); return true; }
  const info = tid('chat-info-pane-button');
  if (info.length === 1 && !tab.length && !window.infoAsked) { window.infoAsked = true; info[0].click(); }      // 다시 누르면 칸이 닫힌다
  return false;
}

// 에이전트의 줄마다 「제거」 단추 — 그 이름으로 시작하는 줄 안의 것만 본다. 하나고 click 이면 누른다. {줄 수, 단추 수}
function pressRemove({ all, tidy }, name, click) {
  const lines = all('[role="menuitem"], [role="listitem"], [role="treeitem"], [role="option"], [role="row"], li').filter((e, _, among) => !among.some(x => x !== e && e.contains(x)));
  const rows = lines.filter(e => tidy(e.textContent).startsWith(name));
  // 줄 안의 단추는 줄을 가리켜야 서는 판이 있다
  for (const row of rows) for (const kind of ['pointerover', 'mouseover', 'mouseenter']) row.dispatchEvent(new MouseEvent(kind, { bubbles: true }));
  // 단추가 줄 곁에 서는 판이 있다. ⚠ 다른 줄까지 드는 데로는 안 올라간다 — 거기의 단추는 다른 사람을 방에서 뺀다
  const own = box => {
    const known = [...box.querySelectorAll('[data-tid="chat-header-remove-user-button"]')];
    return known.length ? known : [...box.querySelectorAll('button, [role="button"]')].filter(e => /제거/.test(tidy(e.textContent) + tidy(e.getAttribute('aria-label')) + tidy(e.title)));
  };
  const near = box => {
    while (!own(box).length && box.parentElement && lines.filter(e => box.parentElement.contains(e)).length === 1) box = box.parentElement;
    return own(box);
  };
  const buttons = [...new Set(rows.flatMap(near))];      // 방 목록에 선 에이전트와의 1:1 방도 이름은 같다 — 단추가 있는 줄이 참여자다
  if (buttons.length === 1 && click) buttons[0].click();
  return { rows: rows.length, buttons: buttons.length };
}

// 못 간 화면에 선 것의 표지 — 사람의 이름 · 글은 안 든다
function marks({ all }) {
  return [...new Set(all('[data-tid]').map(e => e.getAttribute('data-tid')).filter(t => /^[a-z-]+$/.test(t) && /chat-info|participant|member|roster|people|bot|agent|remove|user/.test(t)))].slice(0, 40).join(' ');
}

// 앱 칸에서 이름이 같은 앱 하나에 오른쪽 단추 메뉴를 연다 — 걸린 수를 낸다
function appMenu({ tidy }, name) {
  const items = [...document.querySelectorAll('[data-tid^="flyout-draggable-"]')].filter(e => tidy(e.textContent) === name);
  if (items.length !== 1) return items.length;
  const t = items[0].querySelector('button, [role="button"], [tabindex]') || items[0];
  const r = t.getBoundingClientRect();
  t.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: r.x + 10, clientY: r.y + 10 }));
  return 1;
}

function pressMenu({ all, tidy }, text) {
  const hits = all('[role="menu"] [role="menuitem"]').filter(e => tidy(e.textContent) === text);
  if (hits.length !== 1) return false;
  hits[0].click();
  return true;
}

// ── 한 판 ───────────────────────────────────────────────────────────────────

const step = (page, f, ...args) => until(STEP_SECONDS, () => page.run(f, ...args));

// 다음 방은 새로 연 화면에서 시작한다 — 지난 방의 상자 · 고르는 창이 남지 않는다
async function fresh(page, first) {
  if (!first) await page.reload();
  await ready(page);
  await sleep(SEARCH_MS);
  await page.run(closeDialogs);
}

// 앱 꾸러미를 올려 고르는 창까지 간다 — 서면 '' , 아니면 못 간 까닭
async function upload(page, zip) {
  // 안 걸릴 말로 찾아야 「스토어에서 검색」 단추가 선다
  if (!await page.run(({ appSearch }) => !!appSearch())) await page.run(({ press }) => press('appbar-flyout-button'));
  const typed = await step(page, ({ appSearch, type }, word) => {
    const i = appSearch();
    if (!i) return false;
    type(i, word);
    return true;
  }, NO_HIT);
  if (!typed) return '앱 칸의 검색을 못 열었다';
  await sleep(SEARCH_MS);
  if (!await step(page, pressStore)) return '「스토어에서 검색」 단추가 없다';
  if (!await step(page, ({ press }) => press('store-reflow-manage-apps-button'))) return '「앱 관리」 단추가 없다';
  // 「앱 업로드」 는 앱 관리 화면에 바로 선 단추이거나, 더보기 메뉴 안의 줄이다 — Teams 판마다 다르다
  const uploadAt = await step(page, ({ press }) => press('manage-apps-upload-an-app') ? 'button' : press('manage-apps-overflow-menu') ? 'menu' : '');
  if (!uploadAt) return '앱 관리에 「앱 업로드」 단추도 더보기 단추도 없다';
  if (uploadAt === 'menu' && !await step(page, ({ press }) => press('publish-an-app'))) return '「앱 업로드」 메뉴가 없다';
  if (uploadAt === 'button') await page.run(({ press }) => press('publish-an-app'));      // 단추가 메뉴를 펴는 판이면 그 줄을 누른다
  const { root } = await page.send('DOM.getDocument', { depth: -1, pierce: true });
  let input = 0;
  await until(STEP_SECONDS, async () => (input = (await page.send('DOM.querySelector', { nodeId: root.nodeId, selector: 'input[type="file"][accept=".zip"]' })).nodeId));
  if (!input) return '앱 꾸러미를 받는 칸이 없다';
  await page.send('DOM.setFileInputFiles', { files: [zip], nodeId: input });
  let shown = {};
  await until(STEP_SECONDS, async () => { shown = await page.run(afterUpload); return shown.picker || shown.install; });
  if (shown.install && !await step(page, ({ press }) => press('install-app-btn'))) return '「추가」 단추를 못 눌렀다';
  if (!shown.picker && !shown.install) return `올린 뒤 고르는 창이 안 섰다${shown.said ? ` — ${shown.said}` : ''}`;
  return await step(page, ({ tid }) => tid('contextless-config-picker-search-input').length) ? '' : '방을 고르는 창이 안 섰다';
}

// 그 방을 열고 참여자를 편다 — 서면 '' , 아니면 못 간 까닭
async function openMembers(page, room) {
  let hits = 0;
  await until(STEP_SECONDS, async () => (hits = await page.run(openRoom, room.conv, room.names, false)) === 1);
  if (hits !== 1) return hits ? '방 목록에서 그 이름의 방이 여럿이라 못 가렸다' : '웹 Teams 의 방 목록에서 그 방을 못 찾았다';
  return await step(page, openBots) ? '' : '방의 참여자를 못 폈다';
}

async function attachOne(page, job, room) {
  const why = await upload(page, job.zip);
  if (why) return { done: false, why };
  if (!await page.run(({ tid, type }, word) => { const i = tid('contextless-config-picker-search-input')[0]; if (!i) return false; type(i, word); return true; }, room.search)) return { done: false, why: '고르는 창의 검색칸이 없다' };
  await sleep(SEARCH_MS);
  const hits = await page.run(pickRow, room.row, !!room.person, room.crowd || null);
  if (hits !== 1) return { done: false, why: hits ? `고르는 창에 「${room.row}」 줄이 ${hits} 개라 못 가렸다` : `고르는 창에 「${room.row}」 줄이 없다` };
  if (!await step(page, ({ press }) => press('go'))) return { done: false, why: '「이동」 단추를 못 눌렀다' };
  await sleep(SEARCH_MS);            // 누른 것이 서버에 가기 전에 다시 싣지 않는다
  return { done: null, why: '「이동」 을 눌렀지만 그 방에 에이전트가 선 것을 못 봤다 — Teams 에서 그 방의 참여자를 본다' };
}

async function detachOne(page, job, room) {
  const lost = await openMembers(page, room);
  if (lost) return { done: false, why: lost, marks: await page.run(marks) };
  let got = { rows: 0, buttons: 0 };
  await until(STEP_SECONDS, async () => (got = await page.run(pressRemove, job.name, false)).buttons === 1);
  if (got.buttons !== 1) return { done: false, why: got.rows ? `에이전트의 줄에서 「제거」 단추를 못 가렸다(단추 ${got.buttons} 개)` : `참여자에 「${job.name}」 으로 시작하는 줄이 없다`, marks: await page.run(marks) };
  if ((await page.run(pressRemove, job.name, true)).buttons !== 1) return { done: false, why: '에이전트의 줄이 그 사이 바뀌었다' };
  if (!await step(page, ({ press }) => press('remove-user-confirm-btn'))) return { done: null, why: '「제거」 확인 단추를 못 눌렀다', marks: await page.run(marks) };
  await sleep(SEARCH_MS);
  return { done: null, why: '「제거」 를 눌렀지만 그 방에서 빠진 것을 못 봤다' };
}

async function uninstall(page, job) {
  if (!await step(page, ({ press }) => press('appbar-flyout-button'))) return { done: false, why: '앱 칸을 못 열었다' };
  if (!await until(STEP_SECONDS, () => page.run(() => document.querySelectorAll('[data-tid^="flyout-draggable-"]').length))) return { done: false, why: '앱 칸의 앱 목록이 안 섰다' };
  const hits = await page.run(appMenu, job.name);
  if (hits === 0) return { done: true, why: '깐 앱에 그 이름이 없다' };
  if (hits !== 1) return { done: false, why: `깐 앱에 「${job.name}」 이 ${hits} 개라 못 가렸다` };
  if (!await step(page, pressMenu, '제거')) return { done: false, why: '앱 메뉴에 「제거」 가 없다' };
  if (!await step(page, ({ press }) => press('manage-apps-uninstall-confirm-button'))) return { done: false, why: '「제거」 확인 단추를 못 눌렀다' };
  return await until(STEP_SECONDS, () => page.run(({ tidy }, name) =>
    ![...document.querySelectorAll('[data-tid^="flyout-draggable-"]')].some(e => tidy(e.textContent) === name), job.name))
    ? { done: true, why: '지웠다 — 앱 칸에서 빠진 것을 봤다' }
    : { done: null, why: '「제거」 를 눌렀지만 앱 칸에서 빠진 것을 못 봤다' };
}

async function work(page, job) {
  if (job.do === 'uninstall') {
    await fresh(page, true);
    say({ app: job.name, ...await uninstall(page, job) });
    return { end: true, why: '' };
  }
  const one = job.do === 'attach' ? attachOne : detachOne;
  for (const [i, room] of job.rooms.entries()) {
    const shut = await fresh(page, i === 0).then(() => null, e => e);
    if (shut && i === 0) return { end: true, why: shut.message, unopened: !shut.login, login: !!shut.login };      // 로그인이 끊긴 것은 다시 해도 같다
    if (shut) throw shut;
    say({ room: room.conv, ...await one(page, job, room).catch(e => ({ done: null, why: `그 방을 다루다 멈췄다 — ${e.message}` })) });
  }
  return { end: true, why: '' };
}

finish(session(job => job.seconds, helpers, work), e => ({ end: true, why: e.message }));
