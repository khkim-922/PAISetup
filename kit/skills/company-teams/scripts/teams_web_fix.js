// 웹 Teams 의 일정 화면에서 내가 보낸 회의 한 건을 찾아 편집 양식을 읽고, 사람이 본 판과 같을 때만 취소하거나 시각 · 제목을 고친다 — 두고 쓰는
// 프로필의 Edge 를 접어 띄워 사람의 Edge · 앞 창 · 키보드를 안 건드린다. 부르는 쪽은 teams_web.py 의 fix_meeting 하나다(사람에게 할 말과 확인
// 열쇠는 스킬 company-calendar 의 teams_change 가 짓는다).
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · profile 두고 쓰는 프로필 폴더 ·
//   it {title, day 「2026-12-31」, card 카드 이름의 앞머리, times [시작 날, 시작 시각, 끝 날, 끝 시각] 양식이 적는 꼴} 가리킨 회의 ·
//   act list 주마다의 카드를 읽기만(it 대신 days — 볼 주마다 그 주의 하루) · look 편집 양식까지 열어 읽기만 · peek 미리 보기의 참가 링크만(남이 연 회의도 된다 — mark 가 없다) · cancel · change · mark 사람이 본 판의 표(읽기 답의 mark) · note 취소 메모 · to 고친 뒤의 it
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} · {open: true} · {step: "clicking"} 못 되돌리는 단추를 누르기 직전 · 끝에 {state, …} —
//   listed(cards 카드마다 label · when · title · day) 주를 읽었다 · seen(meeting · mark) 읽었다 · moved(meeting · mark) 본 판과 달라 안 눌렀다 · none · many(near 그날의 카드) · not_mine ·
//   done(landed 일정에서 다시 봤나 · why) 눌렀고 창이 닫혔다 · stopped(why) 안 눌렀다 · unsure(why) 눌렀는데 됐는지 모른다
//   meeting {people 참석자마다 이름표의 첫 줄 · repeat · tail 카드 이름의 뒷부분 · links 양식의 설명에 든 참가 링크들 — 방 열쇠는 teams_web.py 가 뽑는다}. peek 의 meeting 은 links 뿐이다
// ⚠ 양식에 값을 넣어도 단추를 안 누르고 Edge 를 닫으면 일정은 그대로다
// 화면에서 잰 것과 안 잰 것은 스킬 company-calendar 의 references/SOURCES.md 「보낸 Teams 회의 고치기 · 취소」 가 든다.
'use strict';
const { createHash } = require('crypto');
const { READY_SECONDS, say, stopWith, until, sleep, ready, press, session, finish } = require('./teams_web_page.js');

const TOTAL_SECONDS = 210;         // 한 판의 위 — teams_web.py 의 시한보다 짧아 Edge 를 제 손으로 닫고 끝난다
const CARDS_SECONDS = 8;           // 주를 연 뒤 그 주의 카드가 서기까지 — 다 지나도 없으면 빈 주다
const WEEK_MS = 1500;              // 주를 넘긴 뒤 그 주의 카드로 갈리기까지
const TURNS = 3;                   // 가리킨 주로 다시 넘겨 보는 위
const PEEK_SECONDS = 10;           // 카드를 누른 뒤 미리 보기가 서기까지
const FORM_SECONDS = 30;           // 「편집」을 누른 뒤 양식이 서기까지
const SETTLE_MS = 4000;            // 양식이 선 뒤 칸이 다 채워지기까지
const LINK_SECONDS = 5;            // 양식의 설명 · 미리 보기에 참가 링크가 서기까지 — 다 지나도 없으면 없는 회의다
const FIELD_SECONDS = 5;           // 칸에 넣은 값이 서기까지
const BOX_SECONDS = 10;            // 취소 확인 창이 뜨기까지
const GONE_SECONDS = 20;           // 누른 뒤 창이 닫히기까지
const LAND_SECONDS = 20;           // 바꾼 것이 일정 화면에 서기까지

