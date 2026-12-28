// 웹 Teams 에서 내가 보낸 글 하나를 지운다 — 두고 쓰는 프로필의 Edge 를 접어 띄워, 사람의 Edge · 앞 창 · 키보드를 안 건드린다. 부르는 쪽은
// teams_web.py 하나다(확인 열쇠는 company_teams.py 가 앞에서 잰다).
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · profile 두고 쓰는 프로필 폴더 · room 방 열쇠 · names 그 방을 알아볼 이름들 · self 나에게 채팅인가 ·
//   id 지울 글 · text 그 글의 글자
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} 띄운 Edge · {step: "clicking"} 삭제를 누르기 직전 ·
//   끝에 {deleted: true | false | null, why}. false 는 삭제를 안 눌렀다, null 은 눌렀는데 지워진 것을 못 봤다
// ⚠ 웹 Teams 는 켜질 때 최근 방 하나를 스스로 연다 — 그 방의 새 글이 읽음으로 바뀔 수 있다
// 화면에서 잰 것과 안 잰 것은 references/SOURCES.md 「지우기」 가 든다.
'use strict';
const { READY_SECONDS, say, stopWith, until, sleep, openRoom, ready, session, finish } = require('./teams_web_page.js');

const TOTAL_SECONDS = 210;         // 한 판의 위 — teams_web.py 의 시한보다 짧아 Edge 를 제 손으로 닫고 끝난다
const ROOM_SECONDS = 15;           // 방을 누른 뒤 그 방의 글이 서기까지
const MENU_SECONDS = 5;
const GONE_SECONDS = 15;           // 누른 뒤 화면에서 글이 사라지기까지
const SCROLLS = 40;                // 옛 글을 찾아 위로 넘기는 위
const SCROLL_MS = 800;

let clicked = false;

// ── 화면 안에서 도는 것 ─────────────────────────────────────────────────────

// 화면 안의 함수가 다 첫 인자로 받는 도우미. 글은 글자와 숫자만 견준다 — 빈칸 · 이모지 · 기호는 캐시와 화면이 달리 적는다
function helpers() {
  const bare = s => (s || '').normalize('NFC').replace(/[^\p{L}\p{N}]/gu, '');
  const seen = e => !!e && e.getClientRects().length > 0;
  const mids = () => [...document.querySelectorAll('[data-mid]')].map(e => e.getAttribute('data-mid')).filter(x => /^\d+$/.test(x));
  const target = id => [...document.querySelectorAll(`[data-mid="${id}"]`)];
  const holds = (id, text) => target(id).some(e => bare(e.textContent).includes(bare(text)));
  const deletes = () => [...document.querySelectorAll('[data-tid="message-actions-delete"]')].filter(seen);
  return { bare, seen, mids, target, holds, deletes };
}

// 글 목록을 한 화면 위로 넘긴다 — 넘길 칸이 없으면 false
function scrollUp() {
  let e = document.querySelector('[data-mid]');
  while (e && !(e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement;
  if (!e) return false;
  e.scrollTop -= e.clientHeight * 0.8;
  return true;
}

// 그 글의 메뉴를 연다
function openMenu({ target }, id) {
  const e = target(id)[0];
  e.scrollIntoView({ block: 'center' });
  const r = e.getBoundingClientRect();
  e.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: r.left + 5, clientY: r.top + 5 }));
}

// 그 글이 아직 보인 그대로인지 다시 보고 같은 걸음에 삭제를 누른다
function pressDelete({ target, holds, deletes }, id, text) {
  const items = deletes();
  if (items.length !== 1 || target(id).length !== 1 || !holds(id, text)) return false;
  items[0].click();
  return true;
}

// 누른 뒤 뜬 확인 상자 — 「삭제」 단추가 하나뿐일 때만 누르고 상자의 글을 낸다. 없으면 ''
function confirmBox({ seen }) {
  for (const box of [...document.querySelectorAll('[role="dialog"], [role="alertdialog"]')].filter(seen)) {
    const yes = [...box.querySelectorAll('button')].filter(b => seen(b) && /^(삭제|Delete)$/.test(b.textContent.trim()));
    if (yes.length === 1) { const said = box.textContent.trim().slice(0, 200); yes[0].click(); return said; }
  }
  return '';
}

// ── 한 판 ───────────────────────────────────────────────────────────────────

