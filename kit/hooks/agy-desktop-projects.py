"""agy 데스크탑(Antigravity)의 프로젝트 목록에 작업 루트 저장소를 더한다 — 세션 훅이 `plant_agy_projects` 를 부른다.

**왜 있나.** 맨바닥 설치 뒤 Antigravity 를 열면 프로젝트 목록이 비어 사람이 저장소마다 더한다. Codex 데스크탑(0126)과 같은 손을
덜어 준다.

**어디에 쓰나**(Antigravity 2.22.0 · #162 조사). 프로젝트 하나에 파일 하나 — `~/.gemini/config/projects/<uuid>.json`(protobuf
`exa.project_pb.Project` 를 JSON 으로). 언어 서버가 그 폴더를 지켜 목록을 화면에 민다. 사람이 프로젝트를 지우면 파일이 사라질 뿐
묘비가 없다.
  새 파일 — `{"id": <uuid4>, "name": <폴더 이름>, "projectResources": {"resources": [{"gitFolder": {"folderUri": <U>}}]},
  "isWorkspaceOnly": false}`. `settings` 칸은 안 넣는다 — 프로젝트 설정이 전역 Turbo(0127)를 가린다.
  `U` 는 앱이 짓는 꼴(VS Code 의 `URI.file(…).toString()`) — `file:///` + 드라이브 소문자 + `%3A` + 슬래시 경로, 나머지 글자는 퍼센트
  인코딩하고 `/` 는 둔다.
  임시 파일은 `~/.gemini/config/` 에 쓰고 이름 바꾸기로 `projects/` 에 넣는다 — 지켜보는 언어 서버가 반쯤 쓴 파일을 안 읽게.

**안 쓰는 것.**
  - 이미 선 저장소 — 그 폴더의 읽히는 `*.json` 가운데 그 뿌리를 `folderUri` 로 든 것이 있으면(디코딩한 경로를 대소문자 없이)
  - 사람이 뺀 저장소 — 목록에 한 번 선 뿌리를 우리 기록(`~/.gemini/config/.paisetup-agy-projects.json`)에 남기고, 거기 있는데 지금
    없으면 다시 안 넣는다. 기록이 `projects/` 밖인 까닭 — 그 안의 못 읽는 파일은 앱이 기본값으로 덮는다. 기록이 없을 때만 「본 적
    없음」이고, 있는데 못 읽으면 아무것도 안 쓰고 미룬다. 기록은 쓴 뒤에도 앱이 안 떠 있다고 가렸을 때만 남긴다 — 그 사이 떴으면 앱이
    새 파일을 못 봤을 수 있다
  - 앱이 떠 있을 때(실행 파일 `Antigravity.exe`) · 떠 있나를 못 가렸을 때 · agy 가 서지 않은 PC(`~/.gemini/config/` 가 없다) · 윈도 밖
"""

import contextlib
import importlib.util
import json
import ntpath
import os
import urllib.parse
import uuid

CONFIG_REL = ('.gemini', 'config')
PROJECTS_DIR = 'projects'
PROJECT_EXT = '.json'
SEEN_FILE = '.paisetup-agy-projects.json'
EXE_NAME = 'antigravity.exe'                # 떠 있나 — 실행 파일 이름을 소문자로 견준다(제거 프로그램은 이름이 다르다)
RESOURCES, PROJECT_RESOURCES, GIT_FOLDER, FOLDER_URI = 'resources', 'projectResources', 'gitFolder', 'folderUri'
FILE_SCHEME = 'file://'
BASE_FILE = 'plant-base.py'                 # 심기 도우미들의 바탕(곁 파일) — 떠 있나 · 기록 읽기 · 옆에 쓰고 옮기기 · 한 줄 계약
AP_HAVE, AP_NOW, AP_GONE = 'listed', 'listed-now', 'removed-by-user'
AP_OFF, AP_ABSENT, AP_RUNNING = 'not-windows', 'agy-absent', 'app-running'
AP_UNKNOWN, AP_RECORD = 'running-unknown', 'record-unreadable'