let clicked = false;

// ── 화면 안에서 도는 것 ─────────────────────────────────────────────────────

// 화면 안의 함수가 다 첫 인자로 받는 도우미. 찾는 것마다 배열을 낸다 — 하나일 때만 누른다
function helpers() {
  const tidy = s => (s || '').replace(/\s+/g, ' ').trim();
  const seen = e => !!e && e.getClientRects().length > 0;
  const all = (at, css) => [...at.querySelectorAll(css)].filter(seen);
  const named = (at, text) => all(at, 'button').filter(b => tidy(b.textContent) === text);
  const tid = name => all(document, `[data-tid="${name}"]`);
  const cards = () => all(document, 'div[data-testid="calendar-in-day-event-card"]');
  const card = head => cards().filter(e => tidy(e.getAttribute('aria-label')).startsWith(head));
  const boxes = () => all(document, '[role="dialog"], [role="alertdialog"]');
  const peek = title => boxes().filter(b => tidy(b.innerText).includes(title));
  const edit = title => peek(title).flatMap(b => named(b, '편집'));
  // 양식의 다섯 칸 — 제목 · 시작 날 · 시작 시각 · 끝 날 · 끝 시각
  const fields = () => ['input[placeholder="제목 추가"]', ...['시작 날짜', '시작 시간', '종료 날짜', '종료 시간'].map(n => `input[aria-label="${n}"]`)]
    .map(css => document.querySelector(css));
  const cancelBox = () => boxes().filter(b => tidy(b.innerText).includes('모임을 취소하시겠습니까?') && named(b, '모임 취소').length === 1);
  // 참석자의 이름표 — 장소의 이름표는 aria-haspopup 이 false 고, 응답 추적 창에는 주최자와 같은 참석자가 또 선다. 이름 뒤에는 그 시각의 가용성이 늦게 붙는다
  const people = () => all(document, '[data-tid="CalendarPersonaPill"][aria-haspopup="dialog"]').filter(e => !e.closest('[data-tid="calv2-sf-tracking-view"]'))
    .map(e => tidy(e.innerText.trim().split('\n')[0]));
  const links = () => [...document.querySelectorAll('[data-tid="ckeditor"] a[href]')].map(a => a.href).filter(l => /meetup-join/i.test(l));
  // 미리 보기는 짧은 참가 링크를 단추의 글로 적는다(a 가 아니다)
  const peekLinks = title => peek(title).flatMap(b => tidy(b.innerText).match(/teams\.microsoft\.com\/meet\/\d+\?p=[\w-]+/g) || []).map(l => `https://${l}`);
  return { tidy, named, tid, cards, card, boxes, peek, edit, fields, people, links, peekLinks, cancelBox };
}

// 지금 화면의 카드 — title 칸의 첫 줄이 「2026년 12월 31일 목요일 오후 2:00 - 오후 2:30」, 그 뒤가 제목이다
function shownCards({ tidy, cards }) {
  return cards().map(e => {
    const [when, ...title] = (e.getAttribute('title') || '').split('\n');
    const d = /(\d+)년 (\d+)월 (\d+)일/.exec(when);
    return { label: tidy(e.getAttribute('aria-label')), when: tidy(when), title: tidy(title.join(' ')),
             day: d ? `${d[1]}-${d[2].padStart(2, '0')}-${d[3].padStart(2, '0')}` : '' };
  });
}

// 양식에 선 값 — 칸이 덜 섰으면 null
function readForm({ tidy, fields, people, tid }) {
  const values = fields().map(e => e && tidy(e.value));
  if (values.some(v => !v)) return null;
  const again = tid('calv2-sf-recurrence')[0];
  return { title: values[0], times: values.slice(1), people: people(),
           repeat: again ? tidy(again.innerText || again.value || again.getAttribute('aria-label')) : '', cancels: tid('calv2-sf-cancel-event').length === 1 };
}

