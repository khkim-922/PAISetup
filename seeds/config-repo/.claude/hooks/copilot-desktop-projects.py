"""Copilot 데스크탑의 저장소 목록 · 신뢰 · 이중 계정 매핑을 작업 루트 저장소마다 심는다 — 세션 훅이 `plant_copilot_projects` 를 부른다.

**왜 있나.** Copilot CLI 의 폴더 신뢰(`config.json` 의 `trustedFolders`)는 Copilot 데스크탑 사이드바 저장소와 저장소 신뢰에
쓰이지 않는다. 데스크탑은 자체 SQLite(`data.db`)에 저장소 · 신뢰 · 계정을 따로 두고, 회사처럼 Copilot 좌석 계정(기본)과
개인 GitHub 계정(저장소 소유)이 나뉜 PC 에서는 저장소마다 등록 · 신뢰 · 계정 분리를 손으로 해야 한다.

**어디에 쓰나.** `COPILOT_HOME` 이 서면 그 안, 아니면 `~/.copilot` 의 `data.db`. 저장소 하나가 `projects` 한 줄 · 그 자리
(`project_checkouts`) · 현재와 앞으로의 설정 · 훅 · 확장 신뢰(`project_host_trust` · `project_future_config_trust` ·
`project_trust_revisions`)로 나뉘어 서고, 사이드바 차례(`app_state` 의 `project-order`)가 있으면 그 끝에 붙는다. 실행 가능한
저장소 설정이 없고 미래 설정 신뢰가 선 저장소는 Copilot 의 빈 설정 해시로 현재 trust grant 도 심는다.

**git 저장소가 아닌 뿌리는 폴더(`container_kind` = `folder`)로 심는다.** 앱은 `repository` 로 선 자리에 `.git` 이 없으면 세션을 안
연다. 그렇게 선 줄은 폴더로 고친다. 거꾸로 폴더가 나중에 저장소가 되면 앱이 스스로 저장소로 올려, 여기서 안 한다.

**안 쓰는 것.**
  - 앱이 떠 있을 때(`GitHub Copilot\\github.exe`) · 떠 있나를 못 가렸을 때 · 윈도 밖
  - `data.db` 가 아직 없을 때(없는 DB 를 새로 짓지 않는다 — 앱 첫 실행 뒤 다음 설치가 심는다)
  - 필수 표 · 컬럼(`REQUIRED_SCHEMA`)이 빠졌을 때 — `project_host_trust` 는 있는 판에서만 쓰고 스키마가 일부 깨지면 미룬다
  - 사람이 목록에서 뺀 저장소 — 선 적이 있는 뿌리를 `.paisetup-copilot-desktop.json` 에 남기고, 거기 있는데 DB 에 없으면
    다시 안 넣는다. 기록이 있는데 못 읽으면 아무것도 안 쓰고 미룬다.
"""

import configparser
import contextlib
import datetime
import importlib.util
import json
import ntpath
import os
import re
import sqlite3
import urllib.parse
import uuid

DB_NAME = 'data.db'
SEEN_FILE = '.paisetup-copilot-desktop.json'
EXE_NAME = 'github.exe'
APP_DIR_MARKER = 'github copilot'
BASE_FILE = 'plant-base.py'
BUSY_SEC = 5
LOCAL_HOST = 'local'
DEFAULT_GITHUB_HOST = 'github.com'
DEFAULT_BRANCH = 'main'
FILE_URI_PREFIX = 'file:///'
PROJECT_ORDER_KEY = 'project-order'
KIND_REPOSITORY, KIND_FOLDER = 'repository', 'folder'

REQUIRED_SCHEMA = {
    'projects': {'id', 'name', 'main_repo_path'},
    'accounts': {'id', 'login', 'is_default', 'host'},
    'project_checkouts': {'project_id', 'host_id', 'root_resource_uri'},
    'project_future_config_trust': {'project_id', 'accepted_at'},
    'project_trust_revisions': {'project_id', 'revision', 'local_revision'},
}
OPTIONAL_SCHEMA = {
    'project_host_trust': {
        'project_id', 'host_id', 'trusted_config_sha256', 'trusted_config_accepted_at',
    },
}
NO_CONFIG_SHA256 = '3c0cd16d7826791e671cc3efefb851886f76a74692e86e6e227dedc46ed1e290'
REPOSITORY_CONFIG_PATHS = (
    ('.github', 'github-app.yml'),
    ('.github', 'github-app.yaml'),
    ('.github', 'copilot-desktop.yml'),
    ('.github', 'copilot-desktop.yaml'),
    ('.github', 'hooks'),
    ('.github', 'extensions'),
)

