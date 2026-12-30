"""맡기기 러너 넷이 어느 도구에 맡기든 똑같이 하는 것을 정한다 — 기본 시간 한도와 넘겼을 때 끊기, 받는 프롬프트 파일의 인코딩, 답 파일과 끝 줄의 꼴, 레인이 압축하는 문턱, Claude 의 한도로 보는 문구, 로컬 서버를 띄우고 재우고 그림 앱과 GPU 를
비켜 쓰는 때가 여기서 정해진다. 러너 넷은 agy-background · codex-copilot-background · claude-background · claude-lane 이다. 러너가 여기서 싣는 이름은 곁의 ``handout.py`` 한 자리에 적힌다.

부르는 꼴 — 러너는 스킬 홈에 이 스킬과 나란히 깔린다::

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
    import runner_common as common
    common.main(build_parser, help_epilog, run, FOOTER, EXIT)

`run(a)` 는 가른 인자에 프롬프트 글(`a.prompt`)과 붙인 파일 글(`a.attached`)이 선 채로 불린다. 부르는 법이 틀렸으면 `Refused(까닭)`
를, 띄우기 전에 다른 갈래로 멈추면 `Halt(갈래, 까닭)` 를 올린다 — 한 판(`main`)이 그 까닭을 답 파일의 칸 없는 끝 줄로 남긴다.

러너가 도는 동안 부른 Claude 대화가 식지 않게, 요청이 루프백 프록시를 지나는 자리에서는 그 프록시에 「이 세션(의 이 레인)이
나를 기다린다」를 알린다(`waiting_notice`). 프록시가 없거나 답이 없으면 아무 일도 없다.
"""
import argparse
import codecs
import contextlib
import functools
import glob
import http.client
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from typing import NamedTuple
from urllib.parse import urlsplit

CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
DEFAULT_TIMEOUT_SEC = 1800      # 맡긴 일 한 번의 기본 시간 한도(초) — 짧은 일도 그대로 둔다(끝나는 대로 돌아온다)
POLL_SEC = 2                    # 두 확인(tick) 사이 최대 간격 — 기다림의 끝은 자식 프로세스의 상태에서 보고, 이건 그 사이 한도일 뿐
PS_TIMEOUT_SEC = 10             # 끊을 자식을 `ps` 에 묻는 끝(윈도 밖)
STDERR_TAIL_CHARS = 2000        # 실패했을 때 답 파일에 옮기는 오류 출력 끝의 글자 수
# stderr 곁 파일의 확장자 — 러너가 답 파일 이름과 제 머리 뒤에 붙인다. .md 로 둔다 — 회사 PC 의 Fasoo 가 .txt 를 감싸 러너가
# 제 꼬리를 못 읽는다(.md · .json 은 평문으로 남는다)
ERR_EXT = '.stderr.md'
# 맡긴 레인이 스스로 압축하는 문턱(토큰) — 메인 세션은 큰 창을 그대로 쓰고 레인만 이 근처에서 압축해, 한 판이 창 끝까지 불어
#   한 번에 수십만 토큰을 다시 읽히지 않게 한다. 러너마다 그 도구의 손잡이로 싣는다. 하네스 서브에이전트는 설정 저장소 루트
#   `agents/general-purpose.md` 머리말의 `autoCompactWindow` 가 같은 값을 든다 — 바꿀 때 둘을 함께 고친다
LANE_COMPACT_TOKENS = 400000  # 맡긴 레인이 스스로 압축하는 문턱(토큰)
# 자리 값 — 설치기가 심는다(`inside` 사내 · `outside` 사외). 도구의 창이 자리마다 달라 문턱을 걸지 가르는 러너가 읽는다
SITE_ENV = 'PAISETUP_SITE'
SITE_INSIDE = 'inside'
SHIM_EXT = ('.cmd', '.bat')     # npm 이 윈도에 까는 실행 껍데기 — 그것이 부르는 것을 바로 띄운다(`npm_head`)
JS_EXT = ('.js', '.mjs', '.cjs')
# ── Claude CLI ── 받는 쪽이 Claude CLI 인 러너(claude-background · claude-lane)가 같이 쓰는 그 CLI 의 사실
CLAUDE_BIN = 'claude'
CLAUDE_NPM_PACKAGE = ('@anthropic-ai', 'claude-code')   # 셔틀(`.cmd`)이 부르는 꾸러미 — 띄울 것은 그 `package.json` 의 `bin`(`npm_head`)
# 부른 쪽 Claude 세션의 표지 — 남으면 받는 쪽이 그 대화 id 를 이어 쓴다(리모트 세션은 `CLAUDE_CODE_REMOTE_SESSION_ID` 까지 걷어야 새 id 가 선다)
CLAUDE_DROP_ENV = ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_CODE_REMOTE_SESSION_ID')
# 레인의 표지 — 받는 Claude 가 부르는 훅(셸 실수 문 `shell-slip.py`)이 이 값으로 레인을 알아보고 설치기 실행을 막는다
LANE_ENV = 'PAISETUP_LANE'
# 그 프로세스의 자동 압축 창 — 설정의 모델별 창보다 낮으면 이것이 이기고, 그 프로세스가 띄우는 서브에이전트에도 걸린다
CLAUDE_COMPACT_ENV = 'CLAUDE_CODE_AUTO_COMPACT_WINDOW'
# 한도 · 과부하의 꼴 — 결과의 `api_error_status`(429 · 529)나 문구. 다른 실패와 갈라야 「잠시 뒤 다시」와 「고칠 것」이 갈린다
CLAUDE_QUOTA_STATUS = (429, 529)
CLAUDE_QUOTA_RE = re.compile(r'usage limit|credit balance|rate[_ ]limit|overloaded|\b429\b|\b529\b', re.I)
CLAUDE_MODEL_RE = re.compile(r'[A-Za-z0-9._:/\[\]-]+')   # `--model` 값의 꼴 — 따옴표 · 공백을 막는다
# 프롬프트를 표준 입력으로 받아 날 출력을 한 줄에 JSON 하나로 내게 하는 깃발 — `claude_result` 가 읽는 꼴이 이 깃발에 매인다
CLAUDE_STREAM_ARGS = ('-p', '--output-format', 'stream-json', '--verbose')
# ── agy ── 사용자 에이전트 자리(홈 아래) — 설치가 리뷰 에이전트를 여기 둔다. 맡길 곳 조회와 agy 러너의 API 홈이 같이 읽는다
AGY_AGENTS = ('.gemini', 'config', 'agents')
# ── 끝 줄 ── 러너 넷이 함께 쓰는 칸의 뜻 — 칸 표(`FOOTER_FIELDS`)는 러너가 들고 이 칸들의 줄만 `shared_field` 로 받는다. 칸의 글은
# `shared_cells` 가 짓는다
SHARED_FIELDS = {'rc': '종료 코드', 'elapsed': '걸린 시간 — `<N>s` 꼴(초)', 'tokens': '`tokens in=<N> out=<N>` — 입력 · 출력 토큰',
                 'raw': '날 출력(jsonl) 파일 경로 — 답이 안 온 갈래에서만',
                 'log': '받는 쪽의 대화 기록 절대 경로 — 기록이 남았을 때만',
                 'mode': '레인 — read(읽기만) · write(--write) · review(--review)'}
FIELD_COLUMN_MIN = 9            # `--help` 의 칸 표에서 이름 칸의 너비 — 가장 긴 이름 + 1 이 이보다 크면 그쪽
PROMPT_VIA_STDIN = '표준 입력으로 넘긴다(길이 한도 없음)'   # 프롬프트가 받는 쪽에 가는 길 — `--help` 의 「프롬프트 파일」 문단이 읽는다
# 이어 묻기 값을 못 싣는 까닭 — `{who}` 는 받는 쪽의 이름, `{where}` 는 그 대화가 남았어야 할 자리
NO_RESUME = ('이어 묻기 못 함 — 대화 기록이 안 남았다({where} 에 이 대화가 없다). {who} 제 홈에 못 쓰는 자리'
             '(맡긴 쪽의 샌드박스)에서 돌았거나 대화가 서기 전에 멈췄다')
# ── 붙인 파일 ── 받는 쪽이 읽는 글이라 영어다. 파일마다 절대 경로를 단 덩어리로 프롬프트 앞에 선다
ATTACH_LEAD = ('The runner attached the files below because this session cannot open paths outside its work directory. '
               'Wherever the prompt or one of these files tells you to read one of these paths, read it here instead.')