function focusField({ fields }, i) {
  const e = fields()[i];
  e.focus();
  e.select();
  return document.activeElement === e;
}

function focusNote({ cancelBox }) {
  const e = cancelBox()[0].querySelector('textarea');
  if (e) e.focus();
  return !!e && document.activeElement === e;
}

// 확인 창이 하나이고 메모가 그대로일 때만 같은 걸음에 「모임 취소」를 누른다 — 머리의 같은 글 단추를 안 누르게 창 안에서만 찾는다
function pressCancel({ named, cancelBox }, note) {
  const box = cancelBox();
  if (box.length !== 1 || (note && box[0].querySelector('textarea').value !== note)) return false;
  named(box[0], '모임 취소')[0].click();
  return true;
}

function pressUpdate({ tid }) {
  const b = tid('calv2-sf-send-updates');
  if (b.length !== 1 || b[0].disabled || b[0].getAttribute('aria-disabled') === 'true') return false;
  b[0].click();
  return true;
}

// ── 움직임 ──────────────────────────────────────────────────────────────────

const DAY_MS = 86400000;
const mondayOf = day => { const t = Date.parse(`${day}T00:00:00Z`); return t - (new Date(t).getUTCDay() + 6) % 7 * DAY_MS; };
const today = () => { const n = new Date(); return new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())).toISOString().slice(0, 10); };

// 그 날이 든 주를 연다 — 어느 주가 서 있나는 카드의 날이 대고, 카드가 없는 주만 넘긴 수로 셈한다
async function openWeek(page, day, from) {
  let at = mondayOf(from), old = [];
  for (let turn = 0; ; turn++) {
    let now = [];
    await until(CARDS_SECONDS, async () => { now = await page.run(shownCards); return now.length > 0 && (!turn || now.some(c => !old.includes(c.label))); });
    if (turn) { await sleep(WEEK_MS); now = await page.run(shownCards); }   // 지나온 주의 카드가 잠깐 서는 틈을 넘긴다
    const days = now.map(c => c.day).filter(Boolean).sort();
    if (days.length) at = mondayOf(days[days.length - 1]);
    const weeks = (mondayOf(day) - at) / (7 * DAY_MS);
    if (!weeks) return;
    if (turn >= TURNS) throw stopWith('일정 화면에서 그 날이 든 주로 못 넘어갔다');
    old = now.map(c => c.label);
    for (let i = 0; i < Math.abs(weeks); i++) {
      await press(page, 'tid', weeks > 0 ? 'calendar-goto-nextweek-button' : 'calendar-goto-previousweek-button', '주 넘기는 단추');
      await sleep(300);
    }
    at = mondayOf(day);
  }
}

// 가리킨 회의의 카드를 눌러 미리 보기를 연다 — 눌렀으면 {week 그 주의 카드}, 아니면 끝 낱말
async function openCalendar(page) {
  await ready(page);
  await page.run(() => { location.hash = '#/calendarv2'; });
  if (!await until(READY_SECONDS, () => page.run(({ tid }) => tid('calendar-surface-today-button').length))) throw stopWith(`일정 화면이 ${READY_SECONDS} 초 안에 안 섰다`);
}

async function listWeeks(page, days) {
  await openCalendar(page);
  const cards = [];
  let from = today();
  for (const day of days) {
    await openWeek(page, day, from);
    await sleep(SETTLE_MS);      // 주의 카드는 한꺼번에 안 선다
    cards.push(...await page.run(shownCards));
    from = day;
  }
  return { state: 'listed', cards };
}

async function openCard(page, it) {
  await openCalendar(page);
  await openWeek(page, it.day, today());
  await until(CARDS_SECONDS, () => page.run(({ card }, head) => card(head).length > 0, it.card));
  await sleep(SETTLE_MS);            // 주의 카드는 한꺼번에 안 선다 — 같은 회의가 둘인데 하나만 선 틈에 세면 남은 하나를 못 본다
  const week = await page.run(shownCards);
  const hits = week.filter(c => c.label.startsWith(it.card)).length;
  if (hits !== 1) return { state: hits ? 'many' : 'none', near: week.filter(c => c.day === it.day).map(({ when, title }) => ({ when, title })) };
  await press(page, 'card', it.card, '일정 화면의 그 회의');
  return { week };
}