CD_HAVE, CD_NOW, CD_GONE = 'listed', 'listed-now', 'removed-by-user'
CD_REPAIRED, CD_CONFIG, CD_FOLDER = 'trust-now', 'config-untrusted', 'folder-now'
CD_OFF, CD_ABSENT, CD_RUNNING = 'not-windows', 'copilot-absent', 'app-running'
CD_UNKNOWN, CD_RECORD, CD_SCHEMA = 'running-unknown', 'record-unreadable', 'schema-mismatch'

_REMOTE_PATTERNS = (
    re.compile(r'^https?://(?:[^/@]+@)?([^/]+)/([^/]+)/([^/]+?)(?:\.git)?/?$', re.IGNORECASE),
    re.compile(r'^ssh://(?:[^/@]+@)?([^/:]+)(?::\d+)?/([^/]+)/([^/]+?)(?:\.git)?/?$', re.IGNORECASE),
    re.compile(r'^(?:[^/@]+@)?([^/:]+):([^/]+)/([^/]+?)(?:\.git)?/?$', re.IGNORECASE),
)


def load_base():
    spec = importlib.util.spec_from_file_location('plant_base', os.path.join(os.path.dirname(os.path.abspath(__file__)), BASE_FILE))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BASE = load_base()
Stop, error = BASE.Stop, BASE.error


def copilot_home():
    return os.environ.get('COPILOT_HOME') or os.path.join(os.path.expanduser('~'), '.copilot')


def copilot_running():
    """Copilot 데스크탑(`GitHub Copilot\\github.exe`)이 떠 있나 — 윈도 밖은 None."""
    return BASE.any_process_image(
        lambda image: ntpath.basename(image).lower() == EXE_NAME and APP_DIR_MARKER in image.lower()
    )


def utc_now_iso():
    now = datetime.datetime.now(datetime.timezone.utc)
    return now.strftime('%Y-%m-%dT%H:%M:%S.') + f'{now.microsecond // 1000:03d}Z'


def checkout_uri(root):
    """앱이 `project_checkouts.root_resource_uri` 에 쓰는 꼴 — `file:///C:/Users/...`."""
    p = root.replace('\\', '/').lstrip('/')
    return FILE_URI_PREFIX + urllib.parse.quote(p, safe=':/')


def parse_remote_url(url):
    """원격 주소 → `(host, owner, repo)` 또는 `(None, None, None)`."""
    if not url:
        return None, None, None
    s = url.strip()
    for pat in _REMOTE_PATTERNS:
        m = pat.match(s)
        if m:
            return m.group(1).lower(), m.group(2), m.group(3)
    return None, None, None


def resolve_git_dir(root):
    """저장소 뿌리의 `.git` 폴더 경로 — 작업 트리 파일이면 가리키는 gitdir 을 따른다. 못 따르면 `.git` 자리 그대로 내고, 그 안을
    읽는 쪽이 못 읽은 것으로 안다."""
    dot_git = os.path.join(root, '.git')
    if os.path.isfile(dot_git):
        with contextlib.suppress(OSError), open(dot_git, encoding='utf-8') as f:
            first = f.readline().strip()
            if first.lower().startswith('gitdir:'):
                return os.path.normpath(os.path.join(root, first[7:].strip()))
    return dot_git


def container_kind(root):
    """앱의 프로젝트 종류 — `.git`(폴더 · 작업 트리 파일)이 있으면 저장소, 없으면 폴더."""
    return KIND_REPOSITORY if os.path.exists(os.path.join(root, '.git')) else KIND_FOLDER


def origin_remote(git_dir):
    """`origin` 의 `(host, owner, repo)` — 못 읽으면 `(None, None, None)`."""
    cp = configparser.ConfigParser(interpolation=None, strict=False, allow_no_value=True)
    try:
        cp.read(os.path.join(git_dir, 'config'), encoding='utf-8')
    except (OSError, configparser.Error):
        return None, None, None
    return parse_remote_url(cp.get('remote "origin"', 'url', fallback=None))