ATTACH_OPEN, ATTACH_CLOSE = '===== BEGIN ATTACHED FILE: {path} =====', '===== END ATTACHED FILE: {path} ====='
# `--attach` 의 도움말 — 앞은 러너 넷이 같고, 뒤(누구에게 싣나)는 러너가 준다. 작업 자리 밖 경로를 스스로 여는 받는 쪽만 받는 러너는
# 기본 말을 쓴다
ATTACH_HELP = '붙일 파일 — 여럿 줄 수 있고, 프롬프트 파일과 같은 인코딩만 받는다(못 읽으면 띄우기 전에 usage).'
ATTACH_NOT_CARRIED = '이 러너의 받는 쪽은 작업 자리 밖 경로도 스스로 열어 안 싣는다 — 프롬프트에 경로만 두면 된다'
# ── git ── 훅이 자식에게 물려주는 저장소 변수 — 남겨 두면 git 이 받은 자리가 아니라 훅을 돌린 저장소를 읽고 고친다. 이름은 git 이
# 댄다(`git rev-parse --local-env-vars`). git 이 못 대면 이 목록으로 걷는다
GIT_LOCAL_VARS = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                  'GIT_COMMON_DIR', 'GIT_PREFIX', 'GIT_IMPLICIT_WORK_TREE', 'GIT_CONFIG_PARAMETERS', 'GIT_NAMESPACE')
GIT_ASK_TIMEOUT_SEC = 20
# 하네스와 셸 레인 러너가 레인의 작업 트리를 세우는 자리 — 본 사본 뿌리 기준. 저장소가 무시하고, 거두기는 본 사본의 변경을 셀 때 뺀다
HARNESS_TREES = ('.claude', 'worktrees')
# 프롬프트 파일이 받는 인코딩 — `decode_prompt` 가 받는 것과 같은 말이고 거절 사유 · `--help` 가 이 글을 읽는다
PROMPT_ENCODINGS = 'UTF-8(BOM 은 있어도 없어도) · UTF-16 LE/BE(BOM 이 있어야)'
# 답 파일의 인코딩 — 윈도는 BOM 을 단다(PowerShell 5.1 `Get-Content` 는 BOM 없는 파일을 ANSI 로 읽어 한글 · `·` 를 깨뜨린다).
# 다른 OS 는 BOM 없이 둔다 — 첫 줄을 끝 줄 머리(`^[…-bg]`)로 찾는 손을 BOM 이 헛짚게 한다
ANSWER_ENCODING = 'utf-8-sig' if os.name == 'nt' else 'utf-8'
# ── 기다리는 대화 알리기 ── 부른 Claude 의 Bash 가 자식에게 주는 환경에서 읽는다 — 세션 번호는 메인 · 레인이 같이 받고,
# 레인 번호는 어느 환경 값에도 없다. 요청이 지나는 길은 Claude Code 와 같은 `ANTHROPIC_BASE_URL`
SESSION_ENV = 'CLAUDE_CODE_SESSION_ID'
BASE_URL_ENV = 'ANTHROPIC_BASE_URL'
CONFIG_DIR_ENV = 'CLAUDE_CONFIG_DIR'
LOOPBACK_HOSTS = ('127.0.0.1', 'localhost', '::1')
# ── 로컬 추론 서버 ── 이 PC 의 GPU 에 띄운 OpenAI · Anthropic 호환 서버(llama-server 의 기본 포트). 루프백에만 묶어 다른 기계가 못 닿는다.
# Claude CLI 는 인증 값이 없으면 로그인을 찾아 안 뜨는데 서버는 그 값을 안 보니, 자리만 채우는 토큰을 싣는다
LOCAL_URL = 'http://127.0.0.1:9931'
LOCAL_TOKEN = 'local'
# local 레인의 인계 표지 — 레인이 인계 보고의 첫 줄과 인계 초안 파일 이름에 단다. 러너가 보고를 가르고 거두기가 초안을 알아본다.
#   레인 안의 인계 훅은 가볍게 떠야 해 이 바탕을 안 싣고 같은 글자를 따로 들며, 셸 레인 검사가 둘이 같은지 잰다
HANDOFF_MARK = 'HANDOFF'
# Codex 의 웹 검색을 정하는 자리 값 — 러너가 띄울 때 읽고, 조회는 그 값이 웹을 끄면 고르는 자리에 찍는다
CODEX_WEB_SEARCH_ENV = 'CC_BG_CODEX_WEB_SEARCH'
CODEX_WEB_OFF = 'disabled'
LOCAL_MODELS_PATH = '/v1/models'
LOCAL_WINDOW_KEY = 'n_ctx'      # 모델 목록의 meta 가 서버의 문맥 크기를 드는 열쇠(llama-server)
LOCAL_PROBE_SEC = 2             # 로컬 서버에 떠 있나 묻는 시한(초) — 안 뜬 서버는 바로 거절하고, 적재 중인 서버는 이 안에 답을 못 낸다
# 포트를 누가 받나 묻기의 끝 — 듣는 포트는 앱이 바빠도 커널이 바로 받는다. ⚠ 윈도는 닫힌 루프백 포트의 거절을 다시 두드린 뒤 2초쯤에야
#   알려, 이 끝이 없으면 안 뜬 서버를 묻는 한 번이 그만큼 든다
PORT_PROBE_SEC = 0.3  # 포트를 누가 쥐었나 묻는 시한(초)
PORT_POLL_SEC = 0.2             # 끝낸 프로세스가 포트를 놓았나 보는 간격
# 서버가 안 떴으면 local 레인이 띄운다 — 무엇을 어떤 설정으로 띄우나는 이 PC 의 로컬 모델 집에 둔 설정 파일 한 자리가 든다.
# ⚠ 집은 AppData 밖이어야 한다 — 패키지로 깔린 앱(Claude 데스크톱)이 띄운 셸이 AppData 에 쓴 파일은 그 앱 전용 폴더로 돌려져 다른
#   프로세스에 안 보인다
LOCAL_HOME = os.path.join(os.path.expanduser('~'), 'llm')
LOCAL_SETTINGS = 'server.conf'  # 꼴은 `LOCAL_SETTINGS_SHAPE` · (있으면) `env = 이름=값 …` 한 줄. 주소(--host · --port)는 여기서 덧붙인다
LOCAL_SETTINGS_SHAPE = '`exe = <서버 실행 파일>` · `args = <서버 인자>` 두 줄(경로는 그 폴더 기준 · 주소는 러너가 붙인다)'
# 다른 서버 판 — 기본 판(`LOCAL_SETTINGS`)과 같은 꼴의 파일을 `server.<이름>.conf` 로 두면 레인이 `--server <이름>` 으로 고른다. 판마다
#   `use = <쓰는 때 한 줄>`(조회가 찍어 부모가 고른다) · `effort = <레인 기본 노력>`(레인이 노력을 안 받았을 때)을 둘 수 있다
LOCAL_PROFILE_FILE = 'server.{}.conf'
LOCAL_PROFILE_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}')
LOCAL_USERS = 'server-users'    # 도는 local 레인마다 러너 pid 이름의 파일(안은 레인 이름 한 줄) — 판을 바꾸려고 서버를 내리기 전에 남이 쓰는 중인가를 본다
LOCAL_STOP_SEC = 30             # 서버 판을 바꾸거나 그림 앱을 내릴 때 포트를 놓기를 기다리는 시한(초)
# 프로세스가 살았나 묻기 — 윈도는 열쇠만 받아 종료 값을 읽는다
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259
LOCAL_LOG = 'llama-server.log'
LOCAL_LOCK = 'server-start.lock'  # 서버를 띄우는 러너가 홀로 쥐는 잠금 파일 — 집에 둔다
LOCAL_START_SEC = 300           # 띄운 로컬 서버가 모델을 다 올리기를 기다리는 시한(초) — 넘으면 서버를 두고 거절한다
# 이만큼 요청이 없으면 서버가 잠들어 모델을 내리고 GPU 메모리를 놓는다 — 프로세스와 모델 목록은 남아 조회는 안 깨우고, 다음 요청이
# 모델을 다시 올린다(몇 초). 설정 파일의 args 앞에 붙여, 설정에 같은 깃발을 적으면 그 값이 이긴다
LOCAL_IDLE_SEC = 600  # 로컬 서버가 요청 없이 쉬다 잠들어 GPU 를 놓기까지(초)
LOCAL_IDLE_FLAG = '--sleep-idle-seconds'
# CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP — 숨은 콘솔과 제 프로세스 묶음으로 떼어 띄워, 부른 쪽이 끝나도 서버는 산다.
# ⚠ DETACHED_PROCESS(콘솔 없음)를 쓰지 않는다 — 띄운 것이 콘솔 프로그램을 또 띄우면(가상환경 python.exe 는 진짜 파이썬을 자식으로
#   띄운다) Windows 가 그 자식에게 새 콘솔 창을 연다. 숨은 콘솔은 자식이 물려받아 창이 안 뜬다
LOCAL_DETACH = 0x08000000 | 0x00000200 if os.name == 'nt' else 0
LOCAL_PROPS_PATH = '/props'     # 서버 상태 — 잠들었나를 `LOCAL_SLEEP_KEY` 가 든다(llama-server)
LOCAL_SLEEP_KEY = 'is_sleeping'
LOCAL_SLOTS_PATH = '/slots'     # 슬롯마다 처리 중인가 — `LOCAL_BUSY_KEY` 가 든다(llama-server)
LOCAL_BUSY_KEY = 'is_processing'
# 표지 없는 사용을 알아보는 창 — 한 번 찍은 「처리 중 아님」은 레인이 도구를 부르는 사이의 틈일 수 있어, 이 창 안에서 여러 번 묻고 하나라도
# 처리 중이면 쓰는 중으로 본다. 틈은 보통 몇 초라 6 초 · 5 번(1.5 초 간격)이면 틈 하나를 넘기고, 놀고 있는 서버를 띄울 때 드는 값도 6 초에 그친다
LOCAL_BUSY_WINDOW_SEC = 6  # 표지 없이 쓰이는 로컬 서버를 알아보려고 지켜보는 시간(초)
LOCAL_BUSY_SAMPLES = 5  # 그 시간 안에 서버에 묻는 횟수
# 카드별 메모리 — 윈도 카운터 `\GPU Adapter Memory(<카드>)\<칸>`. 칸 이름은 카운터 경로의 끝 마디를 소문자로 읽은 것이다
CARD_COUNTER = r'\GPU Adapter Memory(*)\{}'
# 프로세스가 카드마다 둔 전용 몫 — 인스턴스는 `pid_<pid>_<카드>`. pid 는 아래 대본이 포트를 쥔 프로세스(`$c`)에서 채운다
CARD_PROCESS_COUNTER = r'\GPU Process Memory(pid_$($c.OwningProcess)_*)\dedicated usage'
CARD_PROCESS_RE = re.compile(r'^pid_\d+_')
# 포트를 쥔 프로세스를 찾아 그 프로세스의 카드별 몫과 카드 전체의 몫을 `<인스턴스>\t<칸>\t<값>` 줄로 낸다
CARD_SCRIPT = ('$c=Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1;'
               "if($c){{(Get-Counter \"{process}\",'{dedicated}','{shared}' -ErrorAction SilentlyContinue).CounterSamples | "
               "ForEach-Object {{ \"$($_.InstanceName)`t$($_.Path.Split('\\')[-1])`t$([int64]$_.CookedValue)\" }}}}")
CARD_DEDICATED = 'dedicated usage'
CARD_SHARED = 'shared usage'
GB = 10 ** 9                    # 카드 메모리를 찍는 단위
CARD_SPILL_BYTES = 10 ** 8      # 카드가 시스템 RAM 으로 넘긴 몫을 넘침으로 보는 크기(바이트) — 공유 몫이 이를 넘으면 넘침이다 — 막 뜬 서버가 두는 공유 몫보다 크고, 넘친 판의 공유 몫보다 한참 작다
CARD_READ_SEC = 30              # 카드 메모리를 읽는 시한(초) — 파워셸이 뜨고 카운터를 여는 데 1 초 남짓이다
# ── 갱신 확인 ── 판의 서버 빌드와 `-hf` 가중치가 상류보다 뒤졌나(`local_update`). 받거나 바꾸지는 않는다 — 판에 적은 잰 속도는 한 빌드 ·
#   한 가중치의 것이라, 바꾸기는 사람이 받고 견준 뒤 판을 고친다
# 빌드 릴리스는 `b<번호>` 태그로 서고 사전 릴리스로 올라온다 — `releases/latest` 는 판 번호 릴리스(`v1.2.0`)를 가리켜 빌드 번호가 아니다.
#   한 쪽(30)에는 하루 넘는 빌드가 든다
LLAMA_RELEASES_URL = 'https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30'
LLAMA_TAG_RE = re.compile(r'b(\d+)')
LLAMA_BUILD_RE = re.compile(r'\(build (\d+)')   # `<exe> --version` 이 stderr 에 내는 `version: … (build 13578, commit …)`
LLAMA_COMPARE_URL = 'https://github.com/ggml-org/llama.cpp/compare/b{}...b{}'
# llama-server 가 Hugging Face 저장소(`<user>/<model>[:quant]`)를 받는 깃발 — 본 모델과 초안 모델(`--help`)
HF_REPO_FLAGS = ('-hf', '-hfr', '--hf-repo', '--spec-draft-hf', '-hfd', '-hfrd', '--hf-repo-draft')
HF_TREE_URL = 'https://huggingface.co/api/models/{}/tree/{}?recursive=true'   # 파일마다 `lfs.oid`(LFS 아닌 파일은 `oid`)
HF_REF = 'main'                 # `-hf` 가 따라가는 가지 — 캐시의 `refs/main` 이 받아 둔 커밋을 든다
# 묻는 답을 집의 이 파일에 12 시간 둔다 — GitHub 은 로그인 없이 시간당 60 번이다. 못 받은 답은 안 둔다(다음 판이 다시 묻는다)
UPDATE_CACHE = 'update-check.json'
UPDATE_CACHE_SEC = 12 * 3600  # 서버 빌드 · 가중치의 갱신 확인 답을 다시 쓰는 시간(초)
UPDATE_SEC = 6                  # 갱신 확인 전체의 시한(초) — 레인 띄우기를 이보다 늦추지 않는다. 캐시가 빈 판도 묻기 셋이 2 초 남짓이다
UPDATE_ASK_SEC = 3              # 바깥에 한 번 묻는 끝
UPDATE_VERSION_SEC = 5          # `--version` 의 끝 — 장치를 안 열어 0.1 초 안에 끝난다
# ── 그림 앱 ── 같은 GPU 에 띄우는 ComfyUI. 둘을 함께 올리면 VRAM 이 넘쳐, 한쪽이 GPU 를 쓰기 전에 다른 쪽을 내린다(`yield_comfy` ·
# `yield_local_server`). ⚠ 그림 앱이 알리는 빈 VRAM 은 로컬 서버가 Vulkan 으로 쥔 메모리를 못 본다 — 그 값으로 가르지 않는다
COMFY_URL = 'http://127.0.0.1:8188'
COMFY_QUEUE_PATH = '/queue'     # 도는 일(`queue_running`) · 기다리는 일(`queue_pending`)
COMFY_ENTRY = 'main.py'         # ComfyUI 프로세스 명령줄의 진입 파일 — 포트를 쥔 프로세스가 그림 앱인가를 가른다
WAIT_PATH = '/runner-wait'      # 프록시의 로컬 문 — 상류로 안 넘긴다. 옛 프록시는 403 으로 답해 아무 일도 없다
WAIT_EVERY_SEC = 60             # 부른 대화가 기다린다고 프록시에 알리는 간격(초) — 프록시의 데우기 간격(270초)보다 짧으면 러너가 도는 동안 횟수가 안 찬다
WAIT_TIMEOUT_SEC = 0.5          # 알림 한 번의 끝 — 곁 스레드에서만 기다려 러너를 안 늦춘다
# 부른 레인 찾기 — 그 세션의 레인 기록(`projects/*/<세션>/subagents/agent-<레인>.jsonl`, 이어 묻기 값 훅과 같은 자리)에서
# 끝 조각만 읽는다. 러너를 띄운 도구 호출은 기록의 끝에 있다
LANE_TAIL_BYTES = 262144
SESSION_RE = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
LANE_FILE_RE = re.compile(r'agent-([A-Za-z0-9_-]{1,128})\.jsonl')
# 부른 레인을 찾는 판 수 — 러너를 띄운 호출은 러너가 뜰 때 이미 기록에 있다. 못 찾으면 그 뒤로는 메인만 알린다
LANE_SCANS = 2


def write(path, text):
    """답 파일을 쓴다 — 인코딩은 `ANSWER_ENCODING`."""
    with open(path, 'w', encoding=ANSWER_ENCODING) as f:
        f.write(text)


