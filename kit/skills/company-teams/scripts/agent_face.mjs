// 에이전트의 제 이름과 아이콘을 회사 Teams 에 등록하거나 걷는다 — Microsoft 의 Teams Developer CLI 가 든 부품을 걸음마다 부른다. agent_face_run.py 만 부른다.
//
// 부르는 꼴:  node agent_face.mjs <CLI 의 dist 폴더>      표준 입력에 할 일 JSON 하나
//   {do: "make", name, color, outline, clientId, teamsAppId, key, bot}   이미 된 것은 값을 주면 건너뛴다(color · outline 은 그림 파일의 자리)
//   {do: "drop", clientId, teamsAppId}
//   {do: "zip", clientId, name, color, outline, out}   로그인 없이 앱 꾸러미만 짓는다 — 웹 Teams 에 올려 방에 붙일 것
// 내는 것 — 표준 출력에 걸음마다 JSON 한 줄 {step, …}. 된 걸음은 되는 대로 낸다 — 뒤에서 멈춰도 부르는 쪽이 거기서 잇는다
//   login {tenant} · entra {clientId} · key {secret, until} · app {teamsAppId} · bot · done {link} · nobot · noapp · dropped · zip {out} · failed {at, why}
// ⚠ key 줄에는 비밀 키가 그대로 든다 — 부르는 쪽은 잠가서만 남긴다. 로그인은 이 프로세스의 메모리에만 있다
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const part = (name) => import(pathToFileURL(path.join(process.argv[2], name)));
const [auth, apps, { apiFetch }, { openInBrowser }, { TDP_BASE_URL }] = await Promise.all(
  ['auth/index.js', 'apps/index.js', 'utils/http.js', 'utils/browser.js', 'utils/tdp-host.js'].map(part));

const GRAPH = 'https://graph.microsoft.com/v1.0';
const AUDIENCE = 'AzureADMyOrg';                 // 이 회사 계정만 — 에이전트 등록도 한 회사 것으로 선다
const SCOPES = ['personal', 'groupChat'];
const SEEN_TRIES = 10, SEEN_MS = 3000;           // 막 만든 앱이 디렉터리에 뜨기까지
// Microsoft 의 앞단(Front Door)이 개발자 포털 서버에 못 닿으면 같은 부름도 들쭉날쭉 50x 를 낸다 — 다시 불러도 같은 결과인 부름만 다시 부른다
const BUSY_TRIES = 8, BUSY_MS = 2000;
const busy = (e) => /: 50[234]\b/.test(String(e?.message));
// msal 은 로그인 뒤 화면을 Content-Type 없이 낸다 — DOCTYPE 으로 시작해야 브라우저가 HTML 로 읽고 charset 이 선다
const PAGE = '<!DOCTYPE html><meta charset="utf-8">';
const say = (step, more = {}) => process.stdout.write(`${JSON.stringify({ step, ...more })}\n`);
let at = 'login';

async function login() {
  const client = await auth.getMsalClient();
  const got = await client.acquireTokenInteractive({ scopes: auth.loginScopes, responseMode: 'form_post', openBrowser: openInBrowser,
    successTemplate: `${PAGE}<h2>로그인했습니다. 이 탭은 닫으셔도 됩니다.</h2>`, errorTemplate: `${PAGE}<h2>로그인하지 못했습니다.</h2>` });
  say('login', { tenant: got.account.tenantId });
  at = 'allow';
  const token = async (scopes) => (await client.acquireTokenSilent({ scopes, account: got.account })).accessToken;
  return { portal: await token(auth.teamsDevPortalScopes), graph: await token(auth.graphScopes), tenant: got.account.tenantId };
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
const packed = ({ clientId, name, color, outline }) => apps.createManifestZip({ botId: clientId, botName: name, scopes: SCOPES,
  colorIconBuffer: readFileSync(color), outlineIconBuffer: readFileSync(outline) });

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
    ({ teamsAppId } = await again(() => apps.importAppPackage(portal, packed({ ...job, clientId }), true)));      // 답만 못 받은 지난 판이 있어도 같은 앱에 덮인다
    say('app', { teamsAppId });
  }
  at = 'bot';
  if (!job.bot) {
    await botMade(portal, { clientId, name: job.name });
    say('bot');
  }
  say('done', { link: apps.installLink(teamsAppId, tenant) });
}

const gone = (url, token) => again(async () => {
  const got = await apiFetch(url, { method: 'DELETE', headers: { Authorization: `Bearer ${token}` } });
  if (!got.ok && got.status !== 404) throw new Error(`Failed to delete: ${got.status} ${await got.text()}`);
});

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
  if (job.do === 'zip') {
    at = 'zip';
    writeFileSync(job.out, packed(job));
    say('zip', { out: job.out });
  } else {
    await (job.do === 'drop' ? drop : make)(job, await login());
  }
} catch (e) {
  say('failed', { at, why: String(e?.message ?? e) });
}
process.exit(0);                                 // 로그인을 기다리던 작은 서버가 남아 있어도 끝낸다
