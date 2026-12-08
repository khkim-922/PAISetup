"""프록시의 순수 함수 검사 — 본문을 고치는 손 · 모델 이름 · 웹서치 · 분류기의 보정이 사내망 없이 규칙대로 서나를 단언으로 잰다.

    python -X utf8 posco/pgpt-proxy/Test-ProxyFunctions.py

프록시를 띄우지 않고 함수만 부른다 — 같은 규칙을 HTTP 너머로 재는 시험(`Test-ProxyModelMap` · `Test-ProxyWebSearch` ·
`Test-ProxyImages` · `Test-ProxyStreaming`)이 따로 있어 겹치는 단언도 있다. 단언이 어긋나면 AssertionError 로 선다.
층: 쓰는 사람의 계약(고치는 쪽이 손으로 돌린다). 걷는 조건: 단언마다 그 규칙을 재는 HTTP 시험이 생기면 그 단언을 걷는다.
"""
from __future__ import annotations

import io
import json
import time

import proxy_rig

proxy = proxy_rig.load_proxy()


def sse_error_message(chunk: bytes) -> str | None:
    """SSE 프레임 하나를 통째로 보고 게이트웨이의 오류 글을 낸다 — 실제 스트림은 읽기를 가로질러 `SseObserver` 하나를 쓴다."""
    observer = proxy.SseObserver()
    observer.feed(chunk)
    return observer.error


def check_think_tag() -> None:
    # 분류기 생각 태그: 지시 블록만 바꾸고 대화 기록 블록은 그대로, 답은 원래 이름으로 되돌린다
    order = "Use <thinking> first, then respond with <severity>N</severity>."
    talk = "user said <thinking>x</thinking>"
    asked = {"messages": [{"role": "user", "content": [{"type": "text", "text": talk}, {"type": "text", "text": order}]}]}
    assert proxy.alias_classifier_think_tag(asked) == f"think_tag={proxy.CLASSIFIER_THINK_ALIAS}"
    assert asked["messages"][0]["content"][0]["text"] == talk
    assert asked["messages"][0]["content"][1]["text"] == order.replace("thinking", proxy.CLASSIFIER_THINK_ALIAS)
    plain = {"messages": [{"role": "user", "content": "hello"}]}
    assert proxy.alias_classifier_think_tag(plain) == "" and plain["messages"][0]["content"] == "hello"
    answer = json.dumps({"content": [{"type": "text", "text": f"<{proxy.CLASSIFIER_THINK_ALIAS}>ok</{proxy.CLASSIFIER_THINK_ALIAS}>\n"
                                                              "<severity>8</severity>"}], "stop_reason": "end_turn"}).encode()
    restored = json.loads(proxy.restore_classifier_think_tag(answer))["content"][0]["text"]
    assert restored == "<thinking>ok</thinking>\n<severity>8</severity>"
    assert proxy.restore_classifier_think_tag(b"not json") == b"not json"
    a, c = f"<{proxy.CLASSIFIER_THINK_ALIAS}>", f"</{proxy.CLASSIFIER_THINK_ALIAS}>"
    quoted = json.dumps({"content": [{"type": "text", "text": f"{a}saw {a}x{c} in log{c}<severity>3</severity>"}]}).encode()
    assert json.loads(proxy.restore_classifier_think_tag(quoted))["content"][0]["text"] == \
        f"<thinking>saw {a}x{c} in log</thinking><severity>3</severity>"
    broken = ('{"content":[{"type":"text","text":"' + a + '\\ud83d' + c + '<severity>1</severity>"}]}').encode()
    assert proxy.restore_classifier_think_tag(broken) == broken


def check_classifier_floor() -> None:
    # 분류기 1단계 바닥: 작은 비스트리밍 상한만 올리고, 2단계 · 스트림 · 이미 큰 값은 그대로
    s1 = {"max_tokens": 64}
    assert proxy.raise_classifier_floor(s1) == f"max_tokens_floor={proxy.CLASSIFIER_S1_MIN_TOKENS}" and s1["max_tokens"] == proxy.CLASSIFIER_S1_MIN_TOKENS
    for untouched in ({"max_tokens": 8192}, {"max_tokens": 64, "stream": True}, {}):
        before = dict(untouched)
        assert proxy.raise_classifier_floor(untouched) == "" and untouched == before