def leave(path, text):
    """끝 갈래의 답을 남긴다 — 답 파일을 못 쓰면(폴더가 없다 · 막혔다) 같은 글을 stderr 에 찍어, 부른 쪽이 traceback 대신 까닭을 받는다."""
    try:
        write(path, text)
    except OSError as e:
        print(f'{text.rstrip()}\n(답 파일 {path} 을 못 썼다 — {e})', file=sys.stderr, flush=True)


class Usage(Exception):
    """인자를 못 갈랐다. argparse 는 그 말을 stderr 에 찍고 끝내지만 부른 쪽은 답 파일만 읽는다 — 답 파일에 옮긴다."""


class Halt(Exception):
    """띄우기 전에, 또는 띄우지 못해 멈췄다 — (갈래, 까닭). 러너의 어느 조각이 올리든 한 판(`main`)이 답 파일의 끝 줄
    `<footer> <갈래> · <까닭>` 로 남기고 그 갈래의 종료 코드로 끝낸다."""

    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


class Refused(Halt):
    """부르는 법이 틀렸다 — 글이 그 까닭이고 갈래는 `usage` 다."""

    def __init__(self, reason):
        super().__init__('usage', reason)


class Parser(argparse.ArgumentParser):
    shared_args = False   # `base_parser` 가 켠다 — 켜면 한 판이 같이 받는 인자의 약속을 본다(`common_args`)
    cwd_is_dir = False    # `--cwd` 가 있는 폴더여야 하나 — 그 자리에서 바로 띄우는 러너가 켠다

    def error(self, message):
        raise Usage(message)


class HelpFormat(argparse.RawDescriptionHelpFormatter):
    """`--help` 의 꼴 — 폭만 넓혀 플래그마다 한 줄에 둔다(아래쪽 절은 러너의 `help_epilog` 가 짠 그대로 간다)."""

    def __init__(self, prog):
        super().__init__(prog, max_help_position=26, width=140)


def out_arg(args):
    """인자를 못 갈랐을 때 답 파일 자리 — `--out <경로>` · `--out=<경로>` 만 찾는다. 없으면 None."""
    for i, x in enumerate(args):
        if x == '--out' and i + 1 < len(args):
            return args[i + 1]
        if x.startswith('--out='):
            return x[len('--out='):]
    return None


def decode_prompt(raw):
    """프롬프트 파일 바이트 → 글. 받는 인코딩은 `PROMPT_ENCODINGS` — 그 밖이면 UnicodeDecodeError. BOM 은 걷힌다.
    글에 NUL 이 있어도 거절한다: BOM 없는 UTF-16 · BOM 있는 UTF-32 는 UTF-8 로도 읽혀 NUL 이 낀 채 받는 쪽으로 간다."""
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = raw.decode('utf-16')
    else:
        text = raw.decode('utf-8-sig')
    if '\x00' in text:
        raise UnicodeDecodeError('utf-8', raw, 0, len(raw), 'NUL 문자가 든다')
    return text


def read_prompt(path, what='프롬프트 파일'):
    """프롬프트 파일 → (글, None), 못 넘기면 (None, 까닭). 받는 쪽은 프롬프트를 UTF-8 로 받는다 — PowerShell 5.1 의
    `Set-Content` 기본값(ANSI)으로 쓴 파일은 글자가 깨진 채 넘어가 답이 조용히 틀어진다. 그래서 `decode_prompt` 가 받는
    인코딩만 넘기고, 러너는 이 글을 UTF-8 로 옮겨 넘긴다(파일을 다시 안 읽는다). `what` 은 까닭에 설 그 파일의 이름이다 — 붙인
    파일도 같은 규칙으로 읽는다."""
    if not os.path.isfile(path):
        return None, f'{what}이 없다 — {path}'
    try:
        with open(path, 'rb') as f:
            return decode_prompt(f.read()), None
    except OSError as e:
        return None, f'{what}을 못 읽었다 — {e}'
    except UnicodeDecodeError:
        return None, (f'{what}이 받는 인코딩이 아니다 — {PROMPT_ENCODINGS} 만 받는다. '
                      f'PowerShell 5.1 이면 `Set-Content -Encoding utf8` 로 쓴다: {path}')


# 봉투가 레인에게 스킬을 대는 줄(`assets/envelope.md`) — 다음 칸이나 빈 줄까지가 한 줄이다
ENVELOPE_KINDS = re.compile(r'^- Kinds of work:[ \t]*(.+(?:\n(?!- |#|[ \t]*$).+)*)', re.M)


def base_parser(description, cwd_help, attach_note=ATTACH_NOT_CARRIED, cwd_is_dir=True):
    """러너 넷이 같이 받는 인자 다섯(`-h` · `--prompt-file` · `--out` · `--cwd` · `--attach`)을 단 인자 가르개 — 나머지 인자는 러너가
    제 차례로 잇는다(`--timeout` 도 러너마다 뜻 · 자리가 달라 러너가 단다). `attach_note` 는 그 러너가 붙인 파일을 누구에게 싣나를
    말한다. `cwd_is_dir` 가 거짓이면 `--cwd` 가 폴더인지는 러너가 제 물음으로 본다."""
    ap = Parser(add_help=False, formatter_class=HelpFormat, description=description)
    ap.shared_args, ap.cwd_is_dir = True, cwd_is_dir
    ap.add_argument('-h', '--help', action='store_true', help='이 도움말을 표준 출력에 찍고 끝낸다(파일은 안 쓴다)')
    ap.add_argument('--prompt-file', required=True, metavar='FILE', help='맡길 프롬프트 파일 — 받는 인코딩은 아래 「프롬프트 파일」')
    ap.add_argument('--out', required=True, metavar='FILE', help='답 파일 — 어느 갈래로 끝나든 답과 끝 줄을 여기 쓴다')
    ap.add_argument('--cwd', required=True, metavar='DIR', help=cwd_help)
    ap.add_argument('--attach', action='append', default=[], metavar='FILE', help=f'{ATTACH_HELP} {attach_note}')
    return ap


def skills_option(ap):
    """받는 쪽이 실을 스킬을 고르는 인자 — 받는 러너는 `skills_asked` 로 읽는다. 안 주면 그 러너가 여느 때 싣는 대로다."""
    ap.add_argument('--skills', default='', metavar='WHICH', help='받는 쪽이 실을 스킬 — envelope(봉투의 「Kinds of work」 줄에 고른 것만) · none · all · 일의 성격이나 스킬 이름을 「·」 로 이어(앞에 「-」 를 붙이면 뺀다 — 하나만 뺄 때는 --skills=-이름). '
                                                                  '안 주면 이 러너가 여느 때 싣는 대로다. 받는 쪽이 못 고르면 안 띄우고 그렇다고 한다')


def skills_asked(given, prompt):
    """`--skills` 의 값 → 조건(`launch_options` 의 ALL · NONE · only(…)), 안 줬으면 None. 봉투에 그 줄이 없거나 모르는 말이 있으면 Refused."""
    from launch_options import ALL, NONE, only      # 훅은 이 파일 하나만 싣는다 — 곁의 파일은 쓰는 자리에서 부른다
    from skill_kinds import UNKNOWN, loaded, menu, words
    given = given.strip()
    if given == 'envelope':
        found = ENVELOPE_KINDS.search(prompt)
        if not found:
            raise Refused('--skills envelope — 봉투에 「Kinds of work」 줄이 없다')
        given = ' '.join(found[1].split())
    if given in ('', ALL, NONE):
        return given or None
    names, unknown = loaded(words(given))
    if unknown:
        raise Refused(f'--skills — {UNKNOWN.format(words=", ".join(unknown))}\n{menu()}')
    return only(*sorted(names))


def tools_menu():
    """일마다 드는 도구의 갈래와 그 이름들 — 고르는 쪽이 보는 추천. 넣고 빼는 것은 고르는 쪽이 정한다."""
    from launch_options import CLAUDE_TOOLS, TOOL_USES
    return ' / '.join(f'{use}: ' + ' · '.join(f'{g}({" ".join(CLAUDE_TOOLS[g])})' if g in CLAUDE_TOOLS else g for g in groups) for use, groups in TOOL_USES.items())


def tools_asked(given):
    """고른 갈래의 말을 (넣는 것, 빼는 것)으로, 안 줬으면 None. 빼는 것만 있으면 넣는 것이 비고, 그 레인이 여느 때 싣는 데서 뺀다.
    「all」 은 둘 다 비어 여느 때대로다. 모르는 말이 있거나 다 빠지면 고를 것을 대며 Refused."""
    from launch_options import ALL, CLAUDE_TOOLS, MCP
    from skill_kinds import split, words
    if not given.strip():
        return None
    if given.strip() == ALL:
        return [], []
    add, drop = split(words(given))
    if unknown := [w for w in (*add, *drop) if w not in (*CLAUDE_TOOLS, MCP)]:
        raise Refused(f'--tools — 이런 갈래는 없다: {", ".join(unknown)}. 고를 것 — {tools_menu()}')
    left = [g for g in add if g not in drop]
    if add and not left:
        raise Refused(f'--tools — 고른 것이 다 빠졌다. 고를 것 — {tools_menu()}')
    return left, [] if left else drop


def common_args(ap, a):
    """같이 받는 인자의 약속 — 프롬프트 파일을 읽어 `a.prompt` 에, 붙인 파일들을 읽어 `a.attached`(없으면 빈 글)에 두고, 가르개가
    시키면 `--cwd` 가 폴더인지 본다. 하나라도 틀리면 Refused. `base_parser` 로 짓지 않은 가르개에는 아무것도 안 한다."""
    if not ap.shared_args:
        return
    a.prompt, bad = read_prompt(a.prompt_file)
    if bad:
        raise Refused(bad)
    if ap.cwd_is_dir and not os.path.isdir(a.cwd):
        raise Refused(f'--cwd 가 폴더가 아니다 — {a.cwd}')
    a.attached = attached_text(a.attach)


def attached_text(paths):
    """붙인 파일들 → 프롬프트 앞에 실을 글(없으면 빈 글). 머리말 한 줄 뒤에 파일마다 절대 경로를 단 덩어리가 준 차례로 선다 —
    받는 쪽이 「이 경로를 읽어라」를 그 덩어리에 대어 읽는다. 받는 인코딩은 프롬프트 파일과 같고, 못 읽으면 Refused."""
    if not paths:
        return ''
    parts = [ATTACH_LEAD]
    for path in paths:
        text, bad = read_prompt(path, '붙인 파일')
        if bad:
            raise Refused(bad)
        full = os.path.abspath(path)
        parts.append(f'{ATTACH_OPEN.format(path=full)}\n{text.rstrip()}\n{ATTACH_CLOSE.format(path=full)}')
    return '\n\n'.join(parts) + '\n\n'


def npm_head(name, package):
    """띄울 머리 — PATH 의 `name` 이 npm 셔틀(`.cmd`)이면 곁의 꾸러미(`node_modules/<package>`)의 `package.json` `bin` 을
    따라간다: JS 면 node 로, 실행 파일이면 그대로. 셔틀은 인자를 cmd.exe 에 거쳐 넘겨(8191자 · `& | % ^` 해석) 건너뛴다.
    꾸러미가 판을 올리며 JS 에서 네이티브 실행 파일로 옮겨도(claude-code 가 옮겼다) 따라간다. 셔틀이 아니면 찾은 그것, 못
    찾거나 못 풀면 None."""
    found = shutil.which(name)
    if not found:
        return None
    if not found.lower().endswith(SHIM_EXT):
        return [found]
    pkg = os.path.join(os.path.dirname(found), 'node_modules', *package)
    try:
        with open(os.path.join(pkg, 'package.json'), encoding='utf-8') as f:
            bin_field = json.load(f).get('bin')
    except (OSError, ValueError):
        return None
    rel = bin_field.get(name) if isinstance(bin_field, dict) else bin_field
    target = os.path.join(pkg, rel) if isinstance(rel, str) else ''
    if not os.path.isfile(target):
        return None
    if not target.lower().endswith(JS_EXT):
        return [target]
    node = shutil.which('node')
    return [node, target] if node else None


def claude_head():
    """Claude CLI 를 띄울 머리 — `npm_head` 로 찾는다. 못 찾으면 None."""
    return npm_head(CLAUDE_BIN, CLAUDE_NPM_PACKAGE)


CLAUDE_MISSING = 'Claude Code CLI(`claude`)를 못 찾는다'   # Claude CLI 를 받는 러너가 머리를 못 찾았을 때의 까닭
NOT_LAUNCHED = '못 띄웠다 — {why}'                          # 받는 쪽 프로세스가 OS 에서 안 떴을 때의 까닭(`watch` 의 'spawn')


