# shellcheck disable=SC2034,SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 세션 상태를 심는다 — 한 프로세스가 다 한다. 늘 0 · 다 못 심었으면 PC_WIDE_FAIL=1 · 찍는 줄은 stdout ────────────────────────
#   드는 것: 홈 SessionStart 훅 · 작업 루트 저장소들의 폴더 신뢰(고른 도구마다 · VS Code 자체) · 데스크탑 앱 상태(아래 「폴더
#   신뢰」 칸 머리말). 읽는 값 MODE · PROJECT_DIR · CONFIG_ROOT · `home_hook_*` 셋.
#   명시한 설치(`--install`)와 심기만(`--plant`)이 부른다 — 설치기 · 로그온 자동 실행 · 사람이 바로 돌린 deploy.ps1 의 저장소마다
#   부름 · 리눅스 설정 스크립트. 심기만은 설정 저장소가 없는 PC 에서도 돈다 — 그때 고른 제품은 몸통 곁의 손(홈 씨앗에 함께
#   실린다)이 읽고, 부른 자리(홈 씨앗)는 저장소가 아니라 거는 집합에 안 넣는다(작업 루트 훑기만).
#   세션은 안 부른다 — 폴더 신뢰 창은 훅보다 먼저 떠 세션이 제 저장소에는 늘 늦고, VS Code 세션에서는 VS Code 가 떠 있어
#   그 칸이 미루기만 한다. 로그온마다 자동 실행이 바깥 `--install` 로 이것을 지난다.
# ⚠ 홈 설정 파일에서 SessionStart 밖은 안 건드린다 — Claude 도구 훅 등록은 갈 곳 표의 손이 같은 파일에 놓는다(`tool_homes`).
#   손은 SessionStart 를 안 건드리고 여기는 그 밖을 안 건드린다 — 한쪽이 상대의 항목을 제 것으로 읽으면 PC 전체 일이 도는
#   세션마다 둘이 번갈아 고쳐 쓴다.
# 파이썬을 한 번만 띄우고 그 안에서 다 한다 — 윈도우에서는 프로세스 뜨는 값이 일 자체보다 크다. 해석기가 못 뜨는 것은
#   종료코드로 안다(윈도우의 `python3` 는 부르면 49 로 죽는 스토어 껍데기다) — 존재로 묻지 않고 불러 보고 지면 말한다. 진
#   뒤에만 해석기를 한 번 더 띄워 「못 뜬다」와 「죽었다」를 가른다 — 성한 길은 프로세스 하나다.
# 옛 항목을 지운다 — 명령 글자가 바뀌면 옛 항목이 남아 옛 고리가 같이 돈다. 우리 꼴(작업 루트를 훑는 고리를 든 명령 —
#   `home_hook_shape`)만 걷고, 무엇을 걷었는지 화면에 댄다.
plant_session_state() {
  _pse="$(mktemp)"   # stderr 를 받아 둔다 — 「못 부른다」와 「죽었다」를 가르는 물증이다
  _psp="$PROJECT_DIR"; _psh="${CONFIG_ROOT:+$CONFIG_ROOT/.claude/hooks/tool-homes.py}"
  if [ "$MODE" = plant ]; then
    _psp=""
    [ -n "$_psh" ] || _psh="${_self%/*}/tool-homes.py"
  fi
  _pss="$("$PY_CMD" - "$HOME/.claude/settings.json" "$(home_hook_cmd)" "$_psp" "$(home_hook_root)" \
    "$_psh" "${_self%/*}/codex-hook-trust.py" "$MODE" "$(home_hook_shape)" "$(home_hook_matcher)" \
    <<'PSSEOF' 2>"$_pse"
import contextlib, functools, importlib.util, json, os, pathlib, re, sys, tempfile

sys.dont_write_bytecode = True   # 불러 쓰는 손 · 도우미 곁에 캐시를 흘리지 않는다 — 씨앗 자리는 거울로 깔린다
settings, cmd, proj, root, hand, codex_helper, mode, shape, matcher = sys.argv[1:10]
if not shape:   # 빈 자는 모든 항목에 맞아 사람의 SessionStart 까지 걷는다 — 쓰기 전에 죽는다
    sys.exit("홈 훅 꼴(home_hook_shape)을 못 받았다")
install = mode in ("install", "plant")   # 명시한 설치 · 심기만 — 할 일이 없는 칸도 줄을 남기고, Codex 를 띄워 신뢰를 적을 수 있다
msgs = []
failed = False   # 다 못 심었다 — 끝에서 3 으로 알린다. 셸이 표식에 판을 안 적는다


def save(path, cfg, like=None, head=""):
    """JSON 으로 옆에 쓰고 옮긴다. like — 원래 글(새 파일은 빈 글). 주면 그 줄끝(LF · CRLF)과 끝 줄바꿈 유무를 따르고,
    안 주면 이 판의 기본(끝에 줄바꿈)이다. 들여쓰기는 두 칸 — Claude 가 제 설정을 쓰는 꼴과 같다. head — JSON 앞에 그대로
    다시 쓸 글(원래 글 머리의 주석 줄 · 줄끝 그대로)."""
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d)
    nl = None if like is None else ("\r\n" if "\r\n" in like else "\n")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline=nl) as f:
            f.write(head.replace("\r\n", "\n") if nl else head)
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            if like is None or like.endswith("\n"):
                f.write("\n")
        os.replace(tmp, path)
        return True
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False


def load_module(name, path):
    """파일 경로의 모듈을 부른다 — 이름에 `-` 가 들어 import 문으로는 못 부른다. 못 불러오면 예외가 그대로 올라간다."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@functools.lru_cache(maxsize=None)
def load_hand():
    """갈 곳 표의 손 모듈 — 손이 없는 자리는 None. 못 불러오면 예외가 그대로 올라간다."""
    if not hand or not os.path.isfile(hand):
        return None
    return load_module("tool_homes_hand", hand)


def hand_lock():
    """갈 곳 표의 손과 같은 잠금 — 손도 같은 홈 settings.json 을 통째로 읽고 고쳐 쓴다(훅 등록).
    잠금은 손의 것을 불러 쓴다(자리 · 기다림 · 못 잡으면 `Busy`). 손이 없는 자리는 잡을 상대도 없어 그냥 간다."""
    mod = load_hand()
    if mod is None:
        return contextlib.nullcontext()
    home = pathlib.Path(os.path.dirname(os.path.dirname(os.path.abspath(settings))))
    return mod.Lock(home / mod.HUB)


# 홈 SessionStart 훅 — 우리 옛 꼴은 걷고 지금 꼴만 남긴다
# 우리 꼴만 걷는다 — 자는 셸의 `home_hook_shape` 한 자리가 든다. 이름에 `session-start.sh` 가 든 다른 항목은 그 사람의 것이다.
OUR_HOME_CMD = re.compile(shape)


# ⚠ 「없음」과 「못 읽음」을 가른다(아래 Claude 신뢰의 `~/.claude.json` 과 같은 규율). 못 읽은 파일을 빈 설정으로 보고
#   쓰면 훅 항목만 남기고 사람의 설정(model · env · permissions)을 통째로 덮는다 — 손으로 고친 직후가 파일이 깨지기 가장
#   쉬운 순간이다. 그래서 없을 때만 빈 설정에서 시작하고, 못 읽으면 쓰지 않고 알린다. BOM 은 읽는다(`utf-8-sig`) —
#   윈도우 편집기가 붙이는 것이라 깨진 것이 아니다.
def plant_home_hook():
    global failed
    cfg_ok = True
    try:
        with open(settings, encoding="utf-8-sig") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict):
            raise ValueError("최상위가 객체가 아니다")
    except FileNotFoundError:
        cfg = {}
    except (OSError, ValueError):
        cfg, cfg_ok, failed = {}, False, True
        msgs.append("  ! 홈 settings.json 을 못 읽었다 — 덮어쓰지 않았다. JSON 문법을 고치면 다음 설치가 훅을 심는다")
    entries = cfg.setdefault("hooks", {}).setdefault("SessionStart", [])
    have, dropped, fixed = False, [], False
    for e in entries:
        keep = []
        for h in e.get("hooks", []):
            c = h.get("command", "")
            if c == cmd:
                # 글자는 지금 것인데 걸리는 사건(matcher)이 다른 항목 — 한 항목의 사건은 그 안의 훅 모두에 걸리므로, 우리만 든
                #   항목은 사건을 고치고 사람 훅과 같이 든 항목은 우리 것만 떼어 제 항목으로 다시 심는다(아래 `not have`)
                if e.get("matcher") == matcher:
                    have = True
                    keep.append(h)
                elif len(e.get("hooks", [])) == 1:
                    e["matcher"] = matcher
                    have, fixed = True, True
                    keep.append(h)
                else:
                    fixed = True
            elif OUR_HOME_CMD.search(c):
                dropped.append(c)
            else:
                keep.append(h)
        e["hooks"] = keep
    entries[:] = [e for e in entries if e.get("hooks")]
    if not have:
        entries.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd, "timeout": 600}]})
    if cfg_ok and (not have or dropped or fixed):
        if save(settings, cfg):
            if not have:
                msgs.append("  홈 SessionStart 훅 — 심었다")
            elif fixed:
                msgs.append("  홈 SessionStart 훅 — 걸리는 사건을 %s 로 맞췄다" % matcher)
            for c in dropped:
                msgs.append("  홈 SessionStart 훅 — 옛 항목을 걷었다: %s" % c[:70])
        else:
            msgs.append("  ! 홈 settings.json 을 못 썼다 — 쓰기 권한을 본다")
            failed = True


# 읽기부터 쓰기까지 손의 잠금 안에서 한다 — 두 세션이 함께 돌면 한쪽의 고침이 다른 쪽의 통째 쓰기에 덮인다.
#   못 잡거나 손을 못 불러오면 이번엔 안 심고 3 으로 알린다 — 다음 설치가 다시 심는다.
try:
    with hand_lock():
        plant_home_hook()
except Exception as e:  # 손의 `Busy` · 손을 못 불러옴
    failed = True
    msgs.append("  ! 홈 SessionStart 훅 — 손의 잠금을 못 잡아 이번엔 안 심었다(다음 설치가 다시 심는다): %s" % e)

# 폴더 신뢰 — 작업 루트의 우리 저장소에만, 고른 도구(Claude · Codex · agy · Copilot)마다 건다. VS Code 자체의 작업 영역 신뢰는
#   고른 도구와 관계없이 VS Code 가 있으면 건다. 고른 도구의 데스크탑 앱 프로젝트 목록(Codex · agy · Copilot)과 Codex 데스크탑의 기본
#   권한도 이 칸이 같은 규칙(떠 있으면 미룸 · 사람이 뺀 것은 둠)으로 든다.
# 거는 집합은 하나다(`targets`) — 이 저장소와 작업 루트 바로 아래 저장소 가운데 세션 훅(`.claude/hooks/session-start.sh`)이
#   우리 표지를 든 것, 그리고 작업 루트의 작업 폴더(`WORK_DIR` — 표지 없이도 건다). 네 도구 · VS Code · 데스크탑 목록이 다 이
#   목록을 받는다. 그 밖의 폴더는 그대로 묻는다. 신뢰 창은 도구가
#   훅보다 먼저 띄우므로 저장소를 처음 열기 전에 서 있어야 한다 — 설치기 · 로그인 자동 실행이 부르는 `--install` 이 그 자리다.
# 고른 제품은 손이 읽는 그대로 읽는다(사용자 값이 먼저 · 비면 Claude 만). 손을 못 부르면 Claude 는 비었을 때의 뜻대로
#   걸고, Codex · agy · Copilot 은 안 건다 — 고른 줄 모르는 도구에 신뢰를 넓히지 않는다.
# 다 손이 쓰는 파일이 아니라 손의 잠금을 안 잡는다. `~/.claude.json` 은 Claude 가, Codex 설정은 Codex 의 쓰는 자(판
#   맞추기)가, agy · Copilot 설정은 그 도구가 경합을 든다. VS Code 의 DB 는 도우미가 SQLite 거래로 든다.
# 역슬래시는 글자로 안 적고 `chr(92)` 로 짓는다 — 셸을 지나는 글에 박은 역슬래시는 인용 꼴에 따라 삼켜질 수 있다.
BS = chr(92)
CLAUDE, CODEX, AGY, COPILOT = "claude", "codex", "agy", "copilot"   # 고른 제품 값의 이름 — 갈 곳 표의 도구 이름이다
import glob as _glob
# 우리 표지 — 원본은 설치기 `install.ps1` 의 `Test-OurMark` 다. 설치기는 파워셸 · 여기는 파이썬이라 가리킬 수 없어 같은
#   정규식을 여기서 짓는다 — 어긋나면 설치기가 넘긴 훅과 신뢰를 거는 훅이 다른 답을 낸다. 같은 값이어야 한다는 약속은
#   두 저장소에 걸쳐 사람이 맞춘다. `-match` 처럼 대소문자를 안 가리고, 못 읽으면 우리 것이 아니다.
OUR_HOOK = (".claude", "hooks", "session-start.sh")
# 작업 폴더 — 설치기가 작업 루트 아래 늘 짓는 자리(`install.ps1` 의 `$WorkDirName` · 두 이름이 같은가는 `scripts/check-home-hook.sh`
#   가 잰다). 설정 저장소를 안 받은 사람도 처음 여는 자리에 신뢰 창이 안 뜨게, 우리 표지가 없어도 있으면 건다.
WORK_DIR = "work"
MARK_LINES = 12
_MARK_AT = re.escape("claude-config/" + "/".join(OUR_HOOK))
OUR_MARK = re.compile(r"^\s*(#|//).*(?:(?:진본|원본)은 " + _MARK_AT + r" 다|\(진본: " + _MARK_AT + r"\))", re.IGNORECASE)
GITDIR_PREFIX = "gitdir:"


def our_hook(repo):
    try:
        with open(os.path.join(repo, *OUR_HOOK), encoding="utf-8-sig", errors="replace") as f:
            return any(OUR_MARK.match(ln) for _, ln in zip(range(MARK_LINES), f))
    except OSError:
        return False


def main_checkout(p):
    """git 작업 트리면 그 본 저장소 — `.git` 이 파일이고 그 `gitdir` 에 `commondir` 이 있으면 작업 트리다. 작업 트리를 못 풀면
    None(뺀다) — 작업 트리마다 신뢰 줄 · 데스크탑 프로젝트가 생기고 지우면 찌꺼기로 남는다. `gitdir` 이 없는 `.git` 파일(본
    저장소에서 걷힌 작업 트리)도 못 푼 것이다. 작업 트리가 아니면 그대로."""
    dotgit = os.path.join(p, ".git")
    if not os.path.isfile(dotgit):
        return p
    try:
        with open(dotgit, encoding="utf-8") as f:
            line = f.readline().strip()
        if not line.startswith(GITDIR_PREFIX):
            return None
        gitdir = os.path.join(p, line[len(GITDIR_PREFIX):].strip())   # 절대 경로면 그대로 선다
        if not os.path.isdir(gitdir):
            return None
        common_file = os.path.join(gitdir, "commondir")
        if not os.path.isfile(common_file):
            return p   # 하위 모듈 — 제 저장소다
        with open(common_file, encoding="utf-8") as f:
            common = os.path.normpath(os.path.join(gitdir, f.readline().strip()))
    except OSError:
        return None
    return os.path.dirname(common) if os.path.basename(common) == ".git" else None


# 겹침은 경로를 고른 꼴로 가린다 — 이 저장소는 문지기가 넘긴 철자(`C:/…/x`)로, 작업 루트 아래는 훑은 철자(`C:/…\x`)로 와 글자가 갈린다.
#   집합에는 처음 온 철자를 둔다. 윈도는 대소문자도 안 가린다(`normcase`).
targets, _target_keys = [], set()
_work = os.path.join(root, WORK_DIR)
_work_key = os.path.normcase(os.path.normpath(_work))
for t in ([proj] if proj else []) + [os.path.dirname(os.path.dirname(os.path.dirname(h)))
                   for h in _glob.glob(os.path.join(root, "*", *OUR_HOOK))] + ([_work] if os.path.isdir(_work) else []):
    r = main_checkout(t)
    k = r and os.path.normcase(os.path.normpath(r))
    if r and k not in _target_keys and (our_hook(r) or k == _work_key):
        targets.append(r)
        _target_keys.add(k)


def picked():
    """고른 제품 가운데 이 칸이 거는 넷 — 손을 못 부르면 None."""
    mod = load_hand()
    if mod is None:
        return None

    class Quiet(mod.Out):   # 모르는 이름은 손이 놓는 자리에서 알린다 — 여기는 넷이 들었나만 본다
        def line(self, text):
            pass
    return mod.read_cond(mod.COND_PICK, None, (CLAUDE, CODEX, AGY, COPILOT), Quiet())


try:
    tools, pick_why = picked(), "갈 곳 표의 손이 없다"
except Exception as e:  # 손을 못 불러옴
    tools, pick_why = None, "손을 못 불렀다: %s" % e


# Claude — `~/.claude.json`(`CLAUDE_CONFIG_DIR` 가 서면 그 안)의 `projects` 에 건다. Claude 는 철자 그대로 맞추므로 받은 철자와
#   사람이 치는 철자(`typed_spellings`)마다 구분자 두 벌 × 드라이브 글자 두 벌로 건다(윈도 — 저장소마다 여덟 남짓). 드라이브
#   글자도 두 벌인 까닭 — 우리 경로는 `C:` 로 오는데 VS Code 는 드라이브 글자를 소문자(`c:`)로 다룬다. 켜서 잃는 것이 없다.
# 더하기만 한다 — 철자 여럿 가운데 어느 쪽이 살아 있나는 PC 마다 달라, 지우는 규칙은 살아 있는 쪽을 지울 수 있다. 이미
#   다 켜져 있으면 안 쓴다 — 돌고 있는 Claude 가 쥔 파일이라 쓸 때마다 경합한다. 이 세션에는 안 먹을 수 있다 — Claude 가
#   제 메모리 판으로 나중에 덮으면 다음 세션부터 선다.
# ⚠ 없는 것과 못 읽은 것을 가른다 — 없으면 `projects` 만 든 파일을 새로 짓는다(첫 실행의 안내는 그대로 돌고 심은 항목은
#   산다). 못 읽은 것(앱이 쓰는 도중 · 깨졌다 · 꼴이 다르다)은 손대지 않고 진 것으로 알린다 — 안 알리면 진 판이 PC 전체
#   일의 표식에 「맞췄다」로 적힌다. 다시 거는 것은 다음 설치다. 쓸 때는 원래 글의 줄끝과 끝 줄바꿈을 따른다.
def _drive_cases(p):
    return {p[0].upper() + p[1:], p[0].lower() + p[1:]} if len(p) > 1 and p[1] == ":" else {p}


def disk_spelling(p):
    """그 자리의 디스크 철자 — 윈도면 `realpath`(대소문자를 디스크대로), 그 밖은 경로를 고른 꼴."""
    return os.path.realpath(p) if os.name == "nt" else os.path.normpath(p)


def typed_spellings(p):
    """사람이 그 자리를 여는 흔한 철자 — 디스크 철자와 통째 소문자에 드라이브 글자 두 벌(윈도). 철자 그대로 맞추는
    도구(Claude · agy)에 이 꼴을 다 건다 — 탐색기 · VS Code · 탭 완성은 디스크 철자를, 손으로 친 경로는 대개 통째 소문자를
    준다. 대소문자를 섞어 친 꼴은 못 덮는다. 윈도 밖은 철자가 하나다."""
    d = disk_spelling(p)
    if os.name != "nt":
        return [d]
    out = []
    for b in (d, d.lower()):
        for v in ((b[:1].upper() + b[1:], b[:1].lower() + b[1:]) if len(b) > 1 and b[1] == ":" else (b,)):
            if v not in out:
                out.append(v)
    return out


def plant_claude():
    global failed
    # 받은 철자 · 사람이 치는 철자마다 구분자 두 벌 × 드라이브 글자 두 벌
    forms = sorted({v for t in targets for b in {t, *typed_spellings(t), *([t.lower()] if os.name == "nt" else [])}
                    for f in (b.replace("/", BS), b.replace(BS, "/")) for v in _drive_cases(f)})
    cdir = os.environ.get("CLAUDE_CONFIG_DIR")
    tp = os.path.join(cdir or os.path.expanduser("~"), ".claude.json")
    shown = tp if cdir else "~/.claude.json"
    try:
        with open(tp, encoding="utf-8", newline="") as f:
            like = f.read()
        tcfg = json.loads(like)
        pr = tcfg.get("projects", {}) if isinstance(tcfg, dict) else None
        if not isinstance(pr, dict) or any(not isinstance(pr.get(k, {}), dict) for k in forms):
            raise ValueError("최상위 · projects · 그 항목이 객체가 아니다")
    except FileNotFoundError:
        like, tcfg = "", {}
    except (OSError, ValueError):
        failed = True
        msgs.append("  ! 신뢰(Claude) — %s 를 못 읽었다 — 손대지 않았다. 다음 설치가 다시 건다" % shown)
        return
    pr = tcfg.setdefault("projects", {})
    todo = [k for k in forms if not pr.get(k, {}).get("hasTrustDialogAccepted")]
    if not todo:
        if install:
            msgs.append("  신뢰(Claude) — 이미 다 걸려 있다 (%d 자리)" % len(forms))
        return
    for k in todo:
        pr.setdefault(k, {})["hasTrustDialogAccepted"] = True
    if save(tp, tcfg, like):
        msgs.append("  신뢰(Claude) — %s%d 자리에 걸었다 (다음 세션부터 안 묻는다)"
                    % ("" if like else "%s 이 없어 새로 짓고 " % shown, len(todo)))
    else:
        failed = True
        msgs.append("  ! 신뢰(Claude) — %s 를 못 썼다 — 다음 설치가 다시 건다" % shown)


def codex_helper_module():
    """몸통 곁의 Codex 신뢰 도우미 — 없으면 None."""
    if not os.path.isfile(codex_helper):
        return None
    return load_module("codex_hook_trust", codex_helper)


# Codex — 몸통 곁의 Codex 신뢰 도우미가 `config.toml` 의 `projects` 에 Codex 제 철자로 적는다(도우미 머리말).
# app-server 는 명시한 설치 · 심기만(MODE 가 install · plant)일 때만 띄운다 — 아니면 설정 파일만 보고 빈 자리를 말한다(Codex
#   가 느리거나 서면 오래 걸린다). 이 칸을 부르는 자리는 다 그 둘이다(plant_session_state 머리말).
# 못 걸어도 진 것으로 안 돌린다(표식은 적는다) — 진 까닭이 Codex 쪽에 있으면 다음 설치도 똑같이 져, 그때마다 PC 전체 일을
#   통째로 다시 돈다. 줄은 늘 남기고, 다시 거는 것은 다음 설치가 든다.
def plant_codex(mod):
    try:
        states, _ = mod.plant_projects(targets, mod.codex_home(None), start=install)
    except mod.Stop as s:
        msgs.append("  ! 신뢰(Codex) — 못 걸었다: %s" % s.line)
        return
    now = sum(1 for _, s in states if s == mod.P_NOW)
    kept = sum(1 for _, s in states if s == mod.P_KEPT)
    empty = sum(1 for _, s in states if s is None)
    if now:
        msgs.append("  신뢰(Codex) — %d 자리에 걸었다 (다음 열기부터 안 묻는다)" % now)
    if empty:
        msgs.append("  신뢰(Codex) — %d 자리가 비었다 — 세션은 Codex 를 안 띄운다. 다음 설치(로그인 자동 실행 · --install)가 건다"
                    % empty)
    if install and kept:
        msgs.append("  신뢰(Codex) — 사람이 「신뢰 안 함」으로 둔 %d 자리는 안 덮었다" % kept)
    if install and not (now or empty or kept):
        msgs.append("  신뢰(Codex) — 이미 다 걸려 있다 (%d 자리)" % len(states))


def say_held(label, mod, prefix, states, held, words):
    """심기 도우미의 결과 한 판을 말로 — 더한 수 · 안 풀리는 기록 · (설치에서만) 미룬 까닭 · 사람이 뺀 수 · 이미 다 든 수.
    `prefix` 는 도우미의 상태 낱말 머리(`DP_` · `AP_` · `VT_`)이고, `words` 는 그 판의 말이다 — now · record · gone · all 은 한 줄 글,
    held 는 미룬 까닭의 이름(`RUNNING` …) → 글."""
    now = sum(1 for _, s in states if s == getattr(mod, prefix + "NOW"))
    gone = sum(1 for _, s in states if s == getattr(mod, prefix + "GONE"))
    fixed = {}   # 도우미가 그 상태를 가진 판에서만 센다
    for word, name in (("repaired", "REPAIRED"), ("folder", "FOLDER"), ("config", "CONFIG")):
        state = getattr(mod, prefix + name, None)
        fixed[word] = sum(1 for _, s in states if state and s == state)
    if now:
        msgs.append(label + words["now"] % now)
    for word, count in fixed.items():
        if count:
            msgs.append(label + words[word] % count)
    if held == getattr(mod, prefix + "RECORD"):   # 저절로 안 풀린다 — 말 수를 줄이는 판(MODE 가 install 이 아님)에서도 알린다
        msgs.append("  ! " + label[2:] + words["record"])
    if not install:
        return
    for why, text in words["held"].items():
        if held == getattr(mod, prefix + why):
            msgs.append(label + text)
    if gone:
        msgs.append(label + words["gone"] % gone)
    if held is None and not (now or gone or any(fixed.values())):
        msgs.append(label + words["all"] % len(states))


# Codex 데스크탑 — 저장소 뿌리를 데스크탑 프로젝트 목록(제 상태 파일)에 더한다(도우미 `plant_desktop_projects`). 신뢰는
#   앞 칸이 이미 걸어, 더한 프로젝트는 열 때 안 묻는다. 데스크탑이 떠 있으면 안 쓰고 미룬다 — 이번 설치가 띄운 창은 설치기가
#   이 걸음 앞에서 닫는다. 사람이 목록에서 뺀 저장소는 다시 안 넣는다.
# 못 더해도 진 것으로 안 돌린다 — 신뢰와 같은 까닭이다. 다시 더하는 것은 다음 설치가 든다.
def plant_codex_desktop(mod):
    label = "  프로젝트(Codex 데스크탑) — "
    try:
        states, held = mod.plant_desktop_projects(targets, mod.codex_home(None))
    except mod.Stop as s:
        msgs.append("  ! 프로젝트(Codex 데스크탑) — 못 더했다: %s" % s.line)
        return
    say_held(label, mod, "DP_", states, held, {
        "now": "%d 개 더했다 (다음에 데스크탑을 열면 보인다)",
        "record": "우리 기록(%s)을 못 읽어 아무것도 안 더했다(사람이 뺀 것을 다시 넣지 않으려고)" % mod.DESKTOP_SEEN,
        "held": {"RUNNING": "데스크탑이 떠 있어 미뤘다 — 닫힌 뒤의 다음 설치가 더한다",
                 "UNKNOWN": "데스크탑이 떠 있는지 못 가려 미뤘다 — 다음 설치가 다시 본다",
                 "NEVER": "데스크탑을 아직 한 번도 안 띄웠다 — 띄운 뒤의 다음 설치가 더한다",
                 "OFF": "윈도에서만 더한다 — 건너뛰었다"},
        "gone": "사람이 목록에서 뺀 %d 개는 다시 안 넣었다", "all": "이미 다 들어 있다 (%d 개)"})


# Codex 데스크탑 권한 — 같은 상태 파일의 로컬 호스트 권한 모드를 「나 대신 승인」으로 쓴다(도우미 `plant_desktop_agent_mode`).
#   지금 값이 무엇이든 그 한 칸만 쓰고 기록은 안 남긴다 — 설치마다 다시 쓴다. 상태 파일이 없으면 안 짓고, 데스크탑이 떠 있으면 미룬다
#   (설치기는 이번에 깐 Codex 를 설치 끝에 로그인이 섰을 때만 닫고 부른다). 못 심어도 진 것으로 안 돌린다 — 프로젝트 칸과 같은 까닭이다.
def plant_codex_desktop_mode(mod):
    label = "  권한(Codex 데스크탑) — "
    try:
        state, held = mod.plant_desktop_agent_mode(mod.codex_home(None))
    except mod.Stop as s:
        msgs.append("  ! 권한(Codex 데스크탑) — 못 심었다: %s" % s.line)
        return
    if state == mod.DM_NOW:
        msgs.append(label + "새 대화의 기본을 「나 대신 승인」으로 심었다 (계정이 안 열면 앱이 「승인 요청」으로 둔다)")
    if not install:
        return
    if held == mod.DP_RUNNING:
        msgs.append(label + "데스크탑이 떠 있어 미뤘다 — 닫힌 뒤의 다음 설치가 심는다")
    elif held == mod.DP_UNKNOWN:
        msgs.append(label + "데스크탑이 떠 있는지 못 가려 미뤘다 — 다음 설치가 다시 본다")
    elif held == mod.DP_NEVER:
        msgs.append(label + "데스크탑을 아직 한 번도 안 띄웠다(상태 파일을 안 지어 둔다) — 띄운 뒤의 다음 설치가 심는다")
    elif held == mod.DP_OFF:
        msgs.append(label + "윈도에서만 심는다 — 건너뛰었다")
    elif state == mod.DM_HAVE:
        msgs.append(label + "이미 「나 대신 승인」이다")


# agy CLI · Copilot CLI — 제 설정 JSON 의 목록 하나에 저장소 뿌리를 한 줄씩 더한다(두 도구의 데스크탑 · VS Code 확장은 안
#   묻는다). 줄은 디스크 철자로 짓고(윈도 — `realpath`), 이미 섰나는 그 도구가 맞추는 법대로 가린다.
#   agy — `~/.gemini/antigravity-cli/settings.json` 의 `trustedWorkspaces`. 작업 폴더 글을 **철자 그대로** 맞춘다 — 대소문자만
#     다른 줄은 다른 자리라, 사람이 치는 철자(`typed_spellings` — 디스크 · 통째 소문자 × 드라이브 글자)마다 한 줄씩 건다
#   Copilot — `config.json`(`COPILOT_HOME` 이 서면 그 안, 아니면 `~/.copilot`)의 `trustedFolders`. 대소문자 없이 맞추고 아래
#     폴더까지 덮는다
# app-server 같은 것 없이 파일만 쓴다 — MODE 와 관계없이 건다. 새 파일은 두 도구가 제 설정을 쓰는 꼴(두 칸 · LF · 끝
#   줄바꿈)로 짓고, 있던 파일은 원래 줄끝 · 끝 줄바꿈을 따른다. 없던 파일을 지어도 두 도구가 첫 실행에 그대로 읽는다.
# ⚠ 머리의 `//` 주석 줄은 살린다 — Copilot 이 제 `config.json` 맨 위에 두 줄을 단다. 그 밖의 주석이 든 글은 못 읽는 글이다.
# 못 걸어도 진 것으로 안 돌린다 — Codex 와 같은 까닭이다. 못 읽는 파일은 그 도구의 것이라 다음 설치에도 못 읽는다.
#   손대지 않고 줄만 남기며, 다시 거는 것은 다음 설치가 든다.
LISTED_NEW_LIKE = "\n"   # save 에 넘기는 「원래 글」 — LF · 끝 줄바꿈
LINE_COMMENT = "//"


def listed_files():
    """{도구: (파일, 보일 이름, 목록 열쇠, 대소문자를 안 가리나)} — 목록 꼴로 신뢰를 드는 둘."""
    cph = os.environ.get("COPILOT_HOME")
    return {AGY: (os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli", "settings.json"),
                  "~/.gemini/antigravity-cli/settings.json", "trustedWorkspaces", False),
            COPILOT: (os.path.join(cph or os.path.join(os.path.expanduser("~"), ".copilot"), "config.json"),
                      os.path.join(cph, "config.json") if cph else "~/.copilot/config.json", "trustedFolders", True)}


def split_head(text):
    """(머리의 `//` 주석 줄들, 나머지 글) — 줄끝은 그대로 둔다."""
    lines = text.splitlines(keepends=True)
    n = 0
    while n < len(lines) and lines[n].lstrip().startswith(LINE_COMMENT):
        n += 1
    return "".join(lines[:n]), "".join(lines[n:])


def plant_listed(label, path, shown, key, fold):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            like = f.read()
        head, body = split_head(like)
        cfg = json.loads(body)
        ws = cfg.get(key, []) if isinstance(cfg, dict) else None
        if not isinstance(ws, list) or any(not isinstance(w, str) for w in ws):
            raise ValueError("최상위가 객체가 아니거나 %s 가 글 목록이 아니다" % key)
    except FileNotFoundError:
        like, head, cfg, ws = None, "", {}, []
    except (OSError, ValueError):
        msgs.append("  ! 신뢰(%s) — %s 를 못 읽었다 — 손대지 않았다. 다음 설치가 다시 건다" % (label, shown))
        return
    same = (lambda p: os.path.normcase(os.path.normpath(p))) if fold else os.path.normpath
    have = {same(w) for w in ws}
    roots = {}
    for t in targets:   # 대소문자를 가리는 도구(agy)는 사람이 치는 철자마다, 안 가리는 도구는 디스크 철자 하나로
        for s in ([disk_spelling(t)] if fold else typed_spellings(t)):
            roots.setdefault(same(s), s)
    todo = [p for k, p in roots.items() if k not in have]
    if not todo:
        if install:
            msgs.append("  신뢰(%s) — 이미 다 걸려 있다 (%d 자리)" % (label, len(roots)))
        return
    cfg[key] = ws + todo
    if save(path, cfg, LISTED_NEW_LIKE if like is None else like, head):
        msgs.append("  신뢰(%s) — %s%d 자리에 걸었다 (다음 열기부터 안 묻는다)"
                    % (label, "%s 이 없어 새로 짓고 " % shown if like is None else "", len(todo)))
    else:
        msgs.append("  ! 신뢰(%s) — %s 를 못 썼다 — 다음 설치가 다시 건다" % (label, shown))


# agy 데스크탑 — 몸통 곁의 도우미(`agy-desktop-projects.py`)가 저장소 뿌리를 Antigravity 의 프로젝트 목록(프로젝트 하나에
#   파일 하나)에 더한다. agy 를 고를 때만이다. 앱이 떠 있으면 미루고, 사람이 목록에서 뺀 저장소는 다시 안 넣는다.
# 못 더해도 진 것으로 안 돌린다 — Codex 데스크탑과 같은 까닭이다.
AGY_DESKTOP_HELPER = "agy-desktop-projects.py"
AGY_DESKTOP_BASE = "plant-base.py"   # 그 도우미가 곁에서 부르는 바탕 — 둘이 함께 실린다


def plant_agy_desktop():
    label = "  프로젝트(agy 데스크탑) — "
    path = os.path.join(os.path.dirname(codex_helper), AGY_DESKTOP_HELPER)   # 도우미는 다 몸통 곁에 실린다
    base = os.path.join(os.path.dirname(path), AGY_DESKTOP_BASE)
    for need in (path, base):
        if not os.path.isfile(need):
            msgs.append("  ! 프로젝트(agy 데스크탑) — 도우미가 몸통 곁에 없다(%s) — 못 더했다" % need)
            return
    mod = load_module("agy_desktop_projects", path)
    try:
        states, held = mod.plant_agy_projects(targets)
    except mod.Stop as s:
        msgs.append("  ! 프로젝트(agy 데스크탑) — 못 더했다: %s" % s.line)
        return
    say_held(label, mod, "AP_", states, held, {
        "now": "%d 개 더했다 (다음에 앱을 열면 보인다)",
        "record": "우리 기록(~/.gemini/config/%s)을 못 읽어 아무것도 안 더했다(사람이 뺀 것을 다시 넣지 않으려고)" % mod.SEEN_FILE,
        "held": {"RUNNING": "앱이 떠 있어 미뤘다 — 닫힌 뒤의 다음 설치가 더한다",
                 "UNKNOWN": "앱이 떠 있는지 못 가려 미뤘다 — 다음 설치가 다시 본다",
                 "ABSENT": "agy 설정 폴더(~/.gemini/config)가 없어 건너뛰었다",
                 "OFF": "윈도에서만 더한다 — 건너뛰었다"},
        "gone": "사람이 목록에서 뺀 %d 개는 다시 안 넣었다", "all": "이미 다 들어 있다 (%d 개)"})


# Copilot 데스크탑 — 몸통 곁의 도우미가 저장소 뿌리를 그 앱의 상태 DB 에 등록하고 신뢰 · 계정을 심는다. 언제 미루고 무엇을 안
#   건드리나는 그 도우미의 머리말이 든다.
COPILOT_DESKTOP_HELPER = "copilot-desktop-projects.py"


def plant_copilot_desktop():
    label = "  프로젝트(Copilot 데스크탑) — "
    path = os.path.join(os.path.dirname(codex_helper), COPILOT_DESKTOP_HELPER)
    if not os.path.isfile(path):
        msgs.append("  ! 프로젝트(Copilot 데스크탑) — 도우미가 몸통 곁에 없다(%s) — 못 더했다" % path)
        return
    mod = load_module("copilot_desktop_projects", path)
    try:
        states, held = mod.plant_copilot_projects(targets)
    except mod.Stop as s:
        msgs.append("  ! 프로젝트(Copilot 데스크탑) — 못 더했다: %s" % s.line)
        return
    say_held(label, mod, "CD_", states, held, {
        "now": "%d 개 더하고 신뢰 · 계정을 심었다 (다음에 앱을 열면 보인다)",
        "repaired": "%d 개는 등록돼 있었지만 현재 저장소 신뢰가 빠져 있었다 — 보완했다",
        "folder": "%d 개는 git 저장소가 아닌데 저장소로 등록돼 있어 세션이 안 열렸다 — 폴더로 고쳤다",
        "config": "%d 개는 실행 가능한 저장소 설정이 있어 자동으로 현재 신뢰를 걸지 않았다 — 앱에서 확인한다",
        "record": "우리 기록(~/.copilot/%s)을 못 읽어 아무것도 안 더했다(사람이 뺀 것을 다시 넣지 않으려고)" % mod.SEEN_FILE,
        "held": {"RUNNING": "앱이 떠 있어 미뤘다 — 닫힌 뒤의 다음 설치가 더한다",
                 "UNKNOWN": "앱이 떠 있는지 못 가려 미뤘다 — 다음 설치가 다시 본다",
                 "ABSENT": "Copilot 데스크탑 DB(~/.copilot/data.db)가 없어 건너뛰었다 — 앱 첫 실행 뒤 다음 설치가 더한다",
                 "SCHEMA": "Copilot 데스크탑 DB 스키마가 달라 건너뛰었다 — 안전을 위해 DB 를 건드리지 않았다",
                 "OFF": "윈도에서만 더한다 — 건너뛰었다"},
        "gone": "사람이 목록에서 뺀 %d 개는 다시 안 넣었다", "all": "이미 다 들어 있다 (%d 개)"})


# VS Code — 몸통 곁의 VS Code 신뢰 도우미(`vscode-trust.py`)가 VS Code 의 신뢰 목록(공유 DB)에 저장소 뿌리마다 한 줄씩 더한다.
#   설정 파일이 아니라 VS Code 의 상태 DB 라, VS Code 가 떠 있으면 안 쓰고 미룬다 — 설치기는 VS Code 를 이 걸음 뒤에 띄운다.
#   사람이 VS Code 에서 신뢰를 뺀 저장소는 다시 안 넣는다.
# 못 걸어도 진 것으로 안 돌린다 — Codex 와 같은 까닭이다. 다시 거는 것은 다음 설치가 든다.
VSCODE_HELPER = "vscode-trust.py"


def plant_vscode():
    label = "  신뢰(VS Code) — "
    path = os.path.join(os.path.dirname(codex_helper), VSCODE_HELPER)   # 두 도우미 다 몸통 곁에 실린다
    if not os.path.isfile(path):
        msgs.append("  ! 신뢰(VS Code) — 도우미가 몸통 곁에 없다(%s) — 못 걸었다" % path)
        return
    mod = load_module("vscode_trust", path)
    try:
        states, held = mod.plant_trusted_folders(targets)
    except mod.Stop as s:
        msgs.append("  ! 신뢰(VS Code) — 못 걸었다: %s" % s.line)
        return
    say_held(label, mod, "VT_", states, held, {
        "now": "%d 자리에 걸었다 (다음 열기부터 안 묻는다)",
        "record": "우리 기록(~/.vscode-shared/sharedStorage/%s)을 못 읽어 아무것도 안 걸었다(사람이 뺀 것을 다시 넣지 않으려고)" % mod.SEEN_FILE,
        "held": {"RUNNING": "VS Code 가 떠 있어 미뤘다 — 다 닫은 뒤의 다음 설치(로그인 자동 실행 · --install)가 건다",
                 "UNKNOWN": "VS Code 가 떠 있는지 못 가려 미뤘다 — 다음 설치가 다시 본다",
                 "UNMOVED": "VS Code 가 앞서 믿은 폴더 목록을 아직 새 자리로 안 옮겨 미뤘다 — VS Code 를 한 번 연 뒤의 다음 설치가 건다",
                 "ABSENT": "VS Code 가 없어 건너뛰었다",
                 "OFF": "윈도에서만 건다 — 건너뛰었다"},
        "gone": "사람이 신뢰를 뺀 %d 자리는 다시 안 넣었다", "all": "이미 다 걸려 있다 (%d 자리)"})


if tools is None or CLAUDE in tools:
    plant_claude()
elif install:
    msgs.append("  신뢰(Claude) — Claude 를 안 골라 건너뛰었다")
if tools is not None and CODEX in tools:
    try:
        codex_mod = codex_helper_module()
    except Exception as e:  # 도우미를 못 불러옴 — Claude 쪽 줄까지 잃지 않게 여기서 받는다
        codex_mod = None
        msgs.append("  ! 신뢰(Codex) — 도우미를 못 불렀다: %s: %s" % (type(e).__name__, e))
    else:
        if codex_mod is None:
            msgs.append("  ! 신뢰(Codex) — 도우미가 몸통 곁에 없다(%s) — 못 걸었다" % codex_helper)
    for step, what in ((plant_codex, "  ! 신뢰(Codex) — 못 걸었다"),
                       (plant_codex_desktop, "  ! 프로젝트(Codex 데스크탑) — 못 더했다"),
                       (plant_codex_desktop_mode, "  ! 권한(Codex 데스크탑) — 못 심었다")):
        if codex_mod is None:
            break
        try:
            step(codex_mod)
        except Exception as e:  # 모르는 꼴 — 앞뒤 칸의 줄까지 잃지 않게 칸마다 받는다
            msgs.append("%s: %s: %s" % (what, type(e).__name__, e))
elif install:
    msgs.append("  신뢰(Codex) — %s 건너뛰었다" % ("Codex 를 안 골라" if tools is not None else "고른 제품을 못 읽어(%s)" % pick_why))
for tool, label, obj in ((AGY, "agy", "agy 를"), (COPILOT, "Copilot", "Copilot 을")):
    if tools is not None and tool in tools:
        try:
            plant_listed(label, *listed_files()[tool])
        except Exception as e:  # 모르는 꼴 — 앞 도구의 줄까지 잃지 않게 여기서 받는다
            msgs.append("  ! 신뢰(%s) — 못 걸었다: %s: %s" % (label, type(e).__name__, e))
    elif install:
        msgs.append("  신뢰(%s) — %s 건너뛰었다" % (label, "%s 안 골라" % obj if tools is not None else "고른 제품을 못 읽어(%s)" % pick_why))
if tools is not None and AGY in tools:
    try:
        plant_agy_desktop()
    except Exception as e:  # 도우미를 못 불러옴 · 모르는 꼴 — 앞뒤 칸의 줄까지 잃지 않게 여기서 받는다
        msgs.append("  ! 프로젝트(agy 데스크탑) — 못 더했다: %s: %s" % (type(e).__name__, e))
if tools is not None and COPILOT in tools:
    try:
        plant_copilot_desktop()
    except Exception as e:  # 도우미를 못 불러옴 · 모르는 꼴 — 앞뒤 칸의 줄까지 잃지 않게 여기서 받는다
        msgs.append("  ! 프로젝트(Copilot 데스크탑) — 못 더했다: %s: %s" % (type(e).__name__, e))
try:
    plant_vscode()
except Exception as e:  # 도우미를 못 불러옴 · 모르는 꼴 — 앞 도구의 줄까지 잃지 않게 여기서 받는다
    msgs.append("  ! 신뢰(VS Code) — 못 걸었다: %s: %s" % (type(e).__name__, e))

for m in msgs:
    print(m)
sys.exit(3 if failed else 0)
PSSEOF
)"
  _prc=$?
  # 3 은 「돌았는데 다 못 심었다」다 — 까닭은 스크립트가 이미 찍었다. 해석기가 안 뜬 것 · 죽은 것(아래)과 고칠 자리가 달라
  #   한 갈래로 안 섞는다. 어느 쪽이든 표식에 판을 안 적는다.
  if [ "$_prc" -eq 3 ]; then
    PC_WIDE_FAIL=1
    rm -f "$_pse"
    [ -n "$_pss" ] && printf '%s\n' "$_pss"
    return 0
  fi
  if [ "$_prc" -ne 0 ]; then
    PC_WIDE_FAIL=1   # 진 판에 열쇠를 안 적는다 — 다음 판이 PC 전체 일을 다시 돌고, 심기는 다음 설치가 다시 한다
    # 한 문구로 둘을 덮지 않는다 — 해석기가 안 뜬 것과 스크립트가 다 쓰고 나서 죽은 것(인코딩 등)은 고칠 자리가 다르다.
    #   하나로 내면 인코딩으로 죽은 자리를 스토어 껍데기로 오진한다. 진 뒤에만 해석기를 한 번 더 불러 가른다. 죽은 쪽은 홈
    #   훅 · 신뢰가 이미 써졌을 수 있다 — 심겼나는 `--check` 가 잰다.
    if ! "$PY_CMD" -c '' >/dev/null 2>&1; then
      echo "$PROJECT_NAME: ⚠ 홈 SessionStart 훅·신뢰를 못 심는다 — $PY_CMD 를 못 부른다(윈도우면 스토어 껍데기다). 저장소 밖에서 연 세션은 아무 훅도 안 건다."
    else
      _pl="$(grep -v '^[[:space:]]*$' "$_pse" 2>/dev/null | tail -1 | cut -c1-160)"
      [ -n "$_pl" ] || _pl="stderr 가 비었다 (exit $_prc)"
      echo "$PROJECT_NAME: ⚠ 홈 SessionStart 훅·신뢰 — 심는 스크립트가 죽었다: $_pl — 심겼는지는 --check 가 잰다."
    fi
    rm -f "$_pse"
    return 0
  fi
  rm -f "$_pse"
  [ -n "$_pss" ] && printf '%s\n' "$_pss"
  return 0
}