// 미리 보기의 참가 링크 — 편집 양식을 안 열어 빠르고, 남이 연 회의에도 선다
async function readPeek(page, it) {
  if (!await until(PEEK_SECONDS, () => page.run(({ peek }, title) => peek(title).length, it.title))) throw stopWith('그 회의의 미리 보기가 안 떴다');
  let links = [];
  await until(LINK_SECONDS, async () => (links = await page.run(({ peekLinks }, title) => peekLinks(title), it.title)).length);
  return { state: 'seen', meeting: { links } };
}

// 연 미리 보기에서 편집 양식까지 간다 — 양식이 섰으면 {form, week 그 주의 카드}, 아니면 끝 낱말
async function openForm(page, it, week) {
  if (!await until(PEEK_SECONDS, () => page.run(({ edit }, title) => edit(title).length === 1, it.title))) {
    if (await page.run(({ peek }, title) => peek(title).length, it.title)) return { state: 'not_mine' };
    throw stopWith('그 회의의 미리 보기가 안 떴다');
  }
  await press(page, 'edit', it.title, '미리 보기의 「편집」');
  if (!await until(FORM_SECONDS, () => page.run(readForm))) throw stopWith(`편집 양식이 ${FORM_SECONDS} 초 안에 안 섰다`);
  await sleep(SETTLE_MS);
  const { label } = week.find(c => c.label.startsWith(it.card));
  const form = await page.run(readForm);
  if (!form) throw stopWith('편집 양식의 칸이 비었다');
  if (!form.cancels) return { state: 'not_mine' };
  if (form.title !== it.title || form.times.join('|') !== it.times.join('|')) throw stopWith(`연 양식이 가리킨 회의가 아니다(「${form.title}」 ${form.times.join(' ')})`);
  return { form, week, meeting: { people: form.people, repeat: form.repeat, tail: label.slice(it.card.length) } };
}

// 참석자는 몇 분인지만 넣는다 — 이름표의 글은 가용성이 붙으면 같은 회의에서도 바뀐다
const markOf = f => createHash('sha256').update(JSON.stringify([f.title, f.times, f.people.length, f.repeat])).digest('hex').slice(0, 16);

const boxWords = page => page.run(({ tidy, boxes }) => boxes().map(b => tidy(b.innerText).slice(0, 200)).join(' / ')).catch(() => '');

async function pushed(press) {
  say({ step: 'clicking' });
  clicked = true;
  if (!await press()) { clicked = false; throw stopWith('누르기 직전에 화면이 바뀌었다'); }
}

async function cancel(page, job, week) {
  await page.run(({ tid }) => tid('calv2-sf-cancel-event')[0].click());
  if (!await until(BOX_SECONDS, () => page.run(({ cancelBox }) => cancelBox().length === 1))) {
    throw stopWith(`취소 확인 창이 아는 꼴로 안 떴다(뜬 글: ${await boxWords(page) || '없음'})`);
  }
  if (job.note) {
    if (!await page.run(focusNote)) throw stopWith('확인 창에 메모 칸이 없다');
    await page.send('Input.insertText', { text: job.note });
  }
  await pushed(() => page.run(pressCancel, job.note));
  if (!await until(GONE_SECONDS, () => page.run(({ cancelBox, tid }) => !cancelBox().length && !tid('calv2-sf-cancel-event').length))) {
    return { state: 'unsure', why: `「모임 취소」를 눌렀는데 ${GONE_SECONDS} 초 안에 창이 안 닫혔다(뜬 글: ${await boxWords(page) || '없음'})` };
  }
  // 사라졌다고 말하려면 화면이 그려진 것부터 본다 — 같은 주의 다른 카드가 다 섰는데 그 카드만 없을 때다
  const others = week.map(c => c.label).filter(l => !l.startsWith(job.it.card));
  const gone = others.length && await until(LAND_SECONDS, async () => {
    const now = (await page.run(shownCards)).map(c => c.label);
    return now.length >= others.length && !now.some(l => l.startsWith(job.it.card));
  });
  return { state: 'done', landed: !!gone, why: gone ? '' : others.length ? `${LAND_SECONDS} 초 기다려도 일정 화면에서 안 사라졌다` : '그 주에 다른 회의가 없어 화면이 다 그려졌는지 못 가렸다' };
}

