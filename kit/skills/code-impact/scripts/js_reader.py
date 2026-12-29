"""자바스크립트 파일과 HTML 의 스크립트에서 맨 위 이름 · 함수 · 부르거나 넘긴 이름 · 화면 검사가 페이지 안에서 부른 이름 · fetch 의 경로를 줄 번호째 뽑아낸다(화면 단추의 `onclick="…"` 속성은 안 읽는다) — 그 이름이 어느 함수인지는 `js_calls` 가 고른다. 이름이 그 자리에서 무엇을
가리키나는 읽은 쪽(``js_calls.py``)이 페이지 단위로 고른다.

    uv tool run --from graphifyy==<판> python -I js_reader.py  < {"root": 뿌리, "files": [경로, …]}

graphify 의 환경(``tree_sitter`` · ``tree_sitter_javascript``)에서 돈다 — 파이썬 표준 라이브러리는 자바스크립트를 못 읽는다. 곁 모듈을
싣지 않는다(``-I`` 로 돌아 이 폴더가 sys.path 에 없다). 내는 것은 stdout 의 JSON 한 덩이 {경로: 사실}.

사실 — 파일 하나:
  kind      `script`(고전 스크립트) · `module`(import · export 가 있다 · .mjs) · `html`
  scripts   html 만 — 문서 차례의 스크립트 [["src", 글자, 모듈인가] | ["inline", 번호, 모듈인가]]
  units     스크립트 덩이 — .js 는 하나, html 은 안쪽 `<script>` 마다 하나. 덩이마다:
    module   모듈인가 — 모듈의 맨 위 이름은 그 파일만 본다
    globals  맨 위 이름 [이름, 꼴, 줄, 함수인가] — 꼴은 function · class · var · let · const · import
    funcs    이름 있는 함수 · class [이름, 첫 줄, 끝 줄, 맨 위인가, class 인가]
    refs     안쪽 자리(매개변수 · 지역 이름 · 안쪽 함수)가 묶지 않은 이름의 쓰임 [이름, 줄, 감싼 함수의 첫 줄들(안쪽부터), 꼴, 경로 인자]
             꼴 — call(`f()`) · new(`new C()`) · argument(부름의 인자) · wiring(`x.onY = f`) · table(부름의 인자인 객체의 값 `{k: f}`)
             경로 인자 — 부름의 인자 가운데 경로 글자인 것 {자리: [[경로, 끝까지인가], …]} (없으면 빈 사전)
    page     페이지 안에서 도는 몸(`page.evaluate(() => …)` · `page.evaluate("…")` 따위)이 묶지 않은 이름의 쓰임
             [이름, 줄, 감싼 함수의 첫 줄들, 꼴] — 꼴은 call · new · argument · replace(`window.X = …` · `X = …`) · window-call(`window.X()`)
             · window-replace(`window.X = …`)
    fetch    fetch 를 부른 자리 [[경로, 끝까지인가], …], 메서드(모르면 null), 줄, 감싼 함수의 첫 줄들
    wrappers 매개변수를 고치지 않고 fetch 의 첫 인자로 넘기는 맨 위 함수 [이름, 정의 줄, 매개변수 자리, 메서드]
  error     구문 오류가 난 덩이가 있다
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

import tree_sitter as ts
import tree_sitter_javascript as tsjs

PARSER = ts.Parser(ts.Language(tsjs.language()))
JS_EXTS = (".js", ".mjs", ".cjs")
FUNCS = {"function_declaration", "generator_function_declaration", "function_expression", "function", "generator_function",
         "arrow_function", "method_definition"}
DECLS = {"function_declaration", "generator_function_declaration"}
BLOCKS = {"statement_block", "switch_body", "class_body"}
LOOPS = {"for_statement", "for_in_statement"}
VALUE_FUNCS = FUNCS - {"method_definition"} | {"class"}
# 페이지 안에서 도는 몸을 받는 Playwright 의 손 — 이름 → 몸이 놓이는 인자 자리
PAGE_RUNNERS = {"evaluate": 0, "evaluateHandle": 0, "waitForFunction": 0, "addInitScript": 0, "evaluateAll": 0, "$eval": 1, "$$eval": 1}
GLOBAL_OBJECTS = ("window", "globalThis")
ON_PROPERTY = re.compile(r"^on[a-z]+$")
SCRIPT_TAG = re.compile(r"<script\b(?P<attrs>[^>]*)>(?P<body>.*?)</script\s*>", re.IGNORECASE | re.DOTALL)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
ATTR = re.compile(r"""(?P<k>[\w:-]+)\s*(?:=\s*(?:"(?P<a>[^"]*)"|'(?P<b>[^']*)'|(?P<c>[^\s>]+)))?""")
CLASSIC_TYPES = ("", "text/javascript", "application/javascript", "text/ecmascript", "application/ecmascript")


