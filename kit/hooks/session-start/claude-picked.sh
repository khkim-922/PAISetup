# ── PC 전체 일의 열쇠 — 같은 판으로 이미 맞춘 홈은 다시 안 맞춘다 ──────────────────
#    표식(`$PC_WIDE_STAMP`)의 시각은 「PC 전체를 맞춘 때」(오래되면 통째로 돈다)이고, 내용이 「어느 판으로 맞췄나」다 — 첫
#    줄이 설정 저장소의 커밋, 그 뒤 줄은 그때 커밋 안 한 채 밀린 파일. 판이 아니라 작업 나무가 홈에 간 것이라, 그 편집을
#    되돌려도 다음 세션이 그 파일을 다시 보게 적는다.
#    `pc_wide_key` 가 표식과 지금 판을 견줘 값을 세운다(늘 0):
#      PW_RUN      빈 값 = 건너뛴다 · part = 바뀐 것만 · full = 통째로
#      PW_CHANGED  바뀐 파일(뿌리 상대경로 · 줄로 감싼 꼴) — part 에서 `PUSH_ONLY` 가 된다
#      PW_REST     개인 설정 · 전역 도구 대조를 다시 하나 — PC 전체 일의 입력이 바뀌었다
#      PW_HOMESET  홈 settings.json 이 표식보다 새것이거나, 없는데 손이 되메운다(고른 제품에 Claude 가 든다) — 바뀐 파일이
#                  없어도 홈 밀기를 돌려 손이 도구 훅 등록을 되놓는다. 홈 훅 · 신뢰는 세션이 안 심는다 — 명시한 설치만
#                  심는다(plant_session_state 머리말)
#      PW_OID · PW_DIRTY  지금 판 · 커밋 안 한 파일 — `pc_wide_mark` 가 이것으로 적는다
# ⚠ 확실하지 않으면 full 이다 — 표식이 없다 · 비었다 · 판이 저장소에 없다(얕은 클론 · 이력 재작성 뒤 청소) ·
#   `UPGRADE_DAYS` 를 넘었다 · 병합이 덜 끝났다 · 경로가 따옴표로 왔다 · git 이 안 답한다. 건너뛰기가 틀리면 낡은 홈이
#   조용히 남고, 더 도는 것이 틀리면 초만 든다.
# git 에 한 번 묻는다 — `status --porcelain=v2 --branch` 가 판과 커밋 안 한 편집을 같이 낸다. 판이 바뀐 때만 `diff` 하나가
# 는다. `--no-optional-locks` 는 배경 당김(`pull_ff`)과 index 잠금을 안 다투게 한다 — status 는 틈나면 잠금을 잡고 index 를
# 되쓰는데, 그 순간 병합이 진다.
#
# 고른 제품에 Claude 가 드나 — 손(`tool-homes.py`)이 읽는 그대로 손에게 묻는다(`read_cond` · 사용자 값이 먼저 · 비면 Claude 만).
#   0 = 든다 · 1 = 안 든다 · 손이 없다. 손을 못 부르면 든다고 본다 — 부르는 `pc_wide_key` 는 모르면 도는 쪽이다.
claude_picked() {
  _cpf="$CONFIG_ROOT/.claude/hooks/tool-homes.py"
  [ -f "$_cpf" ] || return 1
  py_ready
  _cpo="$("$PY_CMD" - "$_cpf" 2>/dev/null <<'CPEOF'
import importlib.util, sys

sys.dont_write_bytecode = True   # 손 곁에 캐시를 흘리지 않는다 — plant_session_state 와 같은 까닭
spec = importlib.util.spec_from_file_location("tool_homes_hand", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Quiet(mod.Out):   # 모르는 이름은 손이 놓는 자리에서 알린다 — 여기는 Claude 가 들었나만 본다
    def line(self, text):
        pass


sys.stdout.write("yes" if "claude" in mod.read_cond(mod.COND_PICK, None, ("claude",), Quiet()) else "no")
CPEOF
)"
  [ "$_cpo" != no ]
}