def check_classifier_tail() -> None:
    # 분류기 답의 끝: 글은 끝에서 자르고, 빈 답은 블록 꼴로, JSON 이 아니면 빈 글자로
    long_answer = json.dumps({"content": [{"type": "text", "text": "x" * 500 + "<severity>2</severity>"}]}).encode()
    got = proxy.classifier_answer_tail(long_answer)
    assert got.startswith("severity_tags=1 chars=522 tail=")
    assert json.loads(got.split("tail=", 1)[1]).endswith("<severity>2</severity>")
    assert len(json.loads(got.split("tail=", 1)[1])) == proxy.CLASSIFIER_TAIL_CHARS
    assert proxy.classifier_answer_tail(b'{"content": []}') == "tail=[]"
    assert proxy.classifier_answer_tail(b'{"content": [{"type": "thinking", "thinking": "..."}]}') == 'tail=["thinking"]'
    assert proxy.classifier_answer_tail(b"not json") == ""


def pdf_block() -> dict:
    """tool_result 에 실려 오는 PDF 블록 — 판정마다 새로 짓는다(고치는 손이 제자리에서 바꾼다)."""
    return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": "JVBERi0xLjQ="}}


def png_block() -> dict:
    """tool_result 에 실려 오는 그림 블록 — 판정마다 새로 짓는다."""
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0KGgo="}}


def params_payload() -> dict:
    """떼일 파라미터 · 이어 붙일 user 턴 · prefill · 빈 도구 설명이 함께 든 본문."""
    return {
        "temperature": 0.2,
        "top_p": 0.9,
        "messages": [
            {"role": "assistant", "content": "old"},
            {"role": "user", "content": "question"},
            {"role": "user", "content": "more"},
            {"role": "assistant", "content": "prefill"},
        ],
        "tools": [{"name": "Read", "description": ""}],
    }


def check_sanitize_params() -> None:
    # sanitize: 파라미터 제거·병합·prefill 제거. 도구 description 은 건드리지 않는다.
    result = proxy.sanitize_payload(params_payload())
    assert "temperature" not in result and "top_p" not in result
    assert len(result["messages"]) == 1
    assert result["messages"][0]["role"] == "user"
    assert len(result["messages"][0]["content"]) == 2
    assert result["tools"][0]["description"] == ""  # sanitize 는 도구를 안 만진다


def check_orphan_tool_result() -> None:
    # 짝 없는 tool_result: 앞 assistant 턴(그 짝의 tool_use)을 떼면 첫 user 턴에 tool_result 가 남지 않는다 — 남으면
    # Bedrock 이 400(Expected toolResult blocks at messages.0)으로 거절하고 그 대화는 못 선다.
    # 층은 쓰는 사람의 계약이고, 프록시가 앞 assistant 턴을 떼지 않게 되거나 게이트웨이가 짝 없는 결과를 받으면 걷는다
    payload = {"messages": [
        {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_a", "name": "Read", "input": {}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_a", "content": "body"},
                                     {"type": "text", "text": "next"}]},
    ]}
    first = proxy.sanitize_payload(payload)["messages"][0]["content"]
    assert not any(block.get("type") == "tool_result" for block in first), first


def check_hoist_images() -> None:
    # 그림 끌어내기: 그림만 이름표와 함께 나가고 PDF 는 tool_result 안에 바이트 그대로 남는다
    doc, img = pdf_block(), png_block()
    doc_sent = json.dumps(doc)
    turn = [{"type": "tool_result", "tool_use_id": "toolu_h", "content": [doc, img]}]
    assert proxy._hoist_tool_images(turn) == 1
    kept = turn[0]["content"]
    assert len(kept) == 2 and json.dumps(kept[0]) == doc_sent
    assert kept[1]["type"] == "text" and kept[1]["text"].startswith("[image ")
    assert not any("document" in str(item.get("text", "")) for item in kept)
    assert [b["type"] for b in turn] == ["tool_result", "text", "image"] and turn[2] == img
    assert "toolu_h" in turn[1]["text"]


def check_document_notes() -> None:
    # PDF 안내 글: tool_result 안 · user 턴 바로 · 글 원본 셋을 글로 바꾸고 cache_control 은 제자리에 둔다. 그 뒤 그림만 옮긴다
    doc, img = pdf_block(), png_block()
    turn = [{"type": "tool_result", "tool_use_id": "toolu_h", "content": [doc, img]},
            {**doc, "cache_control": {"type": "ephemeral"}},
            {"type": "document", "title": "memo", "source": {"type": "text", "media_type": "text/plain", "data": "본문"}}]
    assert proxy._note_documents(turn) == 3
    assert turn[0]["content"][0] == {"type": "text", "text": proxy._DOCUMENT_NOTE_TEXT}
    assert "pages" in proxy._DOCUMENT_NOTE_TEXT and "drm-office-read" in proxy._DOCUMENT_NOTE_TEXT
    assert turn[1] == {"type": "text", "text": proxy._DOCUMENT_NOTE_TEXT, "cache_control": {"type": "ephemeral"}}
    assert turn[2] == {"type": "text", "text": "[document: memo]\n본문"}
    assert proxy._hoist_tool_images(turn) == 1
    assert [b["type"] for b in turn] == ["tool_result", "text", "image", "text", "text"] and turn[2] == img
    assert proxy._note_documents(turn) == 0
    noted = proxy.sanitize_payload({"model": "claude-opus-5", "messages": [{"role": "user", "content": [doc]}]})
    assert noted["messages"][0]["content"] == [{"type": "text", "text": proxy._DOCUMENT_NOTE_TEXT}]


