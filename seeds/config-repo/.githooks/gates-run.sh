#!/bin/sh
# 게이트 러너 — 몸통 셋(pre-commit · commit-msg · pre-push)이 같이 쓰는 한 벌.
#
# 원본은 claude-config/.githooks/gates-run.sh 다. **저장소마다 사본을 두지 않는다**(결정 0064) —
# 형제의 몸통이 찾는 자(`claude-config-path.sh`)로 이 파일(또는 홈 씨앗의 것)을 찾아 부른다.
#
# gates-contract: 2
# ⚠ **위 줄은 계약 표식이다 — 지우거나 바꾸지 않는다.** 찾는 자가 이 줄이 있는 러너만 받는다. 이 판은
#   조각을 저장소 → 러너 곁(GATES_DIR) 차례로 찾는데, 표식 없는 옛 러너는 저장소 안만 봐서 조각이 없는
#   형제의 커밋을 **전부 막는다**(설치된 옛 홈 씨앗이 그 판이다). 러너가 조각을 찾는 계약을 바꾸면 수를 올리고,
#   찾는 자가 받는 범위도 같이 고친다.
#
# **이 파일은 저장소 이름도 검사 이름도 모른다.** 무엇을 켜고 어떻게 띄우나의 진본은 선언 하나다:
#   .githooks/gates.conf   이 저장소가 어느 조각을 켜나 — 저장소가 커밋한다
#     [pre-commit] · [commit-msg] · [pre-push]   단계마다 켤 조각 이름
#     [when]    그 조각이 지키는 경로. 이 판에서 바뀐 경로가 하나도 안 걸리면 안 띄운다. **진본은 조각 머리말의
#               `# 깨우는 경로 — <글롭 …>` 줄이다** — 러너가 켠 조각마다 끌어내 이 절에 붙인다. 저장소가
#               `이름 = 글롭 …` 을 손으로 더 적으면 합으로 읽는다(좁히지 못한다) — 제 조각을 안 든 형제가 넓힐 자리다
#     [alone]   이름 — 다른 조각과 같이 돌면 안 되는 조각. 혼자 돈다
#     [fresh]   `이름 = 까닭` — 도장을 안 믿고 늘 새로 도는 조각. 절이 서야(비어 있어도) 그 저장소에서 도장을 쓴다(아래 「도장」)
# 검사가 늘면 조각을 더하고 선언에 한 줄을 적는다. 이 파일을 고치는 것은 새 계약이
# 필요할 때뿐이다 (도구 선언 tools.conf 와 같은 결 · claude-config 0004).
#
# ── 조각 계약 ───────────────────────────────────────────────────────────────
#   자리      .githooks/gates.d/<이름>.sh — 선언의 이름이 곧 파일 이름이다.
#              저장소 것이 먼저고, 없으면 러너 곁(GATES_DIR/gates.d/)을 본다
#   들어가는 것  작업 디렉터리가 저장소 뿌리. PROJECT_DIR · GATES_STAGE(절 이름)가 서 있다.
#              GATES_CHANGED — 이 판에서 바뀐 경로를 한 줄에 하나 든 파일(셸 경로). 그 절에 [when] 선언을 든
#                조각이 있고 바뀐 경로를 물을 수 있을 때만 선다 — 없으면 조각이 제 손으로 묻는다.
#                상태(더함 · 지움)는 안 든다. 옮긴 파일은 옛 자리와 새 자리가 다 선다
#              GATES_BASE — pre-push 절에서 고친 경로를 세는 기준 커밋(gates_push_base 가 정한다). 못 정했으면 안 선다
#              commit-msg 절의 조각은 메시지 파일 경로를 $1 로 받는다
#              pre-push 절의 조각은 원격 이름 · 주소를 $1 · $2 로 받는다
#              표준입력은 늘 비어 있다 — 러너가 막는다(아래 고리)
#              훅이 내보낸 저장소 변수(GIT_DIR · GIT_INDEX_FILE …)는 **없다** — 아래 「git 자리」
#   나오는 것    0 통과 · 1 어긋남 · **2 못 쟀다**(도구가 없어 이 검사를 못 돌렸다)
#   쓰는 손      조각이 `. "$(dirname "$0")/../gates-run.sh"` 로 싣고 부른다 — gate_mine · gate_gone(내 몫이 담겼나 · 싣는 파일을 지웠나) ·
#              gate_keep_mine(경로 목록에서 내 몫만) ·
#              gate_stage_paths(이 문의 바뀐 경로) · gates_changed · gates_stamp_seen · gates_ps_loads · gate_head_tree · gate_nogit.
#              뜻은 각 함수 앞 주석이 든다
#
# ── git 자리 ─────────────────────────────────────────────────────────────────
#   git 은 훅에 저장소 변수를 내보낸다 — 커밋 훅은 GIT_INDEX_FILE · GIT_PREFIX, 연결된 작업 트리에서는 GIT_DIR 까지(절대
#   경로로). 그 값이 조각과 조각이 띄운 검사에 그대로 가면, 임시 저장소를 짓는 검사의 `git init` · `add` · `commit` 이 임시
#   자리가 아니라 진짜 저장소의 공유 설정 · 색인 · 가지를 고친다 — 공유 `.git/config` 에 `core.bare = true` 가 서면 그 저장소의
#   모든 작업 트리에서 git 이 선다. 검사마다 손으로 걷게 두면 잊는 검사 하나가 같은 일을 낸다.
#   그래서 러너가 걷는다 — 조각은 그 변수 없이 뜨고(`git rev-parse --local-env-vars` 의 이름 · -c 설정 둘은 남긴다 — git 이
#   다른 저장소로 건널 때와 같다), 조각의 git 은 작업 디렉터리(저장소 뿌리)에서 같은 저장소를 찾는다.
#   담긴 판은 그대로 읽힌다 —
#     · 훅이 준 색인이 제 자리의 기본 색인(`$GIT_DIR/index`)이면 걷는 것으로 끝난다. 조각의 git 이 찾아 읽는 것이 같은 파일이다
#     · 그 밖(`commit -a` · 경로를 댄 커밋 · `-p` — git 이 임시 색인을 지어 GIT_INDEX_FILE 로 준다)은 조각마다 **그 색인의 사본**을
#       GIT_INDEX_FILE 로 준다. 담긴 판은 같고, 조각 안의 검사가 그 색인에 써도 진짜 커밋의 색인은 그대로다
#   ⚠ **진짜 저장소의 변수를 손에 쥔 조각은 없다** — 받는 쪽 목록을 따로 두지 않는 까닭: 조각 거의 다가 담긴 판을 읽어(문의
#     `git diff --cached`) 목록이 곧 전부가 되고, 그러면 걷는 것이 아무것도 안 지킨다. 담긴 판은 위 둘로 다 닿는다.
#   ⚠ **못 세우면 조각을 안 띄우고 「못 쟀다」다** — git 이 걷을 이름을 못 대거나 색인 사본을 못 뜨면, 사본 없는 조각은 커밋 전
#     색인을 재 그 문이 조용히 초록이 된다. 띄우지 않고 까닭을 말한다
#   ⚠ git 자리를 환경으로 정한 커밋(`--git-dir` · `--work-tree`)은 다루지 않는다 — 걷은 조각이 제 자리에서 그 저장소를 못 찾는다.
#     그렇게 커밋하는 자리가 없다
#   ⚠ 러너 자신(바뀐 경로 묻기)은 훅의 변수 그대로 git 을 부른다 — 임시 저장소를 짓지 않는다
#   ⚠ 변수를 걷는 것은 `scripts/check-gate-gatekeeper.sh` ㉑ 이 미끼 저장소에서 잰다 — 걷지 않는 러너로 공유 설정의 `core.bare` 가
#     뒤집히는 꼴을 되살려 빨개지나까지. 색인 사본은 영구 검사가 없다
#
# ⚠ **2 를 어긋남으로 안 센다.** 재는 자가 없는 기계에서 무관한 커밋까지 막으면
#   `--no-verify` 가 습관이 되고, 그러면 게이트가 없는 것만 못해진다.
# ⚠ **그러나 조용히 넘기지도 않는다.** 못 잰 것을 판정 옆에 찍는다 — 「전부 통과」는
#   *여기까지* 통과인데 안 적으면 전부로 읽힌다(규범 [Goal-Driven Execution]).
# ⚠ **하나가 빨개도 나머지를 다 돌린다.** 한 판에 무엇이 빨간지 다 보이는 편이,
#   고칠 때마다 다음 빨강을 하나씩 만나는 것보다 낫다.
# ⚠ **선언에 있는데 조각을 못 찾으면 「못 쟀다」다 — 어긋남이 아니다**(0064). 조각은 claude-config
#   (또는 홈 씨앗)에 살아, 못 찾는 것은 대개 이 PC 의 claude-config 가 뒤처진 탓이고 저장소가 고칠
#   일이 아니다. 막으면 그 저장소 커밋이 통째로 서고 `--no-verify` 가 습관이 된다. 조용히 넘기지는
#   않는다 — 이름을 대며 말하고 「못 쟀다」 목록에 올린다. 대가: 선언의 오타도 막히지 않는다.
#   걷은 조각(`_GATES_RETIRED`)은 예외다 — 못 찾아도 말없이 지나간다.
#
# ── 고르기([when]) ──────────────────────────────────────────────────────────
#   바뀐 경로 — pre-commit 은 담긴 것(`git diff --cached`), pre-push 는 기준(gates_push_base)과 갈라진 자리부터 미는
#     커밋(HEAD)까지다. 작업 트리는 안 센다 — 커밋 안 한 고침은 푸시에 안 실려, 그것으로 조각을 깨우면 재지도 실리지도 않을
#     고침이 검사만 돌린다. 조각이 작업 트리를 재든 미는 커밋을 재든 같다. 커밋한 뒤 작업 트리에서만 되돌린 경로는 미는
#     커밋에 들어 있어 깨운다. 상태로 거르지 않고(지운 것도 바뀐 것이다)
#     `--no-renames` 로 묻는다(옮긴 파일은 떠난 자리도 바뀐 것이다). 다른 절은 안 고른다
#   글롭은 뿌리 기준 `/` 경로에 셸 `case` 무늬로 댄다 — `*` 는 `/` 도 넘는다. 넘치게 걸리는 쪽은 조각이
#     한 번 더 뜨는 값이고, 모자라게 걸리는 쪽은 검사가 조용히 빠지는 값이다
#   ⚠ **선언이 없거나 글롭이 빈 조각은 늘 띄운다** — 모르면 돈다. 빈 값을 「어디에도 안 걸린다」로 읽으면
#     한 줄 실수가 조각을 끈다
#   ⚠ **바뀐 경로를 못 물으면 안 고른다** — 다 띄우고 까닭을 말한다. git 이 싸서 낸 이름(따옴표 · 제어 문자가
#     든 이름 — 첫 글자가 `"` 다)이 하나라도 있어도 같다: 싼 글자에는 글롭이 안 걸린다
#   ⚠ **조각의 문은 이 선언을 읽는다 — 사본이 없다.** `gate_mine` · `gate_gone` 은 선언으로 묻고, 제 손으로 바뀐 경로를 묻는 조각은 그
#     목록을 `gate_keep_mine` 에 거쳐 선언 안의 경로만 쓴다. 문이 내용을 읽어 더 좁히는 조각(싣는 파일 따라가기 · 표)은 제 문을 들고,
#     그 문이 선언 밖에 닿지 않아야 한다. 선언보다 넓은 경로에 깨는 조각이면
#     이 판이 그 조각을 조용히 뺀다 — 그 꼴이 안 섰나를 `scripts/gate-cover.sh` 가 조각을 실제로 돌려 잰다(선언 밖의 경로를
#     다 담아 띄워도 조각이 아무것도 안 하나). 푸시 문의 조각 `gate-cover` 가 바뀐 조각만 골라 미는 판에서 부르고, 밤 판의 게이트지기가 다 잰다
#   안 띄운 조각은 판정 곁 「안 돌렸다」 줄에 이름으로 선다 — 초록은 돈 데까지다
#
# ── 동시 ─────────────────────────────────────────────────────────────────────
#   bash 5.1 이상(`wait -n -p`)이고 띄울 조각이 둘 이상이면 GATES_JOBS 개(기본은 아래 상수)씩 같이 띄운다.
#   출력은 조각마다 받아 두었다가 **선언 순서대로** 표준오류에 낸다 — 같이 돌아도 읽는 글의 차례가 차례 판과
#   같다. GATES_JOBS=1 이거나 다른 셸(dash)이면 차례로 띄우고 출력을 그대로 흘린다.
#   ⚠ [alone] 의 조각은 앞이 다 끝난 뒤 혼자 돌고, 그것이 끝나야 다음이 뜬다 — 같은 자리(고정 임시 파일 ·
#     잠금 · 포트)를 쓰는 조각이다. 러너는 그 자리를 스스로 모른다
#
# ── 도장 ─────────────────────────────────────────────────────────────────────
#   띄울 조각마다 지문을 내어(곁의 도장 손 `gate-stamp.py`) 같은 지문의 마지막 판정이 그날의 초록이면 안 띄우고 「앞서 쟀다」
#   줄에 이름과 잰 시각을 댄다. 돈 조각은 판정을 지문과 함께 남긴다 — 손으로 몸통을 부른 판(`sh .githooks/pre-commit`)이 남긴
#   도장을 뒤의 커밋이, 막힌 커밋의 도장을 다시 친 커밋이 읽는다. 지문의 입력: 단계 · 조각 파일 · 이 러너 · 선언 · 바뀐 경로
#   목록과 그 기준(GATES_BASE — 목록이 같아도 기준의 옛 판을 읽는 조각이 있다) · 조각에 넘길 인자(파일이면 그 바이트) · 저장소의 작업 트리가 보는 판(HEAD 커밋 · 색인 — 훅이 준 색인 그대로 · 색인과
#   다른 파일과 무시 안 된 새 파일의 바이트) · 러너가 저장소 밖에 서면 그쪽 저장소의 판.
#   ⚠ **조각이 무엇을 읽는지 러너는 모른다** — 그래서 저장소 판 전부를 입력으로 든다. 한 글자만 바뀌어도 다 다시 돈다. 저장소와
#     러너 자리 밖을 읽는 조각(형제 저장소 · 홈 · 배포본 작업 나무)은 선언 [fresh] 에 까닭과 함께 적어 늘 돌게 한다.
#   ⚠ **[fresh] 절이 없는 저장소는 도장을 안 쓴다** — 그 절이 「이 저장소의 조각이 무엇을 읽나를 가렸다」는 표지다. 가리지 않은
#     저장소에서 밖을 읽는 조각이 말없이 믿히지 않게.
#   ⚠ 도는 사이 입력이 바뀌면(조각이 나무에 쓴다 · 곁에서 고친다) 그 판의 도장은 안 남기고 이름을 댄다. 빨강 · 못 잰 것도 남겨
#     같은 지문의 앞선 초록을 덮는다. GATES_FRESH=1 이면 도장을 안 믿는다(남기기는 한다). 도장 손 · 파이썬이 없으면 다 돈다.
#
# ── 시간 ─────────────────────────────────────────────────────────────────────
#   돈 조각마다 걸린 시간과 「모두 N초 · 기다린 것 M초 — 오래 걸린 셋」을 꼬리에 낸다 — 어디서 시간이 드나를
#   재는 자다. 시계는 bash 의 EPOCHREALTIME 이고(프로세스를 안 띄운다), 없으면 `date +%s%N`, 그것도 못
#   읽으면 시간 줄을 안 낸다.

