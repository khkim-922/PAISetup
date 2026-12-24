// 보고 창에서 누르신 것 — 줄의 「끝났음 · 내일 다시 · 이런 건 빼기」은 메일 번호마다, 왼쪽 목록의 「보고 맞추기」의 보고 시각 · 이메일 보고 · 문서함 읽기와 「다시 넣기」는 제
// 열쇠로 이 창(file://)의 localStorage 에 남긴다. 일일 보고의 ticks.py 가 로그인 Edge 에서 거두고(시각은 시계 판이 그 손으로 받는다), 거둔
// 때와 결과를 같은 저장소에 돌려 적는다. 창이 보이는 지금 모습(시각표 · 규칙의 수 · 보고에서 빼는 것 · 내일 다시 볼 것)은 지을 때의 것
// (`data-state`)과, 그것을 바꾸는 명령 · 시계 판 · 거두기가 열린 창에 바로 적는 것(STATE) 가운데 늦은 것이다 — 창은 제가 못 읽는 파일을
// 그 길로만 안다. 메일에서 온 글로 글을 짓지 않는다 — 바꾸는 것은 단추의 눌림 · 숨김, 줄의 class, 이 파일이 든 말, 「HH:MM」 꼴로 거른
// 시각, 받은 글을 글자(textContent)로 옮긴 것, 32자리 메일 번호로만 지은 링크뿐이다. 페이지의 CSP 가 이 글 그대로의 해시만 연다.
// 기능(줄의 단추 · 보고 시각 · 두 목록 · 일정 넣기 · 메뉴의 두 스위치 · 부탁 · 결재 창 열기 · 메일 열기 · 맡길 일 · 시간표)마다 제 함수 범위에 살고, 바탕(열쇠 · 저장소 · 때의 꼴 ·
// 지금 모습)만 함께 쓴다 — 한 기능의 이름이 다른 기능의 이름을 덮지 못한다. 남의 기능은 그 기능이 내놓은 문(Marks · Cal · Ask)으로만 부른다.
(function () {
  "use strict";
  // ── 바탕 — 열쇠 · 저장소 · 때의 꼴 · 지금 모습. 기능마다의 범위가 함께 쓴다 ──
  var PREFIX = "$done_prefix", STATE = "$state_key", HAND = "$hand_key", HAND_STALE_MS = Number("$hand_stale_ms"), TAKE_MS = Number("$ask_take_ms");
  var CLOCK = /$hhmm/;                               // 고르신 보고 시각의 꼴 — 거두는 손이 같은 꼴로 다시 거른다
  var UNID = /^$unid_hex$$/;
  var FRESH_CHECK_MS = 26 * 60 * 60 * 1000;          // 비서의 확인(시계 판)이 이만큼 안에 돌았으면 「다음 확인에 받는다」고 말한다(시계 판은 보고 시각마다 · 로그온할 때 돈다)
  var prefsBox = document.getElementById("prefs");
  // 왼쪽 목록의 메뉴 — 한 번에 한 칸만 펴고, 편 칸이 옆 판 안에서 보이게 둔다(누름을 안 받는 창에서도 지금 값은 읽는다)
  Array.prototype.forEach.call(document.querySelectorAll(".menu-item"), function (d) {
    d.addEventListener("toggle", function () {
      if (!d.open) return;
      Array.prototype.forEach.call(document.querySelectorAll(".menu-item[open]"), function (o) { if (o !== d) o.open = false; });
      d.scrollIntoView({ block: "nearest" });
    });
  });
  // ── 옆 판 ── 절을 접어 두고, 왼쪽 목록 · 시간표 · 사람별의 이름을 누르면 그 절(카드의 이름이면 그 카드 하나만)을 오른쪽 판으로 연다.
  // 요소를 옮기지 않고 그 자리에서 class 만 바꾼다 — 카드에 걸린 단추가 그대로 산다. 저장소가 없는 창에서도 열린다
  var Sheet = (function () {
    var layout = document.querySelector(".layout"), open = null, from = null, more = null;
    var x = document.createElement("button");
    x.type = "button";
    x.className = "sheet-x";
    x.textContent = "닫기";
    x.addEventListener("click", close);
    layout.classList.add("folded");

    function close() {
      if (!open) return;
      open.classList.remove("in-sheet", "one");
      Array.prototype.forEach.call(open.querySelectorAll(".has-pick, .is-picked"), function (e) { e.classList.remove("has-pick", "is-picked"); });
      x.remove();
      if (more) more.remove();
      open = more = null;
      if (from && from.isConnected) from.focus();
    }

    // 닻이 든 절을 연다 — 카드 하나의 닻이면 그 카드만. 물음은 절 끝의 「답하기」가 고르신 물음을 함께 보내니 절을 통째로 연다. `extra` 는 판 맨 위에 함께 설 요소
    function show(id, link, extra) {
      var at = document.getElementById(id), box = at && at.closest("main > section, main > .people, main > .prefs, main > .ask, .menu");
      if (!box || box.classList.contains("day")) return false;
      close();
      from = link;
      open = box;
      var row = at.closest(".tasks > li, .rows > li");
      box.classList.add("in-sheet");
      Array.prototype.forEach.call(box.querySelectorAll(":scope > .fold"), function (d) { d.open = true; });
      if (row && row.parentNode.parentNode === box && !box.querySelector(".answer-bar")) {
        box.classList.add("one");
        row.classList.add("is-picked");
        row.parentNode.classList.add("has-pick");
      }
      if (extra) box.insertBefore(more = extra, box.firstChild);
      box.insertBefore(x, box.firstChild);
      box.scrollTop = 0;
      if (row && !box.classList.contains("one")) row.scrollIntoView({ block: "center" });
      x.focus({ preventScroll: true });
      return true;
    }

    document.addEventListener("click", function (e) {
      var a = e.target.closest('a[href^="#"]');
      if (a && show(a.getAttribute("href").slice(1), a, Day && Day.mover(a))) e.preventDefault();
      else if (open && e.target.isConnected && !open.contains(e.target)) close();
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
    return { close: close };
  })();
  var Day = null;

  var store = null;
  try {
    if (location.search === "?$via_edge") {
      store = window.localStorage;
      store.getItem(PREFIX);
    }
  } catch (e) {
    store = null;
  }
  if (!store) {
    var off = document.getElementById("tick-off");
    if (off && (document.querySelector(".marks[data-unid]") || document.querySelector(".todo-row[data-t]"))) {
      off.hidden = false;
      var askOff = document.getElementById("ask-off");   // 「누르신 것을 받지 않는다」 한 줄이 부탁 칸의 까닭까지 든다 — 같은 말을 두 줄 세우지 않는다
      if (askOff) askOff.hidden = true;
    }
    var askLink = document.querySelector('.side a[href="#ask"]');   // 칸을 안 꺼내는 창이라 여는 길도 거둔다
    if (askLink) askLink.parentNode.hidden = true;
    return;
  }
  var prefsOff = document.getElementById("prefs-off");
  if (prefsOff) prefsOff.hidden = true;

  var madeAt = document.querySelector("[data-made]");
  var made = madeAt ? new Date(madeAt.getAttribute("data-made")).getTime() : NaN;

  function objectOf(text) {
    try {
      var v = JSON.parse(text);
      return v && typeof v === "object" ? v : null;
    } catch (e) {
      return null;
    }
  }

  function parse(key) {
    return objectOf(store.getItem(key));
  }

  function time(iso) {
    return new Date(iso || "").getTime();
  }

  // 이 창을 짓기 전에 맺은 기록은 이 창의 것이 아니다 — 기록 `v` 의 맺은 때 칸(`field` — done · folded)이 창을 지은 때보다 앞이면 없는 것으로
  // 읽는다. 읽기와 누름이 이 한 자로 가른다(같은 열쇠에 옛 기록이 남아도 새 누름은 처음부터 선다)
  function mine(v, field) {
    return v && v[field] && time(v[field]) < made ? null : v;
  }

  function two(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function fmt(t, o) {                               // 말의 틀(이 파일의 것 · 파이썬이 넣은 것) — 「{이름}」 자리마다 그 값
    return t.replace(/\{(\w+)\}/g, function (_, k) { return o[k] === undefined ? "" : String(o[k]); });
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }

  function stamp(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    return (d.getMonth() + 1) + "/" + d.getDate() + " " + two(d.getHours()) + ":" + two(d.getMinutes());
  }

  // ── 지금 모습 ── { times, set, room, wait, seen, away, ecm, app, quiet: [{key, unid, words}], later: [{key, unid, words, due}], at }
  function live() {
    var b = objectOf(prefsBox && prefsBox.getAttribute("data-state")), s = parse(STATE);
    var got = s && s.times && (!b || !(time(s.at) < time(b.at))) ? s : b;
    if (!got) return { times: [], set: "", quiet: [], later: [], away: {}, ecm: {}, app: {}, at: "" };
    got.times = (got.times || []).filter(function (t) { return CLOCK.test(t); });
    got.quiet = got.quiet || [];
    got.later = got.later || [];
    got.away = got.away || {};
    got.ecm = got.ecm || {};
    got.app = got.app || {};
    return got;
  }

  function listed(list, unid) {
    return list.some(function (x) { return x.unid === unid; });
  }

  function pageName() {
    try {
      return decodeURIComponent(location.pathname.split("/").pop() || "");
    } catch (e) {
      return "";
    }
  }

  function startOf(el) {
    return time((el.getAttribute("data-start") || "").replace(" ", "T") + ":00$seoul_offset");   // 카드의 시각은 서울 벽시계다
  }

  function handAlive() {
    var h = parse(HAND);
    return !!h && Date.now() - time(h.beat) < HAND_STALE_MS;
  }

  // 지금 남긴 고름 · 누름을 누가 받나 — "hand" 창 곁의 손이 곧 · "clock" 비서의 다음 확인(시계 판이 `FRESH_CHECK_MS` 안에 돌았다) · "" 아무도.
  // 말은 기능마다 제 표가 든다
  function taker(s) {
    return handAlive() ? "hand" : Date.now() - time(s.seen) < FRESH_CHECK_MS ? "clock" : "";
  }

  // 창에서 고른 것(기능마다의 `chosen` 이 낸 것)의 지금 — "" 고른 것 없음 · "stale" 그 뒤 대화에서 바꾸셨다 · "done" 받았다 · "pending" 아직 안 받았다
  function choiceState(c) {
    return !c ? "" : c.stale ? "stale" : c.done ? "done" : "pending";
  }

  // 창 곁의 손만 거두는 누름(부탁 · 결재 창 열기) — 이 창에서 누른 것만. 다른 창에서 누른 것 · 이 창을 짓기 전에 맺은 것은 이 창에서 안 쓴다
  function ownPress(key) {
    var v = parse(key);
    if (!v || v.brief !== pageName()) return null;
    return mine(v, "done");
  }

  // 그 누름을 기다릴 때가 지났나 — 안 맡았으면 누른 지 TAKE_MS(손도 그보다 늦은 누름은 안 맡는다), 맡았으면 맡은 지 openMs(손이 멈춘 것이다)
  function overdue(v, openMs) {
    return v.taken ? Date.now() - time(v.taken) >= openMs : !(Date.now() - time(v.at) < TAKE_MS);
  }

  var mailHref = prefsBox ? prefsBox.getAttribute("data-mail-href") || "" : "";

  // 메일 번호의 링크 — 창이 지은 메일함 주소 틀(`mailHref`)의 자리에 32자리 번호만 넣는다. 지을 수 없으면 글자 그대로
  function mailLink(label, unid) {
    if (!mailHref || !UNID.test(unid || "")) return document.createTextNode(label || "");
    var a = el("a", "", label || unid.toUpperCase());
    a.href = mailHref.replace("$mail_hole", unid.toUpperCase());
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    return a;
  }

  // ── 줄의 단추 ──
  var Marks = (function () {
    var groups = Array.prototype.slice.call(document.querySelectorAll(".marks[data-unid]"));
    // 표시 — { title, at, mark($mark_done · $mark_later · $mark_quiet · $mark_open · $mark_clear), folded(거둔 때) }. 이 창을 짓기 전에
    // 거둔 표시는 이 창의 글에 이미 들었다 — 다시 열린 일이 이 창에 할 일로 섰으면 그 일은 지금 열려 있으니, 옛 표시로 단추를 누르지 않는다.
    // 거둔 「내일 다시」 · 「이런 건 빼기」이 그 뒤의 지금 모습에 없으면 대화에서 걷으신 것이다 — 그 표시도 안 쓴다
    function read(unid) {
      var v = mine(parse(PREFIX + unid), "folded");
      if (v && v.folded && (v.mark === "$mark_later" || v.mark === "$mark_quiet")) {
        var s = live();
        if (time(s.at) > time(v.folded) && !listed(v.mark === "$mark_later" ? s.later : s.quiet, unid)) return null;
      }
      return v;
    }

    function markOf(v) {
      return v && v.mark ? v.mark : null;
    }

    // 바탕 — 「끝났다고 하신 것」의 줄은 눌린 것, 할 일의 줄은 아무것도 안 눌린 것
    function base(g) {
      return g.getAttribute("data-done") === "1" ? "$mark_done" : "none";
    }

    function state(g, v) {
      var m = markOf(v);
      if (!m) return base(g);
      return m === "$mark_open" || m === "$mark_clear" ? "none" : m;
    }

    function named(g) {
      return "「" + (g.getAttribute("data-title") || "이 일") + "」";
    }

    function fresh(m, g) {
      return { $mark_done: "$mark_done_said", $mark_later: "$mark_later_said",
               $mark_quiet: named(g) + " 같은 메일은 다음 보고부터 뺍니다 — 아래 「보고에서 빼는 것」에서 되돌립니다",
               $mark_open: "다음 보고 때 다시 엽니다", $mark_clear: "되돌렸습니다 — 다음 보고부터 다시 올립니다" }[m] || "";
    }

    var FOLDED = { $mark_done: "업무 기록에 남았습니다", $mark_later: "내일 첫 보고로 미뤘습니다", $mark_quiet: "보고에서 빼기로 했습니다", $mark_open: "다시 열었습니다",
                   $mark_clear: "되돌렸습니다" };

    function paintGroup(g) {
      var v = read(g.getAttribute("data-unid"));
      var now = state(g, v);
      var m = markOf(v);
      Array.prototype.forEach.call(g.querySelectorAll("button[data-mark]"), function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-mark") === now ? "true" : "false");
      });
      var note = g.querySelector(".mark-note");
      if (!v) note.textContent = "";
      else if (v.folded) note.textContent = (FOLDED[m] || "") + " · " + stamp(v.folded);
      else note.textContent = fresh(m, g);
      var row = g.closest("li");
      if (row) {
        row.classList.toggle("is-done", now === "$mark_done" && base(g) !== "$mark_done");
        row.classList.toggle("is-later", now === "$mark_later");
        row.classList.toggle("is-quiet", now === "$mark_quiet");
        if (row.id) {                                  // 사람별의 그 일도 같이 — 끝난 일은 지운 꼴로
          Array.prototype.forEach.call(document.querySelectorAll('.people .item[data-anchor="' + row.id + '"]'), function (it) {
            it.classList.toggle("is-done", now === "$mark_done" && base(g) !== "$mark_done");
          });
        }
      }
      g.hidden = false;
    }

    // 누르면 그 단추로, 눌린 단추를 다시 누르면 바탕으로 — 아직 안 거둔 표시가 바탕으로 돌아오면 지운다(누른 적 없는 것과 같다). 거둔 뒤
    // 바탕으로 돌아오면 그 뜻을 적는다 — 끝났던 일은 다시 연 것($mark_open), 미루거나 올리지 말라던 일은 되돌린 것($mark_clear)이다
    function pressMark(g, k) {
      var unid = g.getAttribute("data-unid");
      var v = read(unid);
      var b = base(g);
      var next;
      if (state(g, v) === k) {
        if (b === "$mark_done") next = "$mark_open";
        else if (v && v.folded) next = markOf(v) === "$mark_done" ? "$mark_open" : "$mark_clear";
        else next = null;
      } else {
        next = k;
        if (b === "$mark_done" && k === "$mark_done" && !(v && v.folded)) next = null;
      }
      if (next === null) store.removeItem(PREFIX + unid);
      else store.setItem(PREFIX + unid, JSON.stringify({ title: g.getAttribute("data-title") || "", at: new Date().toISOString(), mark: next }));
    }

    groups.forEach(function (g) {
      Array.prototype.forEach.call(g.querySelectorAll("button[data-mark]"), function (b) {
        b.addEventListener("click", function () {
          try {
            pressMark(g, b.getAttribute("data-mark"));
          } catch (e) {
            g.querySelector(".mark-note").textContent = "표시를 못 남겼습니다 — 대화에서 말씀해 주세요";
            return;
          }
          paintAll();
        });
      });
    });

    return { groups: groups, read: read, state: state, named: named, press: pressMark,
             paint: function () { groups.forEach(paintGroup); } };
  })();

  // ── 보고 시각 ──
  var Times = (function () {
    var TIMES = "$times_key";
    var timesBox = document.getElementById("times");
    // 고르신 시각 — { base(그때 보던 시각), times, at, done(받은 때), said, refused }. 시계는 보던 시각에서 더하고 빼신 것만 지금 걸린
    // 시각표 위에 건다. 걸린 때보다 앞서 고른 것은 낡았다 — 나중의 말씀(대화)이 이긴다
    var picked = [];
    var dirty = false;

    function chosen(s) {
      var c = parse(TIMES);
      if (!c) return null;
      if (!c.done && time(c.at) <= time(s.set)) return { stale: true };
      if (c.done && time(c.done) < time(s.set)) return null;
      return mine(c, "done");
    }

    function chips(s) {
      var add = timesBox.querySelector(".add-time");
      Array.prototype.slice.call(timesBox.querySelectorAll(".chip")).forEach(function (c) { c.parentNode.removeChild(c); });
      picked.forEach(function (t) {
        var waiting = s.times.indexOf(t) < 0;
        var chip = el("span", "chip" + (waiting ? " is-new" : ""), t);
        if (waiting) chip.appendChild(el("span", "chip-new", "걸기 전"));
        var x = el("button", "chip-x", "$time_drop");
        x.type = "button";
        x.setAttribute("aria-label", t + " $time_drop");
        x.addEventListener("click", function () { drop(t); });
        chip.appendChild(x);
        timesBox.insertBefore(chip, add);
      });
    }

    function say(text) {
      var said = document.getElementById("times-said");
      if (said) said.textContent = text;
    }

    function diffWords(base, times) {
      var add = times.filter(function (t) { return base.indexOf(t) < 0; });
      var cut = base.filter(function (t) { return times.indexOf(t) < 0; });
      return [add.length ? add.join(" · ") + " 을 더하고" : "", cut.length ? cut.join(" · ") + " 을 빼고" : ""].filter(Boolean).join(" ");
    }

    function paintTimes() {
      var s = live();
      var c = chosen(s), ch = choiceState(c);
      if (!dirty) {
        var base = ch === "pending" && c.base ? c.base : null;
        picked = s.times.slice();
        if (base) {                                    // 고르신 것을 지금 걸린 것 위에 그대로 다시 얹어 보인다(시계가 하는 셈과 같다)
          c.times.forEach(function (t) { if (CLOCK.test(t) && picked.indexOf(t) < 0 && base.indexOf(t) < 0) picked.push(t); });
          picked = picked.filter(function (t) { return !(base.indexOf(t) >= 0 && c.times.indexOf(t) < 0); }).sort();
        }
        chips(s);
      }
      var on = s.times.length > 0;                     // 이 창을 지은 뒤 대화에서 보고를 내렸으면 고를 것이 없다
      var val = document.getElementById("times-val");
      if (val) val.textContent = on ? s.times.join(" · ") : "$times_none_val";
      timesBox.querySelector(".add-time").hidden = !on;
      document.getElementById("times-save").hidden = !on;
      if (!on) {
        say("지금은 $times_off");
        return;
      }
      var now = "지금 걸린 시각은 " + s.times.join(" · ") + " 입니다";
      var who = taker(s);
      if (dirty) say("「이대로 바꾸기」를 누르시면 " + (diffWords(s.times, picked) || "그대로") + " 비서가 받아 겁니다. " + now);
      else if (ch === "stale") say("창에서 고르신 뒤에 대화에서 시각을 바꾸셨습니다 — 창에서 고르신 것은 안 걸립니다. " + now);
      else if (ch === "done") say((c.said || "") + " · " + stamp(c.done));
      else if (ch && who === "hand") say("고르신 대로 " + (diffWords(c.base || s.times, c.times) || "그대로") + " 곧 겁니다");
      else if (ch && who === "clock") say("고르신 대로 " + (diffWords(c.base || s.times, c.times) || "그대로") + " 비서가 다음 확인(다음 보고 시각이나 로그온)에 받아 겁니다. " +
                               "그때까지는 " + s.times.join(" · ") + " 이 걸려 있습니다");
      else if (ch) say("고르신 것은 비서의 확인이 한동안 돌지 않아 아직 안 걸렸습니다 — 확인이 다시 돌 때까지 안 걸리니 대화에서 「보고 예약 걸려 있어?」 " +
                      "하고 물어 주세요. " + now);
      else say("");
    }

    function drop(t) {
      if (picked.length < 2) {
        say("시각이 하나는 있어야 합니다 — 사람 없는 보고를 내리시려면 대화에서 말씀해 주세요");
        return;
      }
      picked = picked.filter(function (x) { return x !== t; });
      dirty = true;
      chips(live());
      paintTimes();
    }

    if (timesBox) {
      document.getElementById("time-add").addEventListener("click", function () {
        var input = document.getElementById("time-new");
        var t = (input.value || "").slice(0, 5);
        var s = live();
        if (!CLOCK.test(t)) {
          say("더할 시각을 골라 주세요");
          return;
        }
        if (picked.indexOf(t) >= 0) return;
        picked.push(t);
        picked.sort();
        input.value = "";
        dirty = true;
        chips(s);
        paintTimes();
        say("「이대로 바꾸기」를 누르시면 비서가 받을 때 시각끼리의 틈을 재고 겁니다");
      });
      document.getElementById("times-save").addEventListener("click", function () {
        try {
          store.setItem(TIMES, JSON.stringify({ base: live().times, times: picked, at: new Date().toISOString() }));
        } catch (e) {
          say("고르신 시각을 못 남겼습니다 — 대화에서 말씀해 주세요");
          return;
        }
        dirty = false;
        paintTimes();
      });
    }

    return { on: !!timesBox,
             paint: function () { if (timesBox) paintTimes(); },
             tick: function () { if (timesBox && !dirty && choiceState(chosen(live())) === "pending") paintTimes(); } };
  })();

  // ── 보고에서 빼는 것 · 내일 다시 볼 것 — 지금 모습에서 세운다 ──
  var Lists = (function () {
    var UNQUIET = "$unquiet_prefix";
    var quietList = document.getElementById("quiet-list");
    var laterList = document.getElementById("later-list");

    function linked(span, unid, label) {
      if (!mailHref || !UNID.test(unid || "")) return;
      span.appendChild(document.createTextNode(" "));
      span.appendChild(mailLink(label, unid));
    }

    function undoNote(li, v) {
      li.classList.toggle("is-undone", !!v);
      li.querySelector(".undo-note").textContent = !v ? "" : v.folded ? "다시 넣기로 했습니다 · " + stamp(v.folded) : "다음 보고부터 이런 메일도 다시 넣습니다";
    }

    // 이 창에서 방금 「이런 건 빼기」을 누르신 일은 다음 창을 기다리지 않고 바로 서고, 그 줄의 「다시 넣기」는 줄의 단추를 푸는 것과 같다
    function rowOf(item, isFresh, g) {
      var li = el("li", isFresh ? "is-fresh" : "");
      li.setAttribute("data-key", item.key);
      var words = el("span", "", item.words);
      linked(words, item.unid, isFresh ? "근거 메일" : "보기 메일");
      li.appendChild(words);
      var b = el("button", "undo");
      b.type = "button";
      var note = el("span", "undo-note");
      li.appendChild(b);
      li.appendChild(note);
      if (g) {
        b.textContent = "$unquiet_go";
        b.addEventListener("click", function () { Marks.press(g, "$mark_quiet"); paintAll(); });
      } else {
        var key = UNQUIET + item.key;
        var v = mine(parse(key), "folded");
        b.textContent = v && !v.folded ? "되돌리기 취소" : "$unquiet_go";
        b.hidden = !!(v && v.folded);
        undoNote(li, v);
        b.addEventListener("click", function () {
          try {
            if (mine(parse(key), "folded")) store.removeItem(key);
            else store.setItem(key, JSON.stringify({ at: new Date().toISOString() }));
          } catch (e) {
            note.textContent = "표시를 못 남겼습니다 — 대화에서 말씀해 주세요";
            return;
          }
          paintAll();
        });
      }
      return li;
    }

    function paintLists() {
      var s = live();
      var unread = document.getElementById("prefs-unread");      // 못 읽은 파일이 있으면 비어 보이는 칸이 비어 있는 것이 아니라고 말한다
      if (unread) {
        var names = Array.isArray(s.unread) ? s.unread : [];
        unread.hidden = !names.length;
        unread.textContent = names.length ? names.join(" · ") + "$unread_tail" : "";
      }
      if (quietList) {
        quietList.textContent = "";
        s.quiet.forEach(function (item) { quietList.appendChild(rowOf(item, false, null)); });
        Marks.groups.forEach(function (g) {
          var unid = g.getAttribute("data-unid");
          if (Marks.state(g, Marks.read(unid)) !== "$mark_quiet" || listed(s.quiet, unid)) return;
          quietList.appendChild(rowOf({ key: unid, unid: unid, words: Marks.named(g) + " 같은 메일 — 이 창에서 방금 빼셨습니다" }, true, g));
        });
        var none = document.getElementById("quiet-none");
        if (none) none.hidden = quietList.children.length > 0;
      }
      if (laterList) {
        laterList.textContent = "";
        s.later.forEach(function (item) {
          var li = el("li");
          var words = el("span", "", item.words);
          linked(words, item.unid, "근거 메일");
          li.appendChild(words);
          laterList.appendChild(li);
        });
        var head = document.getElementById("later-head");
        if (head) head.hidden = !s.later.length;
      }
      var asof = document.getElementById("prefs-asof");
      if (asof && s.at) asof.textContent = stamp(s.at) + "$asof_tail";
      var none2 = document.getElementById("times-none");     // 지을 때 안 걸렸던 창 — 그 뒤 걸렸으면 그렇다고만 말한다(고르는 칸은 다음 창부터)
      if (none2 && s.times.length) none2.textContent = "지금 걸린 보고 시각은 " + s.times.join(" · ") + " 입니다 — 다음 보고 창부터 여기서 고르실 수 있습니다";
    }

    return { paint: paintLists };
  })();

  // ── 일정 넣기 ──
  var Cal = (function () {
    var CAL = "$cal_prefix";
    // 누름 — { at, brief(누른 창의 파일 이름) }. 넣을 값은 거두는 손이 그 창의 보고 글에서 이 열쇠의 카드를 찾아 읽는다 — 창은 열쇠만 남긴다.
    // 거두는 손이 끝을 돌려 적는다 — { …, state, said, done(맺은 때) } · 사내 로그인이 끊겼으면 done 없이 { state: "$put_session", said, tried }.
    // 같은 줄을 또 눌러도 안 들 끝(넣었다 · 이미 있다 · 지났다 · 그 사이 바뀜)과 확인 안 됨은 잠긴다 — 못 넣음만 다시 누르면 새 누름이다.
    // 시작이 지난 줄은 누르기 전부터 잠긴다. 「일정 넣기」는 맡길 일의 한 줄로 서고(아래 「맡길 일」), 누르면 차례를 기다리지 않고 이 누름을 남긴다
    var LOCKED = { $put_added: true, $put_already: true, $put_past: true, $put_unsure: true, $put_moved: true };
    var SAID = {
      soon: "곧 넣습니다",
      noHand: "바로 넣는 손이 이 창 곁에 없어 비서의 다음 확인(다음 보고 시각이나 로그온)에 넣습니다 — 그 사이 일정이 바뀌면 넣지 않습니다",
      nobody: "바로 넣는 손도 비서의 확인도 돌지 않아 아직 못 넣었습니다 — 대화에서 「그 약속 넣어 줘」 하시면 넣습니다"
    };

    // 이 창을 짓기 전에 맺은 누름은 이 창의 카드가 아니다 — 같은 판을 다음 보고가 다시 세운 카드(지운 일정)는 처음부터 누를 수 있어야 한다
    function putRecord(b) {
      return mine(parse(CAL + b.getAttribute("data-key")), "done");
    }

    // 그 한 건의 누름을 남긴다. 잠긴 끝 · 아직 안 거둔 누름 · 시작이 지난 약속은 안 남긴다 — 거두는 손도 지난 약속은 안 넣는다
    function pressPut(b) {
      var v = putRecord(b);
      if ((v && v.done && LOCKED[v.state]) || (v && !v.done) || startOf(b) <= Date.now()) return;
      store.setItem(CAL + b.getAttribute("data-key"), JSON.stringify({ at: new Date().toISOString(), brief: pageName() }));
    }

    // 아직 안 거둔 그 누름을 지운다 — 누른 적 없는 것과 같다. 누름이 정말 기다리는 때(손이 없다 · 사내 로그인이 끊겼다)에만 단추가 선다
    function cancelPut(b) {
      var v = putRecord(b);
      if (v && !v.done) store.removeItem(CAL + b.getAttribute("data-key"));
    }

    // 「일정 넣기」 줄의 지금 — { st, note, cls, at, cancel }. st: idle · late · wait · $card_done · $card_failed(목록에 넣어 다시 맡긴다) · stopped(그 사이 바뀜 — 잠김) · $card_unsure.
    // late 는 그 줄의 「지난 약속」 말(`data-late` — 종류 표가 들고, 넣는 손이 지난 약속을 맺을 때도 같은 말을 적는다)
    function calState(b, late) {
      var v = putRecord(b);
      if ((!v || (v.done && !LOCKED[v.state])) && startOf(b) <= Date.now()) return { st: "late", note: late, cls: "" };
      if (v && v.done) {
        if (v.state === "$put_added" || v.state === "$put_already") return { st: "$card_done", note: v.said || "", cls: v.state === "$put_added" ? "ok" : "", at: v.done };
        if (v.state === "$put_past") return { st: "late", note: v.said || late, cls: "" };
        return { st: v.state === "$put_unsure" ? "$card_unsure" : LOCKED[v.state] ? "stopped" : "$card_failed", note: v.said || "", cls: "no" };
      }
      if (v) {
        var note = SAID.soon, cancel = true, who = taker(live());
        if (v.state === "$put_session") note = v.said || "";
        else if (who !== "hand" && Date.now() - time(v.at) >= HAND_STALE_MS) note = who === "clock" ? SAID.noHand : SAID.nobody;
        else cancel = false;                           // 손이 살아 있으면 누름은 1초 안에 들어 취소할 틈이 없다
        return { st: "wait", note: note, cls: "", cancel: cancel };
      }
      return { st: "idle", note: "", cls: "" };
    }

    return { state: calState, press: pressPut, cancel: cancelPut };
  })();

  // ── 메뉴의 스위치 — 이메일 보고 · 문서함 읽기 · Copilot 으로 하기 ──
  // 고름 — { on, at, done(받은 때), said, refused } · 창 곁의 손이 바로(없으면 시계 판이) 받아 건다. 걸어 둔 고른 때(지금 모습의 그 칸 chosen)보다
  // 앞서 고른 것은 낡았다 — 나중의 말씀(대화)이 이긴다. 이 창을 짓기 전에 받은 고름의 말은 이 창에서 안 쓴다. 지금 값의 한 줄(nowLine)은 지금 모습에서만 온다.
  // free — 보고가 안 걸렸어도 고르는 스위치(값이 시각표 밖에 산다)
  function Switch(key, name, field, nowLine, talk, free) {
    var btn = document.getElementById(name + "-switch");
    function chosen(s) {
      var c = parse(key);
      if (!c || typeof c.on !== "boolean") return null;
      if (time(c.at) < time((s[field] || {}).chosen)) return c.done ? null : { stale: true };   // 받은 뒤 대화에서 또 바꾸셨으면 그 말은 지났다
      return mine(c, "done");
    }

    function pending() {
      return choiceState(chosen(live())) === "pending";
    }

    function paint() {
      var s = live(), a = s[field] || {}, c = chosen(s), ch = choiceState(c), who = taker(s);
      var waiting = ch === "pending";
      var on = waiting ? c.on : !!a.on;
      var closed = !free && !s.times.length;
      btn.hidden = closed;                    // 이 창을 지은 뒤 대화에서 보고를 내렸으면 고를 것이 없다
      btn.setAttribute("aria-checked", on ? "true" : "false");
      var val = document.getElementById(name + "-val");
      if (val) val.textContent = on ? "$switch_on" : "$switch_off";
      var to = document.getElementById(name + "-to");
      if (to) to.textContent = nowLine(a);
      var said = "", word = on ? "켭니다" : "끕니다";
      if (closed) said = "지금은 $times_off";
      else if (waiting && who === "hand") said = "곧 " + word;
      else if (waiting && who === "clock") said = "비서의 다음 확인(다음 보고 시각이나 로그온)에 " + word + " · 다시 누르시면 취소";
      else if (waiting) said = "비서의 확인이 한동안 돌지 않아 아직 안 바뀌었습니다 — 대화에서 「" + talk + "」 하시면 바로 바뀝니다";
      else if (ch === "stale") said = "창에서 고르신 뒤에 대화에서 바꾸셨습니다 — 창에서 고르신 것은 안 따릅니다";
      else if (ch === "done") said = (c.said || "") + " · " + stamp(c.done);
      var note = document.getElementById(name + "-said");
      if (note) note.textContent = said;
    }

    // 누르면 지금 보이는 것의 반대로 고름을 남기고, 아직 안 받은 고름을 되돌리면(걸린 것과 같아지면) 지운다 — 고른 적 없는 것과 같다
    if (btn) {
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();                           // 메뉴 줄 안의 스위치 — 누르면 고르기만 하고 그 칸을 펴거나 접지 않는다
        ev.stopPropagation();
        var s = live(), a = s[field] || {}, c = chosen(s);
        var waiting = choiceState(c) === "pending";
        var next = !(waiting ? c.on : !!a.on);
        try {
          if (waiting && next === !!a.on) store.removeItem(key);
          else store.setItem(key, JSON.stringify({ on: next, at: new Date().toISOString() }));
        } catch (e) {
          var note = document.getElementById(name + "-said");
          if (note) note.textContent = "고르신 것을 못 남겼습니다 — 대화에서 말씀해 주세요";
          return;
        }
        paint();
      });
    }

    return { on: !!btn,
             paint: function () { if (btn) paint(); },
             tick: function () { if (btn && pending()) paint(); } };
  }

  var Away = Switch("$away_key", "away", "away", function (a) {
    return a.on && a.address ? "$away_to_head" + a.address + "$away_to_tail" : "$away_off";
  }, "보고 메일로도 보내 줘 · 그만 보내");
  var Ecm = Switch("$ecm_key", "ecm", "ecm", function (a) {
    return a.on ? "$ecm_on" : "$ecm_off";
  }, "문서함 첨부 읽어 · 읽지 마");
  var App = Switch("$app_key", "copilot", "app", function (a) {
    return a.on ? "$app_on" : "$app_off";
  }, "보고는 Copilot 으로 해 줘 · Claude 로 해 줘", true);

  // 여는 앱마다 다른 설명 — 두 앱을 고르는 창이면 지금 고르심의 것, 아니면 지을 때의 것(`plain`)
  function hintOf(el, name, plain) {
    return (App.on && el.getAttribute(name + (live().app.on ? "-$app_cli" : "-$app_cli_claude"))) || plain;
  }

  // ── 비서에게 부탁하기 ──
  var Ask = (function () {
    // 부탁 — { words, at, brief(누른 창의 파일 이름), task?(카드의 일 번호), session?(이어 갈 세션) } · 창 곁의 손만 거둔다: 맡으면 taken 을, 다
    // 하면 { state, said, done } 을 적는다. 손이 없으면 남기지 않고 그 자리에서 못 열었다고 말한다 — 시계 판은 부탁을 안 거둔다(자리를 뜬 뒤에
    // 대화 창이 뜨면 놀란다). 누른 지 TAKE_MS 안에 손이 안 맡으면 못 열었다고 맺어 둔다 — 손도 그보다 늦은 부탁은 안 연다. 맡은 뒤
    // ASK_OPEN_MS 안에 안 끝나면 손이 멈춘 것이다. 칸에 치신 말은 그 말 그대로, 추천 · 카드의 「대화로 열기」 · 「대화로 이어 가기」는 창을
    // 지을 때 그 카드의 근거까지 지어 둔 말(data-*)로 남긴다 — 한 번에 하나다
    var ASK = "$ask_key", ASK_OPEN_MS = Number("$ask_open_ms");
    var ASK_ECHO = 60;                                 // 끝의 말 앞에 다시 보이는 친 말의 글자 수 — 긴 부탁도 끝의 말이 묻히지 않게
    var askBox = document.getElementById("ask");
    var askIn = document.getElementById("ask-in"), askGo = document.getElementById("ask-go");
    var ASK_SAID = {
      opening: "대화를 여는 중입니다…",
      noHand: "대화를 열지 못했습니다 — 이 창을 돕는 비서 프로그램이 멈춰 있습니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 여기서 다시 하실 수 있습니다.",
      // 누를 때는 손이 살아 있었는데 끝내 안 맡았다 — 다른 누름(일정 넣기 따위)을 하느라 늦었을 수도, 그 사이 멈췄을 수도 있다
      noAnswer: "대화를 열지 못했습니다 — 이 창을 돕는 비서 프로그램이 답하지 않았습니다. 다시 눌러 주시고, 그래도 안 되면 대화에서 「보고해 줘」 로 보고를 다시 띄워 주세요.",
      // 손이 맡은 뒤 끝을 안 적었다 — 여는 도중에 멈췄으면 대화가 열렸을 수도 있다. 모르는 것을 「못 열었다」로 말하지 않는다
      unknown: "대화가 열렸는지 확인하지 못했습니다 — 이 창을 돕는 비서 프로그램이 답하지 않았습니다. VS Code 나 Copilot 창을 보시고 안 열렸으면 다시 눌러 주세요.",
      unsaved: "부탁을 못 남겼습니다 — 대화에서 말씀해 주세요"
    };
    var askHere = null;                                // 이 창에서 방금 못 연 부탁 — 저장소에 안 남긴 것 { words, said, task }
    var askSeen = "";                                  // 끝을 받아 칸을 맞춘 부탁(누른 때) — 그 뒤 새로 치시는 글은 안 건드린다
    var topId = askIn ? askIn.getAttribute("data-top") || "" : "";

    function askRecord() {
      var v = ownPress(ASK);
      return v && typeof v.words === "string" ? v : null;
    }

    function askWaiting() {
      var v = askRecord();
      return !!v && !v.done && !overdue(v, ASK_OPEN_MS);
    }

    function askLine(words, text, cls) {
      var said = document.getElementById("ask-said");
      said.textContent = "";
      said.className = "ask-said" + (cls ? " " + cls : "");
      if (!text) return;
      var first = words.split("\n")[0];                // 카드의 근거까지 지은 말은 첫 줄(그 일)만 다시 보인다
      said.appendChild(el("q", "", first.length > ASK_ECHO ? first.slice(0, ASK_ECHO) + "…" : first));
      said.appendChild(document.createTextNode(" — " + text));
    }

    // 추천 — 칸이 비어 있고 그 일을 아직 안 열었으면 흐린 글 · 「추천」 표 · 그 카드를 대는 설명이 선다. 치시는 순간 사라지고, 비우면 다시 선다
    function topShown() {
      var v = askRecord();
      return !!topId && !askIn.value && !(v && v.task === topId && v.done && v.state === "$opened");
    }

    function paintSuggest() {
      var hint = document.getElementById("ask-hint");
      if (!topId) {
        hint.textContent = hintOf(askIn, "data-hint", hint.textContent);
        return;
      }
      var on = topShown();
      askIn.placeholder = on ? askIn.getAttribute("data-top-line") : askIn.getAttribute("data-plain");
      askIn.classList.toggle("suggest", on);
      var tag = document.getElementById("ask-tag");
      if (tag) tag.hidden = !on;
      var name = on ? "data-top-hint" : "data-hint";
      hint.textContent = hintOf(askIn, name, askIn.getAttribute(name));
    }

    function paintAsk() {
      var v = askRecord();
      if (v && !v.done && !v.taken && overdue(v, ASK_OPEN_MS)) {    // 손이 끝내 안 맡았다 — 맺어 둔다(늦게 뜬 손이 열지 않게)
        try {
          store.setItem(ASK, JSON.stringify(Object.assign({}, v, { done: new Date().toISOString(), state: "noanswer", said: ASK_SAID.noAnswer })));
        } catch (e) { /* 못 적어도 손이 늦은 부탁은 안 연다 */ }
        v = askRecord();
      }
      var waiting = !!v && !v.done && !overdue(v, ASK_OPEN_MS);
      var hint = document.getElementById("ask-hint");
      askIn.disabled = waiting;
      askGo.disabled = waiting;
      askGo.textContent = waiting ? "여는 중…" : "$talk_go";
      paintSuggest();
      hint.hidden = waiting || !!askHere || (!!v && !topShown());
      if (waiting) {
        if (!askIn.value && !v.task) askIn.value = v.words;
        askLine(v.words, "", "");
        document.getElementById("ask-said").textContent = ASK_SAID.opening;
        return;
      }
      if (askHere) {
        askLine(askHere.words, askHere.said, "no");
        return;
      }
      if (!v) {
        askLine("", "", "");
        return;
      }
      var opened = v.done && v.state === "$opened";
      if (askSeen !== v.at) {                          // 끝을 처음 받았다 — 연 부탁은 칸을 비우고, 못 연 부탁은 다시 누르시게 말을 둔다
        askSeen = v.at;
        askIn.value = opened ? "" : (askIn.value || (v.task ? "" : v.words));
        paintSuggest();
      }
      askLine(v.words, v.done ? (v.said || "") : v.taken ? ASK_SAID.unknown : ASK_SAID.noAnswer, opened ? "ok" : "no");
    }

    // 부탁 하나를 남긴다 — 손이 없거나 못 남기면 그 자리에서 말한다(askHere). 여는 중이면 아무것도 안 한다
    function sendAsk(words, task, session) {
      if (!words || askWaiting()) return;
      askHere = null;
      var rec = { words: words, at: new Date().toISOString(), brief: pageName() };
      if (task) rec.task = task;
      if (session) rec.session = session;
      if (!handAlive()) {
        askHere = { words: words, said: ASK_SAID.noHand, task: task || "" };
      } else {
        try {
          store.setItem(ASK, JSON.stringify(rec));
        } catch (e) {
          askHere = { words: words, said: ASK_SAID.unsaved, task: task || "" };
        }
      }
      paintAll();
    }

    if (askBox) {
      document.getElementById("ask-off").hidden = true;
      askBox.hidden = false;
      askIn.addEventListener("input", paintSuggest);
      askGo.addEventListener("click", function () {
        var words = askIn.value.trim();
        if (!words && topShown()) {
          sendAsk(askIn.getAttribute("data-top-words"), topId, "");
          return;
        }
        if (!words || askWaiting()) {
          askIn.focus();
          return;
        }
        sendAsk(words, "", "");
      });
    }

    return { box: askBox, on: !!askBox, record: askRecord, waiting: askWaiting, send: sendAsk, here: function () { return askHere; },
             paint: function () { if (askBox) paintAsk(); },
             pending: function () { var v = askBox ? askRecord() : null; return !!(v && !v.done); } };
  })();

  // ── 여쭐 것에 답하기 ──
  // 절 끝 「답하기」 — 고르신 물음(처음엔 다 골라 둠)을 한 부탁으로 묶어 부탁 칸의 길(Ask.send)로 연다. VS Code 새 대화의 입력 칸에 물음마다
  // 「→ 」가 채워지고, 사람이 답을 이어 써 보낸다(Copilot 앱도 같고, Copilot CLI 는 받자마자 물음마다 답을 여쭌다). 부탁 칸이 선 창(손이 부탁을 거둘 수 있는 창)에서만 칸과 단추를 꺼낸다
  var Answer = (function () {
    var paints = [];
    function paint() { paints.forEach(function (p) { p(); }); }
    var ANSWER_HEAD = "여쭐 것에 답합니다 — 물음마다 → 뒤에 답을 이어 썼습니다";
    var bars = document.querySelectorAll(".answer-bar");
    if (!Ask.on || !bars.length) return { paint: paint };
    Array.prototype.forEach.call(bars, function (bar) {
      var sec = bar.closest("section");
      if (!sec) return;
      Array.prototype.forEach.call(sec.querySelectorAll(".ask-pick"), function (p) { p.hidden = false; });
      bar.hidden = false;
      var note = bar.querySelector(".answer-note"), built = note.textContent, busy = false;
      function rest() { if (!busy) note.textContent = hintOf(note, "data-hint", built); }
      paints.push(rest);
      rest();
      bar.querySelector(".answer-go").addEventListener("click", function () {
        var picked = Array.prototype.filter.call(sec.querySelectorAll(".ask-pick input"), function (i) { return i.checked; });
        if (!picked.length) {
          note.textContent = "고르신 물음이 없습니다 — 답하실 물음을 골라 주세요.";
          return;
        }
        if (Ask.waiting()) {
          note.textContent = "앞의 부탁을 여는 중입니다 — 끝나면 다시 눌러 주세요.";
          return;
        }
        var lines = [ANSWER_HEAD];
        picked.forEach(function (i, n) { lines.push((n + 1) + ". " + i.getAttribute("data-q") + "\n   → "); });
        Ask.send(lines.join("\n"), "", "");
        note.textContent = Ask.here() ? Ask.here().said : "고르신 물음으로 새 대화를 엽니다 — 왼쪽 목록의 「비서에게 부탁하기」에 여는 상태가 섭니다.";
        busy = true;
        if (!Ask.here()) setTimeout(function () { busy = false; rest(); }, 15000);
      });
    });
    return { paint: paint };
  })();

  // ── 결재 창 열기 ──
  var Appr = (function () {
    // 누름 — APPR<문서 id> 에 { at, brief(누른 창의 파일 이름) }. 창 곁의 손만 거둔다: 맡으면 taken 을, 다 하면 { state(opened · failed · session),
    // said, done } 을 적는다. 손이 없으면 남기지 않고 그 자리에서 대화로 가시라고 말한다 — 시계 판은 안 거둔다(자리를 뜬 뒤에 창이 뜨면 놀란다).
    // 누른 지 TAKE_MS 안에 손이 안 맡으면 못 띄웠다고 맺는다 — 손도 그보다 늦은 누름은 안 맡는다. 띄운 뒤에도 다시 누르실 수 있다(창을 닫으셨을 때)
    var APPR = "$appr_prefix", OPEN_MS = Number("$appr_open_ms");   // 손이 결재 손을 기다리는 시한 + 맡는 틈
    var SAID = {
      opening: "결재 창을 띄우는 중입니다…",
      noHand: "결재 창을 띄우는 비서 프로그램이 이 창 곁에 없습니다 — 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다",
      noAnswer: "결재 창을 띄우는 비서 프로그램이 답하지 않았습니다 — 다시 눌러 주시고, 그래도 안 되면 대화에서 말씀해 주세요",
      unknown: "결재 창이 떴는지 확인하지 못했습니다 — 평소 Edge 를 보시고 없으면 다시 눌러 주세요",
      unsaved: "누름을 못 남겼습니다 — 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다"
    };
    var buttons = Array.prototype.slice.call(document.querySelectorAll("button.appr-go[data-appr]"));
    var here = {};                                     // 이 창에서 남기지 못한 누름의 말 — 문서 id 마다

    function paintOne(b) {
      var doc = b.getAttribute("data-appr"), v = ownPress(APPR + doc);
      var said = b.parentNode.querySelector(".appr-said");
      var waiting = !!v && !v.done && !overdue(v, OPEN_MS);
      b.hidden = false;
      b.disabled = waiting;
      var text = "", cls = "";
      if (here[doc]) { text = here[doc]; cls = "no"; }
      else if (waiting) text = SAID.opening;
      else if (v && v.done) { text = v.said || ""; cls = v.state === "$opened" ? "ok" : "no"; }
      else if (v) { text = v.taken ? SAID.unknown : SAID.noAnswer; cls = "no"; }
      said.textContent = text ? " " + text : "";
      said.className = "appr-said" + (cls ? " " + cls : "");
    }

    function press(b) {
      var doc = b.getAttribute("data-appr"), v = ownPress(APPR + doc);
      if (v && !v.done && !overdue(v, OPEN_MS)) return;
      delete here[doc];
      if (!handAlive()) here[doc] = SAID.noHand;
      else {
        try { store.setItem(APPR + doc, JSON.stringify({ at: new Date().toISOString(), brief: pageName() })); }
        catch (e) { here[doc] = SAID.unsaved; }
      }
      paintAll();
    }

    buttons.forEach(function (b) { b.addEventListener("click", function () { press(b); }); });

    return { on: buttons.length > 0,
             paint: function () { buttons.forEach(paintOne); },
             pending: function () { return buttons.some(function (b) { var v = ownPress(APPR + b.getAttribute("data-appr")); return !!(v && !v.done); }); } };
  })();

  // ── 메일 열기 ──
  var Mail = (function () {
    // 보고 글의 메일 링크(data-mail)는 늘 그대로의 링크다. 창 곁의 손이 살아 있으면 누름을 MAIL<메일 번호> 에 { at, brief } 로 남기고, 손이 사내
    // 세션이 사는 Edge(보고 뒤 로그인을 돌려줬으면 평소 Edge)에 연다 — 이 창은 비서 쪽 Edge 에 떠, 돌려준 뒤 그대로 열면 로그인 창에 떨어진다.
    // 누르는 그 자리에서 빈 탭 하나를 쥔다: 손이 열었으면 닫고, 못 열었거나 늦으면(맡기 전 TAKE_MS · 맡은 뒤 OPEN_MS) 그 탭을 링크로 보낸다 —
    // 누름 밖의 때에 새로 여는 창은 팝업 차단에 막혀, 누른 링크가 아무 일도 안 하는 판이 된다
    var KEY = "$mail_prefix", OPEN_MS = Number("$mail_open_ms");
    var links = Array.prototype.slice.call(document.querySelectorAll("a[data-mail]"));
    var waiting = {};                                  // 손을 기다리는 누름 — 메일 번호 → { href, w(쥔 탭) }

    function settle(unid, open) {
      var got = waiting[unid];
      delete waiting[unid];
      if (!got || !got.w) return;
      try { if (open) got.w.location.href = got.href; else got.w.close(); } catch (e) { /* 사람이 그 탭을 닫았다 */ }
    }

    links.forEach(function (a) {
      a.addEventListener("click", function (ev) {
        var unid = (a.getAttribute("data-mail") || "").toUpperCase();
        if (!UNID.test(unid) || !store || !handAlive() || ev.ctrlKey || ev.shiftKey || ev.metaKey || ev.altKey) return;
        ev.preventDefault();
        if (waiting[unid]) return;                     // 앞 누름을 손이 하는 중 — 덮으면 손의 끝을 잃고 두 번 연다
        try { store.setItem(KEY + unid, JSON.stringify({ at: new Date().toISOString(), brief: pageName() })); }
        catch (e) { window.open(a.href, "_blank", "noopener,noreferrer"); return; }
        var w = window.open("", "_blank");
        if (w) {
          try { w.opener = null; w.document.title = "메일을 여는 중"; w.document.body.textContent = "메일을 여는 중입니다…"; } catch (e) { /* 빈 탭이면 된다 */ }
        }
        waiting[unid] = { href: a.href, w: w };
      });
    });

    return { on: links.length > 0,
             tick: function () {
               Object.keys(waiting).forEach(function (unid) {
                 var v = ownPress(KEY + unid);
                 if (!v) settle(unid, true);
                 else if (v.done) settle(unid, v.state !== "$opened");
                 else if (overdue(v, OPEN_MS)) settle(unid, true);
               });
             },
             pending: function () { return Object.keys(waiting).length > 0; } };
  })();

  // ── 맡길 일 ──
  var Tasks = (function () {
    // 누름 — RUN<창 이름>~<누른 때(ms)> 에 { at, brief, ids(그 차례대로 할 일의 번호), cal(같이 누른 「일정 넣기」 줄의 번호 — 창의 그림만 쓴다),
    // picks(메일의 글이 선 일마다 고르신 말들 — 글에 선 차례), how(batch) }. 창 곁의 손이 맡으면 taken 을, 하는 동안 TASK<창 이름>/<번호> 에 일마다 { run, state, at, said, items, facts,
    // more, session } 을, 다 하면 누름에 { ended, end, said } 를 적는다. 손이 없으면 누를 때 맺어 두고(end $press_nohand), 누른 지 RUN_TAKE_MS 안에
    // 손이 안 맡으면 창이 맺는다($press_noanswer) — 손도 그보다 늦은 누름은 안 맡는다. 맡은 뒤 손의 숨 표가 끊기면 창은 맺지 않는다 — 뒤의 실행은
    // 손과 따로 돌아, 창이 아는 것은 연락이 끊겼다는 것뿐이다. 끝을 듣지 못한 일은 「알 수 없음」으로 서고 다시 맡기기를 내지 않는다 — 손이
    // 돌아오면 손이 적는 끝이 선다. 「일정 넣기」 줄은 이 누름에 안 들고 제 누름(위 「일정 넣기」)을 남긴다.
    // 결과의 글은 글자(textContent)로만 세우고, 링크는 32자리 메일 번호에서만 짓는다
    var RUN = "$run_prefix", TASK = "$task_prefix", RUN_TAKE_MS = Number("$run_take_ms"), REFUSED = "$press_refused";
    var OPENED = Date.now();                           // 이 창이 선 때 — 다시 연 창은 손이 숨 표를 적을 틈을 준 뒤에야 손과 연락이 끊겼다고 읽는다
    var taskRows = Array.prototype.slice.call(document.querySelectorAll(".todo-row[data-t]"));
    var talkRows = Array.prototype.slice.call(document.querySelectorAll(".todo-row[data-talk]"));
    var board = document.getElementById("board");
    var PICK = "$pick_prefix";                         // 메일의 글에서 고르신 말 — PICK<창 이름>/<번호> 에 [{ v, own }]. 누름이 그 말(picks)을 싣고 간다
    var letters = {};                                  // 일의 번호 → 그 글의 정하실 말 칸들
    Array.prototype.forEach.call(document.querySelectorAll(".letter[data-letter]"), function (sheet) {
      letters[sheet.getAttribute("data-letter")] = Array.prototype.slice.call(sheet.querySelectorAll(".pick"));
    });
    var ticked = {};                                   // 표시를 푸신 줄 — 이 창에서만(맡기기 전의 고름이라 남기지 않는다)
    var pressedHere = false;
    var states = {};                                   // 일마다 맨 나중에 그린 상태(`rowState` 의 st) — 시간표가 읽는다
    var tasksBusy = false;                             // 걸린 누름 · 기다리는 「일정 넣기」가 있나 — 있으면 2초마다 다시 그린다
    var PILL = { wait: ["기다림", ""], $card_doing: ["하는 중", "wait"], $card_done: ["됨", "ok"], $card_asked: ["여쭐 것", "need"], $card_failed: ["못 함", "no"],
                 stopped: ["못 함", "no"], $card_unsure: ["확인 안 됨", "no"], nohand: ["못 맡김", "no"], late: ["지남", ""], lost: ["알 수 없음", "wait"] };
    var W = {
      go: "표시한 {n}건 맡기기",
      blank: "글에 고르실 말이 {n}곳 남았습니다 — 고르시면 맡기실 수 있습니다", blankTag: "고르실 말 {n}",
      running: "하는 중 · {n}건 가운데 {k}건 끝", done: "다 함 · {n}건 · {t}", asked: "여쭐 것 {n}건", nohand: "못 맡김", stopped: "못 끝냄",
      pressed: "맡겼습니다 · {t} — 위에서부터 차례로 합니다. 창을 닫으셔도 계속하고, 다시 여시면 결과가 그대로 서 있습니다.",
      runningSaid: "{t} 에 맡기셨습니다 — 끝난 것은 카드마다 섰습니다. 창을 닫으셔도 계속합니다.",
      reopened: "{t} 에 맡기신 일을 아직 하고 있습니다 — 끝난 것은 카드마다 섰습니다.",
      allDone: "결과는 카드마다 섰습니다.", calWait: "맡기신 일의 결과는 카드마다 섰고, 「일정 넣기」는 아직 기다립니다 — 그 줄에 까닭이 있습니다.", teams: " Teams 회의({c})는 Teams 에서 보내셔야 잡힙니다.",
      askedSaid: "{d}건은 했고, {n}건은 여쭐 것이 있어 멈췄습니다 · {t} — {c}.",
      nohandSaid: "맡기지 못했습니다 — 이 창을 돕는 비서 프로그램이 멈춰 있습니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 여기서 맡기실 수 있습니다.",
      noanswerSaid: "맡기지 못했습니다 — 이 창을 돕는 비서 프로그램이 받지 않았습니다. 다시 맡겨 주시고, 그래도 안 되면 대화에서 「보고해 줘」 로 보고를 다시 띄워 주세요.",
      login: "비서 쪽 사내 세션이 끊겨 {t} 에 멈췄습니다 — {counts}. Edge 에서 메일을 한 번 열어 로그인을 살리신 뒤 다시 맡겨 주세요.",
      lost: "연락 끊김",
      lostSaid: "{t} 에 맡기신 일은 뒤에서 이어지고 있을 수 있습니다 — 이 창을 돕는 비서 프로그램과 연락이 끊겨 어디까지 됐는지 모릅니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 실제로 어떻게 됐는지가 카드마다 섭니다.",
      lostRow: "비서 프로그램과 연락이 끊겨 이 일이 어떻게 됐는지 아직 모릅니다 — 뒤에서 하고 있을 수 있습니다",
      died: "도중에 멈췄습니다 · {t} — 비서 프로그램이 끝까지 가지 못했습니다. {counts}.",
      diedApp: " {app} 로 돌던 판입니다 — 그 앱의 한도가 찼거나 로그인이 풀렸으면 「보고 맞추기」에서 앱을 바꾸신 뒤 다시 맡겨 주세요.",
      partly: "다 마쳤습니다 · {t} — {counts}. 까닭은 카드마다 섰습니다.",
      noVscode: "이 PC 에는 VS Code 의 Claude Code 도 Copilot 도 없어 여기서는 이어 가실 수 없습니다 — 쓰시는 대화 창에서 「그 일 이어서 해 줘」 하고 말씀해 주세요.",
      doing: "{t} 에 맡기셨습니다 — 끝나면 여기에 결과가 섭니다",
      failedLogin: "사내 로그인이 끊겨 하지 못했습니다 · {t} — 바뀐 것은 없습니다",
      failedStop: "하지 않았습니다 — 앞의 일 도중에 비서 프로그램이 멈췄습니다. 바뀐 것은 없습니다",
      failedElse: "하지 못했습니다 · {t} — 바뀐 것은 없습니다",
      askedHead: "여쭐 것이 있어 멈췄습니다 · {t}", unsureHead: "도중에 멈춰 됐는지 확인하지 못했습니다 · {t}",
      unsureMore: "「대화로 이어 가기」를 누르시면 비서가 그 일이 됐는지부터 확인합니다 — 다시 맡기시면 같은 일이 두 번 될 수 있습니다.",
      contHint: "작업 폴더에서 이 일의 대화가 열립니다(VS Code 나 Copilot 창) — 여기까지 본 것을 그대로 든 채로요. 그 창은 이 창 뒤에 뜰 수 있습니다.",
      cont: "대화로 이어 가기", talk: "$talk_go", opening: "여는 중…", opened: "열었습니다 · {t}",
      askedWords: "{kind} — {line}\n이 일을 이어서 해 줘. 비서가 멈춘 까닭: {why}", unsureWords: "{kind} — {line}\n이 일을 하다 도중에 멈춰 됐는지 모릅니다 — 됐는지부터 확인해 줘."
    };

    function hm(iso) {
      var d = new Date(iso || "");
      return isNaN(d.getTime()) ? "" : two(d.getHours()) + ":" + two(d.getMinutes());
    }

    function cardOf(row, short) {
      var c = row.getAttribute("data-c"), t = row.getAttribute("data-title") || "";
      return c ? (short ? "카드 " + c : "카드 " + c + " 「" + t + "」") : "「" + t + "」";
    }

    // 이 창의 누름 — 누른 차례로. 맺어야 할 누름(늦었다 · 손이 멈췄다)은 여기서 맺는다
    function allRuns() {
      var out = [], page = pageName();
      for (var i = 0; i < store.length; i++) {
        var k = store.key(i);
        if (!k || k.indexOf(RUN) !== 0) continue;
        var v = parse(k);
        if (v && v.brief === page && Array.isArray(v.ids)) out.push({ key: k, id: k.slice(RUN.length), v: v });
      }
      out.sort(function (a, b) { return time(a.v.at) - time(b.v.at); });
      return out.map(function (r) {
        var v = r.v;
        if (v.ended) return r;
        // 맡지 않은 늦은 누름만 맺는다 — 손도 그 누름은 안 맡는다. 맡은 누름의 끝은 손만 적는다(`contactLost`)
        var end = !v.taken && !(Date.now() - time(v.at) < RUN_TAKE_MS) ? "$press_noanswer" : "";
        if (!end) return r;
        r.v = Object.assign({}, v, { ended: new Date().toISOString(), end: end });
        try { store.setItem(r.key, JSON.stringify(r.v)); } catch (e) { /* 못 적어도 그린 것은 같다 */ }
        return r;
      });
    }

    // 맡긴 누름의 손과 연락이 끊겼나 — 손의 숨 표가 끊겼다. 막 연 창은 손이 숨 표를 적을 틈을 준다: 창을 닫은 동안 손은 숨 표를 못 적었을 뿐이다
    function contactLost(v) {
      return !!v.taken && !v.ended && !handAlive() && Date.now() - OPENED >= HAND_STALE_MS;
    }

    function taskRec(id) {
      return parse(TASK + pageName() + "/" + id);
    }

    // 줄 하나의 지금 — { st, rec, run, note, cls, at, cal }. st: idle · late · wait · $card_doing · $card_done · $card_asked · $card_failed · stopped · $card_unsure · nohand
    function rowState(row, runs) {
      var b = row.querySelector("button.put[data-key]");
      if (b) {
        var c = Cal.state(b, row.getAttribute("data-late") || "");
        c.cal = true;
        return c;
      }
      var id = row.getAttribute("data-t"), run = null;
      for (var i = runs.length - 1; i >= 0 && !run; i--) if (runs[i].v.ids.indexOf(id) >= 0) run = runs[i];
      if (!run) {
        if (row.hasAttribute("data-start") && startOf(row) <= Date.now()) return { st: "late", note: row.getAttribute("data-late") || "" };
        return { st: "idle" };
      }
      var rec = taskRec(id);
      if (!rec || rec.run !== run.id) rec = null;
      var s = rec ? rec.state : "", v = run.v;
      if (s === "$card_done" || s === "$card_asked" || s === "$card_failed" || s === "$card_unsure") return { st: s, rec: rec, run: run };
      if (v.ended) {
        if (v.end === "$press_nohand" || v.end === "$press_noanswer") return { st: "nohand", run: run };
        return { st: s === "$card_doing" ? "$card_unsure" : "$card_failed", rec: rec, run: run };
      }
      if (contactLost(v)) return { st: "lost", rec: rec, run: run };
      return { st: s === "$card_doing" ? "$card_doing" : "wait", rec: rec, run: run };
    }


    // 정하실 말 한 자리의 지금 말 — 안 고르셨으면 빈 글
    function picked(p) {
      var s = p.querySelector("select"), o = s.options[s.selectedIndex];
      return (o && o.getAttribute("data-own") ? p.querySelector("input").value : s.value).replace(/\s+/g, " ").trim();
    }

    function blanks(id) {
      return (letters[id] || []).filter(function (p) { return !picked(p); }).length;
    }

    function paintPick(p) {
      var s = p.querySelector("select"), o = s.options[s.selectedIndex];
      p.querySelector("input").hidden = !(o && o.getAttribute("data-own"));
      p.classList.toggle("open", !picked(p));
    }

    function keepPicks(id) {
      try {
        store.setItem(PICK + pageName() + "/" + id, JSON.stringify(letters[id].map(function (p) {
          return { v: picked(p), own: !p.querySelector("input").hidden };
        })));
      } catch (e) { /* 못 남겨도 이 창에서는 고르신 대로 맡긴다 */ }
    }

    function restorePicks(id) {
      var kept = parse(PICK + pageName() + "/" + id);
      letters[id].forEach(function (p, n) {
        var k = Array.isArray(kept) && kept[n], s = p.querySelector("select");
        if (k && typeof k.v === "string") {
          for (var i = 0; i < s.options.length; i++) {
            var own = !!s.options[i].getAttribute("data-own");
            if (k.own ? own : !own && s.options[i].value === k.v) { s.selectedIndex = i; break; }
          }
          if (k.own) p.querySelector("input").value = k.v;
        }
        paintPick(p);
      });
    }

    // 결과의 몸 — said(문단 · 줄바꿈으로 가른다) · items([{label, unid, note}] — 메일 하나에 한 줄) · facts([[이름, 값]]) · more(회색 끝말)
    function resultBody(rec, cls) {
      var body = el("div", cls);
      String(rec.said || "").split("\n").forEach(function (p) { if (p.trim()) body.appendChild(el("p", "", p)); });
      if (Array.isArray(rec.items) && rec.items.length) {
        var ul = el("ul");
        rec.items.forEach(function (it) {
          if (!it || typeof it !== "object") return;
          var li = el("li");
          li.appendChild(mailLink(String(it.label || ""), String(it.unid || "")));
          if (it.note) li.appendChild(document.createTextNode(" — " + it.note));
          ul.appendChild(li);
        });
        body.appendChild(ul);
      }
      if (Array.isArray(rec.facts) && rec.facts.length) {
        var dl = el("dl", "facts");
        rec.facts.forEach(function (f) {
          if (!Array.isArray(f)) return;
          dl.appendChild(el("dt", "", String(f[0] || "")));
          dl.appendChild(el("dd", "", String(f[1] || "")));
        });
        body.appendChild(dl);
      }
      return body;
    }

    // 「대화로 이어 가기」 — 그 일의 줄 · 멈춘 까닭 · 카드의 근거를 채워 대화를 연다. 손이 세션을 적었으면 그 세션을 잇는다
    function contButton(row, x) {
      var id = row.getAttribute("data-t"), v = Ask.record(), mine = v && v.task === id;
      var b = el("button", "btn", W.cont);
      b.type = "button";
      if (mine && !v.done && Ask.waiting()) { b.textContent = W.opening; b.disabled = true; }
      else if (mine && v.done && v.state === "$opened") { b.textContent = fmt(W.opened, { t: hm(v.done) }); b.disabled = true; }
      else b.disabled = Ask.waiting();
      b.addEventListener("click", function () {
        var o = { kind: row.getAttribute("data-kind"), line: row.getAttribute("data-line"), why: (x.rec && x.rec.said) || "" };
        var words = fmt(x.st === "$card_asked" ? W.askedWords : W.unsureWords, o) + "\n\n" + (row.getAttribute("data-ev") || "");
        Ask.send(words, id, (x.rec && x.rec.session) || "");
      });
      return b;
    }

    function paintRun(row, box, x) {
      box.textContent = "";
      var head = "", cls = "", st = x.st;
      if (st === "$card_done") {
        head = row.getAttribute("data-head") + " · " + hm(x.rec.at) + (row.getAttribute("data-tail") || "");
        cls = "ok";
      } else if (st === "$card_asked") {
        head = fmt(W.askedHead, { t: hm(x.rec.at) });
        cls = "need";
      } else if (st === "$card_unsure") {
        head = fmt(W.unsureHead, { t: hm((x.rec && x.rec.at) || x.run.v.ended) });
        cls = "no";
      }
      box.hidden = !head;
      if (!head) return;
      box.appendChild(el("p", "run-head " + cls, head));
      if (st === "$card_done") box.appendChild(resultBody(x.rec, "run-body"));
      if (st === "$card_asked") {
        box.appendChild(resultBody({ said: x.rec.said, items: x.rec.items, facts: x.rec.facts }, "run-q"));
        if (x.rec.more) box.appendChild(el("p", "run-more", x.rec.more));
        box.appendChild(el("p", "run-more", Ask.box ? W.contHint : W.noVscode));
      }
      if (st === "$card_done" && x.rec.more) box.appendChild(el("p", "run-more", x.rec.more));
      if (st === "$card_unsure") {
        var r = x.rec || {};
        if ((r.facts && r.facts.length) || (r.items && r.items.length)) box.appendChild(resultBody(r, "run-body"));
        else box.appendChild(el("p", "run-more", r.said || (Ask.box ? W.unsureMore : W.noVscode)));
        if (r.more) box.appendChild(el("p", "run-more", r.more));
      }
      if ((st === "$card_asked" || st === "$card_unsure") && Ask.box) {
        var acts = el("div", "run-actions");
        acts.appendChild(contButton(row, x));
        box.appendChild(acts);
      }
    }

    function rowNote(x) {
      var st = x.st;
      if (x.cal) return st === "idle" ? ["", ""] : [x.note || "", x.cls || ""];
      if (st === "late") return [x.note || "", "no"];
      if (st === "nohand") return [x.run.v.end === "$press_nohand" && !handAlive() ? W.nohandSaid : W.noanswerSaid, "no"];
      if (st === "$card_doing") return [fmt(W.doing, { t: hm(x.run.v.at) }), ""];
      if (st === "lost") return [W.lostRow, ""];
      if (st === "$card_failed") {
        if (x.rec && x.rec.said) return [x.rec.said, "no"];
        var v = x.run.v;
        if (v.end === "$press_session") return [fmt(W.failedLogin, { t: hm(v.ended) }), "no"];
        return [v.end === "$press_stopped" ? W.failedStop : fmt(W.failedElse, { t: hm(v.ended) }), "no"];
      }
      return ["", ""];
    }

    // 목록에 넣어 맡길 수 있는 줄 — 맡기기 전의 줄과 맡겼다가 못 한 줄. 못 맡긴 줄은 손이 받을 수 있을 때만(`nohandOk`)
    function pickable(st, nohandOk) {
      return st === "idle" || st === "$card_failed" || (st === "nohand" && nohandOk);
    }

    // 목록에 들었나 — 사람이 넣고 뺀 것이 먼저다. 아니면 맡긴 판이 없을 때는 다 들고, 판 뒤에는 그 판에서 못 한 줄만 든다 — 판 때 빼신 줄은
    // 빠진 채로 서고 넣으시면 든다(넣고 뺀 것은 이 창에서만 살아, 다시 연 창이 빼신 줄을 몰래 다시 넣지 않게)
    function inList(id, st, handed) {
      return ticked[id] !== undefined ? ticked[id] : !handed || st !== "idle";
    }

    function paintRow(row, x, i) {
      var st = x.st;
      var tickBox = row.querySelector(".todo-tick"), input = tickBox.querySelector("input");
      var go = row.querySelector("button.put"), chip = row.querySelector(".st");
      var note = row.nextElementSibling, box = note.nextElementSibling;
      tickBox.hidden = !i.tick;
      input.disabled = st === "late" || !!i.blank;
      input.checked = i.pick && i.on;
      go.hidden = !x.cancel;                           // 카드의 단추는 기다리는 「일정 넣기」를 거두는 것뿐이다 — 맡기기는 막대 하나에서
      chip.hidden = st === "idle" || !!x.cancel;
      if (!chip.hidden) {
        chip.textContent = PILL[st][0];
        chip.className = "st" + (PILL[st][1] ? " " + PILL[st][1] : "");
      }
      row.classList.toggle("muted", st === "late" || (i.tick && !input.checked));
      (letters[row.getAttribute("data-t")] || []).forEach(function (p) {   // 맡긴 글은 그 뒤에 안 바뀐다
        p.querySelector("select").disabled = p.querySelector("input").disabled = !pickable(st, true);
      });
      var n = i.blank ? [fmt(W.blank, { n: i.blank }), ""] : rowNote(x);
      note.textContent = n[0];
      note.className = "put-note" + (n[1] ? " " + n[1] : "");
      if (!x.cal) paintRun(row, box, x);
    }

    function paintBrow(li, row, x, i) {
      var st = x.st, id = row.getAttribute("data-t");
      var slot = li.querySelector(".b-tick"), stat = li.querySelector(".b-st");
      var input = slot.querySelector("input");
      if (i.tick && !input) {
        input = el("input");
        input.type = "checkbox";
        input.setAttribute("data-t", id);
        input.setAttribute("aria-label", row.querySelector(".todo-tick input").getAttribute("aria-label"));
        slot.appendChild(input);
      }
      if (input) {
        input.hidden = !i.tick;
        input.disabled = st === "late" || !!i.blank;
        input.checked = i.pick && i.on;
      }
      stat.textContent = "";
      if (st !== "idle") {
        var at = x.cal ? x.at : x.rec && x.rec.at;
        stat.appendChild(el("span", "st" + (PILL[st][1] ? " " + PILL[st][1] : ""), PILL[st][0] + (st === "$card_done" && at ? " · " + hm(at) : "")));
      }
      if (i.blank) stat.appendChild(el("span", "st need", fmt(W.blankTag, { n: i.blank })));
      li.classList.toggle("muted", st === "late" || (i.tick && !input.checked));
    }

    function counts(c) {
      var parts = [[c.done, "건은 했"], [c.unsure, "건은 됐는지 확인하지 못했"], [c.failed, "건은 하지 않았"]].filter(function (p) { return p[0]; });
      return parts.map(function (p, i) {
        var tail = i === parts.length - 1 ? "습니다" : "고";
        return p[0] + p[1] + tail + (p[1].indexOf("확인") >= 0 && c.unsureWhere ? "(" + c.unsureWhere + ")" : "");
      }).join(", ");
    }

    // 막대 — 맡긴 판이 없으면 목록의 셈과 누름, 판이 있으면 맨 나중 판의 지금과(그 판이 끝났으면) 남은 목록의 누름. 판이 돌거나 손과 연락이
    // 끊긴 동안은 목록을 닫는다 — 끝을 듣지 못한 일이 있는데 또 맡기면 같은 일이 두 번 된다. 줄마다 고를 수 있나 · 목록에 들었나를 `infos` 에 단다
    function paintBoard(infos, runs) {
      var handed = runs.length > 0, open = true, nohandOk = true;
      var chipText = "", chipCls = "", said = "", saidCls = "";
      if (handed) {
        var inBatch = {};
        runs.forEach(function (r) { r.v.ids.concat(Array.isArray(r.v.cal) ? r.v.cal : []).forEach(function (id) { inBatch[id] = true; }); });
        var B = infos.filter(function (i) { return inBatch[i.id]; }), c = { done: 0, asked: 0, failed: 0, unsure: 0, nohand: 0, busy: 0 };
        var last = runs[runs.length - 1].v, askedRows = [], unsureRows = [], teamsDone = [];
        B.forEach(function (i) {
          var st = i.x.st;
          if (st === "$card_done") c.done++;
          else if (st === "$card_asked") { c.asked++; askedRows.push(i); }
          else if (st === "$card_failed" || st === "stopped") c.failed++;
          else if (st === "$card_unsure") { c.unsure++; unsureRows.push(i); }
          else if (st === "nohand") c.nohand++;
          else if (st === "lost") c.lost = (c.lost || 0) + 1;
          if (!i.x.cal && (st === "wait" || st === "$card_doing")) c.busy++;
          if (i.x.cal && st === "wait") c.calWait = (c.calWait || 0) + 1;
          if (st === "$card_done" && i.row.getAttribute("data-kind") === "$kind_teams") teamsDone.push(cardOf(i.row, true));
        });
        c.unsureWhere = unsureRows.map(function (i) { return cardOf(i.row, true); }).join(" · ");
        var settled = B.filter(function (i) { return i.x.st !== "wait" && i.x.st !== "$card_doing"; }).length;
        var t = hm(last.ended || last.at);
        open = !c.lost && !c.busy;
        nohandOk = last.end !== "$press_nohand" || handAlive();   // 손이 멈춰 못 맡긴 줄은 손이 돌아와야 다시 맡긴다
        if (c.lost) {                                  // 손과 연락이 끊겼다 — 끝을 듣지 못한 일이 있는 동안 다시 맡기기를 내지 않는다
          chipText = W.lost; chipCls = "wait";
          said = fmt(W.lostSaid, { t: hm(last.at) });
        } else if (c.busy) {
          chipText = fmt(W.running, { n: B.length, k: settled });
          chipCls = "wait";
          said = pressedHere ? fmt(settled ? W.runningSaid : W.pressed, { t: hm(last.at) }) : fmt(W.reopened, { t: hm(last.at) });
        } else if (last.end === "$press_nohand" || last.end === "$press_noanswer") {
          chipText = W.nohand; chipCls = "no"; saidCls = "no";
          said = last.end === "$press_nohand" && !handAlive() ? W.nohandSaid : W.noanswerSaid;
        } else if (last.end === REFUSED) {             // 아무것도 넘기지 못했다 — 까닭은 일마다 같은 한 줄이다. 못 한 줄은 다시 맡길 수 있다
          chipText = W.nohand; chipCls = "no"; saidCls = "no";
          var why = B.filter(function (i) { return i.x.st === "$card_failed" && i.x.rec && i.x.rec.said; })[0];
          said = why ? why.x.rec.said : W.noanswerSaid;
        } else if (last.end === "$press_session" || last.end === "$press_stopped" || c.failed || c.unsure) {
          chipText = W.stopped; chipCls = "no"; saidCls = "no";
          said = fmt(last.end === "$press_session" ? W.login : last.end === "$press_stopped" ? W.died : W.partly, { t: t, counts: counts(c) });
          if (last.end === "$press_stopped" && App.on && last.cli) said += fmt(W.diedApp, { app: last.cli === "$app_cli" ? "$app_copilot" : "$app_claude" });
        } else if (c.asked) {
          chipText = fmt(W.asked, { n: c.asked }); chipCls = "need"; saidCls = "need";
          said = fmt(W.askedSaid, { d: c.done, n: c.asked, t: hm(askedRows[0].x.rec.at), c: askedRows.map(function (i) { return cardOf(i.row); }).join(" · ") });
        } else if (c.calWait) {                        // 맡긴 일은 다 됐고 「일정 넣기」만 제 손을 기다린다 — 그 줄의 말이 까닭을 댄다
          chipText = fmt(W.running, { n: B.length, k: settled });
          chipCls = "wait";
          said = W.calWait;
        } else {
          chipText = fmt(W.done, { n: B.length, t: t }); chipCls = "ok";
          said = W.allDone + (teamsDone.length ? fmt(W.teams, { c: teamsDone.join(" · ") }) : "");
        }
      }
      infos.forEach(function (i) {
        i.pick = open && pickable(i.x.st, nohandOk);
        i.blank = i.pick ? blanks(i.id) : 0;           // 안 고르신 말이 남은 글은 고르실 때까지 맡길 목록에 못 든다
        i.pick = i.pick && !i.blank;
        i.tick = i.pick || !!i.blank || (open && i.x.st === "late");   // 표시 칸이 서나 — 카드의 줄과 머리 막대의 줄이 같은 자로 선다
        i.on = inList(i.id, i.x.st, handed);
      });
      var pool = infos.filter(function (i) { return i.tick; });
      var on = pool.filter(function (i) { return i.pick && i.on; }), off = pool.filter(function (i) { return i.pick && !i.on; });
      var canGo = on.length + off.length > 0;
      // 맡길 줄이 없고 막대가 말할 거리도 없으면 막대를 안 세운다 — 「0건 · 표시한 0건 맡기기」는 누를 것이 없는 단추다.
      // 「일정 넣기」 줄은 제 누름으로 넣고 그 끝은 카드가 말한다
      var nothing = !handed && !canGo;
      board.querySelector(".bar").hidden = nothing;       // 일의 이름은 늘 보인다
      if (nothing) return;
      var chip = board.querySelector(".bar-st"), go = board.querySelector(".board-go"), s = board.querySelector(".board-said");
      chip.hidden = !chipText;
      chip.textContent = chipText;
      chip.className = "st bar-st" + (chipCls ? " " + chipCls : "");
      go.hidden = !canGo;
      go.textContent = fmt(W.go, { n: on.length });
      go.disabled = !on.length;
      go.onclick = function () { pressTasks(on); };
      s.hidden = !said;
      s.textContent = said;
      s.className = "board-said" + (saidCls ? " " + saidCls : "");
    }

    // 누름 — 목록에 든 줄 모두를 위에서부터. 「일정 넣기」 줄은 제 누름을 남기고, 나머지는 누름 하나에 차례대로 — 한 누름의 일들은 사내 로그인
    // 하나를 함께 쓴다(창 곁의 손 · 사람 없는 실행이 같은 빌림에 든다)
    function pressTasks(list) {
      if (!list.length) return;
      var ids = [], cal = [];
      try {
        list.forEach(function (i) {
          var b = i.row.querySelector("button.put[data-key]");
          if (b) { Cal.press(b); cal.push(i.id); } else ids.push(i.id);
        });
        var now = new Date(), rec = { at: now.toISOString(), brief: pageName(), ids: ids, cal: cal, how: "batch" };
        ids.forEach(function (id) {
          if (letters[id]) (rec.picks = rec.picks || {})[id] = letters[id].map(picked);
        });
        if (!ids.length) { rec.ended = rec.at; rec.end = "$press_done"; }            // 「일정 넣기」뿐인 누름 — 손이 맡을 일이 없다
        else if (!handAlive()) { rec.ended = rec.at; rec.end = "$press_nohand"; }
        store.setItem(RUN + pageName() + "~" + now.getTime(), JSON.stringify(rec));
      } catch (e) {
        var said = document.querySelector(".board-said");
        if (said) { said.hidden = false; said.textContent = "누름을 못 남겼습니다 — 대화에서 말씀해 주세요"; said.className = "board-said no"; }
        return;
      }
      list.forEach(function (i) { delete ticked[i.id]; });
      pressedHere = true;
      paintAll();
    }

    function paintTalks() {
      var v = Ask.record(), waiting = Ask.waiting(), here = Ask.here();
      talkRows.forEach(function (row) {
        var b = row.querySelector(".talk-go");
        if (!b) return;
        var id = row.getAttribute("data-talk"), mine = v && v.task === id, note = row.nextElementSibling, said = "";
        b.hidden = false;
        if (mine && !v.done && waiting) { b.textContent = W.opening; b.disabled = true; }
        else if (mine && v.done && v.state === "$opened") { b.textContent = fmt(W.opened, { t: hm(v.done) }); b.disabled = true; }
        else {
          b.textContent = W.talk;
          b.disabled = waiting;
          said = here && here.task === id ? here.said : mine && v.done ? v.said || "" : "";
        }
        note.textContent = said;
        note.className = "put-note" + (said ? " no" : "");
      });
    }

    function paintTasks() {
      var runs = allRuns();
      var infos = taskRows.map(function (r) { return { row: r, id: r.getAttribute("data-t"), x: rowState(r, runs) }; });
      if (board) paintBoard(infos, runs);
      var byId = {};
      infos.forEach(function (i) { byId[i.id] = i; states[i.id] = i.x.st; paintRow(i.row, i.x, i); });
      if (board) {
        Array.prototype.forEach.call(board.querySelectorAll(".brow[data-t]"), function (li) {
          var i = byId[li.getAttribute("data-t")];
          if (i) paintBrow(li, i.row, i.x, i);
        });
      }
      paintTalks();
      if (Day) Day.paint();
      tasksBusy = runs.some(function (r) { return !r.v.ended; }) || infos.some(function (i) { return i.x.st === "wait"; });
    }

    if (taskRows.length || talkRows.length) {
      document.addEventListener("change", function (e) {
        var i = e.target;
        if (!i.matches || !i.matches("input[data-t]")) return;
        ticked[i.getAttribute("data-t")] = i.checked;
        paintTasks();
      });
      Object.keys(letters).forEach(function (id) {
        restorePicks(id);
        letters[id].forEach(function (p) {
          function changed() { paintPick(p); keepPicks(id); paintTasks(); }
          p.querySelector("select").addEventListener("change", function () {
            changed();
            if (!p.querySelector("input").hidden) p.querySelector("input").focus();
          });
          p.querySelector("input").addEventListener("input", changed);
        });
      });
      taskRows.forEach(function (row) {
        row.querySelector("button.put").addEventListener("click", function () {
          var runs = allRuns(), x = rowState(row, runs);
          if (!x.cancel) return;
          try { Cal.cancel(row.querySelector("button.put[data-key]")); } catch (e) { /* 못 지워도 그린 것은 같다 */ }
          paintAll();
        });
      });
      talkRows.forEach(function (row) {
        var b = row.querySelector(".talk-go");
        if (b) b.addEventListener("click", function () { Ask.send(row.getAttribute("data-words"), row.getAttribute("data-talk"), ""); });
      });
    }

    return { on: !!(taskRows.length || talkRows.length),
             paint: function () { if (taskRows.length || talkRows.length) paintTasks(); },
             tick: function () { if (tasksBusy) paintTasks(); },
             stateOf: function (id) { return states[id] || ""; },
             talks: paintTalks };
  })();

  // ── 시간표 ── 지은 때의 자리(파이썬이 셈했다) 위에서 지금만 따라간다: 지난 토막을 흐리게 · 「지금」 표지 · 안 끝낸 할 일을 지금이나 다음 비는 시간으로 ·
  // 옮기신 자리 · 넘침의 말 · 맡긴 일이 되어 돌아온 일. 옮기신 자리는 이 보고의 것 하나만 남긴다
  Day = (function () {
    var day = document.getElementById("day");
    if (!day) return null;
    var MOVES = "$day_key", LATER = "later", MINUTE = 60 * 1000;
    var all = function (q, root) { return Array.prototype.slice.call((root || day).querySelectorAll(q)); };
    var works = all(".work"), slots = all(".slot[data-s]"), later = day.querySelector(".slot.later"), timed = slots.length > 0;
    var frees = slots.filter(function (s) { return s.classList.contains("free"); });
    var ready = day.querySelector(".ready"), painted = NaN, held = null;
    var num = function (e, name) { return Number(e.getAttribute(name)); };
    works.forEach(function (w) {
      w.home = w.closest(".slot");
      all("a", w).forEach(function (a) { a.draggable = false; });
    });
    slots.forEach(function (s) { s.word = s.querySelector(".tm").textContent; });

    // 자정에서 센 지금의 분 — 다른 날의 시간표면 NaN 이라 어느 토막도 지나지 않는다
    function nowMinute() {
      var d = new Date();
      return day.getAttribute("data-date") === d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()) ? d.getHours() * 60 + d.getMinutes() : NaN;
    }

    function moves() {
      var v = parse(MOVES);
      return v && v.page === pageName() && v.to && typeof v.to === "object" ? v.to : {};
    }

    function move(work, to) {
      var v = moves();
      v[work.getAttribute("data-anchor") + (work.getAttribute("data-back") || "")] = to;
      try { store.setItem(MOVES, JSON.stringify({ page: pageName(), to: v })); } catch (e) { return; }
      paint();
    }

    function lengthWords(n) {
      var h = Math.floor(n / 60), m = n % 60;
      return [h ? h + "시간" : "", m ? m + "분" : ""].filter(Boolean).join(" ") || "0분";
    }

    function doneNow(work) {
      var card = document.getElementById(work.getAttribute("data-anchor"));
      return !!card && (card.classList.contains("is-done") || card.classList.contains("is-later") || card.classList.contains("is-quiet"));
    }

    // 할 일이 적힌 토막 — 옮기신 자리가 먼저, 아니면 지은 자리
    function chosen(work, to) {
      var key = to[work.getAttribute("data-anchor") + (work.getAttribute("data-back") || "")];
      if (key === LATER && later) return later;
      return frees.filter(function (s) { return s.getAttribute("data-s") === key; })[0] || work.home;
    }

    // 적힌 토막이 지났고 안 끝낸 일인가 — 앞의 비는 시간으로 옮겨 앉는다
    function rolls(work, at, now) { return at !== later && !work.classList.contains("is-done") && num(at, "data-e") <= now; }

    // 옮겨 앉을 토막 — 걸리는 시간이 다 드는 다음 비는 시간, 없으면 바로 다음 것. `used` 는 토막마다 이미 앉은 안 끝낸 일의 분이다
    function ahead(work, at, now, used) {
      var next = frees.filter(function (s) { return num(s, "data-e") > now; });
      return next.filter(function (s) {
        return num(s, "data-e") - Math.max(num(s, "data-s"), now) - (used[s.getAttribute("data-s")] || 0) >= num(work, "data-min");
      })[0] || next[0] || at;
    }

    // 비서 칸은 첫 줄 곁에 서고, 두 칸에 걸친 줄 앞까지의 줄만큼 내려온다
    function spanHelper(slot) {
      var side = slot.querySelector(".mine > .helper"), n = 0;
      if (!side) return;
      all(".work:not([hidden])", slot).every(function (w) { return !w.classList.contains("with") && ++n; });
      side.style.setProperty("--span", Math.max(1, n));
    }

    function paintSlot(slot, now) {
      var s = num(slot, "data-s"), e = num(slot, "data-e"), blank = slot.querySelector(".blank");
      slot.classList.toggle("is-past", e <= now);
      slot.classList.toggle("is-now", s <= now && now < e);
      slot.querySelector(".tm").textContent = s <= now && now < e ? "$day_now" : slot.word;
      if (frees.indexOf(slot) < 0) return;
      var here = all(".work:not([hidden])", slot), need = 0;
      here.forEach(function (w) {
        var gone = w.classList.contains("is-done"), due = w.querySelector(".due"), late = !gone && w.hasAttribute("data-due") && num(w, "data-due") <= Math.max(s, now || 0);
        if (!gone) need += num(w, "data-min");
        if (!due) return;
        if (w.dueWords === undefined) { w.dueWords = due.textContent; w.dueLate = due.classList.contains("late"); }
        due.textContent = late && !w.dueLate ? "기한이 지난 자리입니다" : w.dueWords;
        due.classList.toggle("late", late || w.dueLate);
      });
      var over = need - (e - Math.max(s, now || 0));
      blank.hidden = here.length > 0 && !(need && over > 0 && !(e <= now));
      blank.textContent = here.length ? lengthWords(Math.max(0, over)) + "$day_over" : "$day_empty";
      blank.classList.toggle("late", here.length > 0);
    }

    function paintHands(now) {
      var jobs = all(".brow[data-t]").map(function (li) { return Tasks.stateOf(li.getAttribute("data-t")); });
      var open = jobs.filter(function (st) { return st === "idle"; }).length;
      if (jobs.length) day.querySelector(".cols .helper .s").textContent = open ? "맡기실 일 " + open : "맡기신 일 " + jobs.length;
      if (!ready) return;
      ready.hidden = !(now < num(ready, "data-until")) || !jobs.some(function (st) { return st === "idle" || st === "wait" || st === "$card_doing"; });
      ready.textContent = open ? "지금 맡기시면 " + ready.getAttribute("data-out") + "에 나오실 때 되어 있습니다" : ready.getAttribute("data-out") + "에 나오셔서 보시면 됩니다";
    }

    function paintTalk(b) {
      var go = document.querySelector('.todo-row[data-talk="' + b.getAttribute("data-go") + '"] .talk-go');
      var said = b.parentNode.querySelector(".day-said");      // 못 열었다는 말 — 카드는 접혀 있어 이 줄에서 보인다
      b.hidden = !go || go.hidden;
      if (!go) return;
      b.textContent = go.textContent;
      b.disabled = go.disabled;
      said.textContent = go.closest(".todo-row").nextElementSibling.textContent;
      said.hidden = !said.textContent;
    }

    function paint() {
      var now = nowMinute(), to = moves();
      painted = now;
      works.forEach(function (w) {
        w.classList.toggle("is-done", doneNow(w));
        if (w.hasAttribute("data-back")) w.hidden = Tasks.stateOf(w.getAttribute("data-back")) !== "$card_done";
      });
      if (timed) {
        var used = {}, at = works.map(function (w) { return chosen(w, to); });
        var take = function (w, slot) {
          var s = slot.getAttribute("data-s");
          if (s && !w.hidden && !w.classList.contains("is-done")) used[s] = (used[s] || 0) + num(w, "data-min");
        };
        works.forEach(function (w, i) { if (!rolls(w, at[i], now)) take(w, at[i]); });      // 제자리에 있는 일을 먼저 세어야 옮겨 앉을 일이 찬 토막에 안 든다
        works.forEach(function (w, i) { if (rolls(w, at[i], now)) take(w, at[i] = ahead(w, at[i], now, used)); });
        works.forEach(function (w, i) {
          var mine = at[i].querySelector(".mine");
          if (w.parentNode !== mine) mine.insertBefore(w, mine.querySelector(".opt, .blank"));
        });
        slots.forEach(function (s) { paintSlot(s, now); });
      }
      all(".slot.free").forEach(spanHelper);
      if (later) later.hidden = !later.querySelector(".work:not([hidden])") && !held;
      paintHands(now);
      all(".day-talk").forEach(paintTalk);
    }

    function slotName(slot) { return slot === later ? LATER : slot.getAttribute("data-s"); }

    // 판 맨 위의 「하실 때」 — 끌지 않고도 옮기시게. 시간표의 할 일 이름으로 연 판에만 선다
    function mover(link) {
      var work = link.closest(".work");
      if (!work || !timed) return null;
      var now = nowMinute(), box = el("label", "sheet-move", "하실 때"), pick = el("select");
      frees.concat(later || []).forEach(function (s) {
        if (num(s, "data-e") <= now && s !== later) return;
        var o = el("option", "", s === later ? "$day_later" : s.querySelector(".tm").textContent);
        o.value = slotName(s);
        o.selected = s.contains(work);
        pick.appendChild(o);
      });
      pick.addEventListener("change", function () { move(work, pick.value); });
      box.appendChild(pick);
      return box;
    }

    all(".day-talk").forEach(function (b) {
      b.addEventListener("click", function () {
        document.querySelector('.todo-row[data-talk="' + b.getAttribute("data-go") + '"] .talk-go').click();
        paint();
      });
    });
    if (timed) {
      var targets = frees.concat(later || []);
      works.forEach(function (w) {
        w.draggable = true;
        w.addEventListener("dragstart", function (e) { held = w; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ""); });
        w.addEventListener("dragend", function () { held = null; targets.forEach(function (s) { s.classList.remove("drop"); }); paint(); });
      });
      targets.forEach(function (s) {
        s.addEventListener("dragover", function (e) { if (held && !s.classList.contains("is-past")) { e.preventDefault(); s.classList.add("drop"); } });
        s.addEventListener("dragleave", function (e) { if (!s.contains(e.relatedTarget)) s.classList.remove("drop"); });
        s.addEventListener("drop", function (e) { if (held && !s.classList.contains("is-past")) { e.preventDefault(); move(held, slotName(s)); } });
      });
    }
    return { paint: paint, mover: mover,
             tick: function () { var now = nowMinute(); if (now !== painted && !(isNaN(now) && isNaN(painted)) && !held) paint(); } };
  })();

  // ── 다시 그리기 — 기능마다의 그리기를 차례대로 ──
  function paintAll() {
    Marks.paint();
    Times.paint();
    Lists.paint();
    Tasks.paint();
    Away.paint();
    Ecm.paint();
    App.paint();
    Ask.paint();
    Answer.paint();
    Appr.paint();
    if (Day) Day.paint();                            // 카드의 표시 · 맡긴 일의 상태를 읽으니 맨 뒤에 그린다
  }

  window.addEventListener("storage", paintAll);
  window.addEventListener("focus", paintAll);
  if (Tasks.on || Away.on || Ecm.on || App.on || Times.on || Ask.on || Appr.on || Mail.on || Day) {   // 걸린 누름 · 고름 · 부탁의 말이 손의 숨 표 · 흐른 때로 바뀐다 — 걸린 것이 없으면 안 그린다
    window.setInterval(function () {
      Tasks.tick();
      Away.tick();
      Ecm.tick();
      App.tick();
      Times.tick();
      if (Day) Day.tick();
      if (Mail.pending()) Mail.tick();               // 손은 이 탭의 저장소에 바로 쓴다 — 그 쓰기는 이 탭에 storage 사건을 안 일으킨다
      if (Appr.pending()) Appr.paint();
      if (Ask.pending()) {
        Ask.paint();
        Tasks.talks();
      }
    }, 2000);
  }
  paintAll();
})();