def check_truncation_note() -> None:
    # 잘린 호출 알림: 인자 오류 두 꼴(글 · 칸 목록)에만 붙고, 다른 오류 · 오류가 아닌 결과 · 도구 결과가 아닌 글은 그대로다.
    # 같은 입력에는 같은 글이 붙는다
    bad_json = f"{proxy.TOOL_INPUT_ERROR_HEAD} Edit was called with input that could not be parsed as JSON.</tool_use_error>"
    no_field = f"{proxy.TOOL_INPUT_ERROR_HEAD} Bash failed due to the following issue:\nThe required parameter `command` is missing</tool_use_error>"

    def cut_turn() -> list:
        return [{"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": bad_json, "cache_control": {"type": "ephemeral"}},
                {"type": "tool_result", "tool_use_id": "t2", "is_error": True, "content": [{"type": "text", "text": no_field}]},
                {"type": "tool_result", "tool_use_id": "t3", "is_error": True, "content": "Exit code 2\ncould not be parsed as JSON"},
                {"type": "tool_result", "tool_use_id": "t4", "content": bad_json},
                {"type": "text", "text": bad_json}]

    turn, again = cut_turn(), cut_turn()
    cap_note = proxy._TRUNCATION_NOTE_TEXT.format(cap=12500)
    assert proxy._note_truncated_calls(turn, 12500) == 2 and proxy._note_truncated_calls(again, 12500) == 2 and turn == again
    assert turn[0]["content"] == f"{bad_json}\n{cap_note}" and turn[0]["cache_control"] == {"type": "ephemeral"}
    assert turn[1]["content"] == [{"type": "text", "text": no_field}, {"type": "text", "text": cap_note}]
    assert turn[2:] == cut_turn()[2:] and "12500" in cap_note


