"""메일함 스캔 · 정리 스킬이 메일 명령과 똑같이 써야 하는 값을 든다 — 요약이 보이는 묶음의 수, 제목 앞 [말머리]를 무엇으로 치고 몇 통부터 묶음으로 세나, 자리 낱말, 옮기기 · 휴지통 · 규칙 명령의 이름이 여기 있다. 원본만 고친다 —
게이트(`regen`)가 mailbox-scan · mailbox-tidy 에 바이트째 베낀다. 표준 라이브러리 밖은 안 싣는다.

비서 스킬은 회사 손의 코드를 싣지 않고 명령으로만 부른다 — 그래서 이 파일은 게이트(`regen`)가 비서 폴더에 바이트째 베낀다. 원본만 고친다.
표준 라이브러리 밖은 안 싣는다(베낀 자리에서도 그대로 서게).
"""

from __future__ import annotations

import re

# 답(`--json`)이 메일이 선 자리를 대는 낱말 — 받은편지함 · 쓰는 사람의 폴더 · 보낸편지함 · 임시보관함
PLACE_INBOX, PLACE_FOLDER, PLACE_SENT, PLACE_DRAFTS = "inbox", "folder", "sent", "drafts"
FOLDER_SEPARATOR = "\\"           # 폴더 경로(폴더 제목)의 부모 · 자식 가름

# 요약(`summary`)의 자 — 같은 수를 내야 하는 쪽(스캔의 읽는 명령)이 이 값으로 센다
SUMMARY_TOP = 30                  # 요약(summary)이 보이는 묶음의 수 — 나머지는 한 줄로 접는다
HEAD_MIN = 2                      # 제목 말머리를 묶음으로 치는 가장 적은 통 수
# 제목 머리의 대괄호 말머리 — 앞의 답장 · 전달 머리(RE: · FW: · 회신: · 전달:)는 건너뛴다
SUBJECT_HEAD = re.compile(r"\s*(?:(?:RE|FW|FWD|회신|전달)\s*:\s*)*(\[[^\[\]]{1,30}\])", re.IGNORECASE)

# 명령마다 붙여 사람의 줄 대신 답 한 덩이를 받는 깃발
JSON_FLAG = "--json"
# 바꾸기 짝 — 미리 보기 · 실행 명령의 이름 틀과, 비서가 짓는 짝의 이름 · 깃발. 실행은 미리 보기와 같은 인자에 확인 열쇠를 더한다
PREVIEW_COMMAND, APPLY_COMMAND = "preview-{pair}", "apply-{pair}"
CONFIRM_FLAG = "--confirm"
PAIR_MOVE, PAIR_TRASH, PAIR_RESTORE, PAIR_FOLDER, PAIR_RULE = "move", "trash", "restore", "folder", "rule"
MOVE_TO_FLAG, MOVE_INBOX_FLAG = "--to", "--inbox"                    # 옮기기 — 받을 폴더 경로 · 받은편지함으로
FOLDER_CREATE_FLAG, FOLDER_PARENT_FLAG = "--create", "--parent"      # 폴더 만들기 — 이름 · 부모 경로
DELETE_FLAG = "--delete"                                             # 폴더 지우기(경로) · 규칙 지우기(규칙 번호)