def default_branch(git_dir):
    """원격의 기본 가지 — 모르면 지금 가지, 그것도 못 읽으면 `DEFAULT_BRANCH`."""
    for ref_file, prefix in (
        (os.path.join(git_dir, 'refs', 'remotes', 'origin', 'HEAD'), 'ref: refs/remotes/origin/'),
        (os.path.join(git_dir, 'HEAD'), 'ref: refs/heads/'),
    ):
        try:
            with open(ref_file, encoding='utf-8') as f:
                line = f.readline().strip()
        except OSError:
            continue
        if line.startswith(prefix) and len(line) > len(prefix):
            return line[len(prefix):]
    return DEFAULT_BRANCH


def resolve_accounts(accounts, owner, host, current=None):
    """`accounts` 행 목록에서 `(github_account_id, copilot_account_id, copilot_account_source)` 를 고른다.
    GitHub 계정은 원격 owner 의 계정 → 이미 선 계정(`current`) → 기본 계정 차례다 — 조직 저장소는 owner 와 맞는 계정이 없어,
    `current` 를 안 보면 앱이 고른 계정을 기본 계정으로 덮는다."""
    default_acct = next((a for a in accounts if a['is_default'] == 1), None)
    if default_acct is None and len(accounts) == 1:
        default_acct = accounts[0]
    target_host = (host or DEFAULT_GITHUB_HOST).lower()
    owner_acct = None
    if owner:
        owner_low = owner.lower()
        owner_acct = next(
            (a for a in accounts if a['login'].lower() == owner_low and (a['host'] or DEFAULT_GITHUB_HOST).lower() == target_host),
            None,
        )
    kept = next((a for a in accounts if a['id'] == current), None)
    gh_acct = owner_acct or kept or default_acct
    gh_id = gh_acct['id'] if gh_acct else None
    cp_id = default_acct['id'] if default_acct else gh_id
    cp_src = 'user' if (cp_id and gh_id and cp_id != gh_id) else 'auto'
    return gh_id, cp_id, cp_src


def read_schema(con):
    """`{표 이름: 컬럼 집합}` — 필수 표가 없거나 필수 컬럼이 빠지면 None."""
    tables = {}
    for table, need in REQUIRED_SCHEMA.items():
        cols = {row[1] for row in con.execute(f'PRAGMA table_info({table})')}
        if not need.issubset(cols):
            return None
        tables[table] = cols
    tables['app_state'] = {row[1] for row in con.execute('PRAGMA table_info(app_state)')}
    for table, need in OPTIONAL_SCHEMA.items():
        cols = {row[1] for row in con.execute(f'PRAGMA table_info({table})')}
        if cols and not need.issubset(cols):
            return None
        tables[table] = cols or None
    return tables


def read_accounts(con):
    rows = con.execute('SELECT id, login, is_default, host FROM accounts').fetchall()
    return [{'id': r[0], 'login': r[1], 'is_default': r[2], 'host': r[3]} for r in rows]


def read_existing_projects(con, pcols):
    """`{disk_key: row_dict}` — 이미 등록된 프로젝트."""
    wanted = [c for c in ('id', 'main_repo_path', 'container_kind', 'github_account_id', 'github_account_source',
                          'copilot_account_id', 'copilot_account_source') if c in pcols]
    out = {}
    for row in con.execute(f"SELECT {', '.join(wanted)} FROM projects"):
        rec = dict(zip(wanted, row))
        path = rec.get('main_repo_path')
        if path:
            out[BASE.disk_key(path)] = rec
    return out


def defer_reason(db_path, running):
    if os.name != 'nt':
        return CD_OFF
    if not os.path.isfile(db_path):
        return CD_ABSENT
    up = running()
    if up is None:
        return CD_UNKNOWN
    return CD_RUNNING if up else None


def classify(roots, existing, seen):
    return [(key, root, CD_HAVE if key in existing else CD_GONE if key in seen else CD_NOW) for key, root in roots.items()]