# 같이 띄우는 조각 수의 기본값 — GATES_JOBS 가 덮는다. 조각 대부분이 해석기를 띄우는 일이라 코어 수보다
# 프로세스 띄우는 값이 먼저 찬다.
_GATES_JOBS_DEFAULT=4

# _gates_conf <선언파일> <절 이름들(빈칸으로 가른다)> <꼬리표 0|1> [<조각 폴더> …] — 그 절들의 줄을 한 줄에 하나씩.
#   '#' 주석 · 빈 줄 · CRLF · BOM 을 걷는다. 꼬리표 1 이면 줄 앞에 「절 이름 + 빈칸」을 붙이고 줄 안의 빈칸을
#   하나로 모으며 `=` 둘레를 ` = ` 로 맞춘다([when] 줄을 셸이 가르게).
#   꼬리표 1 로 [when] 을 읽으면 끌어낸 줄을 끝에 붙인다 — 손으로 적은 줄이 있으면 gates_when_of 가 합으로 읽는다:
#     · **켠 조각마다 그 조각 머리말의 `# 깨우는 경로 — <글롭 …>` 줄**(여러 줄이면 합). 조각은 <조각 폴더> 차례로 찾는다 —
#       안 주면 선언 곁(`<선언 폴더>/gates.d`) → `$GATES_DIR/gates.d`(서 있을 때만)이다. 러너는 저장소 → 홈 차례로 넘겨 띄울 그
#       조각의 머리말을 읽는다. 조각 안에서는 GATES_DIR 가 안 서니(몸통이 안 내보낸다) 조각은 폴더를 넘긴다 — 형제에서는 조각이
#       홈에 산다. 조각의 문(`gate_mine` · `gate_keep_mine` · `gate_stage_paths`)도 같은 줄을 읽어 사본이 없다
#     · 조각 regen 의 줄 — [regen] 절의 생성기마다 `;` 뒤에 적은 글롭의 합이다. [regen] 절이 없거나 글롭이 비면 아무것도 안 붙인다
#
# ⚠ **절 머리도 이름 줄과 똑같이 다듬고 나서 판정한다.** 머리를 줄 맨 앞의 `[` 로만 물으면 한 칸
#   들여쓰거나 꼬리 주석을 단 절을 통째로 못 알아봐 그 단계의 게이트가 다 꺼진다 — 이 저장소들의
#   문체에서 자연스러운 꼴이다(선언에 주석이 빼곡하고, 파워셸의 `>` 는 BOM 을 붙인다).
# ⚠ **머리말은 첫 줄(`#!`) 뒤 `#` 줄과 빈 줄의 덩이다** — 그 밖의 첫 줄에서 읽기를 멈춘다. 몸통 안의 주석에 같은 꼴을 적어도 안 읽힌다.
_gates_conf() {
    [ -f "$1" ] || return 0
    _gc_conf=$1; _gc_secs=$2; _gc_tag=$3; shift 3
    if [ "$#" -eq 0 ]; then
        set -- "$(dirname "$_gc_conf")/gates.d"
        [ -z "${GATES_DIR:-}" ] || set -- "$@" "$GATES_DIR/gates.d"
    fi
    # 폴더 목록은 줄 하나에 하나 — 경로에 빈칸이 들어도 awk 가 가른다. 환경으로 넘긴다(`-v` 는 역슬래시를 풀어 버린다)
    _gc_dirs=$(printf '%s\n' "$@")
    _GC_DIRS="$_gc_dirs" awk -v secs=" $_gc_secs " -v tag="$_gc_tag" '
        BEGIN { bom = "\357\273\277"; mark = "깨우는 경로 —"; nd = split(ENVIRON["_GC_DIRS"], D, "\n") }
        {
            if (NR == 1 && index($0, bom) == 1) $0 = substr($0, length(bom) + 1)
            sub(/\r$/, "", $0)
            line = $0
            sub(/[[:space:]]*#.*$/, "", line)
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", line)
        }
        line ~ /^\[[^]]*\]$/ {
            s = line; gsub(/[][]/, "", s)
            insec = (index(secs, " " s " ") > 0); next
        }
        s == "regen" && line != "" && index(line, ";") {
            g = substr(line, index(line, ";") + 1)
            gsub(/[[:space:]]+/, " ", g); gsub(/^ | $/, "", g)
            if (g != "") rg = rg (rg == "" ? "" : " ") g
        }
        (s == "pre-commit" || s == "commit-msg" || s == "pre-push") && line != "" && !(line in on) { on[line] = 1; order[++k] = line }
        !insec { next }
        line == "" { next }
        tag == 1 {
            gsub(/[[:space:]]+/, " ", line)
            sub(/ ?= ?/, " = ", line)
            print s " " line
            next
        }
        { print line }
        # heads(<조각 파일>) — 머리말의 깨우는 경로 줄을 모은 글롭(없으면 빈 값). 파일을 못 열면 "-" 다.
        function heads(f,    l, n, p, g, out, r) {
            out = ""; n = 0
            while ((r = (getline l < f)) > 0) {
                n++; sub(/\r$/, "", l)
                if (n == 1 && l ~ /^#!/) continue
                if (l != "" && l !~ /^#/) break
                p = index(l, mark)
                if (p && substr(l, 1, p - 1) ~ /^#[[:space:]]*$/) {
                    g = substr(l, p + length(mark)); gsub(/[[:space:]]+/, " ", g); gsub(/^ | $/, "", g)
                    if (g != "") out = out (out == "" ? "" : " ") g
                }
            }
            close(f)
            return (r < 0 && n == 0) ? "-" : out
        }
        END {
            if (tag != 1 || !index(secs, " when ")) exit
            for (i = 1; i <= k; i++) {
                for (j = 1; j <= nd; j++) {
                    if (D[j] == "") continue
                    h = heads(D[j] "/" order[i] ".sh")
                    if (h == "-") continue
                    if (h != "") print "when " order[i] " = " h
                    break
                }
            }
            if (rg != "") print "when regen = " rg
        }
    ' "$_gc_conf"
}

# gate_list <절> <선언파일> — 절 안의 이름을 한 줄에 하나씩. 세션 진단도 이것을 부른다(파서를 두 벌 안 둔다).
gate_list() { _gates_conf "$2" "$1" 0; }

# gates_push_base [<원격 이름>] — 고친 경로를 세는 기준 커밋을 _gpb 에, 무엇으로 정했나를 _gpb_from 에 둔다. 0 = 섰다 · 1 = 못 정했다(까닭은 _gates_why).
#   러너가 이미 정해 넘긴 GATES_BASE 가 있으면 그것이다. 아니면 처음 서는 것과 갈라진 자리다 —
#     미는 가지가 원격에서 선 커밋(GATES_PUSH_AT — pre-push 몸통이 준다. 여럿이면 그 모두와의 공통 조상) · 원격에 아직 없는 가지면
#     upstream → 그 원격의 기본 가지(<원격>/HEAD · <원격>/main).
#   ⚠ 미는 가지가 upstream 보다 먼저다 — 다른 가지를 upstream 으로 둔 채 `HEAD:main` 으로 밀면, upstream 에만 올라간 커밋이 main 에
#     처음 오르는데도 고친 경로에서 빠진다. 원격의 그 밖의 가지는 같은 까닭으로 기준으로 안 쓴다. 원격에서 선 커밋이 이 클론에
#     없어도(안 받아 온 채 강제 푸시) upstream 으로 안 물러선다.
gates_push_base() {
    _gpb=${GATES_BASE:-}; _gpb_from='러너가 정한 기준'
    [ -z "$_gpb" ] || return 0
    if [ -n "${GATES_PUSH_AT:-}" ]; then
        # shellcheck disable=SC2086 # 빈칸으로 가른 커밋들이다
        _gpb_from='미는 원격 가지'; _gpb=$(git merge-base --octopus $GATES_PUSH_AT HEAD 2>/dev/null) && return 0
    else
        _gpb_from='upstream'; _gpb=$(git merge-base '@{upstream}' HEAD 2>/dev/null) && return 0
    fi
    for _gpb_r in ${1:+"refs/remotes/$1/HEAD" "refs/remotes/$1/main"}; do
        _gpb_from="원격 기본 가지(${_gpb_r#refs/remotes/})"; _gpb=$(git merge-base "$_gpb_r" HEAD 2>/dev/null) && return 0
    done
    _gpb=''; _gpb_from=''
    _gates_why="미는 원격 가지 · upstream · 원격 ${1:-?} 의 기본 가지가 다 없어 고친 경로를 못 가린다"
    return 1
}

# gates_changed <절> <파일> [<거름>] — 이 판에서 바뀐 경로를 한 줄에 하나 <파일> 에 쓴다. <거름>(`--diff-filter` 의 값, 예 AD)을 주면
#   그 상태의 경로만 쓴다 — 조각이 「있음이 바뀐 것」만 물을 때 같은 바탕(gates_push_base)에서 묻는다.
#   0 = 섰다 · 1 = 못 세웠다(까닭은 _gates_why). 뜻은 머리말 「고르기」가 든다.
gates_changed() {
    _gates_why=''
    case "$1" in
        pre-commit)
            git -c core.quotePath=false diff --cached --name-only --no-renames ${3:+--diff-filter=$3} >"$2" 2>/dev/null ||
                { _gates_why='담긴 것을 못 물었다(git diff --cached)'; return 1; } ;;
        pre-push)
            gates_push_base "${_gates_remote:-}" || return 1
            # 미는 커밋까지만 묻는다 — 뜻은 머리말 「고르기」.
            # ⚠ 아래 줄은 한 줄로 두고 끝의 ` HEAD` 를 지키라 — 게이트지기 검사가 그 낱말을 지운 러너(작업 트리를 세는 러너)로 양성 대조를 돈다.
            git -c core.quotePath=false diff --name-only --no-renames ${3:+--diff-filter=$3} "$_gpb" HEAD >"$2" 2>/dev/null || { _gates_why='미는 커밋의 경로를 못 뽑았다(git diff … HEAD)'; return 1; } ;;
        *)
            _gates_why="[$1] 절은 바뀐 경로로 안 고른다"; return 1 ;;
    esac
    while IFS= read -r _gc_p || [ -n "$_gc_p" ]; do
        case "$_gc_p" in
            '"'*) _gates_why="git 이 싸서 낸 이름이 있다($_gc_p)"; return 1 ;;
        esac
    done <"$2"
    return 0
}

