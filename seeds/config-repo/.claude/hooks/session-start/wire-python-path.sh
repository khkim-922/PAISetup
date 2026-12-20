# ── 세션 셸에 venv 를 배선한다 — 설치의 일이 아니라 매 세션의 일이다. venv 가 없으면 아무것도 안 한다 · 늘 0 ──
#    CLAUDE_ENV_FILE 은 세션마다 새로 오는 값이라, 설치 갈래 안에만 두면 지문이 깨끗한 세션(정상 상태)은 배선 없이 출발해
#    에이전트 셸이 시스템 파이썬을 보고 「의존성이 없다」로 오판한다. 갈래 셋 — 닿는 셸이 서로 다르다:
#      CLAUDE_ENV_FILE    훅으로 불린 세션의 도구 셸 — 훅이 발화할 때만 존재한다
#      /etc/profile.d     로그인 셸 — 사람이 컨테이너에 들어온 자리
#      ~/.local/bin 래퍼  그 밖 전부 — 도구 셸은 PATH 를 하네스가 제 목록으로 덮어 rc 파일의 프리펜드가 안 남고, PATH
#                         1순위인 이 폴더만 통한다. 훅이 발화하지 않거나 저장소를 잘못 잡은 세션에도 스냅샷에 실려 남는
#                         유일한 길이다.
#    ⚠ 래퍼는 심링크가 아니다 — venv 파이썬을 링크로 부르면 argv0 곁에서 pyvenv.cfg 를 못 찾아 맨 해석기(패키지 없는 판)로
#      선다. exec 가 실경로를 넘겨야 venv 로 선다.

wire_python_path() {
  [ -x "$VENV_BIN/python" ] || [ -x "$VENV_BIN/python.exe" ] || return 0
  [ -n "${CLAUDE_ENV_FILE:-}" ] &&
    echo "export PATH=\"$VENV_BIN:\$PATH\"" >> "$CLAUDE_ENV_FILE"
  if [ "$OS" = linux ]; then
    [ -w /etc/profile.d ] 2>/dev/null &&
      printf 'export PATH="%s:$PATH"\n' "$VENV_BIN" > "/etc/profile.d/${PROJECT_NAME}-venv.sh"
    # 리눅스는 이 함대에서 리모트 컨테이너 계열뿐이라 PC 파이썬을 덮을 일이 없다
    mkdir -p "$HOME/.local/bin" 2>/dev/null || return 0
    # ⚠ 자리를 갈아 끼운다 — 그 자리로 써 넣지 않는다. 그 이름이 uv 의 링크면(「세션의 python3」 칸의 `--default` 가
    #   세운다) `>` 는 링크를 따라가 uv 의 해석기 실물을 감싸개로 덮는다. 그 실물로 선 venv 가 감싸개를 다시 부르니
    #   python3 가 저를 끝없이 exec 한다. 곁에 쓰고 옮기면 링크 자리만 감싸개로 바뀐다.
    for _wn in python python3; do
      _wt="$HOME/.local/bin/.$_wn.wire.$$"
      if printf '#!/bin/sh\nexec "%s/python" "$@"\n' "$VENV_BIN" > "$_wt" 2>/dev/null &&
         chmod +x "$_wt" 2>/dev/null && mv -f "$_wt" "$HOME/.local/bin/$_wn" 2>/dev/null; then :
      else rm -f "$_wt" 2>/dev/null; fi
    done
    # ⚠ 이 셸이 앞서 기억해 둔 `python3` 자리를 버린다 — PATH 에서 기계 파이썬보다 앞선 이 폴더에 감싸개를 세워도
    #   bash 는 처음 찾은 자리(기계 파이썬)를 기억해 그쪽을 계속 부른다. 그러면 같은 실행 안에서 맨 이름 `python3` 가
    #   둘로 갈린다: 새 프로세스 · 해석기가 PATH 로 찾는 자리(`sys.executable` 이 그것을 낸다)는 감싸개(venv)고, 이 셸이
    #   부르는 것은 기억한 기계 파이썬이다. 전역 파이썬 묶음이 감싸개 쪽에 깔리고 같은 판의 재기는 기계 파이썬에 물어,
    #   멀쩡히 깐 도구가 「안 닿는다」로 진다.
    hash -r
  fi
  return 0
}