def text(n: ts.Node | None) -> str:
    return n.text.decode("utf-8", "replace") if n is not None else ""


def kids(n: ts.Node) -> list:
    return [c for c in n.children if c.is_named]


def pattern_names(n: ts.Node | None) -> list:
    """묶는 자리(매개변수 · 선언 이름 · 구조 분해)의 이름들. 기본값(`a = f()`)의 오른쪽은 묶음이 아니다."""
    if n is None:
        return []
    if n.type in ("identifier", "shorthand_property_identifier_pattern"):
        return [text(n)]
    if n.type == "assignment_pattern":
        return pattern_names(n.child_by_field_name("left"))
    if n.type == "pair_pattern":
        return pattern_names(n.child_by_field_name("value"))
    if n.type in ("object_pattern", "array_pattern", "rest_pattern", "formal_parameters"):
        return [x for c in kids(n) for x in pattern_names(c)]
    if n.type in ("required_parameter", "optional_parameter"):
        return pattern_names(n.child_by_field_name("pattern"))
    return []


class Unit:
    """스크립트 덩이 하나의 이름 찾기 — 자리(scope)마다 묶은 이름을 한 번 세고, 쓰인 이름을 안쪽부터 찾는다."""

    def __init__(self, src: bytes, offset: int, module: bool) -> None:
        self.tree = PARSER.parse(src)
        self.root = self.tree.root_node
        self.offset, self.module = offset, module
        self.cache: dict = {}
        self.bodies: set = set()   # 페이지 안에서 도는 몸의 노드 id — 그 안의 이름은 이 파일의 이름 쓰임이 아니다
        self.out = {"module": module, "globals": [], "funcs": [], "refs": [], "page": [], "fetch": [], "wrappers": []}

    def line(self, n: ts.Node) -> int:
        return self.offset + n.start_point[0] + 1

    # --- 자리마다 묶은 이름 ---
    def hoisted(self, body: ts.Node) -> set:
        """함수 · 프로그램 몸이 끌어올려 묶는 이름 — 안쪽 함수로 안 들어가며 모은 var 선언과, 몸 어디의 function 선언."""
        out: set = set()
        stack = list(kids(body))
        while stack:
            n = stack.pop()
            if n.type in FUNCS - DECLS or n.type in ("class", "class_declaration"):
                continue
            if n.type in DECLS:
                out.add(text(n.child_by_field_name("name")))
                continue
            if n.type == "variable_declaration":
                for d in kids(n):
                    if d.type == "variable_declarator":
                        out.update(pattern_names(d.child_by_field_name("name")))
            if n.type == "for_in_statement" and text(n.child_by_field_name("kind")) == "var":
                out.update(pattern_names(n.child_by_field_name("left")))
            stack.extend(kids(n))
        return out

    def lexical(self, block: ts.Node) -> set:
        """덩이(블록)가 바로 묶는 이름 — let · const · class · function 선언."""
        out: set = set()
        items = kids(block)
        if block.type == "switch_body":
            items = [x for c in items for x in kids(c)]
        for n in items:
            if n.type == "lexical_declaration":
                for d in kids(n):
                    if d.type == "variable_declarator":
                        out.update(pattern_names(d.child_by_field_name("name")))
            elif n.type in ("class_declaration", *DECLS):
                out.add(text(n.child_by_field_name("name")))
            elif n.type == "import_statement":
                out.update(self.import_names(n))
        return out

    @staticmethod
    def import_names(n: ts.Node) -> list:
        out = []
        for c in kids(n):
            if c.type == "import_clause":
                for x in kids(c):
                    if x.type == "identifier":
                        out.append(text(x))
                    elif x.type == "namespace_import":
                        out += [text(i) for i in kids(x) if i.type == "identifier"]
                    elif x.type == "named_imports":
                        for s in kids(x):
                            alias = s.child_by_field_name("alias") or s.child_by_field_name("name")
                            if alias is not None:
                                out.append(text(alias))
        return out

    def binds(self, n: ts.Node) -> set:
        """자리 노드 n 이 묶는 이름. 자리가 아니면 빈 셋."""
        key = n.id
        if key in self.cache:
            return self.cache[key]
        out: set = set()
        if n.type == "program":
            out = self.hoisted(n) | self.lexical(n)
        elif n.type in FUNCS:
            params = n.child_by_field_name("parameters") or n.child_by_field_name("parameter")
            out.update(pattern_names(params))
            if n.type in ("function_expression", "function", "generator_function") and n.child_by_field_name("name") is not None:
                out.add(text(n.child_by_field_name("name")))
            body = n.child_by_field_name("body")
            if body is not None and body.type == "statement_block":
                out |= self.hoisted(body) | self.lexical(body)
        elif n.type in BLOCKS:
            if not (n.parent is not None and n.parent.type in FUNCS and n.type == "statement_block"):
                out = self.lexical(n)
        elif n.type == "class":
            if n.child_by_field_name("name") is not None:
                out.add(text(n.child_by_field_name("name")))
        elif n.type == "catch_clause":
            out.update(pattern_names(n.child_by_field_name("parameter")))
        elif n.type == "for_statement":
            init = n.child_by_field_name("initializer")
            if init is not None and init.type == "lexical_declaration":
                out = self.lexical_decl(init)
        elif n.type == "for_in_statement":
            if text(n.child_by_field_name("kind")) in ("let", "const"):
                out.update(pattern_names(n.child_by_field_name("left")))
        self.cache[key] = out
        return out

    @staticmethod
    def lexical_decl(n: ts.Node) -> set:
        return {x for d in kids(n) if d.type == "variable_declarator" for x in pattern_names(d.child_by_field_name("name"))}

    def bound_below(self, n: ts.Node, name: str, stop: ts.Node, upto: bool = False) -> bool:
        """n 에서 stop 바로 밑까지(upto 면 stop 까지) 올라가며 그 이름을 묶은 자리가 있나."""
        cur = n.parent
        while cur is not None and cur.id != stop.id:
            if name in self.binds(cur):
                return True
            cur = cur.parent
        return upto and cur is not None and name in self.binds(cur)

    def chain(self, n: ts.Node, stop: ts.Node | None = None) -> list:
        """n 을 감싼 이름 있는 함수(선언 · 이름에 담긴 함수 값 · 메서드 · class · 이름 있는 함수 식)의 첫 줄 — 안쪽부터. stop 에서 멈춘다."""
        out = []
        cur = n.parent
        while cur is not None and (stop is None or cur.id != stop.id):
            head = named_head(cur)
            if head is not None:
                out.append(self.line(head))
            cur = cur.parent
        return out

    # --- 읽기 ---
    def read(self) -> dict:
        root = self.root
        for n in kids(root):
            self.top(n)
        self.walk(root)
        return self.out

    def top(self, n: ts.Node) -> None:
        """맨 위 이름 한 줄."""
        g = self.out["globals"]
        if n.type in DECLS:
            g.append([text(n.child_by_field_name("name")), "function", self.line(n), True])
        elif n.type == "class_declaration":
            g.append([text(n.child_by_field_name("name")), "class", self.line(n), True])
        elif n.type in ("lexical_declaration", "variable_declaration"):
            kind = "var" if n.type == "variable_declaration" else text(n.children[0])
            for d in kids(n):
                if d.type != "variable_declarator":
                    continue
                name, value = d.child_by_field_name("name"), d.child_by_field_name("value")
                fn = value is not None and value.type in VALUE_FUNCS
                for x in pattern_names(name):
                    g.append([x, kind, self.line(d), fn and name.type == "identifier"])
        elif n.type == "import_statement":
            g += [[x, "import", self.line(n), False] for x in self.import_names(n)]
        elif n.type == "export_statement":
            for c in kids(n):
                self.top(c)

    def walk(self, root: ts.Node) -> None:
        stack = [root]
        while stack:
            n = stack.pop()
            stack.extend(reversed(kids(n)))
            head = named_head(n)
            if head is not None and n.type in FUNCS | {"class_declaration", "class"}:
                name = head_name(head)
                if name:
                    self.out["funcs"].append([name, self.line(head), self.offset + n.end_point[0] + 1, is_top(head),
                                              n.type in ("class_declaration", "class")])
            if n.type in ("call_expression", "new_expression"):
                self.call(n)
            elif n.type == "assignment_expression":
                left, right = n.child_by_field_name("left"), n.child_by_field_name("right")
                if (left is not None and left.type == "member_expression" and ON_PROPERTY.match(text(left.child_by_field_name("property")))
                        and right is not None and right.type == "identifier"):
                    self.ref(right, "wiring")
        self.out["wrappers"] = self.wrappers()

    def in_body(self, n: ts.Node) -> bool:
        """n 이 페이지 안에서 도는 몸(`page.evaluate(() => …)` 따위) 안에 있나."""
        cur = n.parent
        while cur is not None:
            if cur.id in self.bodies:
                return True
            cur = cur.parent
        return False

    def ref(self, ident: ts.Node, how: str, paths: dict | None = None) -> None:
        """이름의 쓰임 — 안쪽 자리가 묶지 않았고 페이지 안에서 도는 몸 밖일 때만 refs 에 싣는다(몸 안의 이름은 page 가 든다)."""
        name = text(ident)
        if self.bodies and self.in_body(ident):
            return
        if not self.bound_below(ident, name, self.root):
            self.out["refs"].append([name, self.line(ident), self.chain(ident), how, paths or {}])

    def call(self, n: ts.Node) -> None:
        fn = n.child_by_field_name("function") or n.child_by_field_name("constructor")
        args = n.child_by_field_name("arguments")
        items = kids(args) if args is not None and args.type == "arguments" else []
        how = "new" if n.type == "new_expression" else "call"
        if fn is not None and fn.type == "identifier":
            paths = {i: c for i, a in enumerate(items) if (c := path_candidates(a))}
            if text(fn) == "fetch":
                self.fetch(fn, items)
            self.ref(fn, how, paths)
        elif fn is not None and fn.type == "member_expression":
            obj, prop = fn.child_by_field_name("object"), text(fn.child_by_field_name("property"))
            if obj is not None and obj.type == "identifier" and text(obj) in GLOBAL_OBJECTS and prop == "fetch" \
                    and not self.bound_below(obj, text(obj), self.root):
                self.fetch(fn, items, free=True)
            if prop in PAGE_RUNNERS and len(items) > PAGE_RUNNERS[prop]:
                self.page_body(items[PAGE_RUNNERS[prop]])
        for a in items:
            if a.type == "identifier":
                self.ref(a, "argument")
            elif a.type == "object":
                self.table(a)

    def table(self, obj: ts.Node) -> None:
        """부름의 인자인 객체(그 안의 객체 · 배열까지)의 값 자리에 선 이름 — 처리기 표."""
        for c in kids(obj):
            v = c.child_by_field_name("value") if c.type == "pair" else c if c.type == "shorthand_property_identifier" else None
            if v is None:
                continue
            if v.type in ("identifier", "shorthand_property_identifier"):
                self.ref(v, "table")
            elif v.type == "object":
                self.table(v)

    def fetch(self, fn: ts.Node, items: list, free: bool = False) -> None:
        if not items or (not free and self.bound_below(fn, "fetch", self.root)) or (not free and "fetch" in self.binds(self.root)):
            return
        cands = path_candidates(items[0])
        if cands:
            self.out["fetch"].append([cands, fetch_method(items[1] if len(items) > 1 else None), self.line(fn), self.chain(fn)])

    def wrappers(self) -> list:
        """맨 위 함수 가운데 매개변수 하나를 고치지 않고 그대로 fetch 의 첫 인자로 넘기는 것 — [이름, 정의 줄, 매개변수 자리, 메서드]."""
        out = []
        for n in kids(self.root):
            fn, head = None, None
            if n.type in DECLS:
                fn, head = n, n
            elif n.type in ("lexical_declaration", "variable_declaration"):
                d = next((d for d in kids(n) if d.type == "variable_declarator"), None)
                v = d.child_by_field_name("value") if d is not None else None
                if v is not None and v.type in FUNCS:
                    fn, head = v, d
            if fn is None:
                continue
            params = fn.child_by_field_name("parameters") or fn.child_by_field_name("parameter")
            plist = [p for p in (kids(params) if params is not None and params.type == "formal_parameters" else [params] if params is not None else [])]
            names = [text(p) if p.type == "identifier" else None for p in plist]
            body = fn.child_by_field_name("body")
            if body is None:
                continue
            assigned, used = set(), {}
            stack = [body]
            while stack:
                x = stack.pop()
                stack.extend(kids(x))
                if x.type in ("assignment_expression", "augmented_assignment_expression") and x.child_by_field_name("left") is not None \
                        and x.child_by_field_name("left").type == "identifier":
                    assigned.add(text(x.child_by_field_name("left")))
                if x.type == "update_expression":
                    assigned.update(text(c) for c in kids(x) if c.type == "identifier")
                if x.type == "call_expression" and text(x.child_by_field_name("function")) in ("fetch", "window.fetch", "globalThis.fetch"):
                    a = x.child_by_field_name("arguments")
                    items = kids(a) if a is not None else []
                    if items and items[0].type == "identifier" and items[0].text.decode() in names \
                            and not self.bound_below(items[0], text(items[0]), fn):
                        used.setdefault(text(items[0]), set()).add(fetch_method(items[1] if len(items) > 1 else None))
            for name, methods in used.items():
                if name not in assigned:
                    out.append([head_name(head), self.line(head), names.index(name), next(iter(methods)) if len(methods) == 1 else None])
        return out

    # --- 페이지 안에서 도는 몸 ---
    def page_body(self, body: ts.Node) -> None:
        self.bodies.add(body.id)
        if body.type in ("arrow_function", "function_expression", "function"):
            self.page_refs(body, body, self.chain(body))
        elif body.type == "string" or body.type == "template_string" and not any(c.type == "template_substitution" for c in kids(body)):
            src = text(body)[1:-1].encode("utf-8")
            inner = Unit(src, self.line(body) - 1, False)
            self.page_refs(inner.root, inner.root, self.chain(body), inner)

    def page_refs(self, body: ts.Node, stop: ts.Node, outer: list, unit: "Unit | None" = None) -> None:
        """몸 안에서 몸이 묶지 않은 이름의 쓰임 — 그 이름은 페이지의 전역이다(몸은 페이지로 옮겨 가 돌아 둘레 모듈의 이름을 못 본다)."""
        u = unit or self
        page = self.out["page"]

        def free(ident: ts.Node) -> bool:
            return not u.bound_below(ident, text(ident), stop, upto=True)

        def add(ident: ts.Node, how: str) -> None:
            if free(ident):
                page.append([text(ident), u.line(ident), outer, how])

        stack = [body]
        while stack:
            n = stack.pop()
            stack.extend(kids(n))
            if n.type in ("call_expression", "new_expression"):
                fn = n.child_by_field_name("function") or n.child_by_field_name("constructor")
                if fn is not None and fn.type == "identifier":
                    add(fn, "new" if n.type == "new_expression" else "call")
                elif fn is not None and fn.type == "member_expression" and global_member(fn) and free(fn.child_by_field_name("object")):
                    page.append([text(fn.child_by_field_name("property")), u.line(fn), outer, "window-call"])
                args = n.child_by_field_name("arguments")
                for a in kids(args) if args is not None and args.type == "arguments" else []:
                    if a.type == "identifier":
                        add(a, "argument")
            elif n.type == "assignment_expression":
                left = n.child_by_field_name("left")
                if left is not None and left.type == "identifier":
                    add(left, "replace")
                elif left is not None and left.type == "member_expression" and global_member(left) and free(left.child_by_field_name("object")):
                    page.append([text(left.child_by_field_name("property")), u.line(left), outer, "window-replace"])


