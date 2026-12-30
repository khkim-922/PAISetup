// 켠 사람의 Teams 에 에이전트 앱을 깔고 · 새 판으로 갈고 · 지우고, 깔린 판을 읽는다 — 다 HTTP 다. agent_face.mjs 만 부른다.
//
// 부르는 꼴:  const mine = installer({ clientId, user, call, titles, graph })
//   user 는 켠 사람의 회사 계정 id, call(url, {token, absentOk, …fetch 의 칸}) 은 답을 내거나 던지는 부름(absentOk 면 404 도 답이다), titles() · graph() 는 그 서비스의 토큰을, own() 은 제 Teams 의 앱을 지우는 토큰을 낸다
//   await mine.versions()          깔린 앱의 판들 — 안 깔렸으면 []
//   await mine.renew(zip, want)    깔린 것을 지우고 그 판을 깐다 — 깔린 판이 want 하나인 것을 읽고서야 돌아온다
//   await mine.chat()              켠 사람과 에이전트의 1:1 방 열쇠
//   await mine.remove()            지운다 — 안 깔린 것을 읽고서야 돌아온다
// 못 했거나 됐는지 못 읽었으면 까닭을 들고 던진다.
//
// 깔기 · 지우기는 Microsoft 365 Agents Toolkit 의 `atk install` · `atk uninstall` 이 부르는 주소다(그 소스의 packageService.ts). 공개 문서에는 없는 주소라 Microsoft 가 바꿀 수 있다.
import { randomUUID } from 'node:crypto';

export const TITLES = 'https://titles.prod.mos.microsoft.com';
const GRAPH = 'https://graph.microsoft.com/v1.0';
const TAKEN_TRIES = 36, TAKEN_MS = 5000;         // 올린 꾸러미를 서버가 다 들이기까지
const SEEN_TRIES = 20, SEEN_MS = 3000;           // 깔거나 지운 것이 깔린 앱 목록에 서기까지
const CHAT_TRIES = 5;                            // 막 깐 앱의 1:1 방이 서기까지 — 틈은 SEEN_MS 다. 안 서면 부르는 쪽이 에이전트의 자격으로 연다

const rest = (ms) => new Promise((r) => setTimeout(r, ms));

// ask() 가 참을 낼 때까지 — 끝까지 아니면 거짓
async function until(tries, ms, ask) {
  for (let n = 0; n < tries; n++) {
    if (n) await rest(ms);
    if (await ask()) return true;
  }
  return false;
}

// ⚠ Agents Toolkit 과 같은 바이트로 짓는다 — 꾸러미 칸에 filename 이 없고, fetch 의 FormData 는 그것을 늘 붙인다
function form(zip) {
  const edge = `----${randomUUID()}`;
  const body = Buffer.concat([
    Buffer.from(`--${edge}\r\nContent-Disposition: form-data; name="package"\r\nContent-Type: application/octet-stream\r\n\r\n`), zip,
    Buffer.from(`\r\n--${edge}\r\nContent-Disposition: form-data; name="info"\r\n\r\n${JSON.stringify({ builderName: 'TeamsToolKit' })}\r\n--${edge}--\r\n`),
  ]);
  return { method: 'POST', body, headers: { 'Content-Type': `multipart/form-data; boundary=${edge}` } };
}

export function installer({ clientId, user, call, titles, graph, own }) {
  // 회사마다 붙을 서버가 달라 먼저 묻는다
  async function server() {
    const token = await titles();
    const { titlesServiceUrl } = await (await call(`${TITLES}/config/v1/environment`, { token })).json();
    return (path, more = {}) => call(titlesServiceUrl.replace(/\/$/, '') + path, { token, ...more });
  }

  const mineAt = `${GRAPH}/users/${user}/teamwork/installedApps`;
  async function installs() {
    const query = `$expand=teamsApp,teamsAppDefinition&$filter=${encodeURIComponent(`teamsApp/externalId eq '${clientId}'`)}`;
    const got = await (await call(`${mineAt}?${query}`, { token: await graph() })).json();
    return got.value.map((x) => ({ id: x.id, version: x.teamsAppDefinition.version }));
  }
  const versions = async () => (await installs()).map((x) => x.version);

  // ⚠ 옛 판을 다 지운 뒤에 새 판을 깐다 — 손으로 올린 앱은 판 올림(Graph upgrade)을 못 받아 새 꾸러미가 옛 것 곁에 하나 더 깔리는데, 두 판은 같은 봇이라
  // 하나를 지우는 순간 Teams 가 켠 사람과의 1:1 채팅을 막는다. 마지막이 깔기여야 풀린 채로 남는다
  async function renew(zip, want) {
    const ask = await server();          // 앱 설치 서버에 못 붙으면 지우기 전에 멈춘다
    const drop = async ({ id }) => call(`${mineAt}/${encodeURIComponent(id)}`, { token: await own(), method: 'DELETE', absentOk: true });
    for (const old of await installs()) await drop(old);
    if (!await until(SEEN_TRIES, SEEN_MS, async () => !(await versions()).length)) throw new Error('지운 옛 판이 깔린 앱 목록에 아직 있다');
    const { statusId } = await (await ask('/builder/v1/users/packages?scope=Personal', form(zip))).json();
    // 올린 직후에는 서버가 그 접수 번호를 아직 몰라 404 를 낸다 — 다 들일 때까지 기다리는 동안이다
    const taken = await until(TAKEN_TRIES, TAKEN_MS, async () => (await ask(`/builder/v1/users/packages/status/${encodeURIComponent(statusId)}`, { absentOk: true })).status === 200);
    if (!taken) throw new Error('올린 앱을 서버가 아직 다 들이지 못했다');
    let now = [];
    if (!await until(SEEN_TRIES, SEEN_MS, async () => (now = await versions()).length > 0 && now.every((x) => x === want))) throw new Error(`올린 판은 ${want} 인데 깔린 판은 아직 ${now.join(' · ') || '없다'}`);
  }

  async function chat() {
    const [app] = await installs();
    if (!app) throw new Error('깔린 앱 목록에 없다');
    let got;
    if (!await until(CHAT_TRIES, SEEN_MS, async () => (got = await call(`${mineAt}/${encodeURIComponent(app.id)}/chat`, { token: await graph(), absentOk: true })).ok)) throw new Error('1:1 방이 아직 안 섰다');
    return (await got.json()).id;
  }

  async function remove() {
    const ask = await server();
    const { acquisition } = await (await ask('/catalog/v1/users/titles/launchInfo', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ Id: clientId, IdType: 'ManifestId', Filter: { SupportedElementTypes: ['Bots', 'StaticTabs'] } }) })).json();
    if (!acquisition?.titleId) throw new Error('서버가 깔린 앱의 번호를 대지 않았다');
    const title = encodeURIComponent(acquisition.titleId.id ?? acquisition.titleId);
    await ask(`/catalog/v1/users/acquisitions/${title}`, { method: 'DELETE' });
    await ask(`/builder/v1/users/titles/${title}`, { method: 'DELETE', absentOk: true });
    if (!await until(SEEN_TRIES, SEEN_MS, async () => !(await versions()).length)) throw new Error('지웠는데 깔린 앱 목록에 아직 있다');
  }

  return { versions, renew, chat, remove };
}