def load_base():
    spec = importlib.util.spec_from_file_location('plant_base', os.path.join(os.path.dirname(os.path.abspath(__file__)), BASE_FILE))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BASE = load_base()
Stop, error = BASE.Stop, BASE.error   # `Stop` 은 심기 몸통이 `mod.Stop` 으로 잡는다


def config_dir():
    return os.path.join(os.path.expanduser('~'), *CONFIG_REL)


def agy_running():
    """Antigravity 가 떠 있나 — 윈도 밖은 None."""
    return BASE.any_process_image(lambda image: ntpath.basename(image).lower() == EXE_NAME)


def folder_uri(root):
    """앱이 짓는 `folderUri` — VS Code 의 `URI.file(root).toString()`: 드라이브 글자 소문자 · `:` 는 `%3A` · `/` 는 두고 나머지는
    퍼센트 인코딩. UNC 는 권한(소문자)을 `file://` 뒤에 둔다."""
    p = root.replace('\\', '/')
    if p.startswith('//'):
        authority, _, rest = p[2:].partition('/')
        return FILE_SCHEME + urllib.parse.quote(authority.lower(), safe='') + urllib.parse.quote('/' + rest, safe='/')
    if len(p) >= 2 and p[1] == ':':
        return FILE_SCHEME + '/' + p[0].lower() + '%3A' + urllib.parse.quote(p[2:], safe='/')
    return FILE_SCHEME + urllib.parse.quote(p if p.startswith('/') else '/' + p, safe='/')


def uri_key(uri):
    """`folderUri` → 대소문자 없이 견줄 윈도 경로 — `file://` 이 아니면 None."""
    if not isinstance(uri, str) or not uri.lower().startswith(FILE_SCHEME):
        return None
    authority, _, path = uri[len(FILE_SCHEME):].partition('/')
    path = urllib.parse.unquote('/' + path)
    if authority:
        v = '//' + urllib.parse.unquote(authority) + path
    elif len(path) >= 3 and path[0] == '/' and path[2] == ':':
        v = path[1:]
    else:
        v = path
    return os.path.normcase(v.replace('/', '\\'))


def listed_keys(pdir):
    """`projects/` 의 읽히는 파일이 든 저장소 뿌리(견줄 꼴) — 못 읽는 파일은 앱이 덮을 것이라 「없다」로 본다."""
    keys = set()
    for name in (os.listdir(pdir) if os.path.isdir(pdir) else ()):
        if not name.lower().endswith(PROJECT_EXT):
            continue
        try:
            with open(os.path.join(pdir, name), encoding='utf-8-sig') as f:
                obj = json.load(f)
        except (OSError, ValueError):
            continue
        res = obj.get(PROJECT_RESOURCES) if isinstance(obj, dict) else None
        for r in (res.get(RESOURCES) or []) if isinstance(res, dict) else ():
            folder = r.get(GIT_FOLDER) if isinstance(r, dict) else None
            key = uri_key(folder.get(FOLDER_URI)) if isinstance(folder, dict) else None
            if key:
                keys.add(key)
    return keys


def write_project(cfg, pdir, root):
    """새 프로젝트 파일 하나 — 앱의 꼴(두 칸 들여쓰기 · 끝 줄바꿈 없음 · 한글 그대로)이다."""
    new_id = str(uuid.uuid4())
    obj = {'id': new_id, 'name': os.path.basename(root),
           PROJECT_RESOURCES: {RESOURCES: [{GIT_FOLDER: {FOLDER_URI: folder_uri(root)}}]}, 'isWorkspaceOnly': False}
    os.makedirs(pdir, exist_ok=True)
    BASE.replace_into(cfg, os.path.join(pdir, new_id + PROJECT_EXT), json.dumps(obj, ensure_ascii=False, indent=2))