def global_member(n: ts.Node) -> bool:
    obj, prop = n.child_by_field_name("object"), n.child_by_field_name("property")
    return obj is not None and obj.type == "identifier" and text(obj) in GLOBAL_OBJECTS and prop is not None and prop.type == "property_identifier"


def named_head(n: ts.Node) -> ts.Node | None:
    """n 이 이름 있는 함수 · class 면 그 이름이 선 노드(줄을 재는 자리) — 선언 · 메서드 · class 는 그 자신, 이름에 담긴 함수 값은
    그 선언자, 이름 있는 함수 식은 그 자신. 아니면 None."""
    if n.type in DECLS or n.type in ("method_definition", "class_declaration"):
        return n
    if n.type in VALUE_FUNCS:
        p = n.parent
        if p is not None and p.type == "variable_declarator" and p.child_by_field_name("value") == n \
                and p.child_by_field_name("name").type == "identifier":
            return p
        if p is not None and p.type == "pair" and p.child_by_field_name("value") == n:
            return p
        if n.child_by_field_name("name") is not None:
            return n
    return None


def is_top(head: ts.Node) -> bool:
    """이름이 선 노드가 프로그램 맨 위(내보냄 감싸기는 건넌다)에 있나."""
    p = head.parent
    if p is not None and p.type in ("lexical_declaration", "variable_declaration"):
        p = p.parent
    while p is not None and p.type == "export_statement":
        p = p.parent
    return p is not None and p.type == "program"