def claude_env(env):
    """받는 Claude 에 줄 환경의 바탕 — `env` 에서 부른 쪽 세션의 표지(`CLAUDE_DROP_ENV`)를 걷고 레인의 표지(`LANE_ENV`)와 레인의
    압축 창(`CLAUDE_COMPACT_ENV` — 이미 선 값은 사람이 고른 것이라 둔다)을 실은 사본."""
    out = {**{k: v for k, v in env.items() if k not in CLAUDE_DROP_ENV}, LANE_ENV: '1'}
    out.setdefault(CLAUDE_COMPACT_ENV, str(LANE_COMPACT_TOKENS))
    return out


def check_claude_model(model):
    """`--model` 값의 꼴 — 따옴표 · 공백이 들면 Refused. 빈 값은 안 준 것이다."""
    if model and not CLAUDE_MODEL_RE.fullmatch(model):
        raise Refused(f'--model 에 따옴표 · 공백이 든다 — {model!r}')


def claude_quota(api_error_status, text):
    """Claude CLI 의 실패가 한도 · 과부하인가 — 결과의 `api_error_status` 가 `CLAUDE_QUOTA_STATUS` 에 들거나 글(까닭 · stderr)에
    `CLAUDE_QUOTA_RE` 가 걸리면 참."""
    return api_error_status in CLAUDE_QUOTA_STATUS or bool(CLAUDE_QUOTA_RE.search(text))


def claude_result(events):
    """Claude CLI 의 날 출력 이벤트(`CLAUDE_STREAM_ARGS` 로 띄운 것) → 결과 상태 한 벌. 첫 `system/init` 이 인증 · 시작한 대화 id 를,
    모델이 선 마지막 `system/init` 이 쓴 모델을, 마지막 `result` 가 나머지를 든다. 못 읽은 칸은 `-` · 빈 글 · None 이다.
      auth · model — 쓴 인증(apiKeySource) · 모델          session — 결과가 든 대화 id · started_session — 시작 줄이 든 대화 id
      text — 마지막 말                                      has_result · subtype · is_error · api_error_status — 판정에 쓰는 칸
      cost · turns · usage — 비용(USD) · 턴 수 · 토큰 사전   denials — 거절 그대로 · denied_names — 그 도구 이름을 난 차례로"""
    init, result, model = {}, {}, '-'
    for e in events:
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            init = init or e
            model = e.get('model') or model
        elif e.get('type') == 'result':
            result = e
    denials = [d for d in result.get('permission_denials') or [] if d]
    return {'auth': init.get('apiKeySource') or '-', 'model': model,
            'session': result.get('session_id') or '', 'started_session': init.get('session_id') or '',
            'text': result.get('result') or '', 'has_result': bool(result), 'subtype': result.get('subtype') or '',
            'is_error': bool(result.get('is_error')), 'api_error_status': result.get('api_error_status'),
            'cost': result.get('total_cost_usd'), 'turns': result.get('num_turns'), 'usage': result.get('usage') or {},
            'denials': denials,
            'denied_names': [str(d.get('tool_name') or '?') if isinstance(d, dict) else str(d) for d in denials]}


def claude_failure(result, rc, err_text):
    """Claude CLI 한 판이 실패했나 — (갈래, 까닭). 실패가 아니면 (None, ''), 한도 · 과부하면 'quota', 그 밖의 실패면 'failed'.
    `result` 는 `claude_result` 의 것이다. 빈 답 · 거절 · 결제처럼 러너마다 갈리는 갈래는 러너가 이 앞뒤에서 가른다."""
    if rc == 0 and result['has_result'] and not result['is_error'] and result['subtype'] == 'success':
        return None, ''
    reason = result['text'] or result['subtype'] or '결과 이벤트가 없다'
    return ('quota' if claude_quota(result['api_error_status'], f'{reason}\n{err_text}') else 'failed'), reason


def counted(names):
    """이름 목록 → `<이름>:<수>` 를 이름 차례로 쉼표로 이은 글(끝 줄의 도구 · 거절 칸). 비면 빈 글."""
    return ','.join(f'{n}:{names.count(n)}' for n in sorted(set(names)))


def watch(cmd, cwd, env, raw_path, err_path, timeout, stdin_text=None, tick=None):
    """받는 쪽을 한 번 띄워 끝나거나 끊을 때까지 기다린다 → (갈래, 종료 코드, stderr 글). 갈래는 다 돌았으면 None(가르는 것은
    러너의 판정이다), `timeout` 초를 넘겨 끊었으면 'timeout', 못 띄웠으면 'spawn'(stderr 글 자리에 까닭)이다.
    `stdin_text` 를 주면 UTF-8(BOM 없이)로 표준 입력에 싣고 안 주면 표준 입력을 닫아 띄운다. `tick` 을 주면 도는 동안 볼 때마다
    불러, 그것이 갈래를 내는 순간 끊고 그 갈래를 낸다. 답은 파이프가 아니라 `raw_path` · `err_path` 파일로 받는다 — 파이프를 안
    비운 채 기다리면 큰 답에서 멈추고, stderr 가 같은 파일에 섞이면 그 한 줄이 날 출력을 깨뜨린다. 날 출력은 부른 쪽이 푼다.
    윈도 밖에서는 받는 쪽을 제 프로세스 묶음으로 띄운다 — 끊을 때 묶음째 끊고, 러너가 끊기면(`ended_by_signal`) 받는 쪽도 함께 끊는다."""
    started = time.monotonic()
    status = None
    with open(raw_path, 'wb') as raw, open(err_path, 'wb') as err, stdin_of(stdin_text) as stdin:
        try:
            proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=stdin, stdout=raw, stderr=err, creationflags=CREATE_NO_WINDOW,
                                    start_new_session=os.name != 'nt')
        except OSError as e:
            return 'spawn', None, str(e)
        try:
            while proc.poll() is None:
                hit = tick() if tick else None
                if hit or time.monotonic() > started + timeout:
                    kill_tree(proc)
                    status = hit or 'timeout'
                    break
                try:
                    proc.wait(timeout=POLL_SEC)   # 기다림의 끝은 받는 쪽의 상태 — 끝나는 순간 깨어난다
                except subprocess.TimeoutExpired:
                    pass                          # 아직 산다 — POLL_SEC 뒤에 tick 와 한도를 다시 본다
        except BaseException:
            if os.name != 'nt':   # 제 묶음으로 떠서 러너가 받은 신호를 못 받는다 — 두면 홀로 남아 돈다
                kill_tree(proc)
            raise
    with open(err_path, encoding='utf-8', errors='replace') as f:
        err_text = f.read()
    return status, proc.returncode, err_text


@contextlib.contextmanager
def stdin_of(text):
    """받는 쪽의 표준 입력 — 글이 없으면 닫힌 입력, 있으면 그 글을 UTF-8(BOM 없이)로 담아 처음으로 되감은 임시 파일(나가면 지워진다)."""
    if text is None:
        yield subprocess.DEVNULL
        return
    with tempfile.TemporaryFile() as f:
        f.write(text.encode('utf-8'))
        f.seek(0)
        yield f


def wrap_up(status, reason, err_text, *side_files):
    """한 판의 끝 손질 → 답 파일에 쓸 까닭. `ok` 면 곁 파일(날 출력 · stderr)을 지우고 까닭은 그대로, 아니면 곁 파일은 남기고(끝 줄
    `raw=` 가 가리킨다) 까닭 뒤에 stderr 꼬리를 잇는다."""
    if status == 'ok':
        remove(*side_files)
        return reason
    return with_stderr_tail(reason, err_text)


def with_stderr_tail(reason, err_text):
    """실패한 판의 까닭 — 받은 까닭 뒤에 stderr 꼬리(`STDERR_TAIL_CHARS`)를 줄을 바꿔 잇는다. 빈 쪽은 빠진다."""
    return '\n'.join(s for s in (reason, err_text[-STDERR_TAIL_CHARS:].strip()) if s)


def remove(*paths):
    """파일을 지운다 — None 은 건너뛰고, 없거나 못 지우는 것은 그대로 둔다."""
    for path in paths:
        try:
            if path:
                os.remove(path)
        except OSError:
            pass


def write_answer(path, status, answer, footer, reason='', failure=None):
    """답 파일 — `ok` 면 답 · 빈 줄 · 끝 줄, 아니면 답 · 까닭 · 끝 줄. 날 출력은 길어 옮기지 않는다 — 그 자리는 끝 줄이 든다.
    실패 때의 글을 달리 짓는 러너는 `failure` 로 준다(그 글 · 끝 줄)."""
    if status == 'ok':
        write(path, f'{answer.rstrip()}\n\n{footer}\n')
    elif failure is None:
        write(path, f'{answer.rstrip()}\n{reason}\n{footer}\n')
    else:
        write(path, f'{failure}\n{footer}\n')


def taskkill_tree(pid):
    """윈도에서 프로세스 `pid` 와 그 밑 자식까지 끊는다."""
    subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True, creationflags=CREATE_NO_WINDOW)


def descendants(pid):
    """윈도 밖에서 프로세스 `pid` 밑의 자식 · 손자 pid 들 — `ps` 에 묻는다. 못 물으면 빈 목록."""
    try:
        rows = subprocess.run(['ps', '-A', '-o', 'pid=,ppid='], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=PS_TIMEOUT_SEC).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return []
    children = {}
    for row in rows:
        child, parent = map(int, row.split())
        children.setdefault(parent, []).append(child)
    found, todo = [], [pid]
    while todo:
        below = children.get(todo.pop(), [])
        found += below
        todo += below
    return found


def kill_tree(proc):
    """띄운 프로세스와 그 밑 자식까지 같이 끊는다 — 머리만 끊으면 자식이 남는다. 윈도 밖에서는 `watch` 가 띄운 프로세스 묶음과, 그 밑에서
    제 묶음을 따로 세운 자식(받는 쪽이 도구로 띄운 셸)을 끊는다."""
    if os.name == 'nt':
        taskkill_tree(proc.pid)
    elif proc.poll() is None:   # 거둔 pid 는 남의 것일 수 있다
        below = descendants(proc.pid)   # 머리를 끊은 뒤에는 누구의 자식이었는지 안 남는다
        with contextlib.suppress(OSError):
            os.killpg(proc.pid, signal.SIGKILL)
        for pid in below:
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGKILL)
        proc.kill()
    proc.wait()


@contextlib.contextmanager
def ended_by_signal():
    """윈도 밖에서 이 러너를 끊는 신호(SIGTERM · SIGHUP)를 SystemExit 으로 바꾼다 — 받는 쪽을 끊고 임시 파일(키가 든 설정 사본)과 로컬 서버의
    표지를 걷는 `finally` 들이 돈다. 이미 무시하거나 남이 받는 신호는 그대로 두고, 주 스레드가 아니면 아무것도 안 한다. 윈도에는 이 길이
    없다 — 셸이 프로세스를 끊으면 러너에게 알림이 안 온다."""
    def stop(number, _frame):
        raise SystemExit(128 + number)

    taken = []
    if os.name != 'nt' and threading.current_thread() is threading.main_thread():
        taken = [s for s in (signal.SIGTERM, signal.SIGHUP) if signal.getsignal(s) == signal.SIG_DFL]
    for s in taken:
        signal.signal(s, stop)
    try:
        yield
    finally:
        for s in taken:
            signal.signal(s, signal.SIG_DFL)


def read_jsonl(path):
    """한 줄에 JSON 하나인 날 출력 → 객체 목록. `{` 로 안 여는 줄과 못 푸는 줄은 건너뛰고, 파일이 없으면 빈 목록이다."""
    out = []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line.startswith('{'):
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def footer_line(footer, fields, status, cells):
    """끝 줄 — `<footer> <갈래>` 뒤에 칸을 `fields`(이름, 뜻)의 차례로 ` · ` 로 잇는다. `cells` 는 {칸 이름: 꼴을 갖춘 글}이고 있는
    칸만 든다. 이름이 `fields` 에 없으면 KeyError — 칸을 더하면서 뜻을 안 다는 일을 막는다."""
    unknown = set(cells) - {name for name, _ in fields}
    if unknown:
        raise KeyError(f'끝 줄 칸의 표에 없는 칸: {sorted(unknown)}')
    return ' · '.join([f'{footer} {status}'] + [cells[name] for name, _ in fields if name in cells])


def bare_footer(footer, status, reason):
    """칸 없는 끝 줄 `<footer> <갈래> · <까닭>` — 띄우기 전에 끝난 판(부르는 법이 틀렸다 · 러너가 멈췄다)이 남긴다."""
    return f'{footer} {status} · {reason}'


def shared_field(name, before='', after=''):
    """러너의 칸 표에 설 함께 쓰는 칸의 줄 (이름, 뜻) — 뜻은 `SHARED_FIELDS` 의 것이고 러너는 앞뒤에 제 말만 덧댄다."""
    return name, f'{before}{SHARED_FIELDS[name]}{after}'


