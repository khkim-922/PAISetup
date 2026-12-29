"""짝 검사 — 프록시의 끝 assistant 떼기가 실제 요청 길에서 도나, 사내망 밖에서 잰다.

가짜 게이트웨이(`mock_gateway.py` · prefill 에 400 을 낸다)를 루프백에 세우고 그 앞에
프록시를 세운 뒤, assistant 로 끝나는 본문 하나를 **직결**과 **프록시 너머**로 보낸다.
직결 400 · 프록시 200 · 프록시 계수 `trimmed_prefills` 1 이 다 서야 초록이다 — 짧은 답이 오나가
아니라 **떼기가 그 400 을 없앴나**를 잰다. 실물 게이트웨이는 지금 prefill 을 받는다 — 그래서 이 검사가 재는
것은 게이트웨이가 아니라 떼기다. 떼기를 두는 까닭은 프록시 README 의 「`/v1/messages`」 칸이 든다.

    python -X utf8 pair_check.py        # 프록시는 임시 폴더의 사본으로, 가짜 게이트웨이와 함께 빈 포트를 골라 잠깐 쓴다 — 깔린 프록시(18901)와
                                        # 이 폴더 곁의 proxy.log · opus5_proxy.pid 는 안 건드린다
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import proxy_rig
from proxy_rig import free_port

HERE = Path(__file__).resolve().parent


def _post(url: str, body: dict) -> int:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"content-type": "application/json",
                 "Authorization": "Bearer " + "x" * 36,       # 가짜는 길이만 본다
                 "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except OSError as err:
        raise SystemExit(f"{url} 에 닿지 못했다 — {err}") from err


def _wait_port(port: int) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return
        except OSError:
            time.sleep(0.05)
    raise SystemExit(f"가짜 게이트웨이가 {port} 에 안 떴다")


def _wait_health(port: int, pid: int | None = None) -> dict:
    for _ in range(50):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as resp:
                data = json.load(resp)
                if pid is None or data.get("pid") == pid:
                    return data
        except OSError:
            pass
        time.sleep(0.1)
    raise SystemExit(f"프록시가 {port} 에 안 떴다 — 포트가 잡혀 있나 본다")


def run_pair() -> tuple[int, int, object]:
    """가짜 게이트웨이와 그 앞의 프록시를 세워 prefill 로 끝나는 본문을 보낸다 — (직결 상태, 프록시 너머 상태, 프록시가 뗀 수)."""
    mock_port = free_port()
    proxy_port = free_port()
    env = dict(os.environ, PGPT_PROXY_UPSTREAM=f"http://127.0.0.1:{mock_port}",
               PGPT_PROXY_PORT=str(proxy_port), PYTHONUTF8="1")
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    work = proxy_rig.proxy_copy("pgpt-pair-check-")
    mock = subprocess.Popen([proxy_rig.PYTHON, str(HERE / "mock_gateway.py"), str(mock_port)], **quiet)
    proxy = subprocess.Popen([proxy_rig.PYTHON, str(work / proxy_rig.PROXY_FILE)], env=env, **quiet)
    try:
        _wait_port(mock_port)
        _wait_health(proxy_port, proxy.pid)
        body = {"model": "claude-opus-5", "max_tokens": 16, "temperature": 0.2,
                "messages": [{"role": "user", "content": "hi"},
                             {"role": "assistant", "content": "prefill"}]}
        direct = _post(f"http://127.0.0.1:{mock_port}/gpgpta01-gpt/v1/messages", body)
        via = _post(f"http://127.0.0.1:{proxy_port}/gpgpta01-gpt/v1/messages", body)
        trimmed = _wait_health(proxy_port, proxy.pid).get("trimmed_prefills")
    finally:
        proxy.terminate()
        mock.terminate()
        proxy.wait(timeout=5)
        shutil.rmtree(work, ignore_errors=True)       # 프록시가 제 곁에 남긴 proxy.log · opus5_proxy.pid 째
    return direct, via, trimmed


def main() -> int:
    direct, via, trimmed = run_pair()
    verdict = proxy_rig.Verdict()
    verdict.check("직결은 400", direct == 400, direct)
    verdict.check("프록시 너머는 200", via == 200, via)
    verdict.check("프록시가 prefill 을 1번 뗐다", trimmed == 1, trimmed)
    good = 3 - verdict.failures
    print(f"짝 검사: {good}/3 — {'OK' if not verdict.failures else 'FAIL'} "
          f"(직결 {direct} · 프록시 {via} · trimmed_prefills {trimmed})")
    return 1 if verdict.failures else 0


if __name__ == "__main__":
    sys.exit(main())