def check_hoisted_cache_marks() -> None:
    # 옮긴 묶음의 캐시 표식: 끝에 표식이 있으면 묶음 앞 tool_result 에 같은 표식을 단다 · 표식이 앞에 있으면 마지막 이름표에 ·
    # 한도(4)가 찼거나 메시지에 표식이 없으면 안 단다 · 마지막이 아닌 user 메시지는 안 본다
    img = png_block()
    mark = {"type": "ephemeral", "ttl": "1h"}
    system = [{"type": "text", "text": "a"}, {"type": "text", "text": "b", "cache_control": mark},
              {"type": "text", "text": "c", "cache_control": mark}]

    def image_turn(tail_mark: bool, on_result: bool = False) -> dict:
        result = {"type": "tool_result", "tool_use_id": "toolu_m", "content": [dict(img), dict(img)]}
        if on_result:
            result["cache_control"] = {"type": "ephemeral"}
        tail = [{"type": "text", "text": "<system-reminder>", **({"cache_control": {"type": "ephemeral"}} if tail_mark else {})}]
        return {"system": [dict(b) for b in system], "messages": [
            {"role": "user", "content": [{"type": "text", "text": "go"}]},
            {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_m", "name": "Read", "input": {}}]},
            {"role": "user", "content": [result, *([] if on_result else tail)]}]}

    marked = proxy.sanitize_payload(image_turn(tail_mark=True))["messages"][-1]["content"]
    assert [b["type"] for b in marked] == ["tool_result", "text", "image", "text", "image", "text"]
    assert marked[0]["cache_control"] == {"type": "ephemeral"} and marked[0]["cache_control"] is not marked[-1]["cache_control"]
    assert sum("cache_control" in b for b in marked) == 2
    marked = proxy.sanitize_payload(image_turn(tail_mark=False, on_result=True))["messages"][-1]["content"]
    assert [i for i, b in enumerate(marked) if "cache_control" in b] == [0, 3] and marked[3]["type"] == "text"
    assert "cache_control" not in proxy.sanitize_payload(image_turn(tail_mark=False))["messages"][-1]["content"][0]
    full = image_turn(tail_mark=True)
    full["tools"] = [{"name": "Read", "cache_control": mark}]
    assert "cache_control" not in proxy.sanitize_payload(full)["messages"][-1]["content"][0]
    older = image_turn(tail_mark=True)
    older["messages"] += [{"role": "assistant", "content": [{"type": "text", "text": "ok"}]},
                          {"role": "user", "content": [{"type": "text", "text": "next", "cache_control": mark}]}]
    assert "cache_control" not in proxy.sanitize_payload(older)["messages"][2]["content"][0]


def check_usage_diagnostics() -> None:
    # 사용량 칸: 게이트웨이 꼴(message_start 0 · message_delta 실제 값)과 직결 꼴(message_start 실제 값)을 다 잡는다.
    # 생성 글은 안 남긴다
    gateway_like = proxy.SseObserver("anthropic")
    gateway_like.feed(b'event: message_start\ndata: {"type":"message_start","message":{"usage":{"input_tokens":0,'
                      b'"cache_read_input_tokens":0,"cache_creation_input_tokens":0,"output_tokens":0}}}\n\n'
                      b'event: message_delta\ndata: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":'
                      b'{"input_tokens":12,"cache_read_input_tokens":3400,"cache_creation_input_tokens":56,"output_tokens":7}}\n\n')
    assert gateway_like.diagnostics(0.0).endswith("in=12 cache_read=3400 cache_write=56")
    direct = proxy.SseObserver("anthropic")
    direct.feed(b'data: {"type":"message_start","message":{"usage":{"input_tokens":9,"cache_read_input_tokens":800,'
                b'"cache_creation_input_tokens":100,"output_tokens":1}}}\n\n')
    assert direct.diagnostics(0.0).endswith("in=9 cache_read=800 cache_write=100")
    assert proxy.usage_text(proxy._json_usage(b'{"usage":{"input_tokens":5}}')) == "in=5 cache_read=unknown cache_write=unknown"
    assert "in=" not in proxy.SseObserver("responses").diagnostics(0.0)
    # Responses 진단: 글 첫 조각(문자열 delta)과 response.completed 의 출력 토큰을 집는다. 글은 안 남긴다
    responses = proxy.SseObserver("responses")
    responses.feed(b'event: response.created\ndata: {"type":"response.created","response":{"usage":null}}\n\n'
                   b'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"QZXV"}\n\n'
                   b'event: response.completed\ndata: {"type":"response.completed","response":{"usage":'
                   b'{"input_tokens":20,"output_tokens":5}}}\n\n')
    seen = responses.diagnostics(time.monotonic() - 1.0)
    assert "first_text=none" not in seen and "output_tokens=5" in seen and "QZXV" not in seen, seen


def check_tool_description_patch() -> None:
    # patch: Claude Messages 의 최상위 tools 보정 (sanitize 이후 단일 소유자)
    result = proxy.sanitize_payload(params_payload())
    assert proxy.patch_tool_descriptions(result) == 1
    assert result["tools"][0]["description"] == "Read tool"

    # 대화 데이터는 절대 변조하지 않는다 — tool_use input 안의 "tools" 리스트
    conversation = {
        "model": "claude-opus-5",
        "messages": [{"role": "assistant", "content": [{
            "type": "tool_use", "name": "write_config",
            "input": {"tools": [{"name": "x"}]},
        }]}],
        "tools": [],
    }
    assert proxy.patch_tool_descriptions(conversation) == 0
    assert "description" not in conversation["messages"][0]["content"][0]["input"]["tools"][0]


def check_dash_model_ids() -> None:
    # 대시로 온 Claude 소수 판 ID 를 점 표기로 되살린다.
    claude_alias = {"model": "claude-opus-4-6"}
    assert proxy.normalize_claude_model_id(claude_alias, "/gpgpta01-gpt/v1/messages")
    assert claude_alias["model"] == "claude-opus-4.6"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-4-5") == "claude-sonnet-4.5"
    assert proxy.normalize_pgpt_claude_model("claude-opus-4.6") == "claude-opus-4.6"
    assert proxy.normalize_pgpt_claude_model("claude-opus-5") == "claude-opus-5"
    assert proxy.normalize_pgpt_claude_model("claude-fable-5-1") == "claude-fable-5.1"
    assert proxy.normalize_pgpt_claude_model("claude-fable-5.1") == "claude-fable-5.1"
    assert proxy.normalize_pgpt_claude_model("claude-newfamily-7-2") == "claude-newfamily-7.2"
    assert proxy.normalize_pgpt_claude_model("claude-3-5-sonnet-20241022") == "claude-3-5-sonnet-20241022"
    assert proxy.normalize_pgpt_claude_model("gpt-5.6-sol") == "gpt-5.6-sol"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5") == proxy.CLAUDE_SONNET5_SUBSTITUTE
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-20260219") == proxy.CLAUDE_SONNET5_SUBSTITUTE
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-5") == proxy.CLAUDE_SONNET_SUBSTITUTE  # 판 박힌 /model 줄은 분류기 대체가 아니다
    assert proxy.normalize_claude_model_id({"model": "claude-opus-5"}, "/gpgpta01-gpt/v1/messages") is False


def check_auth_header() -> None:
    # Hermes anthropic_messages: x-api-key → Bearer 보강 (원래 헤더 유지)
    headers = proxy.normalize_anthropic_auth({"x-api-key": "pgpt-tok", "Content-Type": "application/json"})
    assert headers["Authorization"] == "Bearer pgpt-tok"
    assert headers["x-api-key"] == "pgpt-tok"
    headers = proxy.normalize_anthropic_auth({"Authorization": "Bearer REAL", "x-api-key": "sk-ant-personal"})
    assert headers["Authorization"] == "Bearer REAL"
    assert "x-api-key" not in headers  # 개인 키가 게이트웨이로 새지 않는다
    assert proxy.normalize_anthropic_auth({"Content-Type": "application/json"}) == {
        "Content-Type": "application/json"
    }


def check_surrogates() -> None:
    # 짝 없는 surrogate 는 UTF-8 로 못 쓴다 — \uXXXX 로 되돌려 보낸다(예외로 연결이 끊기지 않게)
    lone = json.loads('{"t":"a\\ud83d b"}')
    assert proxy._json_bytes(lone) == b'{"t":"a\\ud83d b"}'
    assert proxy._json_bytes({"t": "한글"}) == '{"t":"한글"}'.encode("utf-8")


def check_haiku_substitution() -> None:
    # 하이쿠 대체 — 게이트웨이에 없는 이름은 규칙으로 잡고, 나머지 대시→점 변환은 그대로다
    for haiku in ("claude-haiku-4-5", "claude-haiku-4-5-20251001", "claude-3-5-haiku-latest", "Claude-Haiku-4.5"):
        assert proxy.normalize_pgpt_claude_model(haiku) == proxy.CLAUDE_HAIKU_SUBSTITUTE, haiku
    assert proxy.normalize_pgpt_claude_model("claude-opus-4-7") == "claude-opus-4.7"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-4.6") == "claude-sonnet-4.6"
    haiku_payload = {"model": "claude-haiku-4-5-20251001", "messages": []}
    assert proxy.normalize_claude_model_id(haiku_payload, "/gpgpta01-gpt/v1/messages") is True
    assert haiku_payload["model"] == proxy.CLAUDE_HAIKU_SUBSTITUTE


def check_sse_error_frame() -> None:
    # SSE 오류 프레임 — 게이트웨이가 180초 시한에 끊을 때 남기는 마지막 조각을 읽는다
    frame = (b'event: error\r\ndata: {"type":"error","error":{"type":"api_error","message":'
             b'"HTTP request execution did not complete before the specified timeout configuration: 180000 millis"}}\r\n\r\n')
    assert (sse_error_message(frame) or "").endswith("180000 millis")
    assert sse_error_message(b'data: {"type":"content_block_delta","delta":{"text":"error"}}\n\n') is None


def check_substitution_vs_spelling() -> None:
    # 표기 고침과 다른 모델로 바꾼 것을 가른다
    assert proxy.is_model_substitution("claude-opus-4-7", "claude-opus-4.7") is False
    assert proxy.is_model_substitution("claude-sonnet-4-6-20250929", "claude-sonnet-4.6") is False
    assert proxy.is_model_substitution("claude-sonnet-5.5", "claude-sonnet-4.6") is True
    assert proxy.is_model_substitution("claude-haiku-4-5-20251001", "claude-sonnet-4.6") is True


def check_input_cap_off() -> None:
    # 입력 크기에 따른 상한은 기본 꺼짐 — 큰 본문에도 상한이 그대로다
    assert proxy.output_cap(unstream=False, body_bytes=4_000_000) == proxy.output_cap(unstream=False)


def check_execution_cut() -> None:
    # 실행 절단 판정 — 시한 근방(180초 · 300초)만 든다
    assert proxy.at_execution_limit(180.0) is True
    assert proxy.at_execution_limit(179.0) is True   # 측정 오차·앞단 지연을 담는 폭 안
    assert proxy.at_execution_limit(300.0) is True   # 넘겨 도착한 판도 든다
    assert proxy.at_execution_limit(170.0) is False  # 폭 밖의 느린 오류는 절단이 아니다
    assert proxy.at_execution_limit(12.5) is False
    assert "execution_cuts" in proxy.stats()


def check_keepalive() -> None:
    # keepalive — 상류가 interval 보다 오래 침묵하면 주석이 나가고, 조각은 순서대로 그대로 온다
    class _Silent:
        def __init__(self) -> None:
            self.calls = 0

        def read1(self, _size: int) -> bytes:
            self.calls += 1
            if self.calls == 1:
                time.sleep(0.35)
                return b"data: one\n\n"
            if self.calls == 2:
                return b"data: two\n\n"
            return b""

    handler = proxy.ProxyHandler.__new__(proxy.ProxyHandler)
    handler.wfile = io.BytesIO()  # type: ignore[assignment]
    handler._reset_request_state()
    assert list(handler._read_chunks(_Silent(), 0.1)) == [b"data: one\n\n", b"data: two\n\n"]
    assert handler.wfile.getvalue().count(proxy._KEEPALIVE_LINE) >= 2
    handler.wfile = io.BytesIO()  # type: ignore[assignment]
    assert list(handler._read_chunks(_Silent(), 0.0)) == [b"data: one\n\n", b"data: two\n\n"]
    assert handler.wfile.getvalue() == b""
    assert proxy.stats()["keepalives"] >= 2


def check_web_search_fill() -> None:
    # 웹서치 메움 — 알아보기 · 바꾸기 · 짓기. HTTP 갈래는 Test-ProxyWebSearch.py 가 잰다.
    ws_tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": 8, "allowed_domains": ["python.org"]}
    ws_payload = {"model": "claude-opus-5", "tools": [ws_tool],
                  "messages": [{"role": "user", "content": proxy._WEB_SEARCH_PROMPT_HEAD + "python 3.13 release notes"}]}
    assert proxy.web_search_tool(ws_payload) is ws_tool
    assert proxy.web_search_tool({"tools": [{"name": "WebSearch", "input_schema": {}}]}) is None  # 클라이언트 도구는 안 건다
    assert proxy.web_search_query(ws_payload) == "python 3.13 release notes"
    gem = proxy.web_search_gemini_payload("python 3.13 release notes", ws_tool)
    assert gem["tools"] == [{"googleSearch": {}}] and "python.org" in gem["contents"][0]["parts"][0]["text"]
    assert proxy.web_search_headers({"Authorization": "Bearer k1", "anthropic-version": "2023-06-01"}) == {
        "Authorization": "Bearer k1", "Content-Type": "application/json; charset=utf-8", "x-goog-api-key": "k1"}
    grounded = json.dumps({"candidates": [{"content": {"parts": [{"text": "plan", "thought": True}, {"text": "3.14.8"}]},
                                           "groundingMetadata": {"webSearchQueries": ["a", "b"], "groundingChunks": [
                                               {"web": {"uri": "https://r/1", "title": "python.org"}},
                                               {"web": {"uri": "https://r/1", "title": "python.org"}},
                                               {"web": {"uri": "https://r/2", "title": "docs.python.org"}},
                                               {"web": {"uri": "https://r/3", "title": "herodevs.com"}}]}}]}).encode()
    ws_msg = proxy.gemini_grounding_to_anthropic(grounded, "q", "claude-opus-5", ws_tool)
    assert [b["type"] for b in ws_msg["content"]] == ["server_tool_use", "web_search_tool_result", "text"]
    assert [r["url"] for r in ws_msg["content"][1]["content"]] == ["https://r/1", "https://r/2"]  # 겹침 · 남의 도메인 걷음
    assert ws_msg["content"][2]["text"] == "3.14.8"  # 생각 조각은 안 싣는다
    assert ws_msg["content"][1]["tool_use_id"] == ws_msg["content"][0]["id"]
    ws_events = b"".join(proxy.anthropic_message_events(ws_msg))
    assert b'"web_search_tool_result"' in ws_events and b'"https://r/2"' in ws_events


def check_web_search_query() -> None:
    # 질의는 마지막 user 메시지의 CLI 머리 조각만 — 여러 턴 대화 · 머리 없는 요청은 안 메운다
    assert proxy.web_search_query({"messages": [{"role": "user", "content": [
        {"type": "text", "text": "<system-reminder>x</system-reminder>"},
        {"type": "text", "text": proxy._WEB_SEARCH_PROMPT_HEAD + "foo"}]}]}) == "foo"
    assert proxy.web_search_query({"messages": [{"role": "user", "content": "Hello, what is new in python?"},
                                          {"role": "assistant", "content": "..."},
                                          {"role": "user", "content": "thanks, also search rust"}]}) is None


def check_web_search_domains() -> None:
    # 도메인 견주기는 scheme · 경로 · www 를 떼고, 출처는 구글 경유 주소 그대로 싣고 제미나이가 준 제목으로 거른다
    norm_tool = {"allowed_domains": ["https://www.python.org/blog"], "blocked_domains": ["Bad.example"]}
    assert proxy._domain_list(norm_tool, "allowed_domains") == ["python.org"]
    redirect = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/"
    redirected = json.dumps({"candidates": [{"content": {"parts": [{"text": "t"}]}, "groundingMetadata": {"groundingChunks": [
        {"web": {"uri": redirect + "A", "title": "python.org"}},
        {"web": {"uri": redirect + "B", "title": "sub.bad.example"}},
        {"web": {"uri": redirect + "C"}}]}}]}).encode()
    msg = proxy.gemini_grounding_to_anthropic(redirected, "q", "m", {"allowed_domains": ["www.python.org"]})
    assert [r["url"] for r in msg["content"][1]["content"]] == [redirect + "A"]  # 도메인 모르는 C 도 걷는다
    msg = proxy.gemini_grounding_to_anthropic(redirected, "q", "m", {"blocked_domains": ["bad.example"]})
    assert [r["url"] for r in msg["content"][1]["content"]] == [redirect + "A", redirect + "C"]  # 그 아래 도메인까지 막는다
    assert proxy.web_search_error_code(429) == "too_many_requests" and proxy.web_search_error_code(400) == "invalid_input"
    assert proxy.web_search_error_code(503) == "unavailable"
    ws_err = proxy.web_search_error_message("q", "claude-opus-5")
    assert ws_err["content"][1]["content"] == {"type": "web_search_tool_result_error", "error_code": "unavailable"}
    assert proxy.anthropic_message_events(ws_err)
    assert "web_search_filled" in proxy.stats()


# 모델 목록 표본 — 게이트웨이가 지금 내는 꼴 · 새 이름이 더 선 꼴 · 회사에서 잰 목록의 일부
TODAY_MODELS = frozenset({"claude-opus-5", "claude-opus-4.7", "claude-sonnet-4.6", "gpt-5.5"})
LATER_MODELS = TODAY_MODELS | {"claude-sonnet-5", "claude-sonnet-5.5", "claude-haiku-4.5", "claude-fable-5.1"}
MEASURED_MODELS = frozenset({"claude-fable-5-1", "claude-haiku-5.5", "claude-opus-4.8", "claude-opus-5", "claude-opus-5.5",
                             "claude-sonnet-4.6", "claude-sonnet-5.5"})


def check_model_list_today() -> None:
    # 대체는 게이트웨이 목록을 따른다 — 목록이 없으면 고정 규칙 그대로
    assert proxy.normalize_pgpt_claude_model("claude-haiku-4-5-20251001", TODAY_MODELS) == "claude-sonnet-4.6"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5", TODAY_MODELS) == "claude-sonnet-4.6"
    assert proxy.normalize_pgpt_claude_model("claude-fable-5-1", TODAY_MODELS) == "claude-fable-5.1"  # 사람이 고르는 이름은 구하지 않는다
    assert not proxy.needs_model_list("claude-fable-5.1") and proxy.needs_model_list("claude-haiku-4-5")
    assert proxy.normalize_pgpt_claude_model("claude-fable-5-1") == "claude-fable-5.1"
    assert proxy.normalize_pgpt_claude_model("claude-opus-latest", TODAY_MODELS) == "claude-opus-latest"  # 대상이 아니다 — 400 이 보인다
    assert not proxy.needs_model_list("claude-opus-latest")
    assert proxy.normalize_pgpt_claude_model("claude-opus-6", TODAY_MODELS) == "claude-opus-6"  # 대상 아닌 이름은 그대로


def check_model_list_later() -> None:
    # 목록에 새 이름이 서면 그 이름으로 간다
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5", LATER_MODELS) == "claude-sonnet-5"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-5", LATER_MODELS) == "claude-sonnet-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-7", LATER_MODELS) == "claude-sonnet-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-haiku-4-5-20251001", LATER_MODELS) == "claude-haiku-4.5"
    assert proxy.normalize_pgpt_claude_model("claude-haiku-5", LATER_MODELS) == "claude-haiku-4.5"
    assert proxy.normalize_pgpt_claude_model("claude-fable-5-1", LATER_MODELS) == "claude-fable-5.1"


