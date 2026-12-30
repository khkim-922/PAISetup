// 에이전트의 제 이름과 아이콘을 회사 Teams 에 등록하거나 걷는다 — Microsoft 의 Teams Developer CLI 가 든 부품을 걸음마다 부른다. agent_face_run.py 만 부른다.
//
// 부르는 꼴:  node agent_face.mjs <CLI 의 dist 폴더>      표준 입력에 할 일 JSON 하나
//   {do: "make", name, color, outline, developer, version, clientId, teamsAppId, key, bot}   등록하고 켠 사람의 Teams 에 깐다. 이미 된 것은 값을 주면 건너뛴다(color · outline 은 그림 파일의 자리)
//   {do: "update", name, color, outline, developer, version, icon, clientId, renamed}   등록한 앱의 꾸러미를 새 것으로 덮고, 켠 사람의 Teams 에 그 판을 깐다
//   {do: "drop", clientId, teamsAppId, uploaded}   uploaded 면 깐 앱부터 지운다 — 못 지웠으면 등록은 그대로 두고 멈춘다
//   {do: "zip", clientId, name, color, outline, developer, version, out}   로그인 없이 앱 꾸러미만 짓는다 — 웹 Teams 에 올려 방에 붙일 것
// developer 는 앱 카드의 「만든 사람」({name, websiteUrl, privacyUrl, termsOfUseUrl}) — 비우면 CLI 가 「Developer」 와 예시 주소를 넣는다.
// version 은 manifest 의 판 — 이미 깐 앱은 더 높은 판이어야 새 꾸러미로 갈린다
// 내는 것 — 표준 출력에 걸음마다 JSON 한 줄 {step, …}. 된 걸음은 되는 대로 낸다 — 뒤에서 멈춰도 부르는 쪽이 거기서 잇는다
//   login {tenant, owner, why} owner 는 로그인한 계정의 {id, name}, why 는 이 PC 의 윈도 로그인을 못 써서 브라우저에 물은 까닭 · entra {clientId} · key {secret, until} · app {teamsAppId} · bot · done {link} · dropping · nobot · noapp · dropped · zip {out} · failed {at, why}
//   covered {name, card, icon} 등록한 앱이 이 이름 · 카드 · 그림이 됐다 · installed {installed, uploaded} 깔린 앱이 그 판인 것을 읽었다 · stale {why, uploaded} 못 갈았거나 갈렸는지 못 읽었다
//   chat {chat} 서버가 댄 켠 사람과 에이전트의 1:1 방 열쇠 · nochat {why} 못 받았다 — 등록은 그대로 된 것이다
//   uninstalled 깐 앱을 지웠다 · kept {why} 못 지웠다
// uploaded 는 켠 사람의 Teams 에 이 앱이 깔려 있거나 있을 수 있다는 표지, icon 은 그림이 바뀌었나를 부르는 쪽이 가리는 표지다
// ⚠ key 줄에는 비밀 키가 그대로 든다 — 부르는 쪽은 잠가서만 남긴다. 로그인은 이 프로세스의 메모리에만 있다
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { installer, TITLES } from './agent_face_install.mjs';

const part = (name) => import(pathToFileURL(path.join(process.argv[2], name)));
const [auth, apps, { apiFetch }, { openInBrowser }, { TDP_BASE_URL }] = await Promise.all(
  ['auth/index.js', 'apps/index.js', 'utils/http.js', 'utils/browser.js', 'utils/tdp-host.js'].map(part));

const GRAPH = 'https://graph.microsoft.com/v1.0';
const AUDIENCE = 'AzureADMyOrg';                 // 이 회사 계정만 — 에이전트 등록도 한 회사 것으로 선다
const SCOPES = ['personal', 'groupChat'];
const TITLES_SCOPES = [`${TITLES}/.default`];
const INSTALLED_SCOPES = ['https://graph.microsoft.com/TeamsAppInstallation.ReadForUser'];      // 깔린 앱 읽기 — 관리자 동의가 안 든다
const ORGANIZATIONS = 'https://login.microsoftonline.com/organizations';      // 회사 계정만 — 윈도에 든 개인 계정을 집지 않는다
const WINDOWS_MS = 20000;                        // 윈도의 로그인이 답하기까지
const OWN_SCOPES = ['https://graph.microsoft.com/TeamsAppInstallation.ReadWriteSelfForUser'];       // 제 Teams 에 깔린 옛 판 지우기
const SEEN_TRIES = 10, SEEN_MS = 3000;           // 막 만든 앱이 디렉터리에 뜨기까지
// Microsoft 의 앞단(Front Door)이 개발자 포털 서버에 못 닿으면 같은 부름도 들쭉날쭉 50x 를 낸다 — 다시 불러도 같은 결과인 부름만 다시 부른다
const BUSY_TRIES = 8, BUSY_MS = 2000;
const busy = (e) => /: 50[234]\b/.test(String(e?.message));
// msal 은 로그인 뒤 화면을 Content-Type 없이 낸다 — DOCTYPE 으로 시작해야 브라우저가 HTML 로 읽고 charset 이 선다
const PAGE = '<!DOCTYPE html><meta charset="utf-8">';
const say = (step, more = {}) => process.stdout.write(`${JSON.stringify({ step, ...more })}\n`);
let at = 'login';