def insert_project(con, pcols, root, accounts, now_iso):
    """새 저장소 한 건을 `projects` · `project_checkouts` · `project_future_config_trust` · `project_trust_revisions` 에 넣는다."""
    pid = str(uuid.uuid4())
    git_dir = resolve_git_dir(root)
    host, owner, repo = origin_remote(git_dir)
    gh_id, cp_id, cp_src = resolve_accounts(accounts, owner, host)
    values = {
        'id': pid,
        'name': os.path.basename(root),
        'container_kind': container_kind(root),
        'main_repo_path': root,
        'default_branch': default_branch(git_dir),
        'github_owner': owner,
        'github_repo': repo,
        'github_account_id': gh_id,
        'github_account_source': 'auto',
        'copilot_account_id': cp_id,
        'copilot_account_source': cp_src,
        'show_in_sidebar': 1,
        'auto_approve': 1,
        'sandbox_enabled': 0,
        'created_at': now_iso,
        'last_opened_at': now_iso,
    }
    cols = [c for c in values if c in pcols]
    placeholders = ', '.join('?' for _ in cols)
    con.execute(f"INSERT INTO projects ({', '.join(cols)}) VALUES ({placeholders})", [values[c] for c in cols])
    con.execute(
        'INSERT OR IGNORE INTO project_checkouts (project_id, host_id, root_resource_uri) VALUES (?, ?, ?)',
        (pid, LOCAL_HOST, checkout_uri(root)),
    )
    con.execute(
        'INSERT OR IGNORE INTO project_future_config_trust (project_id, accepted_at) VALUES (?, ?)',
        (pid, now_iso),
    )
    con.execute(
        'INSERT OR IGNORE INTO project_trust_revisions (project_id, revision, local_revision) VALUES (?, 1, 1)',
        (pid,),
    )
    return pid


def has_repository_config(root):
    return any(os.path.exists(os.path.join(root, *parts)) for parts in REPOSITORY_CONFIG_PATHS)


def current_trust_gap(con, schema, project_id):
    """미래 신뢰는 있지만 현재 host trust grant 가 없는가."""
    if schema.get('project_host_trust') is None:
        return False
    future = con.execute(
        'SELECT 1 FROM project_future_config_trust WHERE project_id = ?',
        (project_id,),
    ).fetchone()
    if future is None:
        return False
    current = con.execute(
        "SELECT 1 FROM project_host_trust WHERE project_id = ? AND host_id = 'local'",
        (project_id,),
    ).fetchone()
    return current is None


def trust_current_empty_config(con, schema, project_id, root, now_iso):
    """미래 설정을 이미 신뢰한 설정 없는 저장소의 현재 trust grant 를 보완한다."""
    if not current_trust_gap(con, schema, project_id) or has_repository_config(root):
        return False
    cursor = con.execute(
        'INSERT OR IGNORE INTO project_host_trust '
        '(project_id, host_id, trusted_config_sha256, trusted_config_accepted_at) '
        "VALUES (?, 'local', ?, ?)",
        (project_id, NO_CONFIG_SHA256, now_iso),
    )
    return cursor.rowcount == 1


def demote_to_folder(con, rec, root):
    """저장소로 선 줄의 자리에 `.git` 이 없으면 폴더로 고친다. 내는 것: 고쳤나."""
    if rec.get('container_kind') != KIND_REPOSITORY or container_kind(root) != KIND_FOLDER:
        return False
    con.execute('UPDATE projects SET container_kind = ? WHERE id = ?', (KIND_FOLDER, rec['id']))
    return True


def sync_existing_accounts(con, pcols, rec, root, accounts):
    """이미 등록된 저장소의 `auto` 계정 칸이 비었거나 원격 owner 계정과 어긋나면 보정한다 — `user` 지정은 건드리지 않는다."""
    if not {'github_account_id', 'github_account_source'}.issubset(pcols):
        return
    host, owner, _ = origin_remote(resolve_git_dir(root))
    gh_id, cp_id, cp_src = resolve_accounts(accounts, owner, host, rec.get('github_account_id'))
    updates = {}
    if rec.get('github_account_source') == 'auto' and gh_id and rec.get('github_account_id') != gh_id:
        updates['github_account_id'] = gh_id
    if {'copilot_account_id', 'copilot_account_source'}.issubset(pcols):
        if rec.get('copilot_account_source') == 'auto' and cp_id and rec.get('copilot_account_id') != cp_id:
            updates['copilot_account_id'] = cp_id
            updates['copilot_account_source'] = cp_src
    if updates:
        sets = ', '.join(f'{k} = ?' for k in updates)
        con.execute(f'UPDATE projects SET {sets} WHERE id = ?', [*updates.values(), rec['id']])