def check_model_list_measured() -> None:
    # 철자는 모델마다 다르다 — 목록에 선 철자를 따르고, 대상 아닌 이름은 목록에 없어도 갈아 보내지 않는다
    assert proxy.needs_model_list("claude-fable-5-1") and proxy.needs_model_list("claude-opus-5-5")
    assert not proxy.needs_model_list("claude-opus-5") and not proxy.needs_model_list("claude-opus-5.5")
    assert proxy.normalize_pgpt_claude_model("claude-fable-5-1", MEASURED_MODELS) == "claude-fable-5-1"
    assert proxy.normalize_pgpt_claude_model("claude-opus-5-5", MEASURED_MODELS) == "claude-opus-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-haiku-5-5", MEASURED_MODELS) == "claude-haiku-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-haiku-4-5-20251001", MEASURED_MODELS) == "claude-haiku-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5", MEASURED_MODELS) == "claude-sonnet-5.5"  # 분류기 이름은 5.5 로
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-20260219", MEASURED_MODELS) == "claude-sonnet-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5-5", MEASURED_MODELS) == "claude-sonnet-5.5"
    assert proxy.normalize_pgpt_claude_model("claude-sonnet-5", MEASURED_MODELS - {"claude-sonnet-5.5"}) == "claude-sonnet-4.6"  # 5.5 가 빠지면 가장 새 소넷
    assert proxy.normalize_pgpt_claude_model("claude-opus-9-9", MEASURED_MODELS) == "claude-opus-9.9"
    assert not proxy.is_model_substitution("claude-fable-5-1", "claude-fable-5-1")