# gates_when_of <이름> — 그 조각의 [when] 글롭을 _gw_globs 에 둔다(없으면 빈 값). 읽는 것: _gates_when.
#   같은 이름의 줄이 여럿이면(조각 머리말에서 끌어낸 줄 + 저장소 선언에 손으로 적은 줄) **합**이다 — 어느 줄도 다른 줄을
#   좁히지 못한다. 한 줄이라도 글롭이 비면 빈 값이다(늘 돈다 — 「모르면 돈다」).
gates_when_of() {
    _gw_globs=''; _gw_any=''
    while IFS= read -r _gw_l; do
        [ "${_gw_l%% = *}" = "$1" ] || continue
        _gw_v=''
        case "$_gw_l" in *" = "*) _gw_v=${_gw_l#* = } ;; esac
        case "$_gw_v" in *[!\ ]*) ;; *) _gw_globs=''; _gw_any=empty; break ;; esac
        _gw_globs="${_gw_globs:+$_gw_globs }$_gw_v"; _gw_any=1
    done <<EOF
$_gates_when
EOF
}

# _gates_hit <경로> — 그 경로가 _gw_globs 의 글롭 하나에 걸리나. 0 = 걸린다. 부른 쪽이 `set -f` 를 세운다(글롭이 파일 이름으로 안 부풀게).
_gates_hit() {
    for _gw_g in $_gw_globs; do
        # shellcheck disable=SC2254 # 글롭은 무늬로 대려고 인용하지 않는다
        case "$1" in $_gw_g) return 0 ;; esac
    done
    return 1
}

# gates_wakes <이름> <바뀐 경로 파일> — 그 조각을 띄우나. 0 = 띄운다 · 1 = 안 띄운다(선언이 있고 한 경로도 안 걸렸다).
gates_wakes() {
    gates_when_of "$1"
    case "$_gw_globs" in *[!\ ]*) ;; *) return 0 ;; esac
    # 글롭을 낱말로 가를 때 파일 이름으로 부풀지 않게 — 부른 쪽의 `-f` 상태는 되돌린다.
    case $- in *f*) _gw_f=1 ;; *) _gw_f=''; set -f ;; esac
    _gw_rc=1
    while IFS= read -r _gw_p || [ -n "$_gw_p" ]; do
        _gates_hit "$_gw_p" && { _gw_rc=0; break; }
    done <"$2"
    [ -n "$_gw_f" ] || set +f
    return "$_gw_rc"
}

