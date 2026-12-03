"""표본 — twin_py_a.py 와 같은 몸을 든다."""


def summarize(rows: list[dict]) -> dict:
    total, kinds, worst = 0, {}, None
    for row in rows:
        total += row["count"]
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + row["count"]
        if worst is None or row["count"] > worst["count"]:
            worst = row
    share = {k: round(v / total, 3) for k, v in kinds.items()} if total else {}
    return {"total": total, "share": share, "worst": worst}