def head_name(head: ts.Node) -> str:
    if head.type == "variable_declarator":
        return text(head.child_by_field_name("name"))
    if head.type == "pair":
        return text(head.child_by_field_name("key")).strip("'\"")
    return text(head.child_by_field_name("name"))


def path_candidates(n: ts.Node | None) -> list:
    """경로 글자 — 글자 `"/x"` · 끼움 없는 틀 글자 → [["/x", True]], 머리가 글자인 틀 · 글자로 시작하는 `+` → [["/x/", False]](뒤가 열렸다),
    갈래 `c ? A : B` → 두 쪽. 경로("/" 로 시작하고 "//" 가 아니다)가 아니면 빈 목록."""
    if n is None:
        return []
    if n.type == "parenthesized_expression":
        inner = kids(n)
        return path_candidates(inner[0]) if len(inner) == 1 else []
    if n.type == "string":
        out = [[text(n)[1:-1], True]]
    elif n.type == "template_string":
        parts = kids(n)
        subst = next((i for i, c in enumerate(parts) if c.type == "template_substitution"), None)
        head = "".join(text(c) for c in (parts if subst is None else parts[:subst]) if c.type == "string_fragment")
        out = [[head, subst is None or "?" in head]]
    elif n.type == "binary_expression" and text(n.child_by_field_name("operator")) == "+":
        left = path_candidates(n.child_by_field_name("left"))
        out = [[p, "?" in p] for p, _ in left]
    elif n.type == "ternary_expression":
        a, b = path_candidates(n.child_by_field_name("consequence")), path_candidates(n.child_by_field_name("alternative"))
        return a + b if a and b else []
    else:
        return []
    return [[p, whole] for p, whole in out if p.startswith("/") and not p.startswith("//") and "\\" not in p]