# gates_pick <이름> <in|out> — 표준입력의 경로(한 줄에 하나) 가운데 그 조각을 깨우는 것(in) · 안 깨우는 것(out)을 낸다.
#   고르는 셈은 gates_wakes 와 같은 _gates_hit 다. 선언이 없거나 글롭이 빈 조각은 모든 경로가 깨운다(늘 돈다). 빈 줄은 버린다.
gates_pick() {
    gates_when_of "$1"
    case $- in *f*) _gw_f=1 ;; *) _gw_f=''; set -f ;; esac
    while IFS= read -r _gw_p || [ -n "$_gw_p" ]; do
        [ -n "$_gw_p" ] || continue
        case "$_gw_globs" in
            *[!\ ]*) if _gates_hit "$_gw_p"; then _gw_in=1; else _gw_in=''; fi ;;
            *) _gw_in=1 ;;
        esac
        case "$2" in
            in) [ -z "$_gw_in" ] || printf '%s\n' "$_gw_p" ;;
            *) [ -n "$_gw_in" ] || printf '%s\n' "$_gw_p" ;;
        esac
    done
    [ -n "$_gw_f" ] || set +f
}

# gate_stage_paths — 이 문에서 바뀐 경로를 한 줄에 하나 _gsp_list 에, 그 판의 git 블롭 앞머리(`:` 담긴 판 · `HEAD:` 미는 판)를 _gsp_at 에 둔다.
#   푸시 판은 러너가 준 목록(GATES_CHANGED)을 읽는다 — 푸시 때 담긴 것은 비어 있어 `diff --cached` 로 물으면 늘 초록이다. 러너가 목록을 못 줬으면
#   _gsp_list 는 비고 _gsp_all=1 이다 — 못 줬을 때 물러나는 꼴(다 돈다 · 손이 든 것으로 친다)은 조각마다 다르니 조각이 고른다.
#   상태는 안 본다 — 지움 · 옮겨 떠난 자리도 바뀐 것이다. 거르지 않은 목록이다 — 내 몫만 쓰는 조각은 gate_keep_mine 에 거친다.
gate_stage_paths() {
    _gsp_all=''
    if [ "${GATES_STAGE:-}" = pre-push ]; then
        _gsp_at='HEAD:'
        if [ -n "${GATES_CHANGED:-}" ] && [ -f "$GATES_CHANGED" ]; then _gsp_list="$(cat "$GATES_CHANGED")"; else _gsp_list=''; _gsp_all=1; fi
    else
        _gsp_at=':'
        _gsp_list="$(git -c core.quotePath=false diff --cached --name-only --no-renames)"
    fi
}

# gates_ps_loads <스크립트 폴더> <입구 …> — 폴더 안 PowerShell 입구에서 점 소싱 줄(`. …`)이 대는 `.ps1` 을 끝까지 따라간 이름들(입구 포함)을
#   「 이름 이름 … 」 꼴로 낸다. 모르는 꼴의 싣기는 못 본다 — 그 조각은 싣개(입구 쪽 파일)가 함께 바뀌는 커밋에서만 깨운다.
gates_ps_loads() {
    _pl_dir="$1"; shift
    _pl_seen=' '
    while [ "$#" -gt 0 ]; do
        _pl_f="$1"; shift
        case "$_pl_seen" in *" $_pl_f "*) continue ;; esac
        _pl_seen="$_pl_seen$_pl_f "
        [ -f "$_pl_dir/$_pl_f" ] || continue
        # shellcheck disable=SC2046 # 이름은 빈칸 없는 낱말이다 — 낱말로 갈라 할 일 줄 끝에 붙인다
        set -- "$@" $(grep -E '^[[:space:]]*\.[[:space:]]' "$_pl_dir/$_pl_f" | grep -oE '[A-Za-z0-9_.-]+\.ps1')
    done
    printf '%s' "$_pl_seen"
}

# gate_nogit <명령 …> — 훅의 저장소 변수(GIT_INDEX_FILE · GIT_DIR · GIT_WORK_TREE) 없이 명령을 부른다 — 임시 나무를 짓고 그 안에서 git 을 치는 조각이
#   진짜 저장소의 색인 · 설정을 안 건드리게 한다(머리말 「git 자리」). 하위 셸에서 돈다.
gate_nogit() { ( unset GIT_INDEX_FILE GIT_DIR GIT_WORK_TREE; "$@" ); }

# _gate_head_tree_clean — gate_head_tree 가 지은 임시 작업 나무를 걷는다(EXIT 에서 불린다).
_gate_head_tree_clean() {
    gate_nogit git -C "$_gx_root" worktree remove --force "$wt" >/dev/null 2>&1
    gate_nogit git -C "$_gx_root" worktree prune >/dev/null 2>&1
    rm -rf "$box"
}

# gate_head_tree <말 이름> — 미는 커밋(HEAD)을 임시 작업 나무로 내보내 그 자리를 wt 에, 임시 자리를 box 에 둔다. 어떻게 끝나든 나무를 걷는다(EXIT trap).
#   못 하면 <말 이름>으로 까닭을 말하고 2(못 쟀다)로 끝낸다. 조각이 EXIT trap 을 따로 두지 않아야 한다.
gate_head_tree() {
    box="$(mktemp -d 2>/dev/null)" && [ -n "$box" ] ||
        { printf '· %s — 임시 자리를 못 만들어 미는 판을 못 쟀다.\n' "$1" >&2; exit 2; }
    wt="$box/tree"
    _gx_root="$(git rev-parse --show-toplevel)"
    trap _gate_head_tree_clean EXIT
    gate_nogit git -C "$_gx_root" worktree add --detach -q "$wt" HEAD >/dev/null 2>&1 ||
        { printf '· %s — HEAD 를 임시 작업 나무로 못 내보내 미는 판을 못 쟀다.\n' "$1" >&2; exit 2; }
}

# _gate_decl — 조각이 제 이름(파일 이름에서 `.sh` 를 뗀 것)을 _gd_name 에, 선언의 [when] 을 _gates_when 에 둔다. 조각이 부르는 쪽이다.
#   머리말은 띄워진 조각 파일 자신(`$0`)의 것을 읽는다 — 러너가 고를 때 읽은 그 파일이다. 한 조각 안에서 한 번만 읽는다.
_gate_decl() {
    [ -z "${_gd_done:-}" ] || return 0
    _gd_name=${0##*/}; _gd_name=${_gd_name%.sh}
    _gates_when="$(_gates_conf "${PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}/.githooks/gates.conf" when 1 "$(dirname "$0")" | sed 's/^when //')"
    _gd_done=1
}

# gate_keep_mine — 표준입력의 경로(한 줄에 하나) 가운데 내 몫(이 조각의 [when] — 머리말의 깨우는 경로)에 걸리는 것만 낸다.
#   문이 곧 선언인 조각(확장자 · 경로 목록으로 고르는 조각)은 제 무늬를 두지 않고 바뀐 경로를 여기 거쳐 쓴다 — 무늬가 한 벌이라 선언과
#   문이 어긋날 길이 없다. 거친 뒤 도구에 맞는 확장자로 더 좁히는 것은 둔다 — 문이 선언보다 좁을 뿐이라 덮음이 안 갈리고,
#   손 줄로 넓힌 선언에서도 도구에 맞지 않는 파일이 안 간다. 내용을 읽어 더 좁히는 문(싣는 파일 따라가기 · 표)은 여기 거치지 않는다 — 거르면 그 문이 선언 밖을 바랄 때
#   조용히 잘려, 그 어긋남을 재는 덮음 판정(`scripts/gate-cover.sh`)이 못 본다. 선언이 없거나 글롭이 빈 조각은 다 낸다(러너의 「모르면 돈다」).
gate_keep_mine() {
    _gate_decl
    gates_pick "$_gd_name" in
}

# gate_mine [<있음만 묻는 무늬>] — 이 판에 담긴 경로 가운데 내 몫이 있나. 0 = 있다 · 1 = 없다(조각은 `gate_mine || exit 0`).
#   내 몫은 선언 [when] 이 이 조각에 댄 글롭이다 — 조각이 사본을 안 든다. 선언이 없거나 글롭이 빈 조각은 늘 있다(러너의 「모르면 돈다」).
#   <있음만 묻는 무늬>(ERE)에 드는 경로는 더하거나 지울 때만 내 몫이다 — 고친 글은 결과에 안 닿는 파일이다.
gate_mine() {
    _gate_decl
    gates_when_of "$_gd_name"
    [ -n "$_gw_globs" ] || return 0
    _gm_list="$(git -c core.quotePath=false diff --cached --name-only --no-renames)"
    if [ -n "${1:-}" ]; then
        _gm_list="$(printf '%s\n' "$_gm_list" | grep -Ev "$1" || true)
$(git -c core.quotePath=false diff --cached --name-only --no-renames --diff-filter=AD | grep -E "$1" || true)"
    fi
    _gm_list="$(printf '%s\n' "$_gm_list" | grep . || true)"
    [ -n "$_gm_list" ] || return 1
    gates_wakes "$_gd_name" /dev/stdin <<EOF
$_gm_list
EOF
}

# gate_gone [<뺄 무늬>] — 검사가 싣는 파일(내 몫)을 지운 커밋이면 이름마다 「  ✗ 검사가 싣는 파일을 지웠다 — 」 줄을 내고 1, 아니면 0.
#   지운 입력은 판정이다 — 띄우면 검사가 넘어지거나 「못 쟀다」로 지나간다. 폴더째 싣는 자리의 지움은 검사가 재므로 <뺄 무늬>(ERE)로 뺀다.
gate_gone() {
    _gate_decl
    gates_when_of "$_gd_name"
    [ -n "$_gw_globs" ] || return 0
    _gg_del="$(git -c core.quotePath=false diff --cached --name-only --no-renames --diff-filter=D)"
    [ -z "${1:-}" ] || _gg_del="$(printf '%s\n' "$_gg_del" | grep -Ev "$1" || true)"
    _gg_del="$(printf '%s\n' "$_gg_del" | grep . || true)"
    [ -n "$_gg_del" ] || return 0
    # 한 번에 걸린 것이 없으면 이름마다 묻지 않는다 — 지운 경로가 많아도 느려지지 않는다
    gates_wakes "$_gd_name" /dev/stdin <<EOF || return 0
$_gg_del
EOF
    _gg_out=''
    while IFS= read -r _gg_p; do
        if gates_wakes "$_gd_name" /dev/stdin <<EOF
$_gg_p
EOF
        then _gg_out="$_gg_out  ✗ 검사가 싣는 파일을 지웠다 — $_gg_p
"; fi
    done <<EOF
$_gg_del
EOF
    [ -n "$_gg_out" ] || return 0
    printf '%s' "$_gg_out"
    return 1
}

# 걷은 조각 — 옛 씨앗 틀로 만든 저장소의 선언에 아직 남은 이름(#170). 그 선언은 그 저장소 것이라 우리가 안 고치므로, 조각을
#   못 찾아도 「못 쟀다」로 안 세고 말없이 지나간다 — 매 커밋 「당겨 온다」를 내면 고칠 것이 없는 사람에게 소음만 쌓인다.
#   저장소가 제 조각을 들고 있으면 그것은 그대로 돈다. 세션 진단도 이 목록을 묻는다(`gate_retired`) — 목록은 이 한 자리다.
_GATES_RETIRED=' markdown commit-format shell-syntax rule-globs agy-desktop-projects word-pdf-quiet python-version ui-personal-boxes gh-keyring free-skills npm-path dist-hooks dist-keys offsite-config dist-records model-table tool-autorun stall-plant claude-bg lane-resume '

# gate_retired <이름> — 걷은 조각이면 0.
gate_retired() { case "$_GATES_RETIRED" in *" $1 "*) return 0 ;; esac; return 1; }

