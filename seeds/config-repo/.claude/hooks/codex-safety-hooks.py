r"""Codex 안전 훅 — apply_patch 가 고친 PowerShell 파일에 BOM 을 찍는다.

    python -X utf8 codex-safety-hooks.py utf8-bom   < PostToolUse 입력  (matcher apply_patch)

**입력 꼴.** Codex 는 apply_patch 의 내용을 `*** Begin Patch` 로 여는 패치 글로 `tool_input.command` 에 넘긴다(Codex 문서
「Hooks」 <https://developers.openai.com/codex/hooks>: "Bash and apply_patch use tool_input.command"). 다른 칸은 Codex 가
안 실어 읽지 않는다. agy · Copilot 어댑터도 이 파일의 패치 경로 읽기와 BOM 찍기를 부른다.

**BOM 보정.** Windows PowerShell 5.1 은 BOM 없는 스크립트를 시스템 ANSI 코드페이지로 읽어 한글이 깨진다. 패치 글의
`*** Add File:` · `*** Update File:` · `*** Move to:` 줄에서 경로를 집어, 상대 경로는 입력의 `cwd` 기준으로 풀고
PowerShell 파일이면 BOM 을 붙인다.
"""

import argparse
import json
import os
import re
import sys


POWERSHELL_EXT = ('.ps1', '.psm1', '.psd1')
UTF16_BOMS = (b'\xff\xfe', b'\xfe\xff')   # 이 머리가 선 파일에는 UTF-8 BOM 을 안 붙인다(`add_bom`)


def command_text(data):
    tool_input = data.get('tool_input') if isinstance(data.get('tool_input'), dict) else {}
    return str(tool_input.get('command') or '')


def patch_paths(text):
    for line in text.splitlines():
        # 이름을 바꾸며 고친 파일은 `*** Move to:` 줄의 새 이름에 있다
        m = re.match(r'^\*{3} (?:Add File|Update File|Move to):\s*(.+?)\s*$', line)
        if m:
            yield m.group(1)


def add_bom(path, cwd):
    """PowerShell 파일이면 UTF-8 BOM 을 앞에 붙인다 — 이미 있거나 다른 파일이면 그대로. agy · Copilot 어댑터도 부른다.
    ⚠ UTF-16 BOM(FF FE · FE FF)이 선 파일도 그대로다 — 그 앞에 UTF-8 BOM 을 붙이면 PowerShell 5.1 이 깨진 글로 읽는다
      (Claude 쪽 BOM 훅 `utf8-bom.sh` 와 같은 판정이다)."""
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    path = os.path.normpath(path)
    if not path.lower().endswith(POWERSHELL_EXT) or not os.path.isfile(path):
        return
    try:
        with open(path, 'rb') as f:
            body = f.read()
        if not body.startswith((b'\xef\xbb\xbf',) + UTF16_BOMS):
            part = path + '.codex-bom-part'
            with open(part, 'wb') as f:
                f.write(b'\xef\xbb\xbf' + body)
            os.replace(part, path)
    except OSError:
        return


def utf8_bom(data):
    cwd = str(data.get('cwd') or os.getcwd())
    for raw in patch_paths(command_text(data)):
        add_bom(raw, cwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('utf8-bom',))
    ap.parse_args()
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    utf8_bom(data)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
