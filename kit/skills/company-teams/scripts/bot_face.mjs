// 봇의 제 이름과 아이콘을 회사 Teams 에 등록하거나 걷는다 — Microsoft 의 Teams Developer CLI 가 든 부품을 걸음마다 부른다. bot_face_run.py 만 부른다.
//
// 부르는 꼴:  node bot_face.mjs <CLI 의 dist 폴더>      표준 입력에 할 일 JSON 하나
//   {do: "make", name, color, outline, clientId, teamsAppId, key, bot}   이미 된 것은 값을 주면 건너뛴다(color · outline 은 그림 파일의 자리)
//   {do: "drop", clientId, teamsAppId}
// 내는 것 — 표준 출력에 걸음마다 JSON 한 줄 {step, …}. 된 걸음은 되는 대로 낸다 — 뒤에서 멈춰도 부르는 쪽이 거기서 잇는다
//   login {tenant} · entra {clientId} · key {secret, until} · app {teamsAppId} · bot · done {link} · nobot · noapp · dropped · failed {at, why}
// ⚠ key 줄에는 비밀 키가 그대로 든다 — 부르는 쪽은 잠가서만 남긴다. 로그인은 이 프로세스의 메모리에만 있다
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const part = (name) => import(pathToFileURL(path.join(process.argv[2], name)));
const [auth, apps, { apiFetch }, { openInBrowser }, { TDP_BASE_URL }] = await Promise.all(
  ['auth/index.js', 'apps/index.js', 'utils/http.js', 'utils/browser.js', 'utils/tdp-host.js'].map(part));

const GRAPH = 'https://graph.microsoft.com/v1.0';
const AUDIENCE = 'AzureADMyOrg';                 // 이 회사 계정만 — 봇 등록도 한 회사 것으로 선다
const SCOPES = ['personal', 'groupChat'];
const SEEN_TRIES = 10, SEEN_MS = 3000;           // 막 만든 앱이 디렉터리에 뜨기까지
const say = (step, more = {}) => process.stdout.write(`${JSON.stringify({ step, ...more })}\n`);
let at = 'login';

async function login() {
  const client = await auth.getMsalClient();
  const got = await client.acquireTokenInteractive({ scopes: auth.loginScopes, responseMode: 'form_post', openBrowser: openInBrowser,
    successTemplate: '<meta charset="utf-8"><h2>로그인했습니다. 이 탭은 닫으셔도 됩니다.</h2>', errorTemplate: '<meta charset="utf-8"><h2>로그인하지 못했습니다.</h2>' });
  say('login', { tenant: got.account.tenantId });
  at = 'allow';
  const token = async (scopes) => (await client.acquireTokenSilent({ scopes, account: got.account })).accessToken;
  return { portal: await token(auth.teamsDevPortalScopes), graph: await token(auth.graphScopes), tenant: got.account.tenantId };
}

// 회사가 앱 올리기를 막았나 — 만들기 전에 본다. 못 물어본 것은 막힌 것이 아니다
async function blocked(portal) {
  const asked = await Promise.all([apps.fetchTenantSettings(portal), apps.fetchUserAppPolicy(portal)]).catch(() => null);
  return asked !== null && !(asked[0].isSideLoadingInteractionEnabled && asked[1].value?.isSideloadingAllowed);
}

async function registered(graph, clientId) {
  for (let n = 1; ; n++) {
    try {
      return await apps.getAadAppByClientId(graph, clientId);
    } catch (e) {
      if (n === SEEN_TRIES) throw e;
      await new Promise((r) => setTimeout(r, SEEN_MS));
    }
  }
}

async function make(job, { portal, graph, tenant }) {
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
  let { teamsAppId } = job;
  if (!teamsAppId) {
    const zip = apps.createManifestZip({ botId: clientId, botName: job.name, scopes: SCOPES, colorIconBuffer: readFileSync(job.color), outlineIconBuffer: readFileSync(job.outline) });
    ({ teamsAppId } = await apps.importAppPackage(portal, zip, true));      // 답만 못 받은 지난 판이 있어도 같은 앱에 덮인다
    say('app', { teamsAppId });
  }
  at = 'bot';
  if (!job.bot) {
    if ((await apps.readBotResource(portal, clientId)).status !== 'tm') await apps.registerBot(portal, { botId: clientId, name: job.name, endpoint: '' });
    say('bot');
  }
  say('done', { link: apps.installLink(teamsAppId, tenant) });
}

async function gone(url, token) {
  const got = await apiFetch(url, { method: 'DELETE', headers: { Authorization: `Bearer ${token}` } });
  if (!got.ok && got.status !== 404) throw new Error(`${got.status} ${await got.text()}`);
}

async function drop({ clientId, teamsAppId }, { portal, graph }) {
  at = 'drop';
  await gone(`${TDP_BASE_URL}/botframework/${clientId}`, portal);
  say('nobot');
  if (teamsAppId) await gone(`${TDP_BASE_URL}/appdefinitions/${teamsAppId}`, portal);
  say('noapp');
  await gone(`${GRAPH}/applications(appId='${clientId}')`, graph);          // 앱을 지우면 그 비밀 키도 함께 죽는다
  say('dropped');
}

try {
  const job = JSON.parse(readFileSync(0, 'utf8'));
  await (job.do === 'drop' ? drop : make)(job, await login());
} catch (e) {
  say('failed', { at, why: String(e?.message ?? e) });
}
process.exit(0);                                 // 로그인을 기다리던 작은 서버가 남아 있어도 끝낸다
