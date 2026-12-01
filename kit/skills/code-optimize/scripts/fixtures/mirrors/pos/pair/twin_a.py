def fold(text: str) -> str:
    """글을 접는다 — twin_b.py 의 같은 몸이라 함께 고친다."""
    return " ".join(text.split()).lower()