def tokens_text(usage):
    """받는 쪽이 센 토큰 사전(`input_tokens` · `output_tokens` — 세 CLI 가 같은 열쇠로 낸다) → `in=<N> out=<N>`. 못 받은 칸은 `-`."""
    usage = usage or {}
    return f'in={usage.get("input_tokens", "-")} out={usage.get("output_tokens", "-")}'


def shared_cells(rc, elapsed, tokens=None, raw=None, log=None):
    """함께 쓰는 칸의 글 — `rc`(받는 쪽의 종료 코드 · None 이면 `-`)와 `elapsed`(초)는 늘, `tokens`(`tokens_text` 의 글)를 주면
    `tokens`, `raw`(날 출력 경로)를 주면 `raw`, `log`(대화 기록 경로)를 주면 절대경로 `log` 를 든다."""
    cells = {'rc': f'rc={"-" if rc is None else rc}', 'elapsed': f'{elapsed}s'}
    if tokens is not None:
        cells['tokens'] = f'tokens {tokens}'
    if raw:
        cells['raw'] = f'raw={raw}'
    if log:
        cells['log'] = f'log={os.path.abspath(log)}'
    return cells


def mode_cell(write, review):
    """끝 줄 `mode` 칸의 글 — 쓰기 레인이면 `write`, 리뷰 레인이면 `review`, 아니면 `read`. 칸의 뜻은 `SHARED_FIELDS['mode']`."""
    return f'mode={"write" if write else "review" if review else "read"}'


def resume_cell(name, value, path, where, who, again=()):
    """이어 묻기 칸 — 값이 있고 그 대화의 기록 경로(`path`)가 있으면 `<name>=<value>`, 값이 없으면 `<name>=-`, 값은 있는데 기록이
    없으면 `<name>=-` 뒤에 까닭(`NO_RESUME` — `where` 는 남았어야 할 자리 · `who` 는 받는 쪽의 이름)을 단다. `again` 은 이어 물을 때
    함께 다시 줄 깃발이라 이을 값 뒤에 `함께 <깃발>` 로 붙는다 — 끝 줄만 보고 잇는 쪽이 빠뜨리면 레인의 모드 · 모델이 조용히 바뀐다."""
    if not value:
        return f'{name}=-'
    if not path:
        return f'{name}=- · ' + NO_RESUME.format(where=where, who=who)
    return f'{name}={value}' + (f' 함께 {" ".join(again)}' if again else '')


def trail(tried):
    """넘어온 자취 — (넘긴 것, 그 갈래) 쌍들을 `<것>: <갈래>` 로 적어 `; ` 로 잇는다."""
    return '; '.join(f'{what}: {status}' for what, status in tried)


def footer_help(footer, fields, where='답 파일의 맨 끝 줄이다', more=()):
    """`--help` 의 「끝 줄」 문단 — 끝 줄의 자리(`where`) · 꼴 · 칸 없는 끝 줄 · 러너가 덧대는 줄(`more`) · 칸 표."""
    width = max(FIELD_COLUMN_MIN, max(len(name) for name, _ in fields) + 1)
    return [f'끝 줄: {where}. `{footer} <갈래>` 뒤에 아래 칸이 " · " 로 이어진다(없는 칸은 빠진다).',
            '  갈래는 아래 종료 코드 표의 이름이다. 인자가 틀렸거나 러너가 멈췄으면 칸 없이 `<갈래> · <까닭>` 만 든다.',
            *more, *[f'  {name:<{width}}{meaning}' for name, meaning in fields]]


def prompt_help(route=PROMPT_VIA_STDIN, more=()):
    """`--help` 의 「프롬프트 파일」 문단 — 받는 인코딩 · 받는 쪽에 가는 길(`route`) · 못 받는 인코딩의 끝 · 러너가 덧대는 줄(`more`)."""
    return [f'프롬프트 파일: {PROMPT_ENCODINGS} 만 받는다. 래퍼가 UTF-8 로 옮겨 {route}.',
            '  그 밖(PowerShell 5.1 의 Set-Content 기본인 ANSI 따위)은 `usage` 로 끝나고 까닭이 --out 파일에 남는다.', *more]


def exit_table(exit_codes, words):
    """`--help` 의 「종료 코드」 문단 — 머리 줄과 표. `exit_codes` 에서 같은 코드를 쓰는 이름끼리 묶고 `words` 로 뜻을 단다. 이름은
    끝 줄의 갈래다."""
    names = {}
    for name, code in exit_codes.items():
        names.setdefault(code, []).append(name)
    joined = {code: ' · '.join(ns) for code, ns in names.items()}
    width = max(len(j) for j in joined.values())
    return ['종료 코드(끝 줄의 갈래 이름과 같다):',
            *[f'  {code}  {joined[code]:<{width}}  ' + ' · '.join(words.get(n, n) for n in names[code]) for code in sorted(names)]]


def utf8_stdout():
    """표준 출력을 UTF-8 로 돌린다 — 윈도 파이프의 기본 인코딩(cp949)은 `—` 를 못 적어 죽고, 에이전트 셸은 UTF-8 로 읽는다.
    pythonw 처럼 표준 출력이 없으면 아무것도 안 한다."""
    if sys.stdout is not None and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')


def show_help(ap, epilog, ok):
    """`--help` — 도움말을 표준 출력에 찍고 `ok`(종료 코드)를 낸다. 인자 검사보다 앞서고 파일은 안 쓴다."""
    ap.epilog = epilog
    if sys.stdout is not None:   # pythonw 에는 표준 출력이 없다 — 찍을 곳이 없다
        sys.stdout.write(ap.format_help())
    return ok


def git_env(env=None):
    """git 을 띄울 환경 — `env`(없으면 이 프로세스의 것)에서 훅이 물려준 저장소 변수를 걷은 사본. 걷을 이름은 `git_local_vars` 가 댄다."""
    drop = git_local_vars()
    return {k: v for k, v in (os.environ if env is None else env).items() if k not in drop}


@functools.lru_cache(maxsize=1)
def git_local_vars():
    """git 이 「저장소에 매인 변수」로 치는 이름들 — git 에 처음 쓸 때 한 번 묻고(`git rev-parse --local-env-vars`) 그 답을 이
    프로세스 동안 쓴다. `GIT_LOCAL_VARS` 는 늘 든다 — git 이 못 대도 그 목록으로 걷는다."""
    try:
        said = subprocess.run(['git', 'rev-parse', '--local-env-vars'], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=GIT_ASK_TIMEOUT_SEC, creationflags=CREATE_NO_WINDOW).stdout.split()
    except (OSError, subprocess.SubprocessError):
        said = []
    return frozenset(said) | frozenset(GIT_LOCAL_VARS)


def config_dir(env=None):
    """부른 쪽 Claude 의 설정 폴더 — `CLAUDE_CONFIG_DIR` 가 서 있으면 그것, 아니면 홈의 `.claude`."""
    return (os.environ if env is None else env).get(CONFIG_DIR_ENV) or os.path.join(os.path.expanduser('~'), '.claude')


def claude_conversation_path(conv):
    """Claude 대화 `conv` 의 실제 프로젝트 기록 절대 경로 — 남지 않았으면 None."""
    if not conv:
        return None
    transcripts = os.path.join(config_dir(), 'projects')
    matches = glob.glob(os.path.join(glob.escape(transcripts), '*', glob.escape(conv) + '.jsonl'))
    return os.path.abspath(matches[0]) if matches else None


def loopback_proxy(env=None):
    """요청이 루프백 프록시를 지나면 (호스트, 포트) — `ANTHROPIC_BASE_URL` 이 `http://127.0.0.1:<포트>/…` · `localhost` ·
    `[::1]` 일 때만이다. 아니면(사외 · 게이트웨이 직결 · 값이 없다) None."""
    url = (os.environ if env is None else env).get(BASE_URL_ENV) or ''
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != 'http' or parts.hostname not in LOOPBACK_HOSTS or not port:
        return None
    return parts.hostname, port


class LocalServed(NamedTuple):
    """로컬 추론 서버가 띄운 모델 — 이름과 서버의 문맥 크기(토큰 · 서버가 안 알리면 None)."""
    name: str
    window: int | None


def local_model(url=LOCAL_URL):
    """로컬 추론 서버가 띄운 모델(`LocalServed`) — 서버의 모델 목록에 묻는다. 안 떴거나 적재 중이거나 목록이 비면 None. 서버가 곧
    원본이라 이름도 문맥 크기도 어디에도 따로 적지 않는다. 문맥 크기는 서버 전체의 것이다 — 서버 하나에 레인 하나다."""
    data = _get_json(url, LOCAL_MODELS_PATH).get('data')
    first = next((m for m in (data if isinstance(data, list) else ()) if isinstance(m, dict) and m.get('id')), None)
    if first is None:
        return None
    window = (first.get('meta') or {}).get(LOCAL_WINDOW_KEY)
    return LocalServed(first['id'], window if isinstance(window, int) and window > 0 else None)


def local_port_taken(parts):
    """`parts`(urlsplit 한 주소)에서 누가 연결을 받나 — 모델 목록이 아직 답 못 하는(적재 중 · 바쁜) 서버도 연결은 받는다."""
    try:
        with socket.create_connection((parts.hostname, parts.port), timeout=PORT_PROBE_SEC):
            return True
    except OSError:
        return False


class LocalSettings(NamedTuple):
    """서버 판 하나 — 이름(기본 판은 빈 글) · 띄울 명령([실행 파일, 인자…]) · 서버에만 실을 환경 · 쓰는 때 · 레인 기본 노력(없으면 None)."""
    name: str
    command: list
    env: dict
    use: str
    effort: str | None


def local_settings(home=LOCAL_HOME, name=None):
    """로컬 모델 집의 서버 판(`LocalSettings`) — `name` 이 없으면 기본 판(`LOCAL_SETTINGS`), 있으면 `server.<name>.conf`. 파일이 없으면
    None, 이름 · 꼴이 틀리거나 파일을 못 읽으면 Refused. 경로는 집 기준 그대로다. `env = 이름=값 …` 줄은 없어도 된다 — 서버 런타임이 깃발이 아니라
    환경으로 받는 값(보일 GPU 따위)이 든다."""
    if name and not LOCAL_PROFILE_RE.fullmatch(name):
        raise Refused(f'서버 판 이름 {name!r} — 영숫자로 열고 영숫자 · _ · - 만(32 자까지)')
    path = os.path.join(home, LOCAL_PROFILE_FILE.format(name) if name else LOCAL_SETTINGS)
    if not os.path.isfile(path):
        return None
    cells = {}
    try:
        with open(path, encoding='utf-8-sig') as f:
            for line in f:
                t = line.strip()
                if t and not t.startswith('#'):
                    key, sep, value = t.partition('=')
                    if sep:
                        cells[key.strip()] = value.strip()
    except (OSError, UnicodeDecodeError) as e:
        raise Refused(f'{path} 를 못 읽었다(UTF-8 로 저장한다) — {e}') from e
    if not cells.get('exe'):
        raise Refused(f'{path} 에 exe = <서버 실행 파일> 줄이 없다')
    try:
        args = [a.strip('"') for a in shlex.split(cells.get('args', ''), posix=False)]
    except ValueError as e:
        raise Refused(f'{path} 의 args 줄을 낱말로 못 갈랐다(따옴표가 안 닫혔나) — {e}') from e
    env = {}
    for pair in cells.get('env', '').split():
        key, sep, value = pair.partition('=')
        if not (key and sep):
            raise Refused(f'{path} 의 env 줄에 이름=값 꼴이 아닌 「{pair}」 가 있다')
        env[key] = value
    return LocalSettings(name or '', [os.path.join(home, cells['exe']), *args], env, cells.get('use', ''),
                         cells.get('effort') or None)


def local_profiles(home=LOCAL_HOME):
    """집에 둔 서버 판 전부 — 기본 판이 먼저, 그 뒤 다른 판은 이름 차례. 꼴이 틀리거나 못 읽는 판은 뺀다(조회가 부를 때 한 판 때문에 다 지지 않게)."""
    names = [''] + sorted(os.path.basename(p)[len('server.'):-len('.conf')]
                          for p in glob.glob(os.path.join(glob.escape(home), LOCAL_PROFILE_FILE.format('*'))))
    found = []
    for name in names:
        try:
            settings = local_settings(home, name or None)
        except Refused:
            continue
        if settings:
            found.append(settings)
    return found


