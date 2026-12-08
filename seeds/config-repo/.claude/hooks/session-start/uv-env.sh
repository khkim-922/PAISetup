# ── uv_env <명령…> — uv 가 망을 거치는 자리(저장소 venv · 파이썬 전역 묶음)의 손잡이 셋. pip 이 서는 망에서 uv 도 서게 한다 ──
#    인증서는 OS 저장소를 쓴다 — pip(24.2 뒤)은 그것을 믿는데 uv 는 제 묶음만 믿어, 사내망의 TLS 가로채기에서 uv 만 진다.
#    기다림 · 되풀이는 pip 갈래(`pip-user`)와 같은 값(`PIP_NET_TIMEOUT_S` · `PIP_NET_RETRIES`)이다 — 막힌 망에서 물러나기 전에 무는 값이 그만큼이다.
#    uv 는 `pip.ini` 를 안 읽는다 — 미러를 거기만 둔 PC 는 uv 가 지고 pip 이 받는다.
uv_env() { UV_SYSTEM_CERTS=1 UV_HTTP_TIMEOUT="$PIP_NET_TIMEOUT_S" UV_HTTP_RETRIES="$PIP_NET_RETRIES" "$@"; }