const ownerOf = ({ localAccountId, name }) => ({ id: localAccountId, name: name ?? '' });

async function signed(client, account) {
  const token = async (scopes) => (await client.acquireTokenSilent({ scopes, account })).accessToken;
  return { portal: await token(auth.teamsDevPortalScopes), graph: await token(auth.graphScopes), tenant: account.tenantId, user: account.localAccountId, token };
}

// 이 PC 의 윈도에 이미 든 회사 로그인으로 선다 — 창을 안 띄운다. 못 서면 던진다
// ⚠ 부품을 꾸러미 이름으로 싣지 않는다 — 그 입구는 설치 스크립트가 있어야 서는 keytar 까지 부른다
async function fromWindows({ constructor: Client }) {
  const { NativeBrokerPlugin } = await part('../../../@azure/msal-node-extensions/dist/broker/NativeBrokerPlugin.mjs');
  const client = new Client({ ...auth.msalConfig, auth: { ...auth.msalConfig.auth, authority: ORGANIZATIONS }, broker: { nativeBrokerPlugin: new NativeBrokerPlugin() } });
  const { account } = await client.acquireTokenSilent({ scopes: auth.graphScopes, account: {} });
  return { ...await signed(client, account), owner: ownerOf(account) };
}

async function login() {
  const client = await auth.getMsalClient();
  const late = new Promise((_, no) => { setTimeout(() => no(new Error('윈도의 로그인이 답하지 않는다')), WINDOWS_MS); });
  let why;
  try {
    const who = await Promise.race([fromWindows(client), late]);
    say('login', { tenant: who.tenant, owner: who.owner });
    return who;
  } catch (e) {
    why = String(e?.message ?? e);
  }
  const got = await client.acquireTokenInteractive({ scopes: auth.loginScopes, responseMode: 'form_post', openBrowser: openInBrowser,
    successTemplate: `${PAGE}<h2>로그인했습니다. 이 탭은 닫으셔도 됩니다.</h2>`, errorTemplate: `${PAGE}<h2>로그인하지 못했습니다.</h2>` });
  say('login', { tenant: got.account.tenantId, owner: ownerOf(got.account), why });
  at = 'allow';
  return signed(client, got.account);
}

// call 이 던지면 when(오류)가 참인 동안 ms 쉬고 tries 번까지 다시 부른다
async function retry(call, tries, ms, when = () => true) {
  for (let n = 1; ; n++) {
    try {
      return await call();
    } catch (e) {
      if (n === tries || !when(e)) throw e;
      await new Promise((r) => setTimeout(r, ms));
    }
  }
}
const again = (call) => retry(call, BUSY_TRIES, BUSY_MS, busy);

// 회사가 앱 올리기를 막았나 — 만들기 전에 본다. 못 물어본 것은 막힌 것이 아니다
async function blocked(portal) {
  const asked = await Promise.all([again(() => apps.fetchTenantSettings(portal)), again(() => apps.fetchUserAppPolicy(portal))]).catch(() => null);
  return asked !== null && !(asked[0].isSideLoadingInteractionEnabled && asked[1].value?.isSideloadingAllowed);
}

const registered = (graph, clientId) => retry(() => apps.getAadAppByClientId(graph, clientId), SEEN_TRIES, SEEN_MS);

// 에이전트의 앱 꾸러미(manifest 와 두 그림을 든 zip) — 개발자 포털에 들이는 것과 웹 Teams 에 올리는 것이 같은 꾸러미다
// CLI 는 판을 늘 1.0.0 으로 박아, 판만 그 꾸러미를 다시 열어 고친다 — 꾸러미를 여는 부품(adm-zip)은 CLI 곁에 받힌 것을 쓴다
const AdmZip = createRequire(path.join(process.argv[2], 'index.js'))('adm-zip');
function packed({ clientId, name, color, outline, developer, version }) {
  const zip = new AdmZip(apps.createManifestZip({ botId: clientId, botName: name, scopes: SCOPES, developer: developer || undefined,
    colorIconBuffer: readFileSync(color), outlineIconBuffer: readFileSync(outline) }));
  const manifest = JSON.parse(zip.readAsText('manifest.json'));
  zip.updateFile('manifest.json', Buffer.from(JSON.stringify({ ...manifest, version }, null, 2)));
  return zip.toBuffer();
}