def running_server(parts):
    """`parts`(urlsplit 한 주소)의 포트를 쥔 프로세스의 (pid, 명령 토큰들) — 서버에 어느 판으로 떴나를 직접 묻는다. 못 읽으면 None(윈도
    밖이거나 프로세스가 없다)."""
    if os.name != 'nt':
        return None
    script = (f"$c=Get-NetTCPConnection -LocalPort {parts.port} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1;"
              "if($c){$p=Get-CimInstance Win32_Process -Filter \"ProcessId=$($c.OwningProcess)\"; $p.ProcessId; $p.CommandLine}")
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', script], capture_output=True, text=True, encoding='utf-8',
                             errors='replace', timeout=30, creationflags=CREATE_NO_WINDOW).stdout.strip().splitlines()
    except (OSError, subprocess.SubprocessError):
        return None
    if len(out) < 2 or not out[0].strip().isdigit():
        return None
    return int(out[0]), [t.strip('"') for t in shlex.split(out[1], posix=False)]


def serves(settings, tokens):
    """떠 있는 서버(명령 토큰들)가 이 판으로 떴나 — 실행 파일이 같고 판의 인자가 그 차례 그대로 이어 들었다. 러너가 앞뒤에 붙인 깃발
    (잠드는 시간 · 주소)은 판의 인자 밖이라 안 본다."""
    exe, *args = settings.command
    if not tokens or os.path.normcase(os.path.abspath(tokens[0])) != os.path.normcase(os.path.abspath(exe)):
        return False
    n = len(args)
    return any(tokens[i:i + n] == args for i in range(1, len(tokens) - n + 1)) if n else True


def running_profile(home=LOCAL_HOME):
    """떠 있는 서버의 판 이름(기본 판은 빈 글) — 서버가 없거나 못 읽으면 None, 어느 판과도 안 맞으면 `?`."""
    running = running_server(urlsplit(LOCAL_URL))
    if running is None:
        return None
    return next((s.name for s in local_profiles(home) if serves(s, running[1])), '?')