def check_model_echo() -> None:
    # 응답 이름은 답한 모델의 하이픈 꼴로 돌려준다 — 스트림 첫 이벤트 · 비스트리밍 본문 · 다른 이름이면 손 안 댐
    assert proxy._hyphen_claude_name("claude-opus-5.5") == "claude-opus-5-5"
    assert proxy._hyphen_claude_name("claude-opus-5") == "claude-opus-5" and proxy._hyphen_claude_name("gpt-5.6-sol") == "gpt-5.6-sol"
    sse = b'event: message_start\ndata: {"type":"message_start","message":{"id":"m","model":"claude-opus-5.5","usage":{}}}\n\n'
    echoed, hit = proxy.echo_requested_model(sse, "claude-opus-5.5", "claude-opus-5-5")
    assert hit and b'"model":"claude-opus-5-5"' in echoed and b"5.5" not in echoed
    assert proxy.echo_requested_model(b'{"id":"m", "model": "claude-sonnet-5.5"}', "claude-sonnet-5.5", "claude-sonnet-5-5") \
        == (b'{"id":"m", "model":"claude-sonnet-5-5"}', True)
    assert proxy.echo_requested_model(b'{"model":"claude-opus-5"}', "claude-opus-5.5", "claude-opus-5-5") == (b'{"model":"claude-opus-5"}', False)