// 그 방을 열고 그 글이 보이는 데까지 올라간다 — 글이 섰으면 true
async function reach(page, job) {
  const has = () => page.run(({ target }, id) => target(id).length > 0, job.id);
  await ready(page);
  // 켜질 때 스스로 여는 방의 글이 선 뒤에 고른다 — 앞서면 늦게 선 그 글을 누른 방의 글로 읽는다
  await until(ROOM_SECONDS, () => page.run(({ mids }) => mids().length > 0));
  const before = await page.run(({ mids }) => mids());
  let hits = 0;
  await until(ROOM_SECONDS, async () => await has() || (hits = await page.run(openRoom, job.room, job.names, job.self)) === 1);
  if (await has()) return true;
  if (hits !== 1) throw stopWith(hits ? '방 목록에서 그 이름의 방이 여럿이라 못 가렸다' : '웹 Teams 의 방 목록에서 그 방을 못 찾았다');
  await until(ROOM_SECONDS, async () => await has() || page.run(({ mids }, old) => { const now = mids(); return now.length > 0 && !now.some(x => old.includes(x)); }, before));
  // 그 글보다 옛 글까지 와서도 두 번 내리 안 보이면 없는 글이다
  for (let i = 0, passed = 0; i < SCROLLS && passed < 2 && !await has(); i++) {
    passed = await page.run(({ mids }, id) => { const now = mids().map(Number); return now.length > 0 && Math.min(...now) < Number(id); }, job.id) ? passed + 1 : 0;
    if (!passed && !await page.run(scrollUp)) break;
    await sleep(SCROLL_MS);
  }
  return !!await until(1, has);
}

async function remove(page, job) {
  if (!await page.run(({ bare }, text) => bare(text).length, job.text)) throw stopWith('글자가 없는 글(그림 · 이모지)이라 화면의 글과 맞춰 볼 수 없다');
  if (!await reach(page, job)) throw stopWith('그 방 화면에서 그 글을 못 찾았다');
  if (await page.run(({ target, holds }, id, text) => target(id).length !== 1 || !holds(id, text), job.id, job.text)) throw stopWith('화면의 그 글이 보여 준 글과 다르다');
  const beside = await page.run(({ mids }, id) => {   // 바로 앞 · 바로 뒤 글 — 지운 뒤 그 사이가 비었나를 보는 자리
    const now = mids().map(Number), me = Number(id);
    return [Math.max(...now.filter(x => x < me)), Math.min(...now.filter(x => x > me))].filter(Number.isFinite).map(String);
  }, job.id);
  await page.run(openMenu, job.id);
  if (!await until(MENU_SECONDS, () => page.run(({ deletes }) => deletes().length))) throw stopWith('그 글의 메뉴에 삭제가 없다');
  clicked = true;
  say({ step: 'clicking' });
  if (!await page.run(pressDelete, job.id, job.text)) { clicked = false; throw stopWith('누르기 직전에 화면이 바뀌었다'); }

  let box = '';
  await until(GONE_SECONDS, async () => {
    box = box || await page.run(confirmBox);
    return page.run(({ holds }, id, text) => !holds(id, text), job.id, job.text);
  });
  // 화면이 먼저 지워 보이고 서버가 거절할 수 있다 — 새로 연 화면에서 다시 본다
  await page.run(() => { window.beforeReload = true; });
  await page.reload();
  await until(READY_SECONDS, () => page.run(() => !window.beforeReload));   // 옛 화면이 갈린 뒤에 본다
  await reach(page, job);
  const after = await page.run(({ holds, target, mids }, id, text, beside) => ({
    there: holds(id, text), room: target(id).length > 0 || (beside.length > 0 && beside.every(x => mids().includes(x))) }), job.id, job.text, beside);
  const asked = box ? ` · 확인 상자: ${box}` : '';
  if (after.there) return { deleted: null, why: `삭제를 눌렀지만 새로 연 화면에 글이 아직 있다${asked}` };
  if (!after.room) return { deleted: null, why: `삭제를 눌렀지만 새로 연 화면에서 그 자리를 못 봤다${asked}` };
  return { deleted: true, why: `지웠다 — 새로 연 화면에서 그 글이 없어진 것을 봤다${asked}` };
}

finish(session(TOTAL_SECONDS, helpers, remove),
  e => ({ deleted: clicked ? null : false, why: clicked ? `삭제를 누른 뒤 멈췄다 — ${e.message}` : `안 지웠다 — ${e.message}` }));