def pid_alive(pid):
    """프로세스 `pid` 가 살았나 — 없거나 못 물으면 거짓. 윈도는 열쇠만 받아 종료 값을 읽는다(신호를 안 보낸다 — 윈도의 `os.kill` 은
    프로세스를 끝낸다)."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
        except PermissionError:
            return True
        except OSError:
            return False
        return True
    import ctypes
    kernel = ctypes.windll.kernel32
    handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == STILL_ACTIVE
    finally:
        kernel.CloseHandle(handle)


class LocalHolder(NamedTuple):
    """로컬 서버를 쓰는 중인 러너 하나 — pid · 레인 이름(기록이 없으면 빈 글) · 쓰기 시작한 때(`time.time()` 꼴)."""
    pid: int
    name: str
    since: float


def hold_lane(path):
    """점유 파일에 적힌 레인 이름 — 못 읽거나 글로 안 풀리면 빈 글(그 표지의 주인은 살아 있다)."""
    try:
        with open(path, encoding=ANSWER_ENCODING) as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ''


def hold_since(path):
    """점유 파일의 고친 때 — 못 물으면 지금."""
    try:
        return os.path.getmtime(path)
    except OSError:
        return time.time()


def local_busy(url=LOCAL_URL, fetch=None, sleep=time.sleep, window=LOCAL_BUSY_WINDOW_SEC, samples=LOCAL_BUSY_SAMPLES):
    """로컬 서버가 지금 처리 중인가 — 서버의 상태에 `window` 초 안에서 `samples` 번 묻고(`fetch(url, path, kind)` 로 묻는다 · 시험이 갈아 끼운다)
    하나라도 슬롯이 처리 중이면 True. 잠들었거나 안 떴거나 `/slots` 가 답하지 않으면 False — 그때는 표지만으로 가른다."""
    fetch = fetch or _get_json
    if fetch(url, LOCAL_PROPS_PATH, dict).get(LOCAL_SLEEP_KEY) is True:
        return False
    for i in range(samples):
        if i:
            sleep(window / max(1, samples - 1))
        slots = fetch(url, LOCAL_SLOTS_PATH, list)
        if any(isinstance(s, dict) and s.get(LOCAL_BUSY_KEY) is True for s in slots):
            return True
        if not slots:
            return False
    return False


def local_holders(home):
    """이 러너 밖에서 로컬 서버를 쓰는 중인 러너들 — 죽은 pid 의 파일은 걷는다. 이름은 파일 안의 한 줄, 시작은 파일의 고친 때."""
    folder = os.path.join(home, LOCAL_USERS)
    live = []
    for name in os.listdir(folder) if os.path.isdir(folder) else ():
        if not name.isdigit() or int(name) == os.getpid():
            continue
        path = os.path.join(folder, name)
        if not pid_alive(int(name)):
            remove(path)
            continue
        live.append(LocalHolder(int(name), hold_lane(path), hold_since(path)))
    return live


def holders_phrase(holders, now=None):
    """쓰는 레인들을 한 구로 — `레인 <이름>(<N>분째)`(이름이 없으면 `이름 없는 레인(<N>분째)`), 여럿이면 `, ` 로 잇는다."""
    now = time.time() if now is None else now
    return ', '.join(f'{"레인 " + h.name if h.name else "이름 없는 레인"}({max(0, int((now - h.since) // 60))}분째)' for h in holders)


@contextlib.contextmanager
def local_lane_hold(home=LOCAL_HOME, lane='', url=LOCAL_URL, fetch=None):
    """이 러너가 로컬 서버를 쓰는 동안 집의 `LOCAL_USERS` 에 제 pid 이름의 파일(안은 레인 이름 `lane` 한 줄)을 둔다 — 다른 판을 띄우려는
    러너가 서버를 내리지 않게, 그리고 조회가 누가 쓰나를 찍게. 러너가 죽어 파일이 남아도 그 pid 가 죽어 있어 안 막는다. 다른 러너가 이미
    쓰는 중이면 파일을 두기 전에 Refused — 서버는 한 번에 하나만 받는다. 표지가 있나 보기와 두기는 집의 잠금(`local_start_lock`) 안에서
    한 번에 한다 — 함께 뜬 러너 둘이 서로를 못 보고 다 두지 않게. 표지를 둔 뒤 서버를 지켜본다 — 표지가 없던 서버가 처리 중이면
    (`local_busy`) 표지 없이 쓰는 쪽이 있는 것이라 표지를 걷고 Refused. 러너 밖에서 로컬 서버를 쓰는 스크립트도 이 함수를 쥐고 돈다 — 도는 레인이 있으면 비켜 간다."""
    folder = os.path.join(home, LOCAL_USERS)
    mine = os.path.join(folder, str(os.getpid()))
    refuse_held(home)   # 잠금을 기다리기 전에 — 쓰는 레인이 서버를 띄우는 동안은 그 레인이 잠금을 쥐고 있다
    os.makedirs(folder, exist_ok=True)
    with local_start_lock(home, time.monotonic() + LOCAL_START_SEC):
        refuse_held(home)
        write(mine, lane)
    try:
        if local_busy(url, fetch):
            raise Refused('로컬 서버가 표지 없이 쓰이는 중이다(처리 중인 슬롯이 있는데 쓰는 레인 표지가 없다 — 러너 밖의 앱이나 스크립트) — 그쪽이 끝나기를 '
                          '기다리거나 이 심부름을 다른 줄로 보낸다')
        yield
    finally:
        remove(mine)


def refuse_held(home):
    """다른 러너가 로컬 서버를 쓰는 중이면 그 레인과 표지를 대는 Refused — 아니면 아무것도 안 한다."""
    holders = local_holders(home)
    if holders:
        folder = os.path.join(home, LOCAL_USERS)
        marks = ', '.join(os.path.abspath(os.path.join(folder, str(h.pid))) for h in holders)
        raise Refused(f'로컬 서버는 {holders_phrase(holders)}가 쓰는 중이다 — 한 번에 레인 하나다. 끝난 뒤 다시 띄우거나 이 심부름을 다른 줄로 보낸다 '
                      f'그 레인이 이미 끝났는데 남은 표지면 지운다: {marks}')


def stop_local_server(home, pid, parts, deadline):
    """판을 바꾸려고 떠 있는 서버(`pid`)를 내린다 — 다른 러너가 쓰는 중이면 Refused. 포트를 놓을 때까지 기다리고, `deadline` 을 넘으면
    Refused."""
    holders = local_holders(home)
    if holders:
        raise Refused(f'로컬 서버가 다른 판으로 떠 있고 {holders_phrase(holders)}가 쓰는 중이다 — 그 레인이 끝난 뒤 띄운다. 서버 하나에 레인 하나다')
    if not end_process(pid, parts, deadline):
        raise Refused(f'판을 바꾸려고 내린 로컬 서버(pid {pid})가 {LOCAL_STOP_SEC}초 안에 포트를 안 놓았다')


def end_process(pid, parts, deadline):
    """프로세스 나무 `pid` 를 끝내고 `parts`(urlsplit 한 주소)의 포트를 놓을 때까지 기다린다 — `deadline` 까지 못 놓으면 False."""
    if os.name == 'nt':
        taskkill_tree(pid)
    else:
        with contextlib.suppress(OSError):
            os.kill(pid, 9)
    while local_port_taken(parts):
        if time.monotonic() >= deadline:
            return False
        time.sleep(PORT_POLL_SEC)
    return True


def local_sleeping(url=LOCAL_URL):
    """로컬 추론 서버가 잠들어 모델을 내렸나 — 서버 상태에 묻는다. 답이 없거나 그 칸이 없으면 거짓(깨어 있다고 본다)."""
    return _get_json(url, LOCAL_PROPS_PATH).get(LOCAL_SLEEP_KEY) is True


def comfy_jobs(url=COMFY_URL):
    """그림 앱(ComfyUI) 큐에 든 일의 수(도는 것 + 기다리는 것) — 답이 없으면(안 떴거나 뜨는 중) None."""
    data = _get_json(url, COMFY_QUEUE_PATH) if local_port_taken(urlsplit(url)) else {}
    if not data:
        return None
    return sum(len(data.get(k) or []) for k in ('queue_running', 'queue_pending'))


def _get_json(url, path, kind=dict):
    """`url` 의 `path` 에 GET 으로 물은 JSON(`kind` — 표 dict 나 목록 list) — 답이 없거나 200 이 아니거나 `kind` 가 아니면 빈 `kind`."""
    parts = urlsplit(url)
    conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=LOCAL_PROBE_SEC)
    try:
        conn.request('GET', path)
        resp = conn.getresponse()
        data = json.loads(resp.read().decode('utf-8')) if resp.status == 200 else {}
    except (OSError, ValueError, http.client.HTTPException):
        data = {}
    finally:
        conn.close()
    return data if isinstance(data, kind) else kind()


def yield_comfy(deadline, url=COMFY_URL):
    """로컬 추론 서버가 GPU 를 쓰기 전에 그림 앱을 내린다 — 그림 앱은 일을 마쳐도 GPU 메모리를 몇 GB 쥐고, 놓으라는 요청(`/free`)에도
    그 아래로 안 놓아 서버와 함께 올리면 VRAM 이 넘친다. 다시 띄우는 것은 그림 차례 훅이 그림을 부를 때 한다. 안 떴으면 아무것도 안
    한다. 큐에 일이 있거나 큐가 답하지 않으면(바빠서 늦는 그림 앱일 수 있다) Refused. 포트를 쥔 프로세스를 못 읽거나 그림 앱이 아니면
    안 내린다 — 모르는 프로세스를 끄지 않는다. `deadline` 까지 포트를 못 놓으면 Refused."""
    parts = urlsplit(url)
    if not local_port_taken(parts):
        return
    jobs = comfy_jobs(url)
    if jobs is None:
        raise Refused(f'그림 앱(ComfyUI · {url})이 포트를 쥐었는데 큐에 답하지 않는다(뜨는 중이거나 바쁘다) — 돌던 일을 끊지 않게 '
                      '끄지 않았다. 큐가 답하게 된 뒤 띄운다')
    if jobs:
        raise Refused(f'그림 앱(ComfyUI · {url})이 일 {jobs} 개를 돌리는 중이다 — 끝난 뒤 띄운다. GPU 하나를 둘이 함께 못 쓴다')
    running = running_server(parts)
    if running is None or not any(os.path.basename(t).lower() == COMFY_ENTRY for t in running[1]):
        return
    if not end_process(running[0], parts, deadline):
        raise Refused(f'GPU 를 비우려고 내린 그림 앱(pid {running[0]})이 포트를 안 놓았다')


def yield_local_server(deadline, home=LOCAL_HOME, url=LOCAL_URL):
    """그림 앱이 GPU 를 쓰기 전에 로컬 추론 서버를 내린다 → 내렸으면 그 pid, 안 내렸으면 None. 안 떴거나 잠들었으면(GPU 를 거의 안
    쥔다) 둔다 — 다음 local 레인이 깨우거나 다시 띄운다. local 레인이 쓰는 중이면 Refused. 포트를 쥔 프로세스가 집의 어느 판으로도
    안 떴으면(사람이 따로 띄운 서버) 끄지 않고 Refused — 깨어 GPU 를 쥔 채로 그림을 돌리면 VRAM 이 넘친다. `deadline` 까지 포트를
    못 놓으면 Refused."""
    # 사용자를 포트보다 먼저 본다 — 레인은 사용자 표를 두고 나서 서버를 띄워, 띄우는 동안은 포트를 아직 안 쥐었다
    holders = local_holders(home)
    if holders:
        raise Refused(f'{holders_phrase(holders)}가 로컬 추론 서버로 GPU 를 쓰는 중이다 — 그 레인이 끝난 뒤 그림을 돌린다. '
                      'GPU 하나를 둘이 함께 못 쓴다')
    parts = urlsplit(url)
    if not local_port_taken(parts) or local_sleeping(url):
        return None
    running = running_server(parts)
    if running is None or not any(serves(s, running[1]) for s in local_profiles(home)):
        raise Refused(f'로컬 추론 서버({url})가 깨어 GPU 를 쥐었는데 집({home})의 판으로 뜬 서버가 아니라 끄지 않았다 — '
                      '사람이 그 서버를 내린 뒤 그림을 돌린다')
    if not end_process(running[0], parts, deadline):
        raise Refused(f'GPU 를 비우려고 내린 로컬 추론 서버(pid {running[0]})가 포트를 안 놓았다')
    return running[0]


def ensure_local_server(home=LOCAL_HOME, name=None):
    """로컬 추론 서버가 판 `name`(없으면 기본 판)으로 띄운 모델(`LocalServed`) — 안 떴으면 그 판으로 떼어 띄우고, 다른 판으로 떠 있으면
    아무 레인도 안 쓸 때 내리고 다시 띄운 뒤, 모델 목록이 답할 때까지 기다린다. 그 전에 같은 GPU 의 그림 앱을 내린다(`yield_comfy`). 판 파일이 없거나, 남이 다른 판을 쓰는 중이거나, 서버가
    먼저 죽거나, `LOCAL_START_SEC` 안에 안 서면 Refused(까닭과 기록 자리). 띄운 서버는 러너가 끝나도 살고, `LOCAL_IDLE_SEC` 쉬면 잠들어
    GPU 메모리를 놓는다 — 프로세스를 내리는 것은 사람 몫이다(판을 바꿀 때만 러너가 내린다)."""
    settings = local_settings(home, name)
    if settings is None:
        served = None if name else local_model()
        if served:
            return served
        missing = os.path.join(home, LOCAL_PROFILE_FILE.format(name) if name else LOCAL_SETTINGS)
        raise Refused(f'로컬 추론 서버를 띄울 판 설정({missing})이 없다' + ('' if name else f' — 서버도 {LOCAL_URL} 에 안 떴다')
                      + f'. 설정의 꼴은 {LOCAL_SETTINGS_SHAPE}')
    return serve_settings(settings, home)


def serve_settings(settings, home=LOCAL_HOME):
    """판(`LocalSettings` — 판 파일 그대로든 값 하나를 바꾼 것이든)으로 선 서버의 모델(`LocalServed`) — 그 판으로 떠 있으면 그대로, 다른
    판이면 아무 레인도 안 쓸 때 내리고 다시, 안 떴으면 새로 띄운다. 갈래와 Refused 는 `ensure_local_server` 의 것이다."""
    parts = urlsplit(LOCAL_URL)
    log_path = os.path.join(home, LOCAL_LOG)
    deadline = time.monotonic() + LOCAL_START_SEC
    # ⚠ 띄우기는 한 번에 한 러너만 — 윈도는 같은 포트를 두 서버가 함께 쥐게 두어, 함께 띄우면 둘이 모델을 반씩 올리고 RAM 으로 넘친다
    with local_start_lock(home, deadline):
        yield_comfy(min(deadline, time.monotonic() + LOCAL_STOP_SEC))
        if local_port_taken(parts):
            running = running_server(parts)
            # 못 읽으면(남이 띄운 서버 · 윈도 밖) 판을 안 가린다 — 모르는 서버를 내리지 않는다
            if running is None or serves(settings, running[1]):
                # 연결은 받는데 모델 목록이 아직 답 못 하면 적재 중 · 바쁜 서버다 — 띄우지 않고 기다린다
                return wait_local_server(None, deadline, log_path)
            stop_local_server(home, running[0], parts, min(deadline, time.monotonic() + LOCAL_STOP_SEC))
        return wait_local_server(spawn_local_server(home, settings, parts), deadline, log_path)


@contextlib.contextmanager
def local_start_lock(home, deadline, busy=None):
    """로컬 모델 집의 잠금 파일(`LOCAL_LOCK`)을 홀로 쥔다 — 쥔 러너가 끝나면(죽어도) OS 가 놓는다. `deadline` 까지 못 쥐면 Refused
    (까닭은 `busy`, 없으면 띄우기가 오래 걸린다는 말). 그림 차례 훅도 같은 잠금을 쥐어, 서버를 띄우는 레인과 서버를 내리는 훅 ·
    그림 앱을 띄우는 훅끼리가 겹치지 않는다."""
    with open(os.path.join(home, LOCAL_LOCK), 'a+b') as f:
        while True:
            try:
                f.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise Refused(busy or f'다른 러너가 로컬 추론 서버를 {LOCAL_START_SEC}초 넘게 띄우는 중이다 — 기록 {os.path.join(home, LOCAL_LOG)}') from None
                time.sleep(POLL_SEC)
        try:
            yield
        finally:
            if os.name == 'nt':
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def spawn_local_server(home, settings, parts):
    """판(`LocalSettings`)으로 서버를 떼어 띄운다 → 프로세스. 잠드는 시간은 args 앞, 주소(`parts`)는 뒤에 붙이고 출력은 집의
    기록에 덧붙인다. 못 띄우면 Refused."""
    (exe, *args), env = settings.command, settings.env
    with open(os.path.join(home, LOCAL_LOG), 'ab') as log:
        try:
            return subprocess.Popen([exe, LOCAL_IDLE_FLAG, str(LOCAL_IDLE_SEC), *args, '--host', parts.hostname, '--port', str(parts.port)],
                                    cwd=home, env={**os.environ, **env}, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=log, creationflags=LOCAL_DETACH, close_fds=True)
        except OSError as e:
            raise Refused(f'로컬 추론 서버를 못 띄웠다 — {e}') from e


def wait_local_server(proc, deadline, log_path):
    """모델 목록이 답할 때까지 기다린다 → `LocalServed`. 띄운 서버(`proc` — 남이 띄운 것을 기다리면 None)가 먼저 끝나거나 `deadline` 을
    넘으면 Refused(기록 자리 `log_path`)."""
    while time.monotonic() < deadline:
        served = local_model()
        if served:
            return served
        if proc is not None and proc.poll() is not None:
            raise Refused(f'로컬 추론 서버가 서기 전에 끝났다(종료 {proc.returncode}) — 기록 {log_path}')
        time.sleep(POLL_SEC)
    held = f'pid {proc.pid} 는 두었다' if proc else '먼저 뜬 서버를 기다렸다'
    raise Refused(f'로컬 추론 서버가 {LOCAL_START_SEC}초 안에 안 섰다({held}) — 기록 {log_path}')


class LocalUpdate(NamedTuple):
    """서버 판 하나의 갱신 확인 — 판의 실행 파일 빌드와 상류의 최신 빌드(못 읽으면 None) · 상류 `main` 에서 바뀐 가중치 파일
    `(저장소, 경로)` 들 · 못 잰 것(사람이 읽는 구)들. 못 잰 것이 있으면 「갱신 없음」이 아니다."""
    build: int | None
    latest: int | None
    changed: tuple
    unknown: tuple


def local_update(settings, home=LOCAL_HOME, fetch=None):
    """판(`LocalSettings` · None 이면 판 파일이 없다)의 갱신 확인(`LocalUpdate`) — 실행 파일의 빌드를 llama.cpp 의 최신 빌드 태그와, `-hf`
    저장소마다 캐시에 받아 둔 파일의 LFS oid 를 상류 `main` 의 것과 견준다. 커밋만 바뀌고 oid 가 같으면(README 만 고친 커밋) 안 바뀐 것이다.
    바깥의 답은 집의 `UPDATE_CACHE` 에 둔 것을 먼저 쓰고, 전체가 `UPDATE_SEC` 를 안 넘는다. `fetch(url, timeout)` 은 바깥에 묻는 손이다(시험이
    갈아 끼운다). 무엇이 지든 올리지 않고 못 잰 것으로 남긴다 — 확인은 레인 띄우기를 못 막는다."""
    if settings is None:
        return LocalUpdate(None, None, (), ('판 파일이 없어 서버 빌드 · 가중치를 못 본다',))
    deadline = time.monotonic() + UPDATE_SEC
    fetch = fetch or _get_web_json

    def ask(url):
        left = deadline - time.monotonic()
        return fetch(url, min(UPDATE_ASK_SEC, left)) if left > 0 else None

    try:
        cache = _read_update_cache(home)
        build = exe_build(settings.command[0])
        latest = _remembered(cache, 'llama.cpp', latest_build, ask)
        unknown = [what for what, value in (('llama.cpp 빌드(--version 을 못 읽었다)', build),
                                            ('llama.cpp 최신 빌드(GitHub 이 답하지 않았다)', latest)) if value is None]
        changed = []
        for repo in hf_repos(settings.command[1:]):
            got = repo_changes(repo, hf_cache({**os.environ, **settings.env}), cache, ask)
            if isinstance(got, str):
                unknown.append(got)
            else:
                changed += got
        _write_update_cache(home, cache)
        return LocalUpdate(build, latest, tuple(changed), tuple(unknown))
    except Exception as e:   # 확인은 덤이다 — 무엇이 지든 레인은 뜬다
        return LocalUpdate(None, None, (), (f'갱신 확인이 멈췄다({type(e).__name__}: {e})',))


def exe_build(exe):
    """llama.cpp 실행 파일의 빌드 번호 — `--version` 에 묻는다(서버를 안 띄운다). 못 읽으면 None."""
    try:
        p = subprocess.run([exe, '--version'], capture_output=True, text=True, encoding='utf-8', errors='replace',
                           stdin=subprocess.DEVNULL, timeout=UPDATE_VERSION_SEC, creationflags=CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    found = LLAMA_BUILD_RE.search(p.stdout + p.stderr)
    return int(found.group(1)) if found else None


def latest_build(ask):
    """llama.cpp 의 최신 빌드 번호 — 릴리스 목록의 `b<번호>` 태그 가운데 가장 큰 것. 못 받거나 그런 태그가 없으면 None."""
    got = ask(LLAMA_RELEASES_URL)
    releases = got[0] if got and isinstance(got[0], list) else []
    builds = [int(m.group(1)) for r in releases if isinstance(r, dict) and not r.get('draft')
              for m in [LLAMA_TAG_RE.fullmatch(str(r.get('tag_name') or ''))] if m]
    return max(builds, default=None)


def hf_repos(args):
    """서버 인자에서 `-hf` 류 깃발이 받은 Hugging Face 저장소들(`<user>/<model>` — 양자화 꼬리는 뗀다) — 차례대로, 겹치지 않게."""
    return list(dict.fromkeys(args[i + 1].split(':', 1)[0] for i, a in enumerate(args[:-1]) if a in HF_REPO_FLAGS))


def hf_cache(env):
    """Hugging Face 허브 캐시 폴더 — `huggingface_hub` 의 차례(`HF_HUB_CACHE` · `HF_HOME/hub` · `XDG_CACHE_HOME/huggingface/hub` ·
    `~/.cache/huggingface/hub`)다. llama.cpp 도 같은 이름들을 읽는다."""
    hub = env.get('HF_HUB_CACHE') or env.get('HUGGINGFACE_HUB_CACHE')
    if hub:
        return hub
    base = env.get('XDG_CACHE_HOME') or os.path.join(os.path.expanduser('~'), '.cache')
    return os.path.join(env.get('HF_HOME') or os.path.join(base, 'huggingface'), 'hub')


def hf_snapshot(cache, repo):
    """캐시에 받아 둔 저장소 `repo` 의 (커밋, 그 스냅숏의 파일 경로들 — `/` 로 잇는다) — `refs/main` 이 가리키는 스냅숏이다. 없거나 비면
    None."""
    folder = os.path.join(cache, 'models--' + repo.replace('/', '--'))
    try:
        with open(os.path.join(folder, 'refs', HF_REF), encoding='utf-8') as f:
            commit = f.read().strip()
    except OSError:
        return None
    snap = os.path.join(folder, 'snapshots', commit)
    files = sorted(os.path.relpath(os.path.join(d, n), snap).replace(os.sep, '/') for d, _, names in os.walk(snap) for n in names)
    return (commit, files) if commit and files else None


def hf_oids(repo, rev, ask):
    """저장소 `repo` 의 판 `rev` 에서 파일마다의 oid(LFS 면 `lfs.oid`) — 쪽이 여럿이면 `Link` 의 다음 쪽을 따른다. 못 받으면 None."""
    url, oids = HF_TREE_URL.format(repo, rev), {}
    while url:
        got = ask(url)
        if not got or not isinstance(got[0], list):
            return None
        for entry in got[0]:
            if isinstance(entry, dict) and entry.get('type') == 'file':
                oids[entry.get('path')] = (entry.get('lfs') or {}).get('oid') or entry.get('oid')
        url = got[1]
    return oids


def repo_changes(repo, cache_dir, cache, ask):
    """받아 둔 저장소 `repo` 의 파일 가운데 상류 `main` 에서 oid 가 바뀐(지워진 것 포함) 것들 `[(repo, 경로)]` — 못 재면 사람이 읽는 까닭 한 구."""
    local = hf_snapshot(cache_dir, repo)
    if local is None:
        return f'{repo} 가중치(캐시 {cache_dir} 에 받아 둔 판이 없다)'
    commit, files = local
    mine = _remembered(cache, f'hf {repo}@{commit}', hf_oids, repo, commit, ask)
    theirs = _remembered(cache, f'hf {repo}@{HF_REF}', hf_oids, repo, HF_REF, ask)
    if mine is None or theirs is None or any(f not in mine for f in files):
        return f'{repo} 가중치(Hugging Face 가 답하지 않았거나 받아 둔 파일을 모른다)'
    return [(repo, f) for f in files if theirs.get(f) != mine[f]]


def _remembered(cache, key, ask, *args):
    """`cache[key]` 가 `UPDATE_CACHE_SEC` 안의 것이면 그 값, 아니면 `ask(*args)` 의 값 — None 이 아니면 지금 때와 함께 둔다."""
    now = time.time()
    hit = cache.get(key)
    if isinstance(hit, dict) and 0 <= now - (hit.get('at') or 0) < UPDATE_CACHE_SEC:
        return hit.get('value')
    value = ask(*args)
    if value is not None:
        cache[key] = {'at': now, 'value': value}
    return value


def _read_update_cache(home):
    """집의 갱신 확인 캐시 — 없거나 못 읽으면 빈 사전."""
    try:
        with open(os.path.join(home, UPDATE_CACHE), encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_update_cache(home, cache):
    """캐시에서 철 지난 답을 걷고 집에 쓴다 — 다른 러너가 함께 써도 반쪽 파일이 안 서게 곁 파일에 쓴 뒤 바꿔 끼운다. 못 쓰면 그만이다."""
    now = time.time()
    fresh = {k: v for k, v in cache.items() if isinstance(v, dict) and 0 <= now - (v.get('at') or 0) < UPDATE_CACHE_SEC}
    side = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=home, prefix=UPDATE_CACHE, delete=False) as f:
            side = f.name
            json.dump(fresh, f, ensure_ascii=False)
        os.replace(side, os.path.join(home, UPDATE_CACHE))
    except OSError:
        remove(side)


def _get_web_json(url, timeout):
    """`url` 에 GET 으로 물은 (JSON, 다음 쪽 주소 또는 None) — 답이 없거나 200 이 아니거나 JSON 이 아니면 None. 시스템 프록시를 탄다."""
    request = urllib.request.Request(url, headers={'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            link = resp.headers.get('Link') or ''
    except (OSError, ValueError, http.client.HTTPException):
        return None
    following = re.search(r'<([^>]+)>;\s*rel="next"', link)
    return data, following.group(1) if following else None


class CardMemory(NamedTuple):
    """그래픽 카드 하나의 메모리(바이트) — 카드에 든 몫(전용)과 카드가 시스템 RAM 으로 넘긴 몫(공유)."""
    dedicated: int
    shared: int


def card_spilled(shared):
    """카드의 공유 몫(바이트)이 넘침 문턱(`CARD_SPILL_BYTES`)을 넘었나 — 넘으면 생성이 시스템 RAM 을 거쳐 느려진다."""
    return shared > CARD_SPILL_BYTES


def card_memory(url=LOCAL_URL):
    """로컬 추론 서버가 쓰는 카드의 메모리(`CardMemory`) — `url` 의 포트를 쥔 프로세스가 전용 몫을 가장 많이 둔 카드를 고르고, 그 카드
    전체의 전용 · 공유 몫을 윈도 카운터에서 읽는다. 카드 이름(어댑터 번호)은 PC 마다 달라 적지 않고, 카드 전체의 전용 몫으로 고르지도
    않는다 — 서버가 잠들어 카드를 비우면 내장 그래픽이 가장 커진다. 윈도 밖이거나 서버가 없거나 못 읽으면 None."""
    if os.name != 'nt':
        return None
    script = CARD_SCRIPT.format(port=urlsplit(url).port, process=CARD_PROCESS_COUNTER, dedicated=CARD_COUNTER.format(CARD_DEDICATED),
                                shared=CARD_COUNTER.format(CARD_SHARED))
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', script], capture_output=True, text=True, encoding='utf-8',
                             errors='replace', timeout=CARD_READ_SEC, creationflags=CREATE_NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    cards, mine = {}, {}
    for line in out.splitlines():
        name, _, rest = line.partition('\t')
        counter, _, value = rest.partition('\t')
        if not value.strip().isdigit():
            continue
        if CARD_PROCESS_RE.match(name):
            mine[CARD_PROCESS_RE.sub('', name)] = int(value)
        else:
            cards.setdefault(name, {})[counter.strip().lower()] = int(value)
    used = max(mine, key=mine.get, default=None)
    card = cards.get(used) or {}
    if not mine.get(used) or CARD_DEDICATED not in card or CARD_SHARED not in card:
        return None
    return CardMemory(card[CARD_DEDICATED], card[CARD_SHARED])


def caller_lane(session, marker, config_dir):
    """이 러너를 부른 레인의 번호 — 그 세션의 레인 기록 가운데 끝 조각의 도구 호출(`command` 칸)에 `marker`(이 러너의 답 파일
    이름)가 든 기록이 꼭 하나면 그 번호, 없거나 둘 이상이면 빈 글(메인이 불렀거나 못 가른다 — 레인은 어림하지 않는다)."""
    if not (marker and SESSION_RE.fullmatch(session or '')):
        return ''
    pattern = os.path.join(glob.escape(long_path(config_dir)), 'projects', '*', session, 'subagents', 'agent-*.jsonl')
    found = set()
    for path in glob.glob(pattern):
        name = LANE_FILE_RE.fullmatch(os.path.basename(path))
        if name and _calls_with(path, marker):
            found.add(name.group(1))
    return found.pop() if len(found) == 1 else ''


def long_path(path):
    """윈도에서는 긴 경로 머리(`\\\\?\\`)를 단 절대 경로 — 작업 자리 이름을 접은 기록 폴더 이름이 길어 레인 기록의 경로가 260 자를
    넘으면 머리 없이는 `glob` 이 조용히 빈손으로 온다. 다른 OS 는 그대로."""
    if os.name != 'nt':
        return path
    full = os.path.abspath(path)
    if full.startswith('\\\\?\\'):
        return full
    return '\\\\?\\UNC\\' + full[2:] if full.startswith('\\\\') else '\\\\?\\' + full


def _calls_with(path, marker):
    """기록 끝 조각의 assistant 줄에 `marker` 를 `command` 에 든 도구 호출이 있나. 못 읽는 줄 · 잘린 첫 줄은 건너뛴다."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - LANE_TAIL_BYTES))
            tail = f.read().decode('utf-8', errors='replace')
    except OSError:
        return False
    for line in tail.splitlines():
        if marker not in line or '"tool_use"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get('message') if isinstance(entry, dict) and entry.get('type') == 'assistant' else None
        content = message.get('content') if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            command = (block.get('input') or {}).get('command') if isinstance(block, dict) and block.get('type') == 'tool_use' else None
            # 이름 앞뒤가 이름 글자가 아니어야 한다 — `final_answer.md` 가 `answer.md` 로 걸리지 않게
            if isinstance(command, str) and re.search(rf'(?<![\w.-]){re.escape(marker)}(?![\w.-])', command):
                return True
    return False