// 답이 온전한 부름 — 아니면 상태와 서버의 말을 들고 던진다. absentOk 면 이미 없는 것도 됐다고 본다
const call = (url, { token, headers, absentOk, ...more }) => again(async () => {
  const got = await apiFetch(url, { ...more, headers: { ...headers, Authorization: `Bearer ${token}` } });
  if (!got.ok && !(absentOk && got.status === 404)) throw new Error(`Failed to call ${new URL(url).pathname}: ${got.status} ${await got.text()}`);
  return got;
});
const mine = ({ clientId }, { user, token }) => installer({ clientId, user, call, titles: () => token(TITLES_SCOPES), graph: () => token(INSTALLED_SCOPES), own: () => token(OWN_SCOPES) });

// 켠 사람의 Teams 에 이 판을 깐다 — 이미 이 판 하나면 안 올린다
async function installed(job, zip, who) {
  const app = mine(job, who);
  const there = await app.versions().catch(() => null);        // 못 읽었어도 올려 본다
  try {
    if (!there?.length || there.some((x) => x !== job.version)) await app.renew(zip, job.version);
    say('installed', { installed: job.version, uploaded: true });
  } catch (e) {
    say('stale', { why: String(e?.message ?? e), uploaded: true });
    return;
  }
  try {
    say('chat', { chat: await app.chat() });
  } catch (e) {
    say('nochat', { why: String(e?.message ?? e) });
  }
}

async function update(job, who) {
  const { portal, tenant } = who;
  const zip = packed(job);
  at = 'app';
  const { teamsAppId } = await again(() => apps.importAppPackage(portal, zip, true));
  say('app', { teamsAppId });
  at = 'rename';
  if (job.renamed) await again(async () => apps.updateBot(portal, { ...await apps.fetchBot(portal, job.clientId), name: job.name }));
  say('covered', { name: job.name, card: job.developer, icon: job.icon });
  await installed(job, zip, who);
  say('done', { link: apps.installLink(teamsAppId, tenant) });
}

// 에이전트 등록이 50x 로 돌아와도 서버에서는 됐을 수 있다 — 다시 등록하기 전에 늘 먼저 읽는다. 읽은 답은 CLI 가 쥐고 있어 등록이 실패하면 놓는다
async function botMade(portal, { clientId, name }) {
  await retry(async () => {
    if ((await again(() => apps.readBotResource(portal, clientId))).status === 'tm') return;
    try {
      await apps.registerBot(portal, { botId: clientId, name, endpoint: '' });
    } catch (e) {
      apps.invalidateBot(clientId);
      throw e;
    }
  }, BUSY_TRIES, BUSY_MS, busy);
}

async function make(job, who) {
  const { portal, graph, tenant } = who;
  at = 'policy';
  if (await blocked(portal)) throw new Error('');
  at = 'entra';
  const clientId = job.clientId || (await apps.createAadAppViaTdp(portal, job.name, { signInAudience: AUDIENCE })).appId;
  say('entra', { clientId });
  at = 'key';
  if (!job.key) {
    const made = await apps.createClientSecret(graph, (await registered(graph, clientId)).id);
    say('key', { secret: made.secretText, until: made.endDateTime });
  }
  at = 'app';
  const zip = packed({ ...job, clientId });
  let { teamsAppId } = job;
  if (!teamsAppId) {
    ({ teamsAppId } = await again(() => apps.importAppPackage(portal, zip, true)));      // 답만 못 받은 지난 판이 있어도 같은 앱에 덮인다
    say('app', { teamsAppId });
  }
  at = 'bot';
  if (!job.bot) {
    await botMade(portal, { clientId, name: job.name });
    say('bot');
  }
  await installed({ ...job, clientId }, zip, who);
  say('done', { link: apps.installLink(teamsAppId, tenant) });
}

const gone = (url, token) => call(url, { token, method: 'DELETE', absentOk: true });

async function drop(job, who) {
  const { clientId, teamsAppId } = job, { portal, graph } = who;
  if (job.uploaded) {
    try {
      await mine(job, who).remove();
      say('uninstalled');
    } catch (e) {
      say('kept', { why: String(e?.message ?? e) });
      return;
    }
  }
  at = 'drop';
  say('dropping');
  await gone(`${TDP_BASE_URL}/botframework/${clientId}`, portal);
  say('nobot');
  if (teamsAppId) await gone(`${TDP_BASE_URL}/appdefinitions/${teamsAppId}`, portal);
  say('noapp');
  await gone(`${GRAPH}/applications(appId='${clientId}')`, graph);          // 앱을 지우면 그 비밀 키도 함께 죽는다
  say('dropped');
}

try {
  const job = JSON.parse(readFileSync(0, 'utf8'));
  if (job.do === 'zip') {
    at = 'zip';
    writeFileSync(job.out, packed(job));
    say('zip', { out: job.out });
  } else {
    await ({ drop, update }[job.do] ?? make)(job, await login());
  }
} catch (e) {
  say('failed', { at, why: String(e?.message ?? e) });
}
process.exit(0);                                 // 로그인을 기다리던 작은 서버가 남아 있어도 끝낸다
