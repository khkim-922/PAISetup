# 표본 — 점으로 실려 쓰이는 조각: 함수 정의만 들었다. 몸 안 heredoc 의 줄 머리 괄호가 몸의 끝이 아니다.
frag_one() {
  py -c 'print(1)' <<'FRAGEOF'
}
)
FRAGEOF
  return 0
}

frag_two() { echo "$1"; }