# gates_fresh <선언파일> — 판정 도장을 쓰나와 안 믿을 이름. 0 = 쓴다(_gates_fresh 에 「 이름 이름 … 」) · 1 = 안 쓴다([fresh] 절이 없다).
#   절이 서야(비어 있어도) 그 저장소에서 도장을 쓴다 — 뜻은 머리말 「도장」. 도장을 쓰는 문(러너 · 스킬 검사 · tool-homes · 뽑기)이 다 이것을 묻는다.
gates_fresh() {
    _gates_fresh=' '
    grep -Eq '^[[:space:]]*\[fresh\][[:space:]]*(#.*)?.?$' "$1" 2>/dev/null || return 1
    while IFS= read -r _gf_l; do
        [ -n "$_gf_l" ] || continue
        _gf_l=${_gf_l#fresh }; _gates_fresh="$_gates_fresh${_gf_l%% = *} "
    done <<EOF
$(_gates_conf "$1" fresh 1)
EOF
    return 0
}

# gates_stamp_seen <잰 줄> — 도장 손이 낸 「날짜 시각」 줄이면 0. 도장을 믿는 문(러너 · 스킬 검사 · tool-homes · 뽑기)이 다 이것을 묻는다.
# ⚠ 믿는 것은 시각이 선 줄뿐이다 — 「-」 · 빈 값 · 줄끝 글자(CR) 따위를 「있다」로 읽으면 없는 도장을 믿는다.
gates_stamp_seen() { case "$1" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" "*) return 0 ;; esac; return 1; }

# _gates_now — 지금을 마이크로초로 _gn 에 둔다. 못 재면 빈 값.
_gates_now() {
    # shellcheck disable=SC3028 # bash 의 시계다 — 없는 셸은 빈 값이라 아래 `date` 로 물러선다
    _gn=${EPOCHREALTIME:-}
    if [ -n "$_gn" ]; then
        _gn=${_gn%[.,]*}${_gn#*[.,]}
    else
        _gn=$(date +%s%N 2>/dev/null) || _gn=''
        case "$_gn" in ''|*[!0-9]*) _gn='' ;; *) _gn=${_gn%???} ;; esac
    fi
    case "$_gn" in ''|*[!0-9]*) _gn='' ;; esac
}

# _gates_secs <마이크로초> — 「1.6」 꼴을 _gs 에 둔다.
_gates_secs() { _gs="$(($1 / 1000000)).$(($1 % 1000000 / 100000))"; }

# _gates_replay <파일> — 받아 둔 출력을 표준오류로 낸다. 프로세스를 안 띄운다(cat 하나가 이 PC 들에서 수십 ms 다).
_gates_replay() {
    [ -f "$1" ] || return 0
    while IFS= read -r _rl || [ -n "$_rl" ]; do printf '%s\n' "$_rl"; done <"$1" >&2
}

# _gates_msg_gone <이름> · _gates_msg_shadow <이름> — 조각 자리에 대한 러너의 말. 차례 판은 그 자리에서, 동시 판은
#   그 조각의 출력 앞에 낸다.
_gates_msg_gone() {
    printf '· 선언에 [%s] 가 있는데 조각을 못 찾았다(.githooks/gates.d/%s.sh) — 이 PC 의 claude-config 가\n' "$1" "$1"
    printf '  뒤처졌나 본다(당겨 온다). 선언의 오타일 수도 있다. 이 검사는 못 쟀다.\n'
}
_gates_msg_shadow() {
    printf '· [%s] 는 이 저장소의 조각이 설정 저장소 원본을 가리고 돈다 — 옛 사본이면 지운다.\n' "$1"
}

# _gates_judge <이름> <종료코드> [<자리 번호>] — 판정을 모은다. 빨간 조각은 이름과, 출력을 받아 둔 판이면 그 자리 번호를 적어 둔다.
_gates_judge() {
    case "$2" in
        0) ;;
        2) _cant="$_cant $1" ;;
        *) _fail=1; _red="$_red $1"; [ -z "${3:-}" ] || _redat="$_redat $3" ;;
    esac
}

# _gates_gitenv — 조각에 물릴 git 자리를 정한다(뜻은 머리말 「git 자리」). 0 = 섰다 · 1 = 못 세웠다(까닭은 _gwhy).
#   둔다: _gunset — 조각 앞에서 걷을 이름들 · _gidx — 조각마다 사본을 떠 줄 색인(빈 값 = 조각이 제 자리에서 찾는 색인이 곧 담긴 판이다).
_gates_gitenv() {
    _gunset=''; _gidx=''; _gwhy=''
    # 걷을 이름은 git 이 댄다 — 손으로 적은 목록은 git 이 이름을 더하는 날 조용히 낡는다
    _ge_out="$(git rev-parse --local-env-vars 2>/dev/null)" ||
        { _gwhy='훅의 git 자리를 못 물었다(git rev-parse --local-env-vars)'; return 1; }
    while IFS= read -r _ge_l; do
        case "$_ge_l" in
            # -c 설정은 저장소를 가리키지 않는다 — git 도 다른 저장소로 건널 때 이 둘만 남긴다
            GIT_CONFIG_PARAMETERS|GIT_CONFIG_COUNT) ;;
            GIT_*[!A-Z0-9_]*) _gwhy="git 이 낸 저장소 변수 이름을 못 읽었다($_ge_l)"; return 1 ;;
            GIT_?*) _gunset="$_gunset $_ge_l" ;;
            *) _gwhy="git 이 낸 저장소 변수 이름을 못 읽었다($_ge_l)"; return 1 ;;
        esac
    done <<EOF