def defer_reason(cfg, running):
    """미룰 까닭 — AP_OFF(윈도 밖) · AP_ABSENT(agy 설정 폴더 없음) · AP_UNKNOWN(떠 있나 못 가림) · AP_RUNNING(떠 있다). 해도 되면 None."""
    if os.name != 'nt':
        return AP_OFF
    if not os.path.isdir(cfg):
        return AP_ABSENT
    up = running()
    if up is None:
        return AP_UNKNOWN
    return AP_RUNNING if up else None


def unique_roots(paths):
    """받은 뿌리 → {견줄 꼴: 실제 경로} — 같은 폴더는 한 번만 센다."""
    roots = {}
    for p in paths:
        d = os.path.realpath(p)
        roots.setdefault(os.path.normcase(d), d)
    return roots


def classify(roots, listed, seen):
    """뿌리마다 `(견줄 꼴, 뿌리, 상태)` — AP_HAVE(목록에 섰다) · AP_GONE(섰다가 사람이 뺐다) · AP_NOW(새로 더할 것)."""
    return [(key, root, AP_HAVE if key in listed else AP_GONE if key in seen else AP_NOW) for key, root in roots.items()]


def write_new(cfg, pdir, judged):
    """AP_NOW 인 뿌리마다 프로젝트 파일을 쓴다 — 못 쓰면 ERROR=agy-write 의 `Stop`(앞서 쓴 것은 그대로다)."""
    for _, root, state in judged:
        if state == AP_NOW:
            try:
                write_project(cfg, pdir, root)
            except OSError as exc:
                raise error('agy-write', f'{pdir}: {exc}') from exc


def remember(cfg, seen_path, seen, new_seen, running):
    """우리 기록을 남긴다 — 떴거나 못 가렸으면 안 남긴다(다음 판이 다시 본다). 못 적어도 다음 판이 목록에 선 것을 보고 다시 적는다."""
    if new_seen != seen and running() is False:
        with contextlib.suppress(OSError):
            BASE.replace_into(cfg, seen_path, json.dumps(sorted(new_seen), ensure_ascii=False, separators=(',', ':')))


def plant_agy_projects(paths, cfg=None, running=agy_running):
    """받은 저장소 뿌리를 agy 데스크탑 프로젝트로 하나씩 더한다 — `((이름, 상태) 목록, 미룬 까닭 또는 None)`.
    상태 = AP_HAVE(이미 어느 프로젝트의 폴더다) · AP_NOW(이번에 더했다) · AP_GONE(목록에 섰다가 사람이 뺐다 — 안 넣었다).
    미룬 까닭 = AP_OFF(윈도 밖) · AP_ABSENT(agy 가 서지 않았다) · AP_RUNNING(앱이 떠 있다) · AP_UNKNOWN(떠 있나를 못 가렸다) ·
    AP_RECORD(우리 기록을 못 읽었다) — 미룬 판은 아무것도 안 쓴다.
    `cfg` 는 `~/.gemini/config` 자리를 못박는다(검사용). 폴더를 못 읽으면 ERROR=agy-projects · 못 쓰면 ERROR=agy-write 의 `Stop`."""
    cfg = cfg or config_dir()
    why = defer_reason(cfg, running)
    if why:
        return [], why
    seen_path = os.path.join(cfg, SEEN_FILE)
    seen = BASE.read_seen_list(seen_path)
    if seen is None:
        return [], AP_RECORD
    pdir = os.path.join(cfg, PROJECTS_DIR)
    try:
        listed = listed_keys(pdir)
    except OSError as exc:
        raise error('agy-projects', f'{pdir}: {exc}') from exc
    roots = unique_roots(paths)
    judged = classify(roots, listed, seen)
    write_new(cfg, pdir, judged)
    remember(cfg, seen_path, seen, seen | {k for k in roots if k in listed} | {k for k, _, st in judged if st == AP_NOW}, running)
    return [(os.path.basename(root), st) for _, root, st in judged], None
