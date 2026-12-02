# ── 파일이 그 값을 드나 — `[ "$(cat <파일>)" = <값> ]` 과 같은 답을 프로세스 없이 낸다 ──
#    없거나 못 읽는 파일 · 폴더는 빈 값이다(`cat` 이 지고 아무것도 안 낸다). 꼬리 줄바꿈은 다 떼고 견준다(명령 치환의 규칙).
#    도장(`STAMP` · `GSTAMP`)처럼 작은 파일에 쓴다 — 줄마다 셸이 읽는다.
#    ⚠ CR 을 든 파일은 `cat` 에 묻는다 — 명령 치환이 CR 을 다루는 법이 bash 마다 다르다(Git Bash 는 CR+LF 의 CR 을 걷고 리눅스
#      bash 는 남긴다). 셸이 읽은 글자로 견주면 한쪽에서 답이 갈린다.
file_holds() {  # file_holds <파일> <값> — 0 같다 · 1 다르다
  _fhv=''; _fhl=''
  if [ -f "$1" ] && [ -r "$1" ]; then
    while IFS= read -r _fhl; do _fhv="$_fhv$_fhl
"; done < "$1"
    _fhv="$_fhv$_fhl"
  fi
  case "$_fhv" in *$'\r'*) [ "$(cat "$1" 2>/dev/null)" = "$2" ]; return ;; esac
  while :; do case "$_fhv" in *"
") _fhv="${_fhv%?}" ;; *) break ;; esac; done
  [ "$_fhv" = "$2" ]
}