def fetch_method(opts: ts.Node | None) -> str | None:
    """fetch 의 두 번째 인자에서 메서드 — 없으면 GET, 글자 객체에 `method` 글자가 있으면 그 값, 객체에 method 도 펼침도 없으면 GET,
    그 밖은 모른다(None)."""
    if opts is None:
        return "GET"
    if opts.type != "object":
        return None
    method = "GET"
    for c in kids(opts):
        if c.type == "spread_element":
            return None
        if c.type == "pair" and text(c.child_by_field_name("key")).strip("'\"") == "method":
            v = c.child_by_field_name("value")
            if v is None or v.type != "string":
                return None
            method = text(v)[1:-1].upper()
        elif c.type == "shorthand_property_identifier" and text(c) == "method":
            return None
    return method


def blank(s: str) -> str:
    """줄 수를 지키며 글을 빈칸으로 — HTML 주석을 가린다."""
    return re.sub(r"[^\n]", " ", s)


def read_html(data: str) -> tuple[list, list, bool]:
    """HTML 의 스크립트 — 차례 [["src", 경로, 모듈인가] | ["inline", 번호, 모듈인가]] · 안쪽 덩이 사실 · 구문 오류가 있나."""
    masked = COMMENT.sub(lambda m: blank(m.group(0)), data)
    order, units, broken = [], [], False
    for m in SCRIPT_TAG.finditer(masked):
        attrs = {a["k"].lower(): (a["a"] if a["a"] is not None else a["b"] if a["b"] is not None else a["c"] or "")
                 for a in ATTR.finditer(m["attrs"])}
        kind = attrs.get("type", "").strip().lower()
        module = kind == "module"
        if not module and kind not in CLASSIC_TYPES:
            continue
        if "src" in attrs:
            order.append(["src", attrs["src"], module])
            continue
        offset = data.count("\n", 0, m.start("body"))
        u = Unit(data[m.start("body"):m.end("body")].encode("utf-8"), offset, module)
        broken |= u.root.has_error
        order.append(["inline", len(units), module])
        units.append(u.read())
    return order, units, broken


def main() -> int:
    ask = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    root = pathlib.Path(ask["root"])
    out: dict = {}
    for rel in ask["files"]:
        try:
            data = (root / rel).read_bytes()
        except OSError:
            continue
        if rel.lower().endswith((".html", ".htm")):
            order, units, broken = read_html(data.decode("utf-8", "replace"))
            if units or order:
                out[rel] = {"kind": "html", "scripts": order, "units": units, "error": broken}
            continue
        u = Unit(data, 0, rel.lower().endswith(".mjs"))
        module = u.module or any(n.type in ("import_statement", "export_statement") for n in kids(u.root))
        u.module = module
        u.out["module"] = module
        out[rel] = {"kind": "module" if module else "script", "units": [u.read()], "error": u.root.has_error}
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
