"""코드 그래프에서 어느 관계를 부름으로 치나 · 채운 부름에 어떤 표시를 다나 · 줄 번호를 어떻게 읽나를 정해, 그래프를 채우는 쪽과 판을 견주는 쪽과 스킬 code-optimize 가 같은 값을 쓰게 한다.

그래프를 채우는 손(``graph_fill.py``)과 판을 견주는 손(``version_diff.py``)이 함께 쓰고, 다른 스킬(code-optimize 의 ``tree.py``)은
``handout.py`` 가 내준 이름만 싣는다. 값을 고치면 그것을 싣는 쪽을 같은 판에 고친다.
"""

CHECK_RELATION = "check_calls"       # 화면 검사가 페이지 안에서 이름으로 부르거나 갈아 끼운 전역 — 채움이 단다
DOOR_RELATION = "http_calls"         # fetch 의 경로가 닿는 서버의 손 — 채움이 단다
CALL_RELATIONS = ("calls", "indirect_call", CHECK_RELATION, DOOR_RELATION)   # graphify 의 affected 기본 관계 밖의 둘은 graph.sh 가 더해 걷게 한다
CONFIDENCE = "FILLED"                # explain 이 [FILLED] 로 찍는다. graphify 는 다음 갱신에서 이 값을 INFERRED 로 바꾸지만 fill 이 다시 짓는다


def line_no(loc: object) -> int:
    """`L<줄>` 꼴의 자리에서 줄 번호. 꼴이 아니면 0."""
    s = str(loc or "")
    return int(s[1:]) if s[:1] == "L" and s[1:].isdigit() else 0


def top_kind(node: dict) -> int:
    """파일의 맨 위 문장을 싣는 노드인가 — 2 셸의 「<파일 이름> script」 노드(graphify 가 맨 위 문장의 부름을 여기에 단다) · 1 파일 노드
    (이름표가 파일 이름) · 0 아니다. 한 파일에 둘이 다 있으면 2 가 맨 위 문장의 부름을 싣는다."""
    rel = str(node.get("source_file") or "")
    base = rel.rsplit("/", 1)[-1]
    label = node.get("label")
    return 0 if not rel else 2 if label == f"{base} script" else 1 if label == base else 0
