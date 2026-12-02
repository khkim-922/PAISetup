# ── 심겼나 — 판정도 문구도 진단 단계 한 자리가 낸다. 여기는 재기만 한다(낡은 항목의 루트를 줄마다 낸다) ──
#    `--check` 만 정직하게 잴 수 있는 자리다 — 설치 갈래는 재기 전에 심어 버려 늘 초록이 나온다. 그래서 이 값을 쓰는 자는
#    진단 단계이고, 거기서 `--check` 가 이 기계의 홈을 있는 그대로 낸다.
#    가드가 심기와 같은 해석기다 — 못 부르면 「없다」가 아니라 「못 잼」이다(못 잼도 초록으로 읽지 않는다).
#    ⚠ 이름이 아니라 루트로 묻는다 — 심는 쪽은 루트가 박힌 문자열을 완전일치로 거르므로, 재는 쪽이 부분일치면 어느 루트가
#      박혀 있든 초록이다. 저장소를 옮기면 새 항목이 붙고 낡은 항목은 남으므로 갈래가 넷이다. 낡은 것을 지우지는 않는다 —
#      작업 루트를 둘 둔 기계가 정당하고, 사람이 손댄 설정을 말없이 지우는 것은 이 훅의 일이 아니다. 자리를 말하고 간다.
home_hook_planted() {   # 0=이 루트로 심김 · 1=안 심김 · 2=못 잼 · 3=심겼는데 낡은 항목이 남음
  [ -n "$(py_num "$PY_CMD")" ] || return 2
  "$PY_CMD" - "$HOME/.claude/settings.json" "$(home_hook_cmd)" "$(home_hook_shape)" "$(home_hook_matcher)" <<'HOOKEOF'
import json, re, sys
path, cmd, shape, matcher = sys.argv[1:5]
try:
    cfg = json.load(open(path, encoding="utf-8"))
except (OSError, ValueError):
    raise SystemExit(1)
found, stale = False, []
for e in cfg.get("hooks", {}).get("SessionStart", []):
    for h in e.get("hooks", []):
        c = h.get("command", "")
        ours = re.search(shape, c)
        if c == cmd and e.get("matcher") == matcher:
            found = True
        elif ours:
            # 글자가 옛 꼴이거나, 글자는 지금 것인데 걸리는 사건이 다른 항목 — 둘 다 다음 심기가 갈아 심는다.
            # 우리 꼴이면 그 루트(꼴의 첫 묶음)를 댄다 — 「파일을 열어 보라」는 말은 안 열린다. 그 사람의 항목은 안 센다
            stale.append(ours.group(1))
for s in stale:
    print(s)
raise SystemExit((3 if stale else 0) if found else 1)
HOOKEOF
}

