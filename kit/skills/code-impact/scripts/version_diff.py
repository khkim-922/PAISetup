"""graphify 판을 올리기 전에 묶은 판과 새 판이 같은 나무에서 지은 그래프를 견줘, 새 판이 잃은 부름의 수와 견본을 대고 새로 선 부름은 수만 댄다.

부르는 꼴: python -X utf8 -I version_diff.py <묶은 판 graph.json> <새 판 graph.json> <묶은 판> <새 판>
내는 것:   잃은 부름 · 새로 선 부름의 수와 잃은 것의 견본. 종료 0 잃은 부름 없음 · 1 잃은 부름 있음 · 2 못 읽었다
견주는 자리: 부름(`calls` · `indirect_call`)만 — 노드 id 는 판마다 달라질 수 있어 「부르는 쪽 이름 · 파일 → 불리는 쪽 이름 · 파일」로 맞춘다.
새로 선 부름은 나아진 것일 수도 지어낸 것일 수도 있어 수만 대고 가르지 않는다 — 판단은 사람 몫이다.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I 로 돌면 이 폴더가 sys.path 에 없다 — 곁의 graph_shape 를 싣는다

from graph_shape import CALL_RELATIONS  # noqa: E402

SAMPLE = 15  # 잃은 부름을 이름까지 보이는 수


def call_edges(path: str) -> set:
    graph = json.load(open(path, encoding="utf-8"))
    nodes = {n["id"]: (n.get("label") or n["id"], (n.get("source_file") or "").replace("\\", "/")) for n in graph["nodes"]}
    edges = set()
    for e in graph.get("links") or graph.get("edges") or []:
        if e.get("relation") in CALL_RELATIONS and e["source"] in nodes and e["target"] in nodes:
            edges.add((*nodes[e["source"]], *nodes[e["target"]]))
    return edges


def main() -> int:
    old_path, new_path, old_v, new_v = sys.argv[1:5]
    try:
        old, new = call_edges(old_path), call_edges(new_path)
    except (OSError, ValueError, KeyError) as err:
        print(f"그래프를 못 읽었다 — {err}")
        return 2
    lost, gained = sorted(old - new), new - old
    print(f"부름 간선 — {old_v} {len(old)} · {new_v} {len(new)} · 잃은 것 {len(lost)} · 새로 선 것 {len(gained)}")
    for src, sfile, dst, dfile in lost[:SAMPLE]:
        print(f"  잃음  {sfile} {src}  →  {dfile} {dst}")
    if len(lost) > SAMPLE:
        print(f"  … 그 밖 {len(lost) - SAMPLE}")
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