// 칸 하나에 넣고 선 값을 다시 읽는다
async function put(page, i, value) {
  const at = () => page.run(readForm).then(f => f && [f.title, ...f.times][i]);
  if (await at() === value) return;
  if (!await page.run(focusField, i)) throw stopWith('양식의 칸에 못 들어갔다');
  await page.send('Input.insertText', { text: value });
  if (i) for (const type of ['keyDown', 'keyUp']) await page.send('Input.dispatchKeyEvent', { type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
  if (!await until(FIELD_SECONDS, async () => await at() === value)) throw stopWith(`양식의 칸에 「${value}」를 넣었는데 「${await at()}」로 섰다`);
}

async function change(page, job, was) {
  // 시작을 옮기면 끝이 길이를 지켜 따라오니 앞에서부터 넣는다
  for (const [i, value] of [job.to.title, ...job.to.times].entries()) await put(page, i, value);
  await sleep(1000);
  const now = await page.run(readForm);
  if (!now || markOf({ ...was, title: job.to.title, times: job.to.times }) !== markOf(now)) throw stopWith('넣은 뒤의 양식이 보여 드린 판과 다르다');
  await pushed(() => page.run(pressUpdate));
  if (!await until(GONE_SECONDS, () => page.run(({ tid }) => !tid('calv2-sf-send-updates').length))) {
    return { state: 'unsure', why: `「업데이트 보내기」를 눌렀는데 ${GONE_SECONDS} 초 안에 안 끝났다(뜬 글: ${await boxWords(page) || '없음'})` };
  }
  const landed = await sees(page, job).catch(() => false);
  return { state: 'done', landed, why: landed ? '' : '일정 화면에서 새 제목 · 시각의 회의를 못 봤다' };
}

// 고친 회의가 일정 화면에 섰나 — 양식이 열린 채면 닫고 본다
async function sees(page, job) {
  await page.run(({ tid }) => { const b = tid('calv2-sf-close')[0]; if (b) b.click(); });
  if (!await until(LAND_SECONDS, () => page.run(({ tid }) => tid('calendar-surface-today-button').length))) return false;
  await openWeek(page, job.to.day, job.it.day);
  return !!await until(LAND_SECONDS, () => page.run(({ card }, head) => card(head).length === 1, job.to.card));
}

async function work(page, job) {
  if (job.act === 'list') return listWeeks(page, job.days);
  const card = await openCard(page, job.it);
  if (!card.week) return card;
  if (job.act === 'peek') return readPeek(page, job.it);
  const got = await openForm(page, job.it, card.week);
  if (!got.form) return got;
  const mark = markOf(got.form);
  const read = async state => {
    let links = [];
    await until(LINK_SECONDS, async () => (links = await page.run(h => h.links())).length);
    return { state, meeting: { ...got.meeting, links }, mark };
  };
  if (job.act === 'look') return read('seen');
  if (job.mark !== mark) return read('moved');
  return job.act === 'cancel' ? cancel(page, job, got.week) : change(page, job, got.form);
}

if (require.main === module) finish(session(TOTAL_SECONDS, helpers, work), e => ({ state: clicked ? 'unsure' : 'stopped', why: e.message }));

module.exports = { helpers, work };