def check_model_name_parsing() -> None:
    # 이름에서 계열 · 판을 읽고, 손으로 준 대체 표를 읽는다 — 깨진 칸은 버린다
    assert proxy.claude_family_version("claude-3-5-haiku-20241022") == ("haiku", (3, 5))
    assert proxy.parse_model_map(" claude-haiku*=claude-opus-5 ; bad ;x=") == [("claude-haiku*", "claude-opus-5")]


def check_list_key_choice() -> None:
    # 목록을 묻는 열쇠는 Bearer 가 먼저, 없으면 x-api-key
    assert proxy.bearer_token({"Authorization": "Bearer k1", "x-api-key": "k2"}) == "k1"
    assert proxy.bearer_token({"x-api-key": "k2"}) == "k2" and proxy.bearer_token({}) is None


def check_model_list_off() -> None:
    # 목록 조회를 끄면 묻지 않고, 조회 수는 /health 칸에 선다
    assert proxy.GatewayModelList(proxy.UPSTREAM, ttl=0, retry=1, timeout=1).get("k") is None
    assert "model_list_fetches" in proxy.stats()


def main() -> int:
    """보정 함수 단언을 주제마다 차례로 건다 — 어긋나면 AssertionError 로 선다."""
    check_think_tag()
    check_classifier_floor()
    check_classifier_tail()
    check_sanitize_params()
    check_orphan_tool_result()
    check_hoist_images()
    check_document_notes()
    check_truncation_note()
    check_hoisted_cache_marks()
    check_usage_diagnostics()
    check_tool_description_patch()
    check_dash_model_ids()
    check_auth_header()
    check_surrogates()
    check_haiku_substitution()
    check_sse_error_frame()
    check_substitution_vs_spelling()
    check_input_cap_off()
    check_execution_cut()
    check_keepalive()
    check_web_search_fill()
    check_web_search_query()
    check_web_search_domains()
    check_model_list_today()
    check_model_list_later()
    check_model_list_measured()
    check_model_echo()
    check_model_name_parsing()
    check_list_key_choice()
    check_model_list_off()
    print("함수 검사: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