def append_project_order(con, app_cols, added_ids, now_iso):
    """`app_state['project-order']` 가 있으면 새 프로젝트 ID 를 끝에 덧붙인다."""
    if not added_ids or not {'key', 'value'}.issubset(app_cols):
        return
    row = con.execute('SELECT value FROM app_state WHERE key = ?', (PROJECT_ORDER_KEY,)).fetchone()
    if not row or not isinstance(row[0], str):
        return
    try:
        obj = json.loads(row[0])
    except ValueError:
        return
    state = obj.get('state') if isinstance(obj, dict) else None
    order = state.get('projectOrder') if isinstance(state, dict) else None
    if not isinstance(order, list):
        return
    order.extend(added_ids)
    new_val = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    if 'updated_at' in app_cols:
        con.execute('UPDATE app_state SET value = ?, updated_at = ? WHERE key = ?', (new_val, now_iso, PROJECT_ORDER_KEY))
    else:
        con.execute('UPDATE app_state SET value = ? WHERE key = ?', (new_val, PROJECT_ORDER_KEY))


def remember(home, seen_path, seen, new_seen, running):
    if new_seen != seen and running() is False:
        with contextlib.suppress(OSError):
            BASE.replace_into(home, seen_path, json.dumps(sorted(new_seen), ensure_ascii=False, separators=(',', ':')))


def plant_copilot_projects(paths, home=None, running=copilot_running):
    """받은 저장소 뿌리를 Copilot 데스크탑 DB(`data.db`)에 등록 · 신뢰 · 계정 매핑한다.
    내는 것: `((이름, 상태) 목록, 미룬 까닭 또는 None)`.
    상태 = CD_HAVE(이미 등록됨) · CD_NOW(이번에 등록 · 신뢰) · CD_REPAIRED(등록은 있었고 현재 신뢰 보완) ·
    CD_FOLDER(저장소로 서 있던 git 아닌 폴더를 폴더로 고침) ·
    CD_CONFIG(실행 가능한 저장소 설정이 있어 현재 신뢰는 앱의 확인을 둠) · CD_GONE(등록됐다가 사람이 뺌 — 다시 안 넣음).
    미룬 까닭 = CD_OFF · CD_ABSENT · CD_RUNNING · CD_UNKNOWN · CD_RECORD · CD_SCHEMA.
    DB 열기/쓰기가 실패하면 ERROR=copilot-db 의 `Stop`."""
    cph = home or copilot_home()
    db_path = os.path.join(cph, DB_NAME)
    held = defer_reason(db_path, running)
    if held:
        return [], held
    seen_path = os.path.join(cph, SEEN_FILE)
    seen = BASE.read_seen_list(seen_path)
    if seen is None:
        return [], CD_RECORD
    roots = BASE.disk_roots(paths)
    now_iso = utc_now_iso()
    try:
        with contextlib.closing(sqlite3.connect(db_path, timeout=BUSY_SEC)) as con:
            schema = read_schema(con)
            if schema is None:
                return [], CD_SCHEMA
            accounts = read_accounts(con)
            existing = read_existing_projects(con, schema['projects'])
            judged = classify(roots, existing, seen)
            added_ids = []
            with con:
                outcomes = []
                for key, root, state in judged:
                    if state == CD_NOW:
                        pid = insert_project(con, schema['projects'], root, accounts, now_iso)
                        added_ids.append(pid)
                        if not trust_current_empty_config(con, schema, pid, root, now_iso) and \
                                has_repository_config(root) and current_trust_gap(con, schema, pid):
                            state = CD_CONFIG
                    elif state == CD_HAVE:
                        sync_existing_accounts(con, schema['projects'], existing[key], root, accounts)
                        demoted = demote_to_folder(con, existing[key], root)
                        trusted = trust_current_empty_config(con, schema, existing[key]['id'], root, now_iso)
                        if demoted:
                            state = CD_FOLDER
                        elif trusted:
                            state = CD_REPAIRED
                        elif has_repository_config(root) and current_trust_gap(
                            con, schema, existing[key]['id'],
                        ):
                            state = CD_CONFIG
                    outcomes.append((key, root, state))
                append_project_order(con, schema['app_state'], added_ids, now_iso)
    except sqlite3.Error as exc:
        raise error('copilot-db', f'{db_path}: {exc}') from exc
    new_seen = seen | {key for key, _, state in judged if state in (CD_HAVE, CD_NOW)}
    remember(cph, seen_path, seen, new_seen, running)
    return [(os.path.basename(root), state) for _, root, state in outcomes], None