$_ge_out
EOF
    # 색인 — 훅이 준 것이 제 자리의 기본 색인이면 걷는 것으로 끝난다(조각의 git 이 찾아 읽는 것이 같은 파일이다). 그 밖
    #   (`commit -a` · 경로를 댄 커밋 · `-p` — git 이 임시 색인을 지어 준다)은 조각마다 사본을 떠 준다.
    case "${GIT_INDEX_FILE-}" in
        '' | "${GIT_DIR:-.git}/index") ;;
        /* | [A-Za-z]:[/\\]*) _gidx=$GIT_INDEX_FILE ;;
        *) _gidx="$PWD/$GIT_INDEX_FILE" ;;
    esac
    return 0
}

# _gates_piece <자리 번호> <조각 파일> [인자…] — 조각을 띄운다. **하위 셸에서만 부른다** — 변수를 걷고 그 자리를 조각으로 갈아 끼운다.
#   색인 사본을 못 뜨면 조각을 안 띄우고 「못 쟀다」(2)로 끝난다 — 사본 없이 띄우면 조각은 담긴 판이 아니라 커밋 전 색인을 잰다.
_gates_piece() {
    _gp=$1; shift
    # shellcheck disable=SC2086 # 이름 목록을 낱말로 가른다
    unset $_gunset
    if [ -n "$_gidx" ]; then
        { [ -n "$_tmpd" ] && cp "$_gidx" "$_tmpd/$_gp.idx"; } 2>/dev/null ||
            { printf '· 담긴 판의 색인 사본을 못 떠(%s) 이 조각을 안 띄웠다 — 못 쟀다.\n' "$_gidx" >&2; exit 2; }
        GIT_INDEX_FILE="$_tmpd/$_gp.idx"; export GIT_INDEX_FILE
    fi
    exec sh "$@"
}

# _gates_times — 돈 조각마다의 시간과 꼬리 한 줄을 낸다. 읽는 것: _gn_n · _gnm_<i> · _gtm_<i> · _gw0 · _gjobs_used.
_gates_times() {
    [ "$_ran" -gt 0 ] && [ -n "$_gw0" ] || return 0
    _gates_now
    [ -n "$_gn" ] || return 0
    _gwall=$((_gn - _gw0))
    _gsum=0; _gline=''; _gtop=''; _gpick=' '; _gg=''
    _gi=0
    while [ "$_gi" -lt "$_gn_n" ]; do
        _gi=$((_gi + 1))
        eval "_gt=\${_gtm_$_gi:-} _gg=\$_gnm_$_gi"
        [ -n "$_gt" ] || continue
        _gsum=$((_gsum + _gt)); _gates_secs "$_gt"; _gline="$_gline · $_gg $_gs"
    done
    [ -n "$_gline" ] || return 0
    _gk=0
    while [ "$_gk" -lt 3 ]; do
        _gbest=''; _gbt=-1; _gi=0
        while [ "$_gi" -lt "$_gn_n" ]; do
            _gi=$((_gi + 1))
            eval "_gt=\${_gtm_$_gi:-}"
            [ -n "$_gt" ] || continue
            case "$_gpick" in *" $_gi "*) continue ;; esac
            [ "$_gt" -gt "$_gbt" ] && { _gbt=$_gt; _gbest=$_gi; }
        done
        [ -n "$_gbest" ] || break
        _gpick="$_gpick$_gbest "
        eval "_gg=\$_gnm_$_gbest"; _gates_secs "$_gbt"; _gtop="$_gtop · $_gg ${_gs}초"
        _gk=$((_gk + 1))
    done
    printf '· 조각마다 걸린 시간(초) —%s\n' "${_gline# ·}" >&2
    _gates_secs "$_gsum"; _gss=$_gs
    _gates_secs "$_gwall"
    printf '· 모두 %s초 · 기다린 것 %s초(%s) — 오래 걸린 셋:%s\n' "$_gss" "$_gs" "$_gjobs_used" "${_gtop# ·}" >&2
}

# _gates_stamp_look [조각에 넘길 인자…] — 띄울 조각마다 지문을 내고 같은 지문의 초록 도장이 있는 조각을 「앞서 쟀다」(seen)로 돌린다.
#   뜻은 머리말 「도장」. 둔다: _stamp — 도장을 쓰나(빈 값 = 안 쓴다) · _gkey_<i> — 조각의 지문 · _seen · _nseen · _stampwhy.
#   읽는 것: _conf · _home · _tmpd · _gn_n · _gnm_<i> · _gf_<i> · _gst_<i> · GATES_CHANGED · GATES_FRESH.
_gates_stamp_look() {
    _stamp=''; _seen=''; _nseen=0; _stampwhy=''
    gates_fresh "$_conf" || return 0
    _gsp="$_home/gate-stamp.py"
    _gpysh="$_home/../seeds/check/_check/_py.sh"
    [ -n "$_tmpd" ] || { _stampwhy='임시 자리를 못 만들어 도장 없이 다 돌렸다'; return 0; }
    if [ ! -f "$_gsp" ] || [ ! -f "$_gpysh" ]; then
        _stampwhy="도장 손($_gsp)이나 파이썬 고르개를 못 찾아 도장 없이 다 돌렸다"; return 0
    fi
    # shellcheck disable=SC1090 # 파이썬 고르개의 자리는 러너 곁에서 정해진다
    _gpy=$(. "$_gpysh" 2>/dev/null && printf '%s' "$PY") || _gpy=''
    [ -n "$_gpy" ] || { _stampwhy='파이썬이 없어 도장 없이 다 돌렸다'; return 0; }
    # 러너가 저장소 밖(홈 씨앗 · 붙은 설정 저장소)에 서면 조각이 그쪽 파일도 읽는다 — 그 판도 입력이다.
    _gout=''
    case "$(cd "$_home" 2>/dev/null && pwd -P)/" in
        "$(cd "$PROJECT_DIR" 2>/dev/null && pwd -P)"/*) ;;
        *) _gout="	w=$_home" ;;
    esac
    _gchg="	s=바뀐 경로 없음"
    [ -z "${GATES_CHANGED:-}" ] || _gchg="	f=$GATES_CHANGED"
    _gchg="$_gchg	s=기준 ${GATES_BASE:-없음}"
    _gargs="	s=args"
    # 파일인 인자는 바이트만 든다 — 경로는 작업 나무마다 달라(메시지 파일) 같은 바이트의 도장을 못 읽게 한다
    for _ga in "$@"; do
        if [ -f "$_ga" ]; then _gargs="$_gargs	f=$_ga"; else _gargs="$_gargs	s=$_ga"; fi
    done
    : >"$_tmpd/stamp.spec"
    _gi=0
    while [ "$_gi" -lt "$_gn_n" ]; do
        _gi=$((_gi + 1))
        eval "_g=\$_gnm_$_gi _f=\$_gf_$_gi _st=\$_gst_$_gi _gkey_$_gi=-"
        [ "$_st" = run ] || continue
        case "$_gates_fresh" in *" $_g "*) continue ;; esac
        printf 'piece/%s\ts=%s\tf=%s\tf=%s\tf=%s%s%s%s\tw=%s\n' "$_g" "$_stage" "$_f" "$_home/gates-run.sh" "$_conf" \
            "$_gchg" "$_gargs" "$_gout" "$PROJECT_DIR" >>"$_tmpd/stamp.spec"
    done
    [ -s "$_tmpd/stamp.spec" ] || return 0
    if ! "$_gpy" -X utf8 -I "$_gsp" look "$_tmpd/stamp.spec" >"$_tmpd/stamp.look" 2>/dev/null; then
        _stampwhy='도장 손이 지문을 못 내 도장 없이 다 돌렸다'; return 0
    fi
    _stamp=1
    while IFS='	' read -r _gname _gkey _gat _gsec; do
        _g=${_gname#piece/}
        _gi=0
        while [ "$_gi" -lt "$_gn_n" ]; do
            _gi=$((_gi + 1))
            eval "[ \"\$_gnm_$_gi\" = \"\$_g\" ]" || continue
            eval "_gkey_$_gi=\$_gkey"
            # GATES_FRESH=1 이면 도장을 안 믿는다(남기기는 한다) — 틀린 초록이 의심될 때 다시 재는 길이다.
            gates_stamp_seen "$_gat" || _gat=''
            if [ -n "$_gat" ] && [ "${GATES_FRESH:-}" != 1 ]; then
                eval "_gst_$_gi=seen"
                _seen="$_seen $_g(${_gat#* })"; _nseen=$((_nseen + 1)); _nrun=$((_nrun - 1))
            fi
            break
        done
    done <"$_tmpd/stamp.look"
}

# _gates_stamp_put — 돈 조각의 판정을 도장으로 남긴다. 도는 사이 입력이 바뀐 조각은 안 남기고 이름을 댄다(_stampwhy).
#   읽는 것: _stamp · _tmpd · _gn_n · _gnm_<i> · _gst_<i> · _gkey_<i> · _grc_<i> · _gtm_<i> · _gsp · _gpy.
_gates_stamp_put() {
    [ -n "$_stamp" ] || return 0
    : >"$_tmpd/stamp.put"
    _gi=0
    while [ "$_gi" -lt "$_gn_n" ]; do
        _gi=$((_gi + 1))
        _grc=''; _gt=0
        eval "_g=\$_gnm_$_gi _st=\$_gst_$_gi _gkey=\${_gkey_$_gi:--} _grc=\${_grc_$_gi:-} _gt=\${_gtm_$_gi:-0}"
        [ "$_st" = run ] && [ "$_gkey" != "-" ] || continue
        case "$_grc" in ''|*[!0-9]*) continue ;; esac
        printf 'piece/%s\t%s\t%s\t%s\n' "$_g" "$_gkey" "$_grc" "$((_gt / 1000000)).$((_gt % 1000000 / 100000))" >>"$_tmpd/stamp.put"
    done
    [ -s "$_tmpd/stamp.put" ] || return 0
    _gnot=''
    if "$_gpy" -X utf8 -I "$_gsp" put "$_tmpd/stamp.spec" "$_tmpd/stamp.put" >"$_tmpd/stamp.not" 2>/dev/null; then
        while IFS='	' read -r _gname _gwhy; do
            _gnot="$_gnot ${_gname#piece/}($_gwhy)"
        done <"$_tmpd/stamp.not"
        [ -z "$_gnot" ] || _stampwhy="도장을 안 남겼다:$_gnot — 다음 판에 다시 돈다"
    else
        _stampwhy='도장 손이 도장을 못 써 이 판의 판정을 안 남겼다'
    fi
}

# _gates_read_stage — 이 문의 조각 이름([<문>]) · 글롭([when]) · 혼자 돌 조각([alone])을 선언에서 한 번에 읽어 _list · _gates_when · _alone 에 둔다.
_gates_read_stage() {
    # 선언 한 벌 — 이 단계의 이름 · [when] · [alone] 을 파서 한 번에 읽는다.
    # ⚠ **목록을 인용 없는 확장으로 펴지 않는다.** `for _g in $(…)` 는 낱말 분리와 파일 이름
    #   확장을 같이 받아, 이름에 공백이 들면 두 조각을 찾다 막고 `*` 한 줄은 저장소 뿌리의
    #   파일 이름으로 부푼다 — 오타가 「조각이 없다」로 나와 배포 사고처럼 보인다.
    _list=''; _gates_when=''; _alone=' '
    while IFS= read -r _l; do
        case "$_l" in
            "$_stage "*) _list="$_list${_l#* }
" ;;
            "when "*) _gates_when="$_gates_when${_l#* }
" ;;
            "alone "*) _alone="$_alone${_l#* } " ;;
        esac
    done <<EOF
$(_gates_conf "$_conf" "$_stage when alone" 1 "$PROJECT_DIR/.githooks/gates.d" "$_home/gates.d")
EOF
}

# _gates_select — [when] 을 든 조각이 이 문에 있으면 바뀐 경로를 물어 GATES_CHANGED 로 세운다(_sel). 못 물으면 까닭을 _plan 에 두고 다 띄운다.
_gates_select() {
    # 바뀐 경로 — 이 단계의 조각 가운데 [when] 을 든 것이 있을 때만 묻는다(없으면 git 을 안 띄운다).
    _sel=''
    case "$_stage" in
        pre-commit|pre-push)
            while IFS= read -r _g; do
                [ -n "$_g" ] || continue
                gates_when_of "$_g"
                [ -z "$_gw_globs" ] || { _sel=1; break; }
            done <<EOF
$_list
EOF
            ;;
    esac
    if [ -n "$_sel" ]; then
        if ! _tmpd=$(mktemp -d 2>/dev/null) || [ -z "$_tmpd" ]; then
            _tmpd=''; _sel=''; _plan='고른 판 — 임시 자리를 못 만들어 경로로 안 가리고 다 띄운다'
        elif gates_changed "$_stage" "$_tmpd/changed"; then
            GATES_CHANGED="$_tmpd/changed"; export GATES_CHANGED
        else
            _sel=''; _plan="고른 판 — $_gates_why · 경로로 안 가리고 다 띄운다"
        fi
    fi
}

# _gates_plan — 조각마다 자리와 할 일을 정한다 — 못 찾음(gone) · 안 띄움(skip) · 띄움(run) · 가림(_gsh) 을 번호 붙은 변수(_gnm_<i> …)에 둔다.
_gates_plan() {
    # 조각마다 자리와 할 일을 정한다 — 못 찾음(gone) · 안 띄움(skip) · 띄움(run).
    _gn_n=0; _nrun=0
    while IFS= read -r _g; do
        [ -n "$_g" ] || continue
        _gn_n=$((_gn_n + 1))
        # 저장소 조각이 먼저다 — 저장소가 제 판을 든 자리는 그 판이 돈다.
        _f="$PROJECT_DIR/.githooks/gates.d/$_g.sh"; _own=1
        [ -f "$_f" ] || { _f="$_home/gates.d/$_g.sh"; _own=''; }
        if [ ! -f "$_f" ] && gate_retired "$_g"; then
            _st=skip; _retired=1
        elif [ ! -f "$_f" ]; then
            _st=gone
        elif [ -n "$_sel" ] && ! gates_wakes "$_g" "$_tmpd/changed"; then
            _st=skip; _skip="$_skip $_g"; _nskip=$((_nskip + 1))
        else
            _st=run; _nrun=$((_nrun + 1))
        fi
        # ⚠ **가리면 말한다.** 저장소 조각이 러너 곁의 같은 이름과 다르면, 일부러 든 판일 수도 있지만
        #   걷히지 않은 옛 사본일 수도 있다 — 옛 사본은 원본을 영영 가리고 아무도 모른다(0064).
        # ⚠ 줄끝(CRLF)만 다른 사본은 같은 것으로 본다 — 윈도우 체크아웃이 흔히 그렇고, 빌린 부품
        #   대조(`borrowed_check.py`)도 줄끝을 안 가린다. 띄울 조각만 잰다.
        _sh=''
        [ "$_st" = run ] && [ -n "$_own" ] && [ -z "$_same" ] && [ -f "$_home/gates.d/$_g.sh" ] &&
            ! diff -q --strip-trailing-cr "$_f" "$_home/gates.d/$_g.sh" >/dev/null 2>&1 && _sh=1
        # 자리마다 값 — 같은 셸에서 다시 불려도 앞 판의 값이 안 남게 시간 · 끝남 · 종료코드도 비운다.
        eval "_gnm_$_gn_n=\$_g _gf_$_gn_n=\$_f _gst_$_gn_n=\$_st _gsh_$_gn_n=\$_sh _gtm_$_gn_n= _gt0_$_gn_n= _gdn_$_gn_n= _grc_$_gn_n="
    done <<EOF
$_list
EOF
}

# _gates_git_or_hold — 조각에 물릴 git 자리를 세운다(머리말 「git 자리」). 못 세우면 띄울 조각을 다 「git 없음」(nogit)으로 돌리고 _nrun 을 0 으로 둔다.
_gates_git_or_hold() {
    # 조각에 물릴 git 자리 — 뜻은 머리말 「git 자리」. 못 세우면 띄울 조각을 하나도 안 띄우고 「못 쟀다」에 올린다.
    _gunset=''; _gidx=''; _gwhy=''
    if [ "$_nrun" -gt 0 ] && ! _gates_gitenv; then
        _gi=0
        while [ "$_gi" -lt "$_gn_n" ]; do
            _gi=$((_gi + 1))
            eval "[ \"\$_gst_$_gi\" != run ] || _gst_$_gi=nogit"
        done
        _nrun=0
    fi
}

# _gates_run_pool — 조각을 GATES_JOBS 개씩 같이 띄우고 선언 순서대로 출력 · 판정을 모은다(머리말 「동시」).
_gates_run_pool() {
        _gjobs_used="동시 $_jobs"
        _next=1; _flush=1; _running=0; _solo=''; _pidmap=' '
        while [ "$_flush" -le "$_gn_n" ]; do
            # 띄운다 — 자리가 남고 혼자 도는 조각이 안 돌 때. 안 띄울 자리는 곧장 끝난 것으로 둔다.
            while [ "$_next" -le "$_gn_n" ] && [ "$_running" -lt "$_jobs" ] && [ -z "$_solo" ]; do
                eval "_g=\$_gnm_$_next _f=\$_gf_$_next _st=\$_gst_$_next _sh=\$_gsh_$_next"
                _o="$_tmpd/$_next.out"
                case "$_st" in
                    skip|seen) eval "_gdn_$_next=1 _grc_$_next=skip"; _next=$((_next + 1)); continue ;;
                    gone) _gates_msg_gone "$_g" >"$_o"; eval "_gdn_$_next=1 _grc_$_next=gone"; _next=$((_next + 1)); continue ;;
                esac
                case "$_alone" in
                    *" $_g "*) [ "$_running" -eq 0 ] || break; _solo=1 ;;
                esac
                if [ -n "$_sh" ]; then _gates_msg_shadow "$_g" >"$_o"; else : >"$_o"; fi
                _gates_now; eval "_gt0_$_next=\$_gn"
                # ⚠ **표준입력을 막는다** — 조각이 입력을 읽어도 러너의 것을 못 먹는다.
                _gates_piece "$_next" "$_f" "$@" </dev/null >>"$_o" 2>&1 &
                _pidmap="$_pidmap$!:$_next "
                _running=$((_running + 1)); _next=$((_next + 1))
            done
            # 끝난 앞자리를 선언 순서대로 낸다 — 판정도 이 자리에서 모은다.
            while [ "$_flush" -le "$_gn_n" ]; do
                eval "_d=\${_gdn_$_flush:-} _rc=\${_grc_$_flush:-} _g=\$_gnm_$_flush"
                [ -n "$_d" ] || break
                case "$_rc" in
                    skip) ;;
                    gone) _gates_replay "$_tmpd/$_flush.out"; _cant="$_cant $_g" ;;
                    *) _gates_replay "$_tmpd/$_flush.out"; _ran=$((_ran + 1)); _gates_judge "$_g" "$_rc" "$_flush" ;;
                esac
                _flush=$((_flush + 1))
            done
            [ "$_flush" -le "$_gn_n" ] || break
            [ "$_running" -gt 0 ] || continue
            # 아무 조각이나 끝나기를 기다린다 — 끝난 차례로 자리를 채워 앞의 긴 조각이 뒤를 안 막게.
            _wp=''
            # shellcheck disable=SC3045 # bash 5.1 이상일 때만 이 갈래로 온다(위 `_pool` 판정)
            wait -n -p _wp
            _wrc=$?
            _gates_now
            if [ -n "$_wp" ]; then
                _x=${_pidmap#* "$_wp":}; _x=${_x%% *}
                eval "_t0=\${_gt0_$_x:-} _gg=\$_gnm_$_x _gdn_$_x=1 _grc_$_x=\$_wrc"
                [ -n "$_t0" ] && [ -n "$_gn" ] && eval "_gtm_$_x=\$((_gn - _t0))"
                _running=$((_running - 1))
                case "$_alone" in *" $_gg "*) _solo='' ;; esac
            else
                # ⚠ 기다릴 것이 있는데 아무것도 안 잡혔다 — 셈이 어긋난 자리다. 띄운 것을 하나씩 거둬 끝을
                #   보장한다(멈춘 커밋 훅보다 느린 거둠이 낫다). 시간은 못 잰 것으로 둔다.
                for _pe in $_pidmap; do
                    _x=${_pe#*:}
                    eval "_d=\${_gdn_$_x:-}"
                    [ -z "$_d" ] || continue
                    wait "${_pe%%:*}"
                    eval "_gdn_$_x=1 _grc_$_x=$?"
                done
                _running=0; _solo=''
            fi
        done
}

# _gates_run_serial — 조각을 차례로 띄운다. 출력은 받아 뒀다가 낸다 — 받을 자리가 없으면 곧장 낸다.
_gates_run_serial() {
        _gjobs_used='차례로'
        _gi=0
        while [ "$_gi" -lt "$_gn_n" ]; do
            _gi=$((_gi + 1))
            eval "_g=\$_gnm_$_gi _f=\$_gf_$_gi _st=\$_gst_$_gi _sh=\$_gsh_$_gi"
            case "$_st" in
                skip|seen) continue ;;
                gone) _gates_msg_gone "$_g" >&2; _cant="$_cant $_g"; continue ;;
                nogit) _cant="$_cant $_g"; continue ;;
            esac
            [ -z "$_sh" ] || _gates_msg_shadow "$_g" >&2
            _ran=$((_ran + 1))
            _gates_now; _t0=$_gn
            # ⚠ **표준입력을 막는다** — 이 판은 목록을 변수에서 돌지만, 조각이 입력을 읽어도 훅이 받은
            #   입력(pre-push 의 참조 목록 따위)을 못 먹게 한다.
            #   출력은 받아 뒀다가 낸다 — 빨간 조각의 까닭을 끝에서 한 번 더 내려면 들고 있어야 한다. 받을 자리가 없으면 곧장 낸다.
            if [ -n "$_tmpd" ]; then
                ( _gates_piece "$_gi" "$_f" "$@" ) </dev/null >"$_tmpd/$_gi.out" 2>&1
                _rc=$?
                _gates_now
                _gates_replay "$_tmpd/$_gi.out"
                _at=$_gi
            else
                ( _gates_piece "$_gi" "$_f" "$@" ) </dev/null
                _rc=$?
                _gates_now
                _at=''
            fi
            [ -n "$_t0" ] && [ -n "$_gn" ] && eval "_gtm_$_gi=\$((_gn - _t0))"
            eval "_grc_$_gi=\$_rc"
            _gates_judge "$_g" "$_rc" "$_at"
        done
}

# _gates_report — 안 띄운 것 · 앞서 잰 것 · 고르지 못한 까닭 · 못 잰 것을 판정 곁에 찍고 조각마다 걸린 시간을 낸다.
_gates_report() {
    # 안 띄운 것 · 앞서 잰 것 · 고르지 못한 까닭 · 못 잰 것을 판정 곁에 찍는다.
    # ⚠ 못 잰 까닭은 조각이 이미 제 줄로 냈다 — 여기는 **목록**만 든다. 러너가 까닭을 짐작해 적으면
    #   도구는 있는데 못 잰 자리에서 그 문장이 거짓이 된다.
    [ -z "$_skip" ] || printf '· 안 돌렸다 %s개 — 바뀐 경로가 지키는 자리([when]) 밖이다:%s\n' "$_nskip" "$_skip" >&2
    [ -z "$_seen" ] || printf '· 앞서 쟀다 %s개 — 같은 입력으로 오늘 이미 초록이다(판정 도장 · 괄호는 잰 시각):%s\n' "$_nseen" "$_seen" >&2
    [ -z "$_stampwhy" ] || printf '· %s\n' "$_stampwhy" >&2
    [ -z "$_plan" ] || printf '· %s\n' "$_plan" >&2
    [ -z "$_basefrom" ] || printf '· 고친 경로의 기준 — %s 와 갈라진 자리(%.8s)\n' "$_basefrom" "$GATES_BASE" >&2
    [ -z "$_gwhy" ] || printf '· 조각을 안 띄웠다 — %s\n' "$_gwhy" >&2
    [ -z "$_cant" ] || printf '· 못 쟀다:%s — 위 까닭을 본다. 초록은 여기까지다.\n' "$_cant" >&2
    [ "$_ran" -gt 0 ] || [ -n "$_cant" ] || [ -n "$_skip" ] || [ -n "$_retired" ] || [ -n "$_seen" ] ||
        printf '· [%s] 절에 켜진 조각이 없다 — 이 단계는 아무것도 안 잰다.\n' "$_stage" >&2
    _gates_times
}

# _gates_red_tail — 빨간 조각마다 판정 · ERROR 원인 줄을 꼬리에 모은다. 손이나 파이썬 고르개가 없으면 그 조각의 출력을 통째로 다시 낸다.
_gates_red_tail() {
    # 빨간 조각마다 씨앗의 공용 손이 판정 · ERROR 원인 줄을 꼬리에 모은다 — 끝 몇 줄만 읽는 쪽이 무엇이 왜 막았는지 보게.
    #   손이나 파이썬 고르개를 못 찾거나 손이 지면 그 조각의 출력을 통째로 다시 낸다(원인을 잃지 않는다).
    if [ "$_fail" -ne 0 ]; then
        if [ -n "$_redat" ]; then
            _gcz="$_home/../seeds/check/_check"
            for _ra in $_redat; do
                _ra_name="$(eval "printf '%s' \"\${_gnm_$_ra}\"")"
                if [ -f "$_gcz/gate_causes.py" ] && [ -f "$_gcz/_py.sh" ] &&
                    sh "$_gcz/_py.sh" -X utf8 "$_gcz/gate_causes.py" "$_ra_name" "$_tmpd/$_ra.out" >&2; then :
                else
                    printf '✖ 막은 조각: %s — 그 조각이 낸 것을 다시 낸다:\n' "$_ra_name" >&2
                    _gates_replay "$_tmpd/$_ra.out"
                fi
            done
        else
            printf '✖ 막은 조각:%s — 까닭은 위 그 조각의 줄에 있다.\n' "$_red" >&2
        fi
    fi
}

# run_gates <절> [조각에 넘길 인자…]
run_gates() {
    _stage="$1"; shift
    _conf="$PROJECT_DIR/.githooks/gates.conf"

    # ⚠ **선언이 없는 저장소는 잴 것이 없다** — 막지 않고 지나간다. 게이트를 아직 안 켠
    #   저장소도 정당하기 때문이다. 다만 자리를 말하고 간다: 있다고 믿는 채 없는 것이
    #   제일 나쁘다.
    if [ ! -f "$_conf" ]; then
        printf '· 게이트 선언이 없다(.githooks/gates.conf) — 이 저장소는 아무것도 안 잰다.\n' >&2
        return 0
    fi

    # ⚠ **조각은 하위 셸에서 돈다** — `export` 없이는 계약의 변수가 안 넘어가고, 조각은 `set -u`
    #   아래서 그 자리에 죽는다. 계약을 지키는 자리는 러너 한 곳이다.
    export PROJECT_DIR
    GATES_STAGE="$_stage"; export GATES_STAGE
    unset GATES_CHANGED GATES_BASE
    _basefrom=''; _gates_remote=''
    [ "$_stage" != pre-push ] || _gates_remote=${1:-}
    if [ "$_stage" = pre-push ] && gates_push_base "$_gates_remote"; then
        GATES_BASE=$_gpb; export GATES_BASE; _basefrom=$_gpb_from
    fi

    # 러너 곁 — 몸통이 제 자리에서 굳혀 넘긴다(GATES_DIR). 사본에서 돌면 저장소 `.githooks` 와
    #   같은 자리고, 저장소가 설정 저장소의 원본을 바로 가리킬 때는 원본 곁이다.
    # ⚠ 안 넘어오면 저장소 자리로 물러난다 — 이 값을 모르는 옛 몸통이 새 러너를 부르는 자리다.
    _home="${GATES_DIR:-$PROJECT_DIR/.githooks}"

    _fail=0; _cant=''; _ran=0; _skip=''; _nskip=0; _plan=''; _tmpd=''; _retired=''; _red=''; _redat=''
    _stamp=''; _seen=''; _nseen=0; _stampwhy=''
    _gates_now; _gw0=$_gn

    # 저장소 조각 폴더와 러너 곁이 같은 자리인가 — 같으면(설정 저장소 자신) 가림을 잴 까닭이 없다.
    # 한 번만 잰다: 조각마다 `cmp` 를 띄우지 않으려는 것이다.
    _same=""
    [ "$(cd "$PROJECT_DIR/.githooks/gates.d" 2>/dev/null && pwd -P)" = "$(cd "$_home/gates.d" 2>/dev/null && pwd -P)" ] && _same=1

    _gates_read_stage

    _gates_select

    _gates_plan

    _gates_git_or_hold

    # 조각의 출력 · 도장 명세를 받아 둘 자리 — 같이 띄우는 판은 이것이 있어야 하고, 차례로 도는 판은 없어도 돈다(도장만 빠진다).
    if [ -z "$_tmpd" ] && [ "$_nrun" -gt 0 ]; then
        _tmpd=$(mktemp -d 2>/dev/null) || _tmpd=''
    fi
    # 도장 — 같은 입력으로 그날 이미 초록인 조각은 안 띄운다(뜻은 머리말 「도장」).
    [ "$_nrun" -eq 0 ] || _gates_stamp_look "$@"

    # 같이 띄우나 — 수 · 셸 · 시계 · 띄울 조각이 둘 이상인가.
    _jobs=${GATES_JOBS:-$_GATES_JOBS_DEFAULT}
    case "$_jobs" in ''|*[!0-9]*|0) _jobs=$_GATES_JOBS_DEFAULT ;; esac
    _pool=''
    # shellcheck disable=SC3028 # 시계가 없는 셸은 빈 값이라 풀을 안 켠다 — 켜는 것은 아래 bash 판 확인 뒤다
    if [ "$_jobs" -gt 1 ] && [ "$_nrun" -gt 1 ] && [ -n "${EPOCHREALTIME:-}" ]; then
        case "${BASH_VERSION:-}" in 5.[1-9]*|[6-9].*|[1-9][0-9].*) _pool=1 ;; esac
    fi
    [ -n "$_tmpd" ] || _pool=''

    if [ -n "$_pool" ]; then
        _gates_run_pool "$@"
    else
        _gates_run_serial "$@"
    fi

    _gates_stamp_put

    _gates_report

    _gates_red_tail

    [ -z "$_tmpd" ] || rm -rf "$_tmpd"
    [ "$_fail" -eq 0 ] || printf '\n' >&2
    return "$_fail"
}
