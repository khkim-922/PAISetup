# ── git 이 진 까닭 한 줄 — 삼키지 않는다 ──
#    진본은 여기 한 자리고, 배경 일의 실패 알림(`bg_fail_report` — 당김 · main 맞추기)과 설치 걸음의 「로컬 main」 칸이 같이 쓴다.
#    끝줄이 아니라 첫 `fatal:`/`error:` 줄이다 — 로컬 작업 트리 갈래는 끝줄이 `Aborting` 이라, 끝줄을 집으면 사유가 있는데
#    층이 안 갈린다. 층이 갈리는 것이 요점이다 — 아래가 여기서 나뉘고, 손대는 자리가 서로 다르다:
#     `could not read Username`  자격증명 — GCM 이 사람을 부르려는데 훅엔 부를 사람이 없다
#     `unable to access …`       망·게이트
#     `Your local changes …`     로컬 수정 · 줄끝(`core.autocrlf`)
#     `Not possible to fast-forward`  로컬이 원격과 갈라졌다
#     `! [rejected] … (non-fast-forward)`  fetch 가 로컬 갈래를 못 옮겼다 — 갈라졌다
#    `fatal:`/`error:` 줄이 없으면 끝줄이 아니라 첫 거절 줄(`! [rejected]`)이다 — fetch 의 거절은 갱신 표의 한 줄로 나오고,
#    그 뒤에 `* [new tag] …` 같은 줄이 붙을 수 있어 끝줄은 사유가 아니다.
git_why() {   # git_why <붙잡은 stderr> — 층이 갈리는 한 줄
  _w="$({ printf '%s\n' "$1" | grep -m1 -E '^(fatal|error):' ||
          printf '%s\n' "$1" | grep -m1 -E '^[[:space:]]*! \[rejected\]' ||
          printf '%s\n' "$1" | grep -v '^[[:space:]]*$' | tail -1; } 2>/dev/null | cut -c1-160)"
  printf '%s' "${_w:-사유가 안 나왔다}"
}