def notify_waiting(target, session, lane):
    """루프백 프록시에 한 번 알린다 — 답의 상태 코드, 못 닿았으면 None. `http.client` 는 시스템 프록시 설정을 안 탄다(루프백을
    시스템 프록시로 돌리면 제 길을 끊는다)."""
    host, port = target
    conn = http.client.HTTPConnection(host, port, timeout=WAIT_TIMEOUT_SEC)
    try:
        body = json.dumps({'session': session, 'lane': lane}).encode('utf-8')
        conn.request('POST', WAIT_PATH, body=body, headers={'Content-Type': 'application/json'})
        response = conn.getresponse()
        response.read()
        return response.status
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        conn.close()


class waiting_notice:
    """러너가 도는 동안 곁 스레드가 `WAIT_EVERY_SEC` 마다 부른 대화를 프록시에 알린다 — 부른 쪽이 Claude 이고(세션 번호가 환경에
    선다) 요청이 루프백 프록시를 지날 때만. 레인 번호는 그 레인의 기록에서 찾고, 못 찾으면 세션만 알린다(프록시는 그 세션의
    메인을 잇는다). 러너가 끝나거나 죽으면 알림이 멎고, 프록시는 그 뒤 데우기 세 번에서 제 규칙대로 멈춘다 — 끝을 따로 안
    알린다. 스레드는 데몬이라 러너의 끝을 붙잡지 않고, 어떤 실패도 러너 쪽으로 새지 않는다(답 파일에 아무것도 안 쓴다)."""

    def __init__(self, out, env=None, every=WAIT_EVERY_SEC):
        env = os.environ if env is None else env
        self.target = loopback_proxy(env)
        self.session = env.get(SESSION_ENV) or ''
        self.marker = os.path.basename(out or '')
        self.config_dir = config_dir(env)
        self.every = every
        self.stop = threading.Event()
        self.thread = None

    def __enter__(self):
        if self.target and SESSION_RE.fullmatch(self.session):
            self.thread = threading.Thread(target=self._loop, daemon=True, name='runner-wait')
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        return False

    def _loop(self):
        lane, scans = '', 0
        try:
            while True:
                if not lane and scans < LANE_SCANS:
                    lane, scans = caller_lane(self.session, self.marker, self.config_dir), scans + 1
                notify_waiting(self.target, self.session, lane)
                if self.stop.wait(self.every):
                    return
        except Exception:   # 알림은 덤이다 — 무엇이 지든 러너는 그대로 돈다
            return


def main(build_parser, help_epilog, run, footer, exit_codes, echo=False):
    """러너 한 판 — 표준 출력을 UTF-8 로 돌리고, 인자를 가르고, 같이 받는 인자의 약속을 본 뒤 `run(a)` 의 종료 코드를 낸다.
    `--help` 는 인자 검사보다 앞선다. 인자가 틀렸거나 러너가 `Halt`(`Refused`)를 올렸거나 멈추면 그 까닭을 `--out` 파일의 칸 없는
    끝 줄(`<footer> usage · …` · `<footer> failed · …`)로 남긴다 — 부른 쪽은 그것만 본다. `echo` 면 `Halt` 의 끝 줄을 표준 출력에도
    찍는다(표준 출력에 끝 줄을 내는 러너)."""
    utf8_stdout()
    ap = build_parser()
    args = sys.argv[1:]
    if '-h' in args or '--help' in args:
        return show_help(ap, help_epilog(), exit_codes['ok'])
    try:
        a = ap.parse_args(args)
    except Usage as e:
        out = out_arg(args)
        if out:
            leave(out, bare_footer(footer, 'usage', f'인자가 틀렸다 — {e}') + '\n')
        return exit_codes['usage']
    try:
        with ended_by_signal(), waiting_notice(getattr(a, 'out', None)):
            common_args(ap, a)
            return run(a)
    except Halt as e:
        line = bare_footer(footer, e.status, e)
        leave(a.out, line + '\n')
        if echo:
            print(line, flush=True)
        return exit_codes[e.status]
    except Exception as e:   # 어디서 멈췄든 답 파일과 끝 줄을 남긴다
        leave(a.out, f'{traceback.format_exc()}\n' + bare_footer(footer, 'failed', f'러너가 멈췄다 — {type(e).__name__}: {e}') + '\n')
        return exit_codes['failed']
