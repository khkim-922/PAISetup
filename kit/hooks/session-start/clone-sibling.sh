# ── 형제 저장소 하나를 받는다 — 머리줄 · clone · 걸린 초 · 실패 줄을 낸다. 늘 0 ──
#    저장소마다 초를 붙인다 — 받는 양이 저장소마다 자리 수가 다르고, 합만 보면 그 차가 망 탓인지 파일 수 탓인지 안 갈린다.
#    진 판도 찍는다(진 데 든 시간도 시간이다). 당김 문에 세우는 일(`gate_fresh_clone`)은 부르는 쪽이 받은 뒤에 한다.
#    받을 자리에 `.git` 없는 폴더가 이미 파일을 들고 있으면 clone 은 「이미 있다」로 진다 — 그 자리에서 저장소로 세운다
#    (`adopt_sibling`). 사람이 먼저 만들어 파일을 둔 폴더라 치우지 않는다.
clone_sibling() {  # clone_sibling <이름> <뿌리> <주소 틀 — `<이름>` 자리에 이름이 선다>
  _cst0=$SECONDS
  if [ -e "$2/$1/.git" ]; then   # 이미 저장소다 — 연결된 작업 트리(`.git` 이 파일)도 사람이 쥔 자리라 받지도 입양하지도 않는다
    echo "$PROJECT_NAME: $1 — 이미 저장소다 — 안 받는다 ($2)"
    return 0
  fi
  _csu="$(printf '%s' "$3" | sed "s|<이름>|$1|g")"
  if [ -d "$2/$1" ] && [ -n "$(ls -A "$2/$1" 2>/dev/null)" ]; then
    echo "$PROJECT_NAME: $1 — 파일이 든 폴더라 그 자리에서 저장소로 세운다 ($2)"
    adopt_sibling "$2/$1" "$_csu"
  else
    echo "$PROJECT_NAME: $1 — clone ($2)"
    git clone "$_csu" "$2/$1" ||
      echo "$PROJECT_NAME: ⚠ $1 clone 실패 — 주소 · 계정 · 망을 본다"
  fi
  printf '  · %s clone — %s초\n' "$1" "$((SECONDS - _cst0))"
  return 0
}

