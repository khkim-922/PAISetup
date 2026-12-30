// 보고 창에서 누르신 것을 이 창(file://)의 localStorage 에 남기고, 비서가 거둔 끝과 지금 모습(STATE)을 같은 저장소에서 읽어 다시 그린다. 창은 제가 못 읽는 파일의 형편을 그 길로만 안다.
// 메일에서 온 글로 HTML 을 짓지 않는다 — 글자(textContent)로만 옮기고, 링크는 32자리 메일 번호에서만 짓는다. 페이지의 CSP 가 이 글 그대로의 해시만 연다.
// 기능마다 제 함수 범위에 살고 바탕만 함께 쓴다 — 남의 기능은 그 기능이 돌려준 문으로만 부른다.
(function () {
  "use strict";
  // ── 바탕 — 열쇠 · 저장소 · 때의 꼴 · 지금 모습. 기능마다의 범위가 함께 쓴다 ──
  var PREFIX = "$done_prefix", STATE = "$state_key", HAND = "$hand_key", HAND_STALE_MS = Number("$hand_stale_ms"), TAKE_MS = Number("$ask_take_ms");
  var CLOCK = /$hhmm/;                               // 고르신 보고 시각의 꼴 — 거두는 손이 같은 꼴로 다시 거른다
  var UNID = /^$unid_hex$$/;
  var FRESH_CHECK_MS = 26 * 60 * 60 * 1000;          // 비서의 확인(시계 판)이 이만큼 안에 돌았으면 「다음 확인에 받는다」고 말한다(시계 판은 보고 시각마다 · 로그온할 때 돈다)
  var prefsBox = document.getElementById("prefs");

  function all(q, from) { return Array.from((from || document).querySelectorAll(q)); }

  function isOn(b) { return b.getAttribute("aria-pressed") === "true"; }

  function turn(b, on) { b.setAttribute("aria-pressed", on ? "true" : "false"); }

  // ── 한 틀 ── 고르신 것 하나가 머리의 다섯 날 · 왼쪽 목록의 줄 · 오른쪽 내용 칸에 함께 선다. 묶음의 이름을 누르시면(`held`) 다섯 날에서 그 묶음의 것만 도드라진다. 저장소가 없는 창에서도
  // 고르실 수 있다. 일마다의 자리(`at` — open 하실 차례 · busy 하는 중 · kept 해 두었고 마무리는 사람 몫 · over 끝났다)는 「맡길 일」이 정해 `arrange` 로 한 번에 넘기고, 목록의 차례 ·
  // 묶음의 수 · 탭의 수가 다 거기서 나온다
  var Frame = (function () {
    var BAR_MIN = 0.04;                                // 얹는 막대의 가장 짧은 폭(막대 전체에 견준 몫) — 15분짜리도 보이게
    var VIEW = "brief-view", BY_JOB = "$by_job";           // 고르신 묶는 법은 이 PC 의 이 Edge 에 남아 다음 보고의 창도 그대로 연다
    var pane = document.querySelector(".pane"), week = document.querySelector(".week"), sheets = all(".pane > .item"), rows = all(".row[data-job]");
    var tabBar = document.querySelector(".tabs"), tabs = all("[data-tab]", tabBar), lists = all(".list[data-tab]"), others = all(".list[data-by]");
    var openers = all(".open-sheet"), days = all("section[data-day]", week), ties = all(".tie", week), views = all(".view [data-view]");
    var most = Number(week.getAttribute("data-lines")), held = null;
    var at = {}, shown = "", home = "", homeTab = "", view = others.some(function (l) { return by(l) === kept(); }) ? kept() : BY_JOB;

    function kept() {
      try { return window.localStorage.getItem(VIEW); } catch (e) { return ""; }
    }

    function by(l) { return l.getAttribute("data-by"); }

    function tabOf(id) {
      var sheet = document.getElementById(id);
      return sheet ? sheet.getAttribute("data-tab") : "";
    }

    // 그날에 걸린 일들 — 일정에서 빼신 약속은 이제 그날에 없다
    function jobsOf(day) {
      return (day.getAttribute("data-jobs") || "").split(" ").filter(function (id) {
        return id && ties.some(function (t) { return t.getAttribute("data-job") === id && day.contains(t) && !t.hasAttribute("data-off"); });
      });
    }

    function moved(id) { return !!at[id] && at[id] !== "open"; }

    // 목록마다 지을 때의 차례 — 하시는 동안 줄이 옮겨 서도 「다음 일」은 이 차례를 따른다
    var laid = all(".list").map(function (l) { return { list: l, tab: l.getAttribute("data-tab"), seq: Array.from(l.children), tails: {} }; });

    function rowsIn(o) { return o.seq.filter(function (x) { return x.classList.contains("row"); }); }

    function jobOf(row) { return row.getAttribute("data-job"); }

    // 그 목록의 셈에 드는 줄인가 — 회의 목록은 선 줄을 다, 나머지는 하실 일로 세는 줄만
    function counts(o, id) { return o.list.hasAttribute("data-whole") || !document.getElementById(id).hasAttribute("data-count"); }

    // 그 줄이 이 목록에서 옮겨 서나 — 다른 탭의 일이 약속으로 한 번 더 선 줄은 제 날에 그대로 선다
    function own(o, id) { return !o.tab || tabOf(id) === o.tab; }

    // 그 일이 다섯 날에 선 줄들 — 일정에서 빼신 약속은 없다
    function tiesOf(id) { return ties.filter(function (t) { return t.getAttribute("data-job") === id && !t.hasAttribute("data-off"); }); }

    // 위에 안 그인 채 선 줄인가 — 끝난 일의 기한은 그인다
    function standing(tie) { return !tie.classList.contains("done"); }

    function dayOf(sheet) { return days.filter(function (d) { return d.getAttribute("data-day") === sheet.getAttribute("data-day"); })[0]; }

    // 그 묶음으로 지은 줄들 — 넘기셔서 목록의 밑으로 간 줄까지
    function rowsOf(head) {
      var seq = laid.filter(function (o) { return o.list.contains(head); })[0].seq, out = [];
      for (var n = seq.indexOf(head) + 1; n < seq.length && seq[n].classList.contains("row"); n++) if (!seq[n].hidden) out.push(seq[n]);
      return out;
    }

    // 그 머리 밑에 지금 선 줄들
    function rowsUnder(head) { return rowsOf(head).filter(function (x) { return !moved(jobOf(x)); }); }

    function holds(id) { return !!held && rowsUnder(held).some(function (x) { return jobOf(x) === id; }); }

    // 그날의 막대에 때를 얹는다 — `from` 은 때를 든 줄이나 장
    function overlay(day, from) {
      var start = Number(week.getAttribute("data-from")), whole = Number(week.getAttribute("data-to")) - start, mark = document.createElement("i");
      var part = function (name) { return Math.min(Math.max((Number(from.getAttribute(name)) - start) / whole, 0), 1); };
      var wide = Math.max(part("data-e") - part("data-s"), BAR_MIN);
      mark.className = "new";
      mark.style.left = Math.min(part("data-s"), 1 - wide) * 100 + "%";
      mark.style.width = wide * 100 + "%";
      day.querySelector(".bar").appendChild(mark);
    }

    // 고르신 것이 걸린 날이 밝아지고, 그 일의 때는 제 날의 막대에 얹힌다 — 답은 28일까지, 회의는 30일이면 28일이 밝고 막대는 30일에 선다. `from` 은 누르신 줄이나 날이다
    function light(sheet, from) {
      if (sheet.hasAttribute("data-off")) from = null;
      var mine = tiesOf(sheet.id), its = dayOf(sheet), listed = days.filter(function (d) { return jobsOf(d).indexOf(sheet.id) >= 0; });
      var day = from ? from.closest("section") : listed.indexOf(its) >= 0 ? its : listed[0] || its;
      var here = mine.filter(function (t) { return day && day.contains(t); }), tie = here.indexOf(from) >= 0 ? from : here[0];
      var spot = tie && tie.hasAttribute("data-s") ? tie : its && sheet.hasAttribute("data-s") && !sheet.hasAttribute("data-off") ? sheet : null;
      all(".bar .new", week).forEach(function (x) { x.remove(); });
      ties.forEach(function (t) { t.removeAttribute("aria-current"); });
      if (tie) tie.setAttribute("aria-current", "true");
      if (held) return lightGroup();
      days.forEach(function (d) {
        d.classList.toggle("on", d === day);
        turn(d.querySelector(".day"), d === day);
      });
      rows.forEach(function (x) { x.classList.toggle("that-day", !!day && jobsOf(day).indexOf(x.getAttribute("data-job")) >= 0); });
      if (spot) overlay(spot === tie ? day : its, spot);
    }

    // 누르신 묶음의 것이 걸린 날들이 밝고, 저마다의 때가 막대에 얹힌다. 넘기신 일도 위에서 안 그인 것(넣으신 약속 · 아직 안 보내신 답장의 기한)은 그날 그대로 걸려 있어 함께 센다
    function lightGroup() {
      var lit = [], up = [];
      rowsOf(held).forEach(function (row) {
        var sheet = document.getElementById(jobOf(row)), mine = tiesOf(sheet.id).filter(standing), its = sheet.hasAttribute("data-off") || moved(sheet.id) ? null : dayOf(sheet);
        var on = days.filter(function (d) { return mine.some(function (t) { return d.contains(t); }); });
        var timed = mine.filter(function (t) { return t.hasAttribute("data-s"); });
        timed.forEach(function (t) { overlay(t.closest("section"), t); });
        if (its && sheet.hasAttribute("data-s") && !timed.some(function (t) { return its.contains(t); })) overlay(its, sheet);
        if (!on.length && its) on = [its];
        lit = lit.concat(on);
        if (on.length) up.push(sheet.id);
      });
      days.forEach(function (d) {
        d.classList.toggle("on", lit.indexOf(d) >= 0);
        turn(d.querySelector(".day"), false);
      });
      var here = rowsOf(held);
      rows.forEach(function (x) { x.classList.toggle("that-day", up.indexOf(jobOf(x)) >= 0 && (here.indexOf(x) >= 0 || moved(jobOf(x)))); });
      held.querySelector("i").textContent = up.length ? "다섯 날에 " + up.length + "건" : "다섯 날엔 없음";
    }

    // 하루에 서는 줄 — 눈에 띌 것, 방금 넣으신 것부터. 고르신 것이 가려 있으면 불러내되 서 있던 줄은 그대로 둔다: 넘친 수는 마지막 줄의 끝으로 가고, 그래도 모자라면 두 줄이 한 자리를 나눠
    // 선다. ⚠ 서 있던 약속을 치우면 그 시간이 빈 것으로 보이고, 칸을 키우면 누르신 이름이 손 밑에서 달아난다
    function fit() {
      var ids = held ? rowsOf(held).map(jobOf) : shown ? [shown] : [], is = function (t) { return standing(t) && ids.indexOf(t.getAttribute("data-job")) >= 0; };
      var rank = function (t) { return t.classList.contains("hot") ? 0 : t.hasAttribute("data-put") ? 1 : 2; };
      week.classList.toggle("held", !!held);
      ties.filter(function (t) { return t.hasAttribute("data-off"); }).forEach(function (t) {   // 빼신 약속은 셈에서 빠지고 그인 채 남는다
        t.hidden = false;
        t.classList.remove("mine", "left", "right", "last");
      });
      days.forEach(function (day) {
        var here = ties.filter(function (t) { return day.contains(t) && !t.classList.contains("more") && !t.hasAttribute("data-off"); }), more = day.querySelector(".more");
        var over = here.length > most, first = here.slice().sort(function (a, b) { return rank(a) - rank(b); }).slice(0, over ? most - 1 : most);
        var stood = first.filter(is), called = here.filter(function (t) { return is(t) && first.indexOf(t) < 0; }).slice(0, most - stood.length);
        var shown = here.filter(function (t) { return first.indexOf(t) >= 0 || called.indexOf(t) >= 0; }), tight = over && shown.length >= most;
        var mine = shown.filter(is), rest = shown.filter(function (t) { return !is(t); });
        var pairs = shown.length <= most ? [] : (rest.length > 1 ? rest.slice(0, 2) : []);
        if (shown.length - pairs.length / 2 > most) pairs = pairs.concat(mine.slice(0, 2));
        var whole = shown.filter(function (t) { return pairs.indexOf(t) < 0; });
        here.forEach(function (t) {
          var n = pairs.indexOf(t);
          t.hidden = shown.indexOf(t) < 0;
          t.classList.toggle("mine", is(t));
          t.classList.toggle("left", n >= 0 && n % 2 === 0);
          t.classList.toggle("right", n % 2 === 1);
          t.classList.toggle("last", t === whole[whole.length - 1]);
        });
        day.classList.toggle("tight", tight);
        more.hidden = shown.length === here.length;
        more.classList.toggle("mine", here.filter(is).length > mine.length);
        more.firstChild.textContent = more.getAttribute("data-more").replace("{n}", here.length - shown.length);
      });
    }

    // 묶음을 누르시거나(`head`) 놓는다(null) — 머리의 눌림과 수, 다섯 날에 서는 줄이 함께 바뀐다
    function hold(head) {
      if (held === head) return;
      if (held) {
        turn(held.firstChild, false);
        held.querySelector("i").textContent = rowsUnder(held).length + "건";
      }
      held = head;
      if (held) turn(held.firstChild, true);
      fit();
    }

    // 묶음의 이름을 누르셨다 — 열린 일이 그 묶음의 것이 아니면 그 묶음의 첫 일을 연다. 다시 누르시면 다섯 날만 돌아온다
    function pressHead(head) {
      hold(held === head ? null : head);
      if (held && !holds(shown)) select(jobOf(rowsUnder(held)[0]), true);
      else light(document.getElementById(shown));
    }

    // 왼쪽 목록 — 업무로 묶었으면 고르신 것의 탭이, 사람 · 조직으로 묶었으면 그 목록 하나가 선다
    function list() {
      var tab = homeTab, whole = view !== BY_JOB;
      views.forEach(function (b) { turn(b, b.getAttribute("data-view") === view); });
      tabBar.hidden = whole;
      tabs.forEach(function (t) { t.setAttribute("aria-selected", t.getAttribute("data-tab") === tab ? "true" : "false"); });
      lists.forEach(function (l) { l.hidden = whole || l.getAttribute("data-tab") !== tab; });
      others.forEach(function (l) { l.hidden = by(l) !== view; });
    }

    // 고르신 줄이 목록에서 보이게 — 한 일이 두 묶음에 설 수 있어, 벌써 보이는 줄이 있으면 안 움직인다. 위에 붙어 서는 묶음의 머리 밑은 안 보이는 것이다
    function reveal() {
      var mine = rows.filter(function (x) { return x.hasAttribute("aria-current") && x.offsetParent; }), under = held ? rowsUnder(held) : [];
      if (held) mine = mine.filter(function (x) { return under.indexOf(x) >= 0; });
      var seen = mine.some(function (x) {
        var r = x.getBoundingClientRect(), box = x.closest(".list").getBoundingClientRect();
        return r.top >= box.top + parseFloat(getComputedStyle(x).scrollMarginTop) && r.bottom <= box.bottom;
      });
      if (mine.length && !seen) mine[0].scrollIntoView({ block: "nearest" });
    }

    // 고르신 장이 어느 탭의 목록에 서나 — 누르신 목록, 지금 탭에 그 줄이 서 있으면 지금 탭, 아니면 그 장의 탭
    function tabFor(id) {
      var here = laid.filter(function (o) { return o.tab && o.tab === homeTab; })[0];
      return here && rowsIn(here).some(function (x) { return jobOf(x) === id && !x.hidden; }) ? homeTab : tabOf(id);
    }

    function select(id, quiet, from, tab) {
      var sheet = document.getElementById(id);
      if (!sheet || !sheet.classList.contains("item")) return;
      sheets.forEach(function (x) { x.classList.toggle("on", x === sheet); });
      openers.forEach(function (b) { turn(b, b.getAttribute("data-sheet") === id); });
      rows.forEach(function (x) {
        if (x.getAttribute("data-job") !== id) return x.removeAttribute("aria-current");
        x.setAttribute("aria-current", "true");
      });
      shown = id;
      if (!holds(id)) hold(null);                      // 넘기신 뒤 그 묶음의 다음 일이 오르면 묶음은 눌린 채로 남는다
      fit();
      if (sheet.hasAttribute("data-tab")) { homeTab = tab || tabFor(id); home = id; }
      list();
      light(sheet, from);
      sheet.querySelector(".body").scrollTop = 0;
      reveal();
      if (!quiet && getComputedStyle(pane.parentNode).display === "block") pane.scrollIntoView({ block: "start" });   // 좁은 창은 내용이 목록 밑에 선다
    }

    // 지금 목록에 선 차례에서 셈에 드는 일들
    function order(tab) {
      var here = laid.filter(function (o) { return view === BY_JOB ? o.tab === tab : by(o.list) === view; })[0];
      var ids = rowsIn(here).filter(function (x) { return !x.hidden; }).map(jobOf);
      return ids.filter(function (id, n) { return ids.indexOf(id) === n && counts(here, id); });
    }

    function emptyOf(tab) { return "none-" + (view === BY_JOB ? tab : "0"); }

    // 다음에 볼 것 — `after` 뒤에서 아직 안 치운 첫 일, 없으면 앞에서, 다 치우셨으면 빈 장
    function next(tab, after) {
      var mine = order(tab), n = mine.indexOf(after) + 1;
      return mine.slice(n).concat(mine.slice(0, n)).filter(function (id) { return !moved(id); })[0] || emptyOf(tab);
    }

    // 목록의 밑에 서는 두 묶음의 머리 — 해 두었고 마무리만 남은 것(하는 중인 것까지) · 끝난 것
    function tail(o, name, words, n) {
      var h = o.tails[name] = o.tails[name] || document.createElement("h2");
      if (!h.firstChild) { h.className = "rest"; h.appendChild(document.createElement("span")); h.appendChild(document.createElement("i")); }
      h.firstChild.textContent = words;
      h.lastChild.textContent = n + "건";
      return h;
    }

    // 목록 하나를 지금 자리대로 세운다 — 하실 차례인 것이 제 묶음에 남고, 해 둔 것과 끝난 것은 밑으로 모인다
    function lay(o, unsent) {
      var top = [], last = [], kept = [], over = [], seen = {}, head = null, n = 0;
      var close = function () { if (head) { head.hidden = !n; if (head.lastChild && head !== held) head.querySelector("i").textContent = n + "건"; } };
      o.seq.forEach(function (x) {
        if (!x.classList.contains("row")) {
          if (x.classList.contains("empty")) return top.push(x);
          close();
          head = x; n = 0;
          return top.push(x);
        }
        var id = jobOf(x), now = own(o, id) ? at[id] || "open" : "open", twice = now !== "open" && seen[id];
        x.classList.toggle("dup", !!twice);
        if (x.classList.contains("gone")) { if (head) last.push(head); head = null; return last.push(x); }
        if (now === "open") { n += x.hidden ? 0 : 1; return top.push(x); }
        if (twice || x.hidden) return last.push(x);
        (now === "over" ? over : kept).push(x);
        seen[id] = true;
      });
      close();
      var waits = kept.filter(function (x) { return unsent[jobOf(x)]; }).length;
      var now = top.filter(function (x) { return last.indexOf(x) < 0; });
      if (kept.length) now.push(tail(o, "kept", waits === kept.length ? "보내기 전" : waits ? "넘기신 것 · 보내기 전 " + waits : "넘기신 것", kept.length));
      now = now.concat(kept);
      if (over.length) now.push(tail(o, "over", "끝난 것", over.length));
      now = now.concat(over, last);
      if (now.length !== o.list.children.length || now.some(function (x, i) { return o.list.children[i] !== x; })) {
        var was = o.list.scrollTop;
        o.list.replaceChildren.apply(o.list, now);
        o.list.scrollTop = was;
      }
      var stood = rowsIn(o).filter(function (x) { return !x.hidden; }), empty = o.list.querySelector(".empty");
      if (empty) empty.hidden = stood.length > 0;
      if (o.tab) count(o.tab, stood.filter(function (x) { return !x.classList.contains("gone") && at[jobOf(x)] !== "over" && counts(o, jobOf(x)); }).length);
    }

    function count(tab, n) { tabs.forEach(function (t) { if (t.getAttribute("data-tab") === tab) t.querySelector(".n-left").textContent = n; }); }

    // 일마다의 자리(`now`)를 받아 목록 · 묶음의 수 · 탭의 수를 함께 맞춘다. `unsent` 는 써 두었고 아직 안 나간 일들이다
    function arrange(now, unsent) {
      at = now;
      laid.forEach(function (o) { lay(o, unsent); });
      var pressed = !!held;
      if (held && !rowsUnder(held).length) hold(null);
      fit();
      if (pressed) light(document.getElementById(shown));   // 묶음을 안 누르셨으면 고르신 날의 불은 그대로다
    }

    // 날을 누르시면 그날에 걸린 일로 — 지금 탭에 선 것부터, 아직 안 치운 것부터. 다시 누르시면 그날의 다음 일이고, 걸린 일이 없는 날은 그날의 장이다
    function openDay(day) {
      var jobs = jobsOf(day), left = jobs.filter(function (id) { return !moved(id); }), mine = left.length ? left : jobs, n = mine.indexOf(shown);
      if (!mine.length) return pick(day.getAttribute("data-sheet"), false, day);
      var its = mine.filter(holds)[0];                 // 묶음을 누르신 채면 그날의 그 묶음 것부터
      if (its) return pick(its, false, day);
      var near = mine.filter(function (id) { return view === BY_JOB && tabFor(id) === homeTab; })[0];
      pick(n >= 0 && day.classList.contains("on") ? mine[(n + 1) % mine.length] : near || mine[0], false, day);
    }

    // 일 하나를 고르셨다 — 눌러 두신 묶음은 놓는다
    function pick(id, quiet, from, tab) {
      hold(null);
      select(id, quiet, from, tab);
    }

    function setView(to) {
      hold(null);
      view = to;
      try { window.localStorage.setItem(VIEW, to); } catch (e) { /* 못 남겨도 이 창에서는 선다 */ }
      var here = others.filter(function (l) { return by(l) === view; })[0];
      if (document.getElementById(home).classList.contains("none-sheet") || here && !here.querySelector('.row[data-job="' + home + '"]')) home = next(homeTab, "");
      select(tabOf(shown) ? home : shown, true);
    }

    document.addEventListener("click", function (e) {
      var b = e.target.closest("button"), day = e.target.closest(".week section");
      if (day && (!b || b.classList.contains("day"))) openDay(day);
      if (!b) return;
      if (b.parentNode.tagName === "H2" && b.closest(".list")) pressHead(b.parentNode);
      else if (b.classList.contains("row")) pick(b.getAttribute("data-job"), false, null, b.closest(".list").getAttribute("data-tab"));
      else if (b.classList.contains("jump") || b.classList.contains("to-lead")) pick(b.getAttribute("data-job"));
      else if (b.classList.contains("tie")) pick(b.getAttribute("data-job") || b.getAttribute("data-sheet"), false, b);
      else if (b.hasAttribute("data-view")) setView(b.getAttribute("data-view"));
      else if (b.getAttribute("role") === "tab") pick(next(b.getAttribute("data-tab"), ""), false, null, b.getAttribute("data-tab"));
      else if (b.classList.contains("open-sheet")) pick(isOn(b) ? home : b.getAttribute("data-sheet"));
      else if (b.classList.contains("home")) pick(home);
    });
    var first = document.querySelector(".pane > .item.on");
    if (first) select(first.id, true);

    return { select: select, next: next, emptyOf: emptyOf, shown: function () { return shown; }, home: function () { return home; }, arrange: arrange, fit: fit };
  })();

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
    var askOpen = document.getElementById("ask-open");   // 부탁의 칸을 안 꺼내는 창이라 여는 길도 거둔다
    if (askOpen) askOpen.hidden = true;
    return;
  }
  document.getElementById("prefs-off").hidden = true;
  all('.item[data-count="0"] .tick-off').forEach(function (x) { x.hidden = true; });

  var made = new Date(document.querySelector("[data-made]").getAttribute("data-made")).getTime();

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

  // 이 창을 짓기 전에 맺은 기록은 이 창의 것이 아니다 — `v` 의 맺은 때(`field` — done · folded)가 창을 지은 때보다 앞이면 없는 것으로 읽는다. 읽기와 누름이 이 한 자로 가른다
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

  function button(cls, text, go) {
    var b = el("button", cls, text);
    b.type = "button";
    if (go) b.addEventListener("click", go);
    return b;
  }

  function hm(iso) {
    var d = new Date(iso || "");
    return isNaN(d.getTime()) ? "" : two(d.getHours()) + ":" + two(d.getMinutes());
  }

  function stamp(iso) {
    var d = new Date(iso), clock = hm(iso);
    return clock && (d.getMonth() + 1) + "/" + d.getDate() + " " + clock;
  }

  // 기록 하나를 남긴다 — 못 남기면 거짓이다
  function put(key, rec) {
    try {
      store.setItem(key, JSON.stringify(rec));
      return true;
    } catch (e) {
      return false;
    }
  }

  function isoNow() { return new Date().toISOString(); }

  var CHOSEN = "$chosen_keys".split(" ");            // 비서가 어디까지 하나 — 기능의 이름들

  // ── 지금 모습 ── { times, set, room, wait, seen, away, ecm, app, quiet: [{key, unid, words}], later: [{key, unid, words, due}], at }
  function live() {
    var b = objectOf(prefsBox.getAttribute("data-state")), s = parse(STATE);
    var got = s && s.times && (!b || !(time(s.at) < time(b.at))) ? s : b;
    if (!got) return { times: [], set: "", quiet: [], later: [], away: {}, ecm: {}, app: {}, at: "" };
    got.times = (got.times || []).filter(function (t) { return CLOCK.test(t); });
    got.quiet = got.quiet || [];
    got.later = got.later || [];
    got.away = got.away || {};
    got.ecm = got.ecm || {};
    got.app = got.app || {};
    var held = got.choices || {};
    CHOSEN.forEach(function (k) { got[k] = held[k] || {}; });
    got.mail_way = got.mail_way || {};
    got.known = got.known || { user: [], areas: [], cut: [], from: [] };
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

  // 지금 남긴 고름 · 누름을 누가 받나 — "hand" 창 곁의 손이 곧 · "clock" 비서의 다음 확인(시계 판이 `FRESH_CHECK_MS` 안에 돌았다) · "" 아무도
  function taker(s) {
    return handAlive() ? "hand" : Date.now() - time(s.seen) < FRESH_CHECK_MS ? "clock" : "";
  }

  var CHECK = "다음 확인(다음 보고 시각이나 로그온)에 ", AT_CHECK = "비서의 " + CHECK, STALLED = "비서의 확인이 한동안 돌지 않아 아직 ";

  // 누가 받나에 따라 갈리는 말
  function byTaker(hand, clock, nobody) {
    var who = taker(live());
    return who === "hand" ? hand : who === "clock" ? clock : nobody;
  }

  // 창에서 고른 것(기능마다의 `chosen` 이 낸 것)의 지금 — "" 고른 것 없음 · "stale" 그 뒤 대화에서 바꾸셨다 · "done" 받았다 · "pending" 아직 안 받았다
  function choiceState(c) {
    return !c ? "" : c.stale ? "stale" : c.done ? "done" : "pending";
  }

  // ── 창 곁의 손만 거두는 누름(부탁 · 결재 창 · 메일 열기) ── { at, brief(누른 창의 파일 이름) } 를 남기면 손이 맡을 때 taken 을, 다 하면 { state, said, done } 을 적는다. 손이 없으면 안
  // 남기고 그 자리에서 말한다 — 시계 판은 안 거둔다: 자리를 뜬 뒤에 창이 뜨면 놀란다. 다른 창에서 누른 것은 이 창에서 안 쓴다
  function ownPress(key) {
    var v = parse(key);
    if (!v || v.brief !== pageName()) return null;
    return mine(v, "done");
  }

  // 그 누름을 기다릴 때가 지났나 — 안 맡았으면 누른 지 TAKE_MS(손도 그보다 늦은 누름은 안 맡는다), 맡았으면 맡은 지 openMs(손이 멈춘 것이다)
  function overdue(v, openMs) {
    return v.taken ? Date.now() - time(v.taken) >= openMs : !(Date.now() - time(v.at) < TAKE_MS);
  }

  // 그 누름의 지금 — { st: "wait" 하는 중 · "open" 열었다 · "no" 못 열었거나 모른다, unsure, said }. 맡은 손이 끝을 안 적었으면 열렸을 수도 있어 「못 열었다」가 아니라 모른다고 말한다.
  // `words` 는 그 기능의 opening · noAnswer · unknown
  function outcome(v, openMs, words) {
    if (v.done) return { st: v.state === "$opened" ? "open" : "no", unsure: false, said: v.said || "" };
    if (!overdue(v, openMs)) return { st: "wait", unsure: false, said: words.opening };
    return { st: "no", unsure: !!v.taken, said: v.taken ? words.unknown : words.noAnswer };
  }

  var mailHref = prefsBox.getAttribute("data-mail-href") || "";

  // 메일 번호의 링크 — 창이 지은 메일함 주소 틀(`mailHref`)의 자리에 32자리 번호만 넣는다. 지을 수 없으면 글자 그대로
  function mailLink(label, unid) {
    if (!mailHref || !UNID.test(unid || "")) return document.createTextNode(label || "");
    var a = el("a", "", label || unid.toUpperCase());
    a.href = mailHref.replace("$mail_hole", unid.toUpperCase());
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.setAttribute("data-mail", unid);
    return a;
  }

  var UNMARKED = "표시를 못 남겼습니다 — 대화에서 말씀해 주세요";

  // ── 줄의 단추 ──
  var Marks = (function () {
    var groups = all(".marks[data-unid]");
    // 표시 — { title, at, mark($mark_done · $mark_later · $mark_quiet · $mark_open · $mark_clear), folded(거둔 때) }. 거둔 「내일 다시」 · 「이런 건 빼기」이 그 뒤의 지금 모습에 없으면
    // 대화에서 걷으신 것이라 안 쓴다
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
               $mark_quiet: named(g) + " 같은 메일은 다음 보고부터 뺍니다 — $kept_at에서 되돌립니다",
               $mark_open: "다음 보고 때 다시 엽니다", $mark_clear: "되돌렸습니다 — 다음 보고부터 다시 올립니다" }[m] || "";
    }

    var FOLDED = { $mark_done: "업무 기록에 남았습니다", $mark_later: "내일 첫 보고로 미뤘습니다", $mark_quiet: "보고에서 빼기로 했습니다", $mark_open: "다시 열었습니다",
                   $mark_clear: "되돌렸습니다" };

    // 그 표시의 한 줄 — 거뒀으면 언제 거뒀나, 아니면 다음 보고가 어떻게 하나
    function words(g) {
      var v = read(g.getAttribute("data-unid")), m = markOf(v);
      return !v ? "" : v.folded ? (FOLDED[m] || "") + " · " + stamp(v.folded) : fresh(m, g);
    }

    function paintGroup(g) {
      var now = state(g, read(g.getAttribute("data-unid")));
      all("button[data-mark]", g).forEach(function (b) {
        if (base(g) === "none") turn(b, b.getAttribute("data-mark") === now);
        else b.textContent = now === "none" ? UNDO : "$reopen_go";   // 끝난 일의 줄 — 다시 열었으면 되돌리는 단추다
      });
      g.querySelector(".mark-note").textContent = words(g);
      g.hidden = false;
    }

    // 누르면 그 단추로, 눌린 단추를 다시 누르면 바탕으로. 아직 안 거둔 표시가 바탕으로 돌아오면 지우고, 거둔 뒤면 그 뜻을 적는다 — 끝났던 일은 다시 연 것($mark_open), 나머지는 되돌린
    // 것($mark_clear). `answer`(고르신 답)는 거두는 손이 기록의 일 이름 뒤에 붙인다. 못 남기면 거짓이다
    function pressMark(g, k, answer) {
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
      if (next !== null) return put(PREFIX + unid, { title: g.getAttribute("data-title") || "", at: isoNow(), mark: next, answer: answer });
      store.removeItem(PREFIX + unid);
      return true;
    }

    groups.forEach(function (g) {
      all("button[data-mark]", g).forEach(function (b) {
        b.addEventListener("click", function () {
          var saved = pressMark(g, b.getAttribute("data-mark"));
          if (!saved) return g.querySelector(".mark-note").textContent = UNMARKED;
          paintAll();
          Tasks.leave(g);
        });
      });
    });

    return { groups: groups, state: function (g) { return state(g, read(g.getAttribute("data-unid"))); }, named: named, words: words, press: pressMark,
             paint: function () { groups.forEach(paintGroup); } };
  })();

  // ── 보고 시각 ──
  var Times = (function () {
    var TIMES = "$times_key";
    var timesBox = document.getElementById("times");
    // 고르신 시각 — { base(그때 보던 시각), times, at, taken(창 곁의 손이 맡은 때 — 처음 거시는 것만), done(받은 때), said, refused }. 시계는 보던 시각에서
    // 더하고 빼신 것만 지금 걸린 시각표 위에 건다. 걸린 때보다 앞서 고른 것은 낡았다 — 나중의 말씀(대화)이 이긴다.
    // 보던 시각이 없으면 처음 거시는 것이다 — 시계가 아직 없어 창 곁의 손만 받으니, 못 받은 누름은 이 창이 그렇다고 맺는다(`settle`)
    var picked = [];
    var dirty = false;

    // 단추의 이름 — 안내의 말이 그 단추에 적힌 글을 그대로 부른다
    function named(id) { return "「" + document.getElementById(id).textContent + "」"; }

    function chosen(s) {
      var c = parse(TIMES);
      if (!c || first(c) && !c.done && time(c.at) < made) return null;
      if (!c.done && time(c.at) <= time(s.chosen || s.set)) return { stale: true };
      if (c.done && time(c.done) < time(s.set)) return null;
      return mine(c, "done");
    }

    function first(c) { return !(c.base && c.base.length); }

    // 처음 거시는 누름을 이제 받을 손이 없거나 기다릴 때가 지났으면 까닭과 함께 맺는다 — 맺은 누름은 뒤에 뜬 손도 안 받는다
    function settle(c) {
      var alive = handAlive();
      if (!overdue(c, Number(timesBox.getAttribute("data-run-ms"))) && (alive || !c.taken)) return c;
      c.done = isoNow();
      c.refused = true;
      c.said = c.taken ? "걸렸는지 확인하지 못했습니다 — 다시 눌러 주세요" :
        alive ? "비서가 다른 일을 하느라 받지 못해 걸지 않았습니다 — 잠시 뒤 다시 눌러 주세요" :
          "이 창의 누름을 받을 비서가 지금 없어 걸지 못했습니다 — 새 보고 창에서 누르시거나, 대화에서 「보고 시각 걸어 줘」 하시면 겁니다";
      put(TIMES, c);                                   // 못 남겨도 이 창에서는 그렇다고 선다
      return c;
    }

    function chips(s) {
      var add = timesBox.querySelector(".add-time");
      all(".chip", timesBox).forEach(function (c) { c.remove(); });
      picked.forEach(function (t) {
        var waiting = s.times.indexOf(t) < 0;
        var chip = el("span", "chip", t);
        if (waiting) chip.appendChild(el("span", "chip-new", "걸기 전"));
        var x = button("chip-x", "$time_drop", function () { drop(t); });
        x.setAttribute("aria-label", t + " $time_drop");
        chip.appendChild(x);
        timesBox.insertBefore(chip, add);
      });
    }

    function say(text, bad) {
      var said = document.getElementById("times-said");
      said.textContent = text;
      said.classList.toggle("ok", !bad);
    }

    function press(base, times) {
      if (!put(TIMES, { base: base, times: times, at: isoNow() })) return say("고르신 시각을 못 남겼습니다 — 대화에서 말씀해 주세요", true);
      dirty = false;
      paintTimes();
    }

    function diffWords(base, times) {
      var add = times.filter(function (t) { return base.indexOf(t) < 0; });
      var cut = base.filter(function (t) { return times.indexOf(t) < 0; });
      return [add.length ? add.join(" · ") + " 을 더하고" : "", cut.length ? cut.join(" · ") + " 을 빼고" : ""].filter(Boolean).join(" ");
    }

    function paintTimes() {
      var s = live();
      var c = chosen(s), ch = choiceState(c);
      dirty = dirty && s.times.length > 0;             // 고르시는 사이 대화에서 보고를 내렸으면 고르던 것도 함께 지난다
      if (!dirty) {
        var base = s.times.length && ch === "pending" && c.base ? c.base : null;
        picked = s.times.slice();
        if (base) {                                    // 고르신 것을 지금 걸린 것 위에 그대로 다시 얹어 보인다(시계가 하는 셈과 같다)
          c.times.forEach(function (t) { if (CLOCK.test(t) && picked.indexOf(t) < 0 && base.indexOf(t) < 0) picked.push(t); });
          picked = picked.filter(function (t) { return !(base.indexOf(t) >= 0 && c.times.indexOf(t) < 0); }).sort();
        }
        chips(s);
      }
      var on = s.times.length > 0, input = document.getElementById("time-new"), start = document.getElementById("times-start");
      document.getElementById("times-val").textContent = on ? s.times.join(" · ") : "$times_none_val";
      timesBox.querySelector(".add-time").hidden = false;
      document.getElementById("time-add").hidden = document.getElementById("times-save").hidden = !on;
      var none = document.getElementById("times-none");
      none.hidden = start.hidden = on;
      none.textContent = "지금은 저절로 오는 보고가 없습니다 — 받으실 시각을 고르고 " + named("times-start") + "를 누르시면 날마다 그 시각에 띄워 둡니다.";
      if (on && s.times.indexOf(input.value) >= 0) input.value = "";   // 방금 건 시각이 더할 칸에 남지 않게
      if (!on) {
        if (ch === "pending" && first(c)) { c = settle(c); ch = choiceState(c); }
        start.disabled = input.disabled = ch === "pending" && first(c);
        if (start.disabled) say(c.times.join(" · ") + " 보고를 걸고 있습니다 — 잠시만 기다려 주세요");
        else if (ch === "done" && (c.refused || !c.times.length)) say((c.said || "") + " · " + stamp(c.done), c.refused);
        else say("");                                  // 걸었다는 말은 그 뒤 대화에서 내리면 거짓이다
        return;
      }
      input.disabled = false;
      var now = "지금 걸린 시각은 " + s.times.join(" · ") + " 입니다";
      var who = taker(s);
      if (dirty && !picked.length) say(named("times-save") + "를 누르시면 보고를 그만 띄웁니다 — 이메일 보고와 문서함 읽기도 함께 꺼집니다. " + now);
      else if (dirty) say(named("times-save") + "를 누르시면 " + (diffWords(s.times, picked) || "그대로") + " 비서가 받아 겁니다. " + now);
      else if (ch === "stale") say("창에서 고르신 뒤에 대화에서 시각을 바꾸셨습니다 — 창에서 고르신 것은 안 걸립니다. " + now, true);
      else if (ch === "done") say((c.said || "") + " · " + stamp(c.done), c.refused);
      else if (ch && who && !c.times.length) say("고르신 대로 보고를 " + (who === "hand" ? "곧 내립니다" : "비서가 " + CHECK + "내립니다") + ". " + now);
      else if (ch && who === "hand") say("고르신 대로 " + (diffWords(c.base || s.times, c.times) || "그대로") + " 곧 겁니다");
      else if (ch && who === "clock") say("고르신 대로 " + (diffWords(c.base || s.times, c.times) || "그대로") + " 비서가 " + CHECK + "받아 겁니다. " +
                               "그때까지는 " + s.times.join(" · ") + " 이 걸려 있습니다");
      else if (ch) say("고르신 것은 " + STALLED + "안 걸렸습니다 — 확인이 다시 돌 때까지 안 걸리니 대화에서 「보고 예약 걸려 있어?」 " +
                      "하고 물어 주세요. " + now, true);
      else say("");
    }

    function drop(t) {
      picked = picked.filter(function (x) { return x !== t; });
      dirty = true;
      chips(live());
      paintTimes();
    }

    document.getElementById("time-add").addEventListener("click", function () {
      var input = document.getElementById("time-new");
      var t = (input.value || "").slice(0, 5);
      var s = live();
      if (!CLOCK.test(t)) {
        say("더할 시각을 골라 주세요", true);
        return;
      }
      if (picked.indexOf(t) >= 0) return;
      picked.push(t);
      picked.sort();
      input.value = "";
      dirty = true;
      chips(s);
      paintTimes();
      say(named("times-save") + "를 누르시면 비서가 받을 때 시각끼리의 틈을 재고 겁니다");
    });
    document.getElementById("times-save").addEventListener("click", function () { press(live().times, picked); });
    document.getElementById("times-start").addEventListener("click", function () {
      var t = (document.getElementById("time-new").value || "").slice(0, 5);
      if (CLOCK.test(t)) press([], [t]);
      else say("받으실 시각을 먼저 골라 주세요", true);
    });

    return { paint: paintTimes, due: function () { return !dirty && choiceState(chosen(live())) === "pending"; } };
  })();

  // ── 보고에서 빼는 것 · 내일 다시 볼 것 — 지금 모습에서 세운다 ──
  var Lists = (function () {
    var UNQUIET = "$unquiet_prefix";
    var quietList = document.getElementById("quiet-list");
    var laterList = document.getElementById("later-list");

    // 줄 하나 — 글과 그 메일(`label` 의 링크). `go` 가 있으면 그 뒤에 되돌리는 단추(`said`)와 그 곁의 말 자리가 선다
    function rowOf(item, label, said, go) {
      var li = el("li"), words = el("span", "", item.words);
      if (mailHref && UNID.test(item.unid || "")) words.append(" ", mailLink(label, item.unid));
      li.appendChild(words);
      if (go) li.append(button("quiet undo", said, go), el("span", "undo-note"));
      return li;
    }

    // 지금 모습에 든 「빼는 것」의 줄 — 되돌리기는 다음 보고가 읽을 표시로 남는다
    function quietRow(item) {
      var key = UNQUIET + item.key, v = mine(parse(key), "folded");
      var li = rowOf(item, "보기 메일", v && !v.folded ? "되돌리기 취소" : "$unquiet_go", function () {
        if (mine(parse(key), "folded")) store.removeItem(key);
        else if (!put(key, { at: isoNow() })) return li.querySelector(".undo-note").textContent = UNMARKED;
        paintAll();
      });
      li.querySelector(".undo").hidden = !!(v && v.folded);
      li.querySelector(".undo-note").textContent = !v ? "" : v.folded ? "다시 넣기로 했습니다 · " + stamp(v.folded) : "다음 보고부터 이런 메일도 다시 넣습니다";
      return li;
    }

    // 이 창에서 방금 `mark` 를 누르셨고 아직 지금 모습(`list`)에 안 든 줄들을 `ul` 에 더한다 — 다음 창을 기다리지 않고 바로 서고, 단추는 누르신 것을 푼다
    function addFresh(ul, list, mark, tail, undo) {
      Marks.groups.forEach(function (g) {
        var unid = g.getAttribute("data-unid");
        if (Marks.state(g) !== mark || listed(list, unid)) return;
        var li = rowOf({ unid: unid, words: Marks.named(g) + tail }, "근거 메일", undo, function () { Marks.press(g, mark); paintAll(); });
        ul.appendChild(li);
      });
    }

    function paintLists() {
      var s = live();
      var unread = document.getElementById("prefs-unread");      // 못 읽은 파일이 있으면 비어 보이는 칸이 비어 있는 것이 아니라고 말한다
      var names = Array.isArray(s.unread) ? s.unread : [];
      unread.hidden = !names.length;
      unread.textContent = names.length ? names.join(" · ") + "$unread_tail" : "";
      quietList.replaceChildren.apply(quietList, s.quiet.map(quietRow));
      addFresh(quietList, s.quiet, "$mark_quiet", " 같은 메일 — 이 창에서 방금 빼셨습니다", "$unquiet_go");
      document.getElementById("quiet-none").hidden = quietList.children.length > 0;
      laterList.replaceChildren.apply(laterList, s.later.map(function (item) { return rowOf(item, "근거 메일"); }));
      addFresh(laterList, s.later, "$mark_later", " — 이 창에서 방금 미루셨습니다", UNDO);
      document.getElementById("later-head").hidden = !laterList.children.length;
      if (s.at) document.getElementById("prefs-asof").textContent = stamp(s.at) + "$asof_tail";
    }

    return { paint: paintLists };
  })();

  // ── 약속 ── 약속 하나가 일정에 들어 있나를 여기 한 자리에서 정하고(`on`), 그 열쇠(data-appt)를 단 자리를 다 함께 바꾼다 — 머리의 다섯 날의 줄과 막대 · 「회의」의 줄 ·
  // 그날의 장 · 겹친다는 말 · 머리의 수. 비서가 넣어 둔 것은 지을 때 들어 있고, 이 창에서 넣으실 것은 누르신 것이 들었을 때부터 들어 있다
  var Appts = (function () {
    var PUT = "$cal_prefix", TAKE_OUT = "$undo_prefix";
    var marked = all("[data-appt]"), puts = {}, line = document.querySelector(".kept-n");
    all(".out[data-key]").forEach(function (o) { puts[o.getAttribute("data-key")] = true; });

    // 넣으신 누름과 빼신 누름은 나중 것이 이긴다 — 넣은 뒤에 빼셨으면 넣은 것이, 빼신 뒤에 다시 넣으셨으면 뺀 것이 지났다. 이 창을 짓기 전에 맺은 누름은 이 창의 카드가 아니다
    function putOf(key) {
      var v = mine(parse(PUT + key), "done"), out = gone(key);
      return v && out && time(out.done) > time(v.at) ? null : v;
    }

    function gone(key) {
      var v = mine(parse(TAKE_OUT + key), "done");
      return v && v.done && v.state === "$undone" ? v : null;
    }

    function pressed(key) {
      var v = puts[key] ? putOf(key) : null;
      return v && v.done ? v.state : "";
    }

    function on(key) {
      return puts[key] ? pressed(key) === "$put_added" || pressed(key) === "$put_already" : !gone(key);
    }

    function paint() {
      marked.forEach(function (x) {
        var key = x.getAttribute("data-appt"), show = x.getAttribute("data-show"), is = on(key);
        x.toggleAttribute("data-off", !is && !puts[key]);
        x.toggleAttribute("data-put", !!pressed(key));   // 방금 이 창에서 넣으신 것 — 하루의 줄이 넘쳐도 먼저 선다
        if (show) x.hidden = is !== (show === "in");
      });
      Frame.fit();
      if (!line) return;
      var n = all(".kept-name").filter(function (x) { return !x.hidden; }).length;
      line.textContent = n ? fmt(line.getAttribute("data-some"), { n: n }) : line.getAttribute("data-none");
    }

    return { on: on, paint: paint, removable: function (key) { return on(key) && (!puts[key] || pressed(key) === "$put_added"); },
             putOf: putOf, put: function (key) { return put(PUT + key, { at: isoNow(), brief: pageName() }); }, forget: function (key) { store.removeItem(PUT + key); },
             outOf: function (key) { return gone(key) && on(key) ? null : mine(parse(TAKE_OUT + key), "done"); }, takeOut: function (key) { return put(TAKE_OUT + key, { at: isoNow() }); } };
  })();

  // ── 일정 넣기 ──
  var Cal = (function () {
    // 누름은 열쇠만 남긴다({ at, brief }) — 넣을 값은 거두는 손이 그 창의 보고 글에서 찾아 읽고, 끝을 { state, said, done } 으로 적는다. 사내 로그인이 끊겼으면 done 없이
    // { state: "$put_session", said, tried } 다. 잠긴 끝(LOCKED)은 같은 줄을 또 눌러도 안 든다 — 못 넣음만 다시 누르실 수 있다
    var LOCKED = { $put_added: true, $put_already: true, $put_past: true, $put_unsure: true, $put_moved: true };
    var SAID = {
      soon: "곧 넣습니다",
      noHand: "바로 넣는 손이 이 창 곁에 없어 " + AT_CHECK + "넣습니다 — 그 사이 일정이 바뀌면 넣지 않습니다",
      nobody: "바로 넣는 손도 비서의 확인도 돌지 않아 아직 못 넣었습니다 — 대화에서 「그 약속 넣어 줘」 하시면 넣습니다"
    };

    function putRecord(b) { return Appts.putOf(b.getAttribute("data-key")); }

    // 그 한 건의 누름을 남긴다 — 못 남기면 거짓이다. 잠긴 끝 · 아직 안 거둔 누름 · 시작이 지난 약속은 안 남긴다 — 거두는 손도 지난 약속은 안 넣는다
    function pressPut(b) {
      var v = putRecord(b);
      if ((v && v.done && LOCKED[v.state]) || (v && !v.done) || startOf(b) <= Date.now()) return true;
      return Appts.put(b.getAttribute("data-key"));
    }

    // 아직 안 거둔 그 누름을 지운다. 누름이 정말 기다리는 때(손이 없다 · 사내 로그인이 끊겼다)에만 단추가 선다
    function cancelPut(b) {
      var v = putRecord(b);
      if (v && !v.done) Appts.forget(b.getAttribute("data-key"));
    }

    // 「일정 넣기」의 지금 — { st, note, at, cancel }. st: idle · late · wait · $card_done · $card_failed(목록에 넣어 다시 맡긴다) · stopped(그 사이 바뀜 — 잠김) · $card_unsure.
    // late 는 그 줄의 「지난 약속」 말(`data-late` — 종류 표가 들고, 넣는 손이 지난 약속을 맺을 때도 같은 말을 적는다)
    function calState(b, late) {
      var v = putRecord(b);
      if ((!v || (v.done && !LOCKED[v.state])) && startOf(b) <= Date.now()) return { st: "late", note: late };
      if (v && v.done) {
        if (v.state === "$put_added" || v.state === "$put_already") return { st: "$card_done", note: v.said || "", at: v.done };
        if (v.state === "$put_past") return { st: "late", note: v.said || late };
        return { st: v.state === "$put_unsure" ? "$card_unsure" : LOCKED[v.state] ? "stopped" : "$card_failed", note: v.said || "" };
      }
      if (v) {
        var note = SAID.soon, cancel = true, who = taker(live());
        if (v.state === "$put_session") note = v.said || "";
        else if (who !== "hand" && Date.now() - time(v.at) >= HAND_STALE_MS) note = who === "clock" ? SAID.noHand : SAID.nobody;
        else cancel = false;                           // 손이 살아 있으면 누름은 1초 안에 들어 취소할 틈이 없다
        return { st: "wait", note: note, cancel: cancel };
      }
      return { st: "idle", note: "" };
    }

    return { state: calState, press: pressPut, cancel: cancelPut };
  })();

  // ── 메뉴의 스위치 — 이메일 보고 · 문서함 읽기 · Copilot 으로 하기 ──
  // 고름 — { on, at, done(받은 때), said, refused } · 창 곁의 손이 바로(없으면 시계 판이) 받아 건다. 지금 모습에 걸어 둔 때(chosen)보다 앞서 고른 것은 낡았다 — 나중의 말씀(대화)이 이긴다.
  // `free` 는 보고가 안 걸렸어도 고르는 스위치다(값이 시각표 밖에 산다)
  function pickedOf(key, type, held) {
    var c = parse(key);
    if (!c || typeof c.on !== type) return null;
    if (time(c.at) < time(held.chosen)) return c.done ? null : { stale: true };   // 받은 뒤 대화에서 또 바꾸셨으면 그 말은 지났다
    return mine(c, "done");
  }

  // 고르신 것이 지금 어디까지 왔나 — 그 곁에 설 한 줄. `more` 는 다음 확인을 기다릴 때 덧붙일 말, `talk` 은 대화에서 하실 말
  function choiceSaid(c, word, more, talk) {
    var ch = choiceState(c);
    if (ch === "pending") return byTaker("곧 " + word, AT_CHECK + word + more, STALLED + "안 바뀌었습니다 — 대화에서 「" + talk + "」 하시면 바로 바뀝니다");
    return ch === "stale" ? "창에서 고르신 뒤에 대화에서 바꾸셨습니다 — 창에서 고르신 것은 안 따릅니다" : ch === "done" ? (c.said || "") + " · " + stamp(c.done) : "";
  }

  // `next` 를 고르셨다 — 아직 안 받은 고름을 걸린 것(`now`)으로 되돌리면 지운다: 고른 적 없는 것과 같다. 못 남기면 거짓이다
  function choose(key, c, now, next) {
    if (next !== now || choiceState(c) !== "pending") return put(key, { on: next, at: isoNow() });
    store.removeItem(key);
    return true;
  }

  var UNCHOSEN = "고르신 것을 못 남겼습니다 — 대화에서 말씀해 주세요";

  function Switch(key, name, field, nowLine, talk, free) {
    var btn = document.getElementById(name + "-switch");
    function part(tail) { return document.getElementById(name + tail); }

    function chosen(s) { return pickedOf(key, "boolean", s[field] || {}); }

    function shown(s) {
      var c = chosen(s);
      return choiceState(c) === "pending" ? c.on : !!(s[field] || {}).on;
    }

    function paint() {
      var s = live(), on = shown(s), closed = !free && !s.times.length, val = part("-val"), to = part("-to"), note = part("-said");
      btn.hidden = false;
      btn.disabled = closed;                  // 보고가 안 걸렸으면 흐리게 잠겨 선다 — 값이 시각표의 칸이라 적을 자리가 아직 없다
      document.getElementById("pref-" + name).classList.toggle("is-closed", closed);
      btn.setAttribute("aria-checked", on ? "true" : "false");
      val.textContent = on ? "$switch_on" : "$switch_off";
      to.textContent = closed ? "$times_off" : nowLine(s[field] || {});
      note.textContent = closed ? "" : choiceSaid(chosen(s), on ? "켭니다" : "끕니다", " · 다시 누르시면 취소", talk);
    }

    if (btn) {
      btn.addEventListener("click", function () {
        var s = live();
        if (choose(key, chosen(s), !!(s[field] || {}).on, !shown(s))) paint();
        else part("-said").textContent = UNCHOSEN;
      });
    }

    return { on: !!btn,
             paint: function () { if (btn) paint(); }, due: function () { return !!btn && choiceState(chosen(live())) === "pending"; } };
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

  var Chosen = CHOSEN.map(function (k) {
    return Switch("$choice_prefix" + k, k, k, function (a) { return (a.on ? a.on_words : a.off_words) || ""; }, "일정은 넣지 말고 알려만 줘 · 답장 써 두지 마 · 뉴스 브리핑 그만 보내", true);
  });

  // ── 이메일 보고의 차례 — 셋 가운데 하나 ── 고름은 스위치와 같은 꼴이고 `on` 이 고르신 이름이다
  var Way = (function () {
    var KEY = "$choice_prefix$way_key", buttons = all("#ways .way"), note = document.getElementById("way-said");

    function chosen() { return pickedOf(KEY, "string", live().mail_way); }

    function paint() {
      var c = chosen(), on = choiceState(c) === "pending" ? c.on : live().mail_way.on;
      buttons.forEach(function (b) {
        var its = b.getAttribute("data-way") === on;
        b.hidden = false;
        turn(b, its);
        if (its) document.getElementById("way-val").textContent = b.textContent;
      });
      note.textContent = choiceSaid(c, "바꿉니다", "", "메일은 사람별로 보내 줘");
    }

    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        var way = b.getAttribute("data-way"), c = chosen(), now = live().mail_way.on;
        if (way === now && choiceState(c) !== "pending") return;
        if (choose(KEY, c, now, way)) paint();
        else note.textContent = UNCHOSEN;
      });
    });

    return { paint: paint, due: function () { return choiceState(chosen()) === "pending"; } };
  })();

  // ── 고치시는 값 — 호칭 · 윗분 · 업무의 묶음 · 아는 분의 주소 ──
  // 누름 — { value, at, done(받은 때), state, said, picks(같은 이름이 여럿이면 고르실 분들) } · 값마다 하나. 칸은 지금 모습(known)에서 세우고, 치시는 동안에는 다시 세우지 않는다
  var Fixes = (function () {
    var FIX = "$fix_prefix", typed = {}, last = {}, drawn = {};

    function record(id) { return mine(parse(FIX + id), "done"); }

    function waiting() { return byTaker("바꾸는 중입니다…", AT_CHECK + "바꿉니다", STALLED + "안 바뀌었습니다 — 대화에서 말씀해 주세요"); }

    function said(kind) {
      var id = last[kind], v = id && record(id), box = document.getElementById("known-" + kind + "-said");
      box.textContent = "";
      box.className = "said" + (v && v.state === "$put_added" ? " ok" : "");
      if (!v) return;
      box.appendChild(el("p", "", v.said && (v.done || v.tried) ? v.said : waiting()));
      (v.done && v.picks || []).forEach(function (p) {
        box.appendChild(button("quiet", p.label, function () { send(id, p.value); }));
      });
    }

    function send(id, value) {
      var kind = id.split(":")[0];
      last[kind] = id;
      if (!put(FIX + id, { value: value, at: isoNow() })) return document.getElementById("known-" + kind + "-said").textContent = "고치신 것을 못 남겼습니다 — 대화에서 말씀해 주세요";
      delete typed[id];
      paintAll();
    }

    function field(id, label, value) {
      var li = el("li"), input = el("input"), go = button("quiet", "바꾸기", commit), v = record(id);
      input.type = "text";
      input.maxLength = Number("$fix_max");
      input.value = id in typed ? typed[id] : v && !v.done ? v.value : value;
      input.setAttribute("aria-label", label || value);
      input.placeholder = "비서가 다시 찾습니다";
      go.hidden = input.value.trim() === value || !!(v && !v.done);
      function commit() { if (input.value.trim() !== value) send(id, input.value.trim()); }
      input.addEventListener("input", function () { typed[id] = input.value; go.hidden = input.value.trim() === value; });
      input.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.isComposing) { input.blur(); commit(); } });
      if (label) li.appendChild(el("span", "", label));
      li.append(input, go);
      return li;
    }

    function gone(name) {
      var li = el("li", "cut");
      li.append(el("span", "", "$cut_words"), el("s", "", name), button("quiet", "되살리기", function () { send("area:" + name, name); }));
      return li;
    }

    // 아는 분으로 해 두신 주소 — 「보고 맞추기」의 줄과 빼기
    function drawFrom(list) {
      var box = document.getElementById("known-from"), now = JSON.stringify([list, list.map(function (a) { return record("from:" + a); })]);
      said("from");
      document.getElementById("pref-from").hidden = !list.length && !last.from;
      if (now === drawn.from) return;
      drawn.from = now;
      box.textContent = "";
      list.forEach(function (a) {
        var li = el("li"), b = button("quiet", "빼기", function () { send("from:" + a, ""); }), v = record("from:" + a);
        b.hidden = !!(v && !v.done);
        li.append(el("b", "", a), b);
        box.appendChild(li);
      });
    }

    // 카드의 「아는 분입니다」 — 그 주소가 벌써 아는 분이면 그렇다는 말이 선다
    all(".vouch").forEach(function (b) { b.addEventListener("click", function () { send("from:" + b.getAttribute("data-from"), "1"); }); });

    function paintVouch(list) {
      all(".vouch").forEach(function (b) {
        var a = b.getAttribute("data-from"), v = record("from:" + a), is = list.indexOf(a) >= 0;
        b.hidden = is || !!(v && !v.done);
        b.nextElementSibling.textContent = !v ? is ? "아는 분으로 해 두셨습니다" : "" : v.done || v.tried ? v.said : waiting();
      });
    }

    function draw(kind, rows, known) {
      var box = document.getElementById("known-" + kind);
      if (!box) return;
      said(kind);
      var now = JSON.stringify([known, rows.map(function (r) { return record(r[0]); })]);
      if (now === drawn[kind] || box.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
      drawn[kind] = now;
      box.textContent = "";
      rows.forEach(function (r) { box.appendChild(field(r[0], r[1], r[2])); });
      if (kind === "area") (known.cut || []).forEach(function (name) { box.appendChild(gone(name)); });
    }

    // 머리의 한마디가 부르는 호칭도 바로 바뀐다 — 보고 글의 다른 자리는 그 이름으로 다른 분을 부를 수 있어 안 건드린다
    var calls = [], built = callOf(objectOf(prefsBox.getAttribute("data-state")));
    all("h1, .lead").forEach(function (x) {
      var node = (x.querySelector(".to-lead") || x).firstChild;   // 큰 한마디는 그 일로 가는 단추 속에 선다
      if (built && node && node.nodeType === 3 && node.data.indexOf(built) === 0) calls.push({ node: node, rest: node.data.slice(built.length) });
    });

    function callOf(s) {
      return ((s && s.known && s.known.user || []).filter(function (x) { return x.label === "$call_label"; })[0] || {}).value || "";
    }

    function paint() {
      var s = live(), k = s.known, call = callOf(s);
      draw("user", (k.user || []).map(function (x) { return ["user:" + x.label, x.label, x.value]; }), k);
      draw("area", (k.areas || []).map(function (x) { return ["area:" + x, "", x]; }), k);
      drawFrom(k.from || []);
      paintVouch(k.from || []);
      calls.forEach(function (c) { c.node.data = (call || built) + c.rest; });
    }

    return { paint: paint, due: function () { return !!(last.user || last.area || last.from); } };
  })();

  // ── 알아서 해 둔 것 — 「일정에서 빼기」와 첫 소개 ──
  // 누름 — { at, done(맺은 때), state, said } · 넣은 기록의 열쇠마다. 창 곁의 손(없으면 시계 판)이 그 일정을 지우고 끝을 돌려 적는다
  var Kept = (function () {
    var TOLD = "$choice_prefix$told_key", buttons = all(".undo-put"), last = "";

    function record(b) { return Appts.outOf(b.getAttribute("data-kept")); }

    function words(v) {
      if (!v) return "";
      if (v.done || v.tried) return v.said || "";
      return byTaker("빼는 중입니다…", AT_CHECK + "뺍니다", STALLED + "못 뺐습니다 — 일정에서 직접 지워 주세요");
    }

    function now() { return JSON.stringify(buttons.map(function (b) { return [record(b), words(record(b)), Appts.on(b.getAttribute("data-kept"))]; })); }

    function paint() {
      last = now();
      buttons.forEach(function (b) {
        var key = b.getAttribute("data-kept"), v = record(b);
        b.hidden = !Appts.removable(key) || !!v && !v.done;
        all('[data-kept="' + key + '"]').forEach(function (x) {
          if (x.classList.contains("undo-note")) x.textContent = words(v);
          else if (!x.classList.contains("undo-put")) x.classList.toggle("cut", !Appts.on(key));
        });
      });
    }

    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        if (Appts.takeOut(b.getAttribute("data-kept"))) paintAll();
        else b.nextElementSibling.textContent = "누르신 것을 못 남겼습니다 — 일정에서 직접 지워 주세요";
      });
    });

    // 소개가 선 창을 보셨다 — 그렇다고 적어야 다음 보고부터 약속을 넣기 시작한다
    function told() {
      if (document.querySelector('.kept-line[data-sheet="intro"]') && document.visibilityState === "visible" && !parse(TOLD)) put(TOLD, { on: true, at: isoNow() });
    }

    return { paint: function () { told(); paint(); },
             tick: function () { if (last !== now()) paintAll(); } };
  })();

  // 여는 앱마다 다른 설명 — 두 앱을 고르는 창이면 지금 고르심의 것, 아니면 지을 때의 것(`plain`)
  function hintOf(el, name, plain) {
    return (App.on && el.getAttribute(name + (live().app.on ? "-$app_cli" : "-$app_cli_claude"))) || plain;
  }

  var OPENING = "여는 중…", UNDO = "$undo";

  // ── 비서에게 부탁하기 ──
  var Ask = (function () {
    // 부탁은 한 번에 하나다 — 누름의 꼴에 { words, task?(카드의 일 번호), session?(이어 갈 세션) } 을 더 든다. 카드에서 온 말은 창을 지을 때 그 카드의 근거까지 지어 둔 것(data-*)이다
    var ASK = "$ask_key", ASK_OPEN_MS = Number("$ask_open_ms");
    var ASK_ECHO = 60;                                 // 끝의 말 앞에 다시 보이는 친 말의 글자 수 — 긴 부탁도 끝의 말이 묻히지 않게
    var askIn = document.getElementById("ask-in"), askGo = document.getElementById("ask-go");   // 부탁을 여는 앱이 없는 PC 면 칸이 없다
    var ASK_SAID = {
      opening: "대화를 여는 중입니다…",
      noHand: "대화를 열지 못했습니다 — 이 창을 돕는 비서 프로그램이 멈춰 있습니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 여기서 다시 하실 수 있습니다.",
      noAnswer: "대화를 열지 못했습니다 — 이 창을 돕는 비서 프로그램이 답하지 않았습니다. 다시 눌러 주시고, 그래도 안 되면 대화에서 「보고해 줘」 로 보고를 다시 띄워 주세요.",
      unknown: "대화가 열렸는지 확인하지 못했습니다 — 이 창을 돕는 비서 프로그램이 답하지 않았습니다. VS Code 나 Copilot 창을 보시고 안 열렸으면 다시 눌러 주세요.",
      unsaved: "부탁을 못 남겼습니다 — 대화에서 말씀해 주세요"
    };
    var askHere = null;                                // 이 창에서 방금 못 연 부탁 — 저장소에 안 남긴 것 { words, said, task }
    var ASK_GO = askGo ? askGo.textContent : "";
    var askSeen = "";                                  // 끝을 받아 칸을 맞춘 부탁(누른 때) — 그 뒤 새로 치시는 글은 안 건드린다
    var suggest = function () { return null; };       // 그대로 누르시면 열 말 — { id, words, line, card }. 어느 일의 것인지는 맡길 일이 안다(`Tasks`)

    function askRecord() {
      var v = ownPress(ASK);
      return v && typeof v.words === "string" ? v : null;
    }

    // 부탁의 끝(`outcome`) — 여는 중이면 null. 부탁 칸도 그 부탁으로 넘긴 일도 이 가름 하나를 읽는다
    function askEnd(v) {
      var e = outcome(v, ASK_OPEN_MS, ASK_SAID);
      return e.st === "wait" ? null : e;
    }

    function askWaiting() {
      var v = askRecord();
      return !!v && !askEnd(v);
    }

    function askLine(words, text, cls) {
      var said = document.getElementById("ask-said");
      said.textContent = "";
      said.className = "said" + (cls ? " " + cls : "");
      if (!text) return;
      var first = words.split("\n")[0];                // 카드의 근거까지 지은 말은 첫 줄(그 일)만 다시 보인다
      said.appendChild(el("q", "", first.length > ASK_ECHO ? first.slice(0, ASK_ECHO) + "…" : first));
      said.appendChild(document.createTextNode(" — " + text));
    }

    // 추천 — 칸이 비어 있고 그 일을 아직 안 열었으면 흐린 글 · 「추천」 표 · 그 카드를 대는 설명이 선다. 치시는 순간 사라지고, 비우면 다시 선다
    function topShown() {
      var v = askRecord(), top = askIn.value ? null : suggest();
      return top && !(v && v.task === top.id && v.done && v.state === "$opened") ? top : null;
    }

    function paintSuggest() {
      var hint = document.getElementById("ask-hint");
      var on = topShown(), name = on ? "data-top-hint" : "data-hint";
      askIn.placeholder = on ? on.line : askIn.getAttribute("data-plain");
      document.getElementById("ask-tag").hidden = !on;
      hint.textContent = fmt(hintOf(askIn, name, askIn.getAttribute(name)), { title: on ? on.card : "" });
    }

    // 손이 끝내 안 맡은 부탁을 맺어 둔다 — 늦게 뜬 손이 열지 않게. 못 적어도 손이 늦은 부탁은 안 연다
    function closeLate() {
      var v = askRecord();
      if (v && !v.done && !v.taken && overdue(v, ASK_OPEN_MS)) put(ASK, Object.assign({}, v, { done: isoNow(), state: "noanswer", said: ASK_SAID.noAnswer }));
    }

    function paintAsk() {
      closeLate();
      var v = askRecord(), end = v && askEnd(v), waiting = !!v && !end;
      var hint = document.getElementById("ask-hint");
      askIn.disabled = waiting;
      askGo.disabled = waiting;
      askGo.textContent = waiting ? OPENING : ASK_GO;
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
      if (askSeen !== v.at) {                          // 끝을 처음 받았다 — 연 부탁은 칸을 비우고, 못 연 부탁은 다시 누르시게 말을 둔다
        askSeen = v.at;
        askIn.value = end.st === "open" ? "" : (askIn.value || (v.task ? "" : v.words));
        paintSuggest();
      }
      askLine(v.words, end.said, end.st === "open" ? "ok" : "no");
    }

    // 부탁 하나를 남긴다 — 손이 없거나 못 남기면 그 자리에서 말한다(askHere). 여는 중이면 아무것도 안 한다
    function sendAsk(words, task, session) {
      if (!words || askWaiting()) return;
      var rec = { words: words, at: isoNow(), brief: pageName() };
      if (task) rec.task = task;
      if (session) rec.session = session;
      var said = !handAlive() ? ASK_SAID.noHand : put(ASK, rec) ? "" : ASK_SAID.unsaved;
      askHere = said ? { words: words, said: said, task: task || "" } : null;
      paintAll();
    }

    if (askIn) {
      askIn.addEventListener("input", paintSuggest);
      all('.open-sheet[data-sheet="ask"]').forEach(function (b) { b.addEventListener("click", paintAsk); });   // 보시던 일이 바뀌었을 수 있다
      askGo.addEventListener("click", function () {
        var words = askIn.value.trim(), top = words ? null : topShown();
        if (top) {
          sendAsk(top.words, top.id, "");
          return;
        }
        if (!words || askWaiting()) {
          askIn.focus();
          return;
        }
        sendAsk(words, "", "");
      });
    }

    return { on: !!askIn, record: askRecord, end: askEnd, waiting: askWaiting, send: sendAsk, here: function () { return askHere; }, suggest: function (f) { suggest = f; },
             paint: function () { if (askIn) paintAsk(); }, due: openingAny,
             pending: function () { var v = askIn ? askRecord() : null; return !!(v && !v.done); } };
  })();

  // ── 결재 창 열기 ──
  var Appr = (function () {
    // 띄운 뒤에도 다시 누르실 수 있다(창을 닫으셨을 때)
    var APPR = "$appr_prefix", OPEN_MS = Number("$appr_open_ms");   // 손이 결재 손을 기다리는 시한 + 맡는 틈
    var SAID = {
      opening: "결재 창을 띄우는 중입니다…",
      noHand: "결재 창을 띄우는 비서 프로그램이 이 창 곁에 없습니다 — 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다",
      noAnswer: "결재 창을 띄우는 비서 프로그램이 답하지 않았습니다 — 다시 눌러 주시고, 그래도 안 되면 대화에서 말씀해 주세요",
      unknown: "결재 창이 떴는지 확인하지 못했습니다 — 평소 Edge 를 보시고 없으면 다시 눌러 주세요",
      unsaved: "누름을 못 남겼습니다 — 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다"
    };
    var buttons = all("button.appr-go");
    var here = {};                                     // 이 창에서 남기지 못한 누름의 말 — 문서 id 마다

    // 그 문서의 지금(`outcome`) — 안 누르셨으면 st 가 빈 글이다
    function state(doc) {
      var v = ownPress(APPR + doc);
      if (here[doc]) return { st: "no", said: here[doc] };
      return v ? outcome(v, OPEN_MS, SAID) : { st: "", said: "" };
    }

    function paintOne(b) {
      var now = state(b.getAttribute("data-appr")), said = b.parentNode.querySelector(".appr-said");
      b.hidden = false;
      b.disabled = now.st === "wait";
      said.textContent = now.said ? " " + now.said : "";
      said.className = "appr-said" + (now.st === "no" ? " no" : "");
    }

    function press(doc) {
      if (state(doc).st === "wait") return;
      here[doc] = !handAlive() ? SAID.noHand : put(APPR + doc, { at: isoNow(), brief: pageName() }) ? "" : SAID.unsaved;
      paintAll();
    }

    buttons.forEach(function (b) { b.addEventListener("click", function () { press(b.getAttribute("data-appr")); }); });

    return { state: state, press: press, forget: function (doc) { store.removeItem(APPR + doc); },
             paint: function () { buttons.forEach(paintOne); }, due: openingAny,
             pending: function () { return all("button[data-appr]").some(function (b) { var v = ownPress(APPR + b.getAttribute("data-appr")); return !!(v && !v.done); }); } };
  })();

  // 창 곁의 손이 아직 안 맺은 부탁이나 결재 창이 있나 — 한쪽의 끝이 다른 쪽의 단추와 추천도 바꾼다
  function openingAny() { return Ask.pending() || Appr.pending(); }

  // ── 메일 열기 ──
  var Mail = (function () {
    // 손이 살아 있으면 손이 사내 세션이 사는 Edge 에 연다 — 이 창은 비서 쪽 Edge 에 떠, 보고 뒤 로그인을 돌려줬으면 그대로 연 링크는 로그인 창에 떨어진다.
    // ⚠ 누르는 그 자리에서 빈 탭 하나를 쥐었다가, 손이 열었으면 닫고 아니면 그 탭을 링크로 보낸다 — 누름 밖의 때에 새로 여는 창은 팝업 차단에 막힌다
    var KEY = "$mail_prefix", OPEN_MS = Number("$mail_open_ms");
    var waiting = {};                                  // 손을 기다리는 누름 — 메일 번호 → { href, w(쥔 탭) }

    function settle(unid, open) {
      var got = waiting[unid];
      delete waiting[unid];
      if (!got || !got.w) return;
      try { if (open) got.w.location.href = got.href; else got.w.close(); } catch (e) { /* 사람이 그 탭을 닫았다 */ }
    }

    // 문서 하나에 건다 — 창이 뒤에 짓는 링크(찾은 메일 · 빼고 미룬 것)도 받는다. 가운데 단추와 Ctrl 누름도 같은 로그인 창에 떨어져 함께 받는다
    function press(ev) {
      var a = ev.target.closest("a[data-mail]"), unid = a ? a.getAttribute("data-mail").toUpperCase() : "";
      if (ev.button > 1 || !UNID.test(unid) || !handAlive()) return;
      ev.preventDefault();
      if (waiting[unid]) return;                       // 앞 누름을 손이 하는 중 — 덮으면 손의 끝을 잃고 두 번 연다
      if (!put(KEY + unid, { at: isoNow(), brief: pageName() })) return window.open(a.href, "_blank", "noopener,noreferrer");
      var w = window.open("", "_blank");
      if (w) {
        try { w.opener = null; w.document.title = "메일을 여는 중"; w.document.body.textContent = "메일을 여는 중입니다…"; } catch (e) { /* 빈 탭이면 된다 */ }
      }
      waiting[unid] = { href: a.href, w: w };
    }

    document.addEventListener("click", press);
    document.addEventListener("auxclick", press);

    return { tick: function () {
               Object.keys(waiting).forEach(function (unid) {
                 var v = ownPress(KEY + unid), st = v ? outcome(v, OPEN_MS, {}).st : "no";
                 if (st !== "wait") settle(unid, st !== "open");
               });
             } };
  })();

  var PICK = "$pick_prefix";                           // 이 창에서 고르신 것 — PICK<창 이름>/<일 번호> 에 메일의 글의 말 [{ v, own }](누름이 picks 로 싣고 간다) · /words-<일 번호> 에 고치신 글 · /seats-<일 번호> 에 빼고 넣으신 분과 파일 · /ask-<장> 에 물음의 답 · /sent-<장> 에 대화로 넘긴 표 · /gone-<장> 에 이 창에서만 치운 표

  function pageKey(name) { return PICK + pageName() + "/" + name; }

  // 이 창에서만 쓰는 기록 — 못 남겨도 이 창에서는 고르신 대로 간다
  function keep(name, v) { put(pageKey(name), v); }

  // ── 고르실 말 ── 물음의 답도 메일의 글의 말도 한 꼴이다: 늘어선 단추에서 하나, 아니면 「직접 쓰기」. 메일의 글은 고르신 말이 그 자리에 바로 선다
  var Picks = (function () {
    function boxOf(node) {
      var b = { node: node, opts: all(".opt", node), own: node.querySelector(".own"), ownGo: node.querySelector(".own-go"), task: node.getAttribute("data-for"),
                n: node.getAttribute("data-n"), fill: null };
      var letter = b.task && document.querySelector('.letter[data-letter="' + b.task + '"]');
      if (letter) b.fill = letter.querySelector('.fill[data-n="' + b.n + '"]');
      return b;
    }

    function pressed(b) {
      return b.opts.filter(function (o) { return isOn(o); })[0];
    }

    function answer(b) {
      var on = pressed(b);
      return (on ? on.getAttribute("data-v") : b.own.hidden ? "" : b.own.value).replace(/\s+/g, " ").trim();
    }

    // `words` 를 고른 것으로 세운다 — 늘어선 말에 없으면 직접 쓰신 말이다
    function set(b, words, own) {
      var hit = null;
      b.opts.forEach(function (o) {
        if (!hit && !own && words && o.getAttribute("data-v") === words) hit = o;
        turn(o, o === hit);
      });
      own = own || (!hit && !!words);
      b.own.value = own ? words : "";
      b.own.hidden = b.opts.length > 0 && !own;
    }

    function paint(b, shut) {
      var said = answer(b);
      b.opts.forEach(function (o) { o.disabled = shut; });
      b.own.disabled = shut;
      if (b.ownGo) b.ownGo.hidden = shut || !b.own.hidden;
      if (!b.fill) return;
      Letters.say(b.fill, said || "$fill_open");
      b.fill.classList.toggle("open", !said);
    }

    function wire(b, changed) {
      b.opts.forEach(function (o) {
        o.addEventListener("click", function () { set(b, isOn(o) ? "" : o.getAttribute("data-v"), false); changed(); });
      });
      if (b.ownGo) b.ownGo.addEventListener("click", function () { set(b, "", true); changed(); b.own.focus(); });
      b.own.addEventListener("input", changed);
    }

    return { box: boxOf, answer: answer, set: set, paint: paint, wire: wire,
             ends: function (b) { var on = pressed(b); return !!on && on.hasAttribute("data-end"); },
             own: function (b) { return !b.own.hidden; } };
  })();

  // ── 메일의 글 ── 화면의 글 하나가 곧 나갈 글이다 — 고치신 글도, 고르신 말도, 뺀 분을 부르던 인사도 여기서만 읽고 쓴다. 남기는 꼴은 문단을 빈 줄로 가른 글이고 고르신 말의 자리는
  // 「{?차례}」다: { t(글), cut({ head(이름을 걷기 전의 인사 줄), off([{ ref(뺀 분), names }]) }), was(검토의 답장으로 바꾸기 전의 글) }
  var Letters = (function () {
    var FILL = /\{\?(\d+)\}/;
    var LEFT = "빼신 것이 글에 남아 있습니다 — {names}. 글을 눌러 고쳐 주세요", NOFILE = "붙이는 파일이 없는데 글에는 「{word}」 말이 있습니다 — 글을 눌러 고쳐 주세요";
    var NOROOM = "회의실은 빼셨습니다 — 글에 잡았다고 되어 있으면 눌러 고쳐 주세요";
    var EDITED = "고치신 글 그대로 둡니다. ", EDITED_ASKED = "고치신 글 그대로 둡니다 — 위에서 답하신 것에 맞춰 다시 쓰지 않습니다. ";
    var ATTACHED = /첨부|붙임|동봉|\battach(?:ed|ment|ing)?\b|\benclosed?\b/i;

    // 상자의 글을 남기는 꼴로 읽는다
    function read(box) {
      var out = "";
      (function walk(node) {
        node.childNodes.forEach(function (x) {
          if (x.nodeType === 3) out += x.data.replace(/\u00a0/g, " ");
          else if (x.nodeName === "BR") out += "\n";
          else if (x.classList && x.classList.contains("fill")) out += "{?" + x.getAttribute("data-n") + "}";
          else {
            var block = x.nodeName === "P" ? "\n\n" : x.nodeName === "DIV" ? "\n" : "";
            if (block && out && !/\n\n$$/.test(out)) out += block;
            walk(x);
          }
        });
      })(box);
      return out.replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
    }

    // 고르신 말의 자리에 그 말을 세운다 — 선 말은 `said` 가 든다. 말이 그대로면 안 건드려, 그 자리에 글쇠를 누르시는 중에 창이 다시 그려도 치신 것이 안 지워진다
    function say(f, words) {
      if (f.said === words) return;
      f.said = words;
      fresh(f);
    }

    function fresh(f) {
      if (f.textContent !== f.said || f.childNodes.length > 1) f.textContent = f.said;
      return f;
    }

    // 고르신 말에 손대셨으면 글로 푼다 — 앞뒤에 이어 쓰신 것은 자리 밖으로 내보내 고르신 말이 살고, 말 안을 고치셨으면 자리가 걷혀 고치신 글이 이긴다. 아직 안 고르신 자리의 안내 말은
    // 글이 아니라, 거기에 쓰신 말만 남는다. 커서는 선 데 둔다
    function settle(w) {
      all(".fill", w.box).forEach(function (f) {
        var own = w.fills[f.getAttribute("data-n")], said = own.said, text = f.textContent;
        if (f === own && text === said && f.childNodes.length < 2) return;
        f.normalize();
        var sel = window.getSelection(), node = sel.focusNode, off = sel.focusOffset, t = f.firstChild, more = text.length - said.length, left = text;
        if (f === own && f.childNodes.length === 1 && more > 0 && text.indexOf(said) === 0) {
          var next = beside(f, false);
          off = node === t && off >= said.length ? off - said.length : node === next ? off + more : null;
          next.insertData(0, text.slice(said.length));
          t.deleteData(said.length, more);
          node = next;
        } else if (f === own && f.childNodes.length === 1 && more > 0 && text.slice(more) === said) {
          var prev = beside(f, true);
          off = node === t && off <= more ? prev.data.length + off : null;
          prev.appendData(text.slice(0, more));
          t.deleteData(0, more);
          node = prev;
        } else {
          if (f.classList.contains("open")) left = typedIn(text, said);
          if (left !== text || !f.contains(node) || node === f) { f.textContent = left; node = f.firstChild; off = left.length; }
          if (!node) { node = f.parentNode; off = Array.from(node.childNodes).indexOf(f); }
          f.replaceWith.apply(f, Array.from(f.childNodes));
        }
        if (off !== null) sel.collapse(node, off);
      });
    }

    // 고르신 말의 앞(`before`)이나 뒤에 선 글 — 없으면 빈 글을 세운다
    function beside(f, before) {
      var x = before ? f.previousSibling : f.nextSibling;
      if (!x || x.nodeType !== 3) f[before ? "before" : "after"](x = document.createTextNode(""));
      return x;
    }

    // 안내 말에 손대신 자리에 남을 글 — 가운데에 쓰셨으면 쓰신 말만, 지우기만 하셨으면 빈 글, 통째로 바꾸셨으면 그 글이다
    function typedIn(text, said) {
      var a = 0, z = 0;
      while (a < Math.min(text.length, said.length) && text.charAt(a) === said.charAt(a)) a++;
      while (z < Math.min(text.length, said.length) - a && text.charAt(text.length - 1 - z) === said.charAt(said.length - 1 - z)) z++;
      return a + z >= said.length ? text.slice(a, text.length - z) : a + z >= text.length ? "" : text;
    }

    function write(w, text) {
      w.box.replaceChildren.apply(w.box, text.split(/\n\n+/).map(function (para) {
        var p = el("p");
        para.split(/(\{\?\d+\})/).forEach(function (part) {
          var m = FILL.exec(part);
          if (m) return w.fills[m[1]] && p.appendChild(fresh(w.fills[m[1]]));
          part.split("\n").forEach(function (line, n) {
            if (n) p.appendChild(el("br"));
            if (line) p.appendChild(document.createTextNode(line));
          });
        });
        return p;
      }));
    }

    function namesOf(b) { return b.getAttribute("data-names").split("|").filter(Boolean); }

    // 글의 첫 줄이 그분을 부르는 인사면 그 자리 — { seg, at }. 앞에 다른 분을 부르는 말이 있어도 찾고(줄 끝에 선 이름이면 줄바꿈은 두고 앞의 빈칸부터 걷는다), 인사가 아닌 데 선 이름은 안 건드린다
    function greeting(text, names) {
      var line = text.split("\n")[0], found = null;
      names.some(function (name) {
        var at = line.indexOf(name), after = at < 0 ? null : /^\s*(?:님|님께|께|귀하)?\s*(?:[,·]\s*|$$)/.exec(line.slice(at + name.length));
        if (!after || !after[0] && at + name.length !== line.length || !/^(?:[^,·.!?]{1,24}[,·]\s*)*$$/.test(line.slice(0, at))) return false;
        var end = at + name.length + after[0].length;
        if (!at) while (end >= line.length && text.charAt(end) === "\n") end++;
        else if (end >= line.length) while (line.charAt(at - 1) === " ") at--;
        found = { seg: text.slice(at, end), at: at };
        return true;
      });
      return found;
    }

    // 인사 줄에서 뺀 분들을 부르는 말을 걷은 꼴 — 뺀 차례가 아니라 처음의 줄에서 다시 짓는다
    function without(head, off) {
      return off.reduce(function (text, x) {
        var g = greeting(text, x.names);
        return g ? text.slice(0, g.at) + text.slice(g.at + g.seg.length) : text;
      }, head);
    }

    function open(box) {
      var w = { box: box, id: box.getAttribute("data-words"), fills: {}, cut: null, asked: box.closest(".item").querySelector(".rewrite") }, last = box.closest(".letter");
      ["gap", "note", "back"].forEach(function (name) { w[name] = last = last.nextElementSibling; });
      all(".fill", box).forEach(function (f) { w.fills[f.getAttribute("data-n")] = f; f.said = f.textContent; });
      w.first = read(box);
      var kept = parse(pageKey("words-" + w.id));
      if (kept && typeof kept.t === "string") { write(w, kept.t); w.cut = kept.cut || null; w.was = kept.was; }
      return w;
    }

    function save(w) { keep("words-" + w.id, { t: read(w.box), cut: w.cut, was: w.was }); }

    // 다른 글로 바꾼다 — `was` 는 되돌아올 글이다
    function swap(w, text, was) { write(w, text); w.cut = null; w.was = was; save(w); }

    // 빼거나 도로 넣으신 분 — 부르던 인사도 함께 걷거나 제자리에 되놓는다. 그 사이 인사 줄을 직접 고치셨으면 고치신 줄이 새 처음이다
    function seat(w, b, on) {
      var ref = b.getAttribute("data-ref"), text = read(w.box), off = w.cut ? w.cut.off : [], now = w.cut ? without(w.cut.head, off) : "";
      if (!w.cut || text.indexOf(now) !== 0) {
        if (on) return;
        now = /^[^\n]*\n*/.exec(text)[0];
        off = [];
        w.cut = { head: now, off: off };
      }
      off = off.filter(function (x) { return x.ref !== ref; }).concat(on ? [] : [{ ref: ref, names: namesOf(b) }]);
      var next = without(w.cut.head, off) + text.slice(now.length);
      if (!next.trim()) return;
      write(w, next);
      w.cut = off.length ? { head: w.cut.head, off: off } : null;
      save(w);
    }

    // 글이 지금의 회의실 · 받는 분 · 붙임과 어긋난 데 — 없으면 빈 글. 남아 계신 분과 같은 말로 부르는 이름은 안 짚는다
    function gap(w, seats) { return [w.roomless ? NOROOM : "", astray(w, seats)].filter(Boolean).join(" · "); }

    function astray(w, seats) {
      var text = w.box.textContent, on = function (b) { return isOn(b); };
      var stay = seats.filter(on).reduce(function (list, b) { return list.concat(namesOf(b)); }, []);
      var left = seats.filter(function (b) { return !on(b) && b.getAttribute("data-side") === "out"; }).map(function (b) {
        return namesOf(b).filter(function (x) { return stay.indexOf(x) < 0 && text.indexOf(x) >= 0; })[0];
      }).filter(Boolean);
      if (left.length) return fmt(LEFT, { names: left.map(function (x) { return "「" + x + "」"; }).join(" · ") });
      var files = seats.filter(function (b) { return b.hasAttribute("data-file"); }), said = ATTACHED.exec(text);
      return files.length && !files.some(on) && said ? fmt(NOFILE, { word: said[0] }) : "";
    }

    function edited(w) { return read(w.box) !== w.first; }

    function paint(w, seats, shut) {
      var words = shut ? "" : gap(w, seats), now = edited(w);
      w.box.setAttribute("contenteditable", shut ? "false" : "plaintext-only");
      w.gap.hidden = !words;
      w.gap.textContent = words;
      w.note.hidden = shut;
      w.note.textContent = (now ? w.asked ? EDITED_ASKED : EDITED : "") + w.note.getAttribute("data-said");
      w.back.hidden = shut || !now;
      if (w.asked) w.asked.hidden = now;
    }

    // 누름이 싣고 갈 글 — 그대로 두셨으면 빈 글이다(보고의 글에 고르신 말을 채운 것이 나간다)
    function body(w) {
      return edited(w) ? read(w.box).replace(/\{\?(\d+)\}/g, function (m, n) { return w.fills[n] ? w.fills[n].textContent : ""; }) : "";
    }

    function wire(w, changed) {
      var typing = function () { settle(w); save(w); changed(); };
      w.box.addEventListener("input", function (e) { if (!e.isComposing) typing(); });   // 한글은 한 자를 다 지은 뒤에 읽는다 — 짓는 중에 글을 옮기면 자모가 흩어진다
      w.box.addEventListener("compositionend", typing);
      w.back.addEventListener("click", function () { w.cut = null; w.was = undefined; write(w, w.first); store.removeItem(pageKey("words-" + w.id)); changed(); });
    }

    return { open: open, wire: wire, paint: paint, say: say, seat: seat, body: body, swapped: function (w) { return typeof w.was === "string"; },
             swap: function (w, text) { swap(w, text.trim(), read(w.box)); }, unswap: function (w) { swap(w, w.was); }, empty: function (w) { return !read(w.box); },
             gap: function (w, seats) { return !!gap(w, seats); }, has: function (w, b) { return !b.fill || w.box.contains(b.fill); } };
  })();

  // ── 대화로 넘긴 일 ── 창이 아는 것은 대화를 열어 드렸다는 것까지다. 못 열었거나 열렸는지 모르면 안 넘긴 것으로 되돌린다. 모르던
  // 부탁을 손이 늦게라도 열었다고 맺으면 다시 넘긴 것이다 — 그래서 모르는 동안은 표를 지우지 않고 그렇다고만 적는다(`unsure`)
  var Handed = (function () {
    var UNOPENED = "대화를 열지 못했습니다", UNSURE = "대화가 열렸는지 모릅니다", TALKED = "대화를 열어 드렸습니다";

    // 그 부탁의 끝(`Ask.end`) — 여는 중이거나 지금 부탁이 다른 것이면 null
    function endOf(task) {
      var v = Ask.record();
      return v && v.task === task ? Ask.end(v) : null;
    }

    // 그 부탁의 대화를 못 열었거나 열렸는지 모르나 — { chip(목록에 설 말), said(까닭) }, 아니면 null. 손이 없어 남기지 못한 누름은 이 창만 안다
    function failed(task) {
      var h = Ask.here(), e = endOf(task);
      if (h && h.task === task) return { chip: UNOPENED, said: h.said };
      return e && e.st === "no" ? { chip: e.unsure ? UNSURE : UNOPENED, said: e.said || UNOPENED } : null;
    }

    return {
      mark: function (u, task) { keep("sent-" + u.id, { task: task }); },
      forget: function (u) { store.removeItem(pageKey("sent-" + u.id)); },
      takeBack: function (u) {
        var s = parse(pageKey("sent-" + u.id)), e = s && endOf(s.task);
        if (!e || e.st === "open") return;
        if (!e.unsure) store.removeItem(pageKey("sent-" + u.id));
        else if (!s.unsure) keep("sent-" + u.id, { task: s.task, unsure: true });
      },
      words: function (u) {
        var s = parse(pageKey("sent-" + u.id)), v = Ask.record();
        if (!s) return "";
        if (!v || v.task !== s.task) return s.unsure ? "" : TALKED;
        var e = Ask.end(v);
        return !e ? OPENING : e.st === "open" ? TALKED : "";
      },
      failed: failed
    };
  })();

  // ── 맡기신 누름 ──
  var Runs = (function () {
    // 누름 — RUN<창 이름>~<누른 때(ms)> 에 { at, brief, ids(그 차례대로 할 일의 번호), cal(같이 누른 「일정 넣기」 줄 — 창의 그림만 쓴다), how(batch) } 와 일마다의 picks(고르신 말들) ·
    // words(직접 고치신 글) · asks(물음의 답) · edits(빼고 넣으신 분과 붙임). 손이 맡으면 taken 을, 하는 동안 TASK<창 이름>/<번호> 에 { run, state, at, said, items, facts, more, session }
    // 을, 다 하면 누름에 { ended, end, said } 를 적는다. 안 맡은 채 RUN_TAKE_MS 가 지나면 창이 맺는다 — 손도 그보다 늦은 누름은 안 맡는다.
    // ⚠ 맡은 뒤 손의 숨 표가 끊기면 창은 맺지도, 다시 맡기기를 내지도 않는다 — 뒤의 실행은 손과 따로 돌아, 다시 맡기면 같은 일이 두 번 된다
    var RUN = "$run_prefix", TASK = "$task_prefix", RUN_TAKE_MS = Number("$run_take_ms");
    var OPENED = Date.now();                           // 이 창이 선 때 — 다시 연 창은 손이 숨 표를 적을 틈을 준 뒤에야 손과 연락이 끊겼다고 읽는다

    // 이 창의 누름 — 누른 차례로. 아무도 안 맡은 채 늦은 누름은 여기서 맺어 적는다(못 적은 창에서도 맺은 꼴로 선다)
    function list() {
      var out = [], page = pageName();
      for (var i = 0; i < store.length; i++) {
        var k = store.key(i), v = k && k.indexOf(RUN) === 0 ? parse(k) : null;
        if (!v || v.brief !== page || !Array.isArray(v.ids)) continue;
        var end = !v.taken && !(Date.now() - time(v.at) < RUN_TAKE_MS) ? "$press_noanswer" : "";
        if (end && !v.ended) put(k, Object.assign(v, { ended: isoNow(), end: end }));
        out.push({ key: k, id: k.slice(RUN.length), v: v });
      }
      return out.sort(function (a, b) { return time(a.v.at) - time(b.v.at); });
    }

    // 맡긴 누름의 손과 연락이 끊겼나 — 손의 숨 표가 끊겼다. 막 연 창은 손이 숨 표를 적을 틈을 준다: 창을 닫은 동안 손은 숨 표를 못 적었을 뿐이다
    function contactLost(v) {
      return !!v.taken && !v.ended && !handAlive() && Date.now() - OPENED >= HAND_STALE_MS;
    }

    function taskRec(id) {
      return parse(TASK + pageName() + "/" + id);
    }

    // 맡길 일 하나(결과 자리 `.out`)의 지금 — { st, rec, run, note, at, cal }. st: idle · late · wait · $card_doing · $card_done · $card_asked · $card_failed · stopped · $card_unsure · nohand · lost
    function state(row, runs) {
      if (row.hasAttribute("data-key")) {
        var c = Cal.state(row, row.getAttribute("data-late") || "");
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

    // 누름 하나가 든 일 모두 — 손이 맡는 일과 「일정 넣기」
    function idsOf(v) {
      return v.ids.concat(Array.isArray(v.cal) ? v.cal : []);
    }

    // 누름 하나를 남긴다 — `more` 는 일마다의 고르신 것과 고치신 글이다. 못 남기면 거짓이다
    function add(ids, cal, more) {
      var at = new Date(), key = at.getTime(), rec = Object.assign({ at: at.toISOString(), brief: pageName(), ids: ids, cal: cal, how: "batch" }, more);
      var end = !ids.length ? "$press_done" : handAlive() ? "" : "$press_nohand";       // 「일정 넣기」뿐인 누름은 손이 맡을 일이 없다
      if (end) Object.assign(rec, { ended: rec.at, end: end });
      while (store.getItem(RUN + pageName() + "~" + key)) key++;                       // 잇단 일을 빨리 넘겨도 앞 누름을 덮지 않는다
      return put(RUN + pageName() + "~" + key, rec);
    }

    return { list: list, state: state, idsOf: idsOf, add: add, drop: function (r) { store.removeItem(r.key); } };
  })();

  // ── 맡기신 일 하나의 결과 ── 글은 글자(textContent)로만 세우고, 링크는 32자리 메일 번호와 맡기신 일의 폴더에서만 짓는다
  var Rows = (function () {
    var W = {
      leftover: "여기까지 해 두었습니다 · {t}", paper: "검토서 읽기", meeting: "회의 한 장 읽기", see: "{name} 열기", folder: "들어 있는 폴더 열기", nohandSaid: "맡기지 못했습니다 — 이 창을 돕는 비서 프로그램이 멈춰 있습니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 여기서 맡기실 수 있습니다.",
      noanswerSaid: "맡기지 못했습니다 — 이 창을 돕는 비서 프로그램이 받지 않았습니다. 다시 맡겨 주시고, 그래도 안 되면 대화에서 「보고해 줘」 로 보고를 다시 띄워 주세요.", lostRow: "비서 프로그램과 연락이 끊겨 이 일이 어떻게 됐는지 아직 모릅니다 — 뒤에서 하고 있을 수 있습니다",
      noVscode: "이 PC 에는 VS Code 의 Claude Code 도 Copilot 도 없어 여기서는 이어 가실 수 없습니다 — 쓰시는 대화 창에서 「그 일 이어서 해 줘」 하고 말씀해 주세요.", doing: "{t} 에 맡기셨습니다 — 끝나면 여기에 결과가 섭니다",
      failedLogin: "사내 로그인이 끊겨 하지 못했습니다 · {t} — 바뀐 것은 없습니다", failedStop: "하지 않았습니다 — 앞의 일 도중에 비서 프로그램이 멈췄습니다. 바뀐 것은 없습니다", failedElse: "하지 못했습니다 · {t} — 바뀐 것은 없습니다",
      askedHead: "여쭐 것이 있어 멈췄습니다 · {t}", unsureHead: "도중에 멈춰 됐는지 확인하지 못했습니다 · {t}", unsureMore: "「대화로 이어 가기」를 누르시면 비서가 그 일이 됐는지부터 확인합니다 — 다시 맡기시면 같은 일이 두 번 될 수 있습니다.",
      contHint: "작업 폴더에서 이 일의 대화가 열립니다(VS Code 나 Copilot 창) — 여기까지 본 것을 그대로 든 채로요. 그 창은 이 창 뒤에 뜰 수 있습니다.", cont: "대화로 이어 가기", opened: "열었습니다 · {t}",
      askedWords: "{kind} — {line}\n이 일을 이어서 해 줘. 비서가 멈춘 까닭: {why}", unsureWords: "{kind} — {line}\n이 일을 하다 도중에 멈춰 됐는지 모릅니다 — 됐는지부터 확인해 줘."
    };
    // 지어 둔 파일은 「$made_dir」 안에 있을 때만 링크가 된다 — 브라우저가 그대로 보이는 꼴은 그 파일을, 나머지(워드 · 엑셀)는 이름을 대고 그 폴더를 연다
    var MADE = /^([A-Za-z]:\/(?:[^<>"|?*#%]+\/)?$made_dir\/(?:[^<>"|?*#%]+\/)?)([^\/<>"|?*#%]+)\.([A-Za-z0-9]{1,5})$$/, SEEN = /^(?:html?|pdf|png|jpe?g|txt)$$/i;

    function opener(words, at) {
      var a = el("a", "", words);
      a.href = "file:///" + encodeURI(at);
      a.target = "_blank";
      a.rel = "noopener";
      a.className = "go";
      return a;
    }

    // 지어 둔 것 하나 — {name: 단추가 이름을 안 대는 파일이면 그 이름, link: 여는 단추}. 읽으시라고 지은 것이라 글 속의 링크가 아니라 채운 단추로 선다
    function madeLink(value) {
      var at = value.trim().replace(/\\/g, "/"), m = MADE.exec(at), name, paper;
      if (!m || at.indexOf("..") >= 0) return null;
      name = m[2] + "." + m[3];
      paper = /$paper_tail$$/.test(m[2]) ? W.paper : /$meeting_tail$$/.test(m[2]) ? W.meeting : "";
      if (SEEN.test(m[3])) return { name: paper ? "" : name, link: opener(paper || fmt(W.see, { name: name }), at) };
      return { name: name, link: opener(W.folder, m[1]) };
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
        var dl = el("dl", "run-facts"), opens = el("p", "run-open");
        rec.facts.forEach(function (f) {
          if (!Array.isArray(f)) return;
          var made = madeLink(String(f[1] || ""));
          if (made) opens.appendChild(made.link);
          if (made && !made.name) return;
          dl.append(el("dt", "", String(f[0] || "")), el("dd", "", made ? made.name : String(f[1] || "")));
        });
        if (dl.firstChild) body.appendChild(dl);
        if (opens.firstChild) body.appendChild(opens);
      }
      return body;
    }

    // 그 부탁으로 대화를 여는 중이거나 열었으면 그 말, 아니면 빈 글
    function talkSaid(id) {
      var v = Ask.record();
      if (!v || v.task !== id) return "";
      return Ask.waiting() ? OPENING : v.state === "$opened" ? fmt(W.opened, { t: hm(v.done) }) : "";
    }

    // 「대화로 이어 가기」 — 그 일의 줄 · 멈춘 까닭 · 카드의 근거를 채워 대화를 연다. 손이 세션을 적었으면 그 세션을 잇는다
    function contButton(row, x) {
      var id = row.getAttribute("data-t"), said = talkSaid(id), b = button("go", said || W.cont, function () {
        var o = { kind: row.getAttribute("data-kind"), line: row.getAttribute("data-line"), why: (x.rec && x.rec.said) || "" };
        var words = fmt(x.st === "$card_asked" ? W.askedWords : W.unsureWords, o) + "\n\n$ask_back\n" + (row.getAttribute("data-ev") || "");
        Ask.send(words, id, (x.rec && x.rec.session) || "");
      });
      b.disabled = !!said || Ask.waiting();
      return b;
    }

    // 그릴 것이 앞에 그린 것과 같으면 그대로 둔다 — 다른 일이 도는 동안에도 끌어 잡으신 글과 단추의 초점이 남는다
    function paint(row, box, x) {
      var drawn = JSON.stringify([x.st, x.rec, x.run && x.run.v, Ask.record(), Ask.waiting()]);
      if (box.drawn === drawn) return;
      box.drawn = drawn;
      box.textContent = "";
      var head = "", st = x.st;
      if (st === "$card_done") {
        head = row.getAttribute("data-head") + " · " + hm(x.rec.at) + (row.getAttribute("data-tail") || "");
      } else if (st === "$card_asked") {
        head = fmt(W.askedHead, { t: hm(x.rec.at) });
      } else if (st === "$card_unsure") {
        head = fmt(W.unsureHead, { t: hm((x.rec && x.rec.at) || x.run.v.ended) });
      } else if (st === "$card_failed" && x.rec && (x.rec.facts || x.rec.items)) {   // 못 끝낸 일도 남긴 것은 여신다
        head = fmt(W.leftover, { t: hm(x.rec.at) });
      }
      box.hidden = !head;
      if (!head) return;
      box.appendChild(el("p", "run-head", head));
      var rec = x.rec || {}, made = (rec.facts && rec.facts.length) || (rec.items && rec.items.length);
      box.appendChild(st === "$card_unsure" && !made ? el("p", "run-more", rec.said || (Ask.on ? W.unsureMore : W.noVscode))
        : resultBody(st === "$card_failed" ? { facts: rec.facts, items: rec.items } : rec, st === "$card_asked" ? "" : "run-body"));
      if (rec.more) box.appendChild(el("p", "run-more", rec.more));
      if (st === "$card_asked") box.appendChild(el("p", "run-more", Ask.on ? W.contHint : W.noVscode));
      if (Ask.on && (st === "$card_asked" || st === "$card_unsure")) box.appendChild(contButton(row, x));
    }

    // 못 맡긴 누름의 까닭 — 손이 멈춰 있나, 살아 있는데 안 받았나
    function missed(v) {
      return v.end === "$press_nohand" && !handAlive() ? W.nohandSaid : W.noanswerSaid;
    }

    function note(x) {
      var st = x.st;
      if (x.cal || st === "late") return x.note || "";
      if (st === "nohand") return missed(x.run.v);
      if (st === "$card_doing") return fmt(W.doing, { t: hm(x.run.v.at) });
      if (st === "lost") return W.lostRow;
      if (st === "$card_failed") {
        if (x.rec && x.rec.said) return x.rec.said;
        var v = x.run.v;
        if (v.end === "$press_session") return fmt(W.failedLogin, { t: hm(v.ended) });
        return v.end === "$press_stopped" ? W.failedStop : fmt(W.failedElse, { t: hm(v.ended) });
      }
      return "";
    }

    return { paint: paint, note: note, missed: missed, talkSaid: talkSaid };
  })();

  // ── 맡길 일 ──
  var Tasks = (function () {
    var ticked = {};                                   // 표시를 푸신 줄 — 이 창에서만(맡기기 전의 고름이라 남기지 않는다)
    var tasksBusy = false;                             // 걸린 누름 · 기다리는 「일정 넣기」가 있나 — 있으면 2초마다 다시 그린다
    var PILL = { wait: ["기다림", false], $card_doing: ["하는 중", false], $card_done: ["됨", false], $card_asked: ["여쭐 것", true], $card_failed: ["못 함", true],
                 stopped: ["못 함", true], $card_unsure: ["확인 안 됨", true], nohand: ["못 맡김", true], late: ["지남", false], lost: ["알 수 없음", false] };
    var W = {
      many: "{n}건 함께 맡기기", again: "다시 맡기기", againAll: "{n}건 다시 맡기기", byTalk: "대화로 답하기", tell: "이 답은 대화에서 말씀해 주세요", loose: "글에 남은 것을 봐 주세요", skipped: "넘어가셨습니다", busy: "하는 중",
      running: "하는 중 · {n}건 가운데 {k}건 끝", over: "됐습니다", put: "일정에 넣었습니다", had: "이미 일정에 있습니다", cut: "일정에서 뺐습니다", close: "마치시면 「끝난 일」을 눌러 주세요", closeHere: "{back}만 남았습니다",
      talked: "대화로 여심 — 마무리 전", apprOpen: "결재 창 띄움 — 결재하시기 전", apprLine: "결재를 마치시면 「끝난 일」을 눌러 주세요", restHead: "이제 마무리만 남았습니다",
      restNote: "써 두고 띄워 둔 것들입니다 — 보내시거나 마치신 뒤 그 일에서 「끝난 일」을 누르시면 지워집니다.", offered: "검토서가 왔습니다", met: "회의 한 장이 왔습니다", swap: "검토서의 물음을 써 둔 답장에 넣기", swapped: "답장을 검토서의 물음으로 바꿨습니다 — 아래 글을 봐 주세요",
      unswap: "바꾸기 전 글로", offering: "{name} · {st}", done: "됐습니다 · {t}", asked: "여쭐 것이 있어 멈췄습니다", nohand: "못 맡겼습니다", stopped: "못 끝냈습니다",
      pressed: "맡겼습니다 · {t} — 창을 닫으셔도 계속하고, 다시 여시면 결과가 여기 서 있습니다.", login: "비서 쪽 사내 세션이 끊겨 {t} 에 멈췄습니다 — {counts}. Edge 에서 메일을 한 번 열어 로그인을 살리신 뒤 다시 맡겨 주세요.", lost: "연락이 끊겼습니다",
      lostSaid: "{t} 에 맡기신 일은 뒤에서 이어지고 있을 수 있습니다 — 이 창을 돕는 비서 프로그램과 연락이 끊겨 어디까지 됐는지 모릅니다. 대화에서 「보고해 줘」 로 보고를 다시 띄우시면 실제로 어떻게 됐는지가 섭니다.",
      died: "도중에 멈췄습니다 · {t} — 비서 프로그램이 끝까지 가지 못했습니다. {counts}.", diedApp: " {app} 로 돌던 판입니다 — 그 앱의 한도가 찼거나 로그인이 풀렸으면 「보고 맞추기」에서 앱을 바꾸신 뒤 다시 맡겨 주세요.",
      partly: "다 마쳤습니다 · {t} — {counts}. 까닭은 위에 섰습니다."
    };
    var ANSWER_HEAD = "여쭐 것에 답합니다 — 물음마다 → 뒤에 답을 이어 썼습니다";
    var JOIN_MAX = 3;                                  // 단추 하나에 이름을 이어 쓰는 일의 수 — 넘으면 수만 센다

    // 목록에 넣어 맡길 수 있는 줄 — 맡기기 전의 줄과, 맡겼다가 못 했거나 못 맡긴 줄. 손이 멈춰 있으면 누르셔도 그 까닭이 다시 선다
    function pickable(st) {
      return st === "idle" || st === "$card_failed" || st === "nohand";
    }

    // 목록에 들었나 — 사람이 넣고 뺀 것이 먼저다. 맡긴 판이 있으면 그 판에서 못 한 줄만 든다: 판 때 빼신 줄을 다시 연 창이 몰래 다시 넣지 않게
    function inList(id, st, handed) {
      return ticked[id] !== undefined ? ticked[id] : !handed || st !== "idle";
    }

    function counts(c) {
      var parts = [[c.done, "건은 했"], [c.unsure, "건은 됐는지 확인하지 못했"], [c.failed, "건은 하지 않았"]].filter(function (p) { return p[0]; });
      return parts.map(function (p, i) {
        var tail = i === parts.length - 1 ? "습니다" : "고";
        return p[0] + p[1] + tail;
      }).join(", ");
    }

    // 한 누름의 줄들이 어디까지 갔나 — 갈래마다의 수
    function tally(B) {
      var c = { done: 0, asked: 0, failed: 0, unsure: 0, busy: 0, lost: 0, calWait: 0 };
      B.forEach(function (i) {
        var st = i.x.st;
        if (st === "$card_done") c.done++;
        else if (st === "$card_asked") c.asked++;
        else if (st === "$card_failed" || st === "stopped" || st === "late") c.failed++;
        else if (st === "$card_unsure") c.unsure++;
        else if (st === "lost") c.lost++;
        else if (i.x.cal && st === "wait") c.calWait++;
        else if (st === "wait" || st === "$card_doing") c.busy++;
      });
      return c;
    }

    // ── 일마다의 묶음 ── 내용 칸 한 장 · 목록의 그 줄 · 맡길 일들 · 고르실 말 · 단추. 한 번 누르면 그 일만 간다
    var units = all(".pane > .item[data-tab]").filter(function (s) { return !s.hasAttribute("data-count") && !s.classList.contains("none-sheet"); }).map(function (sheet) {
      var at = function (q) { return sheet.querySelector(".acts " + q); }, mine = '[data-job="' + sheet.id + '"]';
      var u = { id: sheet.id, tab: sheet.getAttribute("data-tab"), sheet: sheet, outs: all(".out:not([data-own])", sheet), picks: {}, ask: null,
                go: at(".go"), marks: at(".marks"), skip: at(".skip"), was: at(".was"), back: at(".back"), said: at(".acts-said"), hint: at(".hint"), off: at(".tick-off"), step: sheet.querySelector(".trail .now b"),
                talks: all("button.talk:not(.offer)", sheet), jumps: all(".jump" + mine + ", .tie" + mine),
                offers: all(".offer", sheet).map(function (b) { return { go: b, note: b.nextElementSibling, out: sheet.querySelector('.out[data-t="' + b.getAttribute("data-offer") + '"]') }; }) };
      u.rows = all(".row" + mine + ", .day-row" + mine).map(function (row) {   // 사람 · 조직으로 묶은 목록과 그날의 장에도 서서 줄이 여럿일 수 있다
        var sub = row.querySelector("span");
        return { node: row, sub: sub, mark: sub.querySelector("em"), kept: Array.from(sub.childNodes) };
      });
      all(".ask", sheet).map(Picks.box).forEach(function (b) {
        if (b.task) (u.picks[b.task] = u.picks[b.task] || []).push(b);
        else u.ask = b;
      });
      u.letters = {};
      all(".words", sheet).map(Letters.open).forEach(function (w) { u.letters[w.id] = w; });
      u.kind = u.go ? ["run-go", "talk-go", "answer-one", "appr-one"].filter(function (c) { return u.go.classList.contains(c); })[0] : "";
      u.goWords = u.go ? u.go.textContent : "";
      u.need = u.hint ? u.hint.textContent : "";
      u.steps = u.step ? Array.from(u.step.childNodes) : [];
      return u;
    });
    var MARKED = { $mark_done: "끝난 일로 적었습니다", $mark_later: "내일 다시 봅니다", $mark_quiet: "보고에서 뺍니다" };

    function talkWords(u) { return u.sheet.querySelector('.talk[data-talk="' + u.go.getAttribute("data-for") + '"]'); }

    // 이 일을 대화로 넘기는 부탁의 이름 — 답하기거나, 채운 단추가 대화인 일. 없으면 빈 글
    function talkTask(u) { return u.kind === "answer-one" ? "answer-" + u.id : u.kind === "talk-go" ? u.go.getAttribute("data-for") : ""; }

    // 고르신 답이 그 자리에서 끝나나(보고 글이 그렇다고 적은 말) — 대화를 열 것이 없다. 끝났다고 적을 표시가 없는 일이면 아니다
    function ends(u) { return !!u.marks && !!u.ask && Picks.ends(u.ask); }

    // 아직 안 고르신 말이 있나 — 물음, 함께 맡길 글의 빈 말
    function missing(u) {
      return !!u.ask && !Picks.answer(u.ask) || u.on.some(function (i) {
        var w = u.letters[i.id];
        return !!w && Letters.empty(w) || (u.picks[i.id] || []).some(function (b) { return Letters.has(w, b) && !Picks.answer(b); });   // 글에서 지우신 자리는 안 고르셔도 된다
      });
    }

    // 뺀 이름이나 파일이 글에 남았나 — 단추 곁에 그렇다고 선다. 막지는 않는다
    function loose(u) { return u.on.some(function (i) { var w = u.letters[i.id]; return !!w && Letters.gap(w, seats(u, i.id)); }); }

    // 이 일에서 고르실 것 모두 — 물음과 메일의 글의 말
    function askedOf(u) { return Object.keys(u.picks).reduce(function (list, id) { return list.concat(u.picks[id]); }, u.ask ? [u.ask] : []); }

    // 정하실 것이 남았나 — 목록의 「정하실 것」 표가 선다. 비서가 골라 둔 말은 정한 것이고, 고르실 말이 하나도 없는 일(결재)은 맺으실 때까지 남는다
    function undecided(u) {
      var asked = askedOf(u);
      return !asked.length || asked.some(function (b) { return !Picks.answer(b); });
    }

    // ── 일 하나의 지금 ── 목록 · 탭의 수 · 다섯 날 · 단추 줄이 다 이것 하나를 읽는다. { at(자리 — `Frame`), need(다시 보셔야 하나), chip(목록의 말), was(단추 줄의 앞말), line(그 곁의 말),
    // bad, back(되돌리는 손), how(어느 기록이 정했나), open(더 맡길 수 있나), handed, unsent(써 두었고 아직 안 나갔나) }. 써 둔 메일과 띄운 창은 사람이 보내고 마쳐야 끝난다
    function idle() { return { at: "open", need: false, chip: "", was: "", line: "", bad: false, back: null, open: true, handed: false, unsent: false }; }

    function moved(u) { return u.now.at !== "open"; }

    // 마무리가 사람 몫인 일에 다는 말 — 「끝난 일」을 누를 수 있는 일이면 그렇게 닫으시라고
    function closing(u, back) { return back ? fmt(u.marks ? W.close : W.closeHere, { back: back }) : ""; }

    // 아직 아무도 안 받은 누름이면 그것을 거두는 손 — 누름의 기록을 지우고, 함께 기다리는 「일정 넣기」도 거둔다
    function takeBack(B, runs) {
      if (!B.every(function (i) { return i.x.st === "wait" && (i.x.cal ? i.x.cancel : !i.x.run.v.taken); })) return null;
      return function () {
        B.forEach(function (i) { if (i.x.cal) Cal.cancel(i.out); });
        runs.forEach(function (r) { if (!r.v.taken) Runs.drop(r); });
      };
    }

    // 맡기신 일에서 — 그 일을 든 누름들만 본다
    function runNow(u, allOf) {
      var now = idle(), ids = {}, inRuns = {};
      u.infos.forEach(function (i) { ids[i.id] = true; });
      var runs = allOf.filter(function (r) { return Runs.idsOf(r.v).some(function (id) { return ids[id]; }); });
      runs.forEach(function (r) { Runs.idsOf(r.v).forEach(function (id) { inRuns[id] = true; }); });
      var B = u.infos.filter(function (i) { return inRuns[i.id] || (i.x.cal && i.x.st !== "idle" && i.x.st !== "late"); });
      var only = u.infos.length === 1 ? Rows.note(u.infos[0].x) : "";
      if (!B.length) return Object.assign(now, { line: only, bad: !!only });
      var c = tally(B), last = runs.length ? runs[runs.length - 1].v : { at: B[0].x.at, ended: B[0].x.at, end: "$press_done" }, t = hm(last.ended || last.at);
      now.handed = true;
      now.open = !c.lost && !c.busy;
      if (c.lost) return Object.assign(now, { at: "busy", chip: W.lost, line: fmt(W.lostSaid, { t: hm(last.at) }), bad: true });
      if (c.busy || (c.calWait && !c.failed && !c.unsure && !c.asked)) {
        return Object.assign(now, { at: "busy", chip: B.length > 1 ? fmt(W.running, { n: B.length, k: B.length - c.busy - c.calWait }) : W.busy,
                                    line: only || (c.busy ? fmt(W.pressed, { t: hm(last.at) }) : ""), back: takeBack(B, runs) });
      }
      if (last.end === "$press_nohand" || last.end === "$press_noanswer") return Object.assign(now, { need: true, chip: W.nohand, line: Rows.missed(last), bad: true });
      if (last.end === "$press_refused") {                      // 아무것도 넘기지 못했다 — 까닭은 일마다 같은 한 줄이다
        var why = B.filter(function (i) { return i.x.st === "$card_failed" && i.x.rec && i.x.rec.said; })[0];
        return Object.assign(now, { need: true, chip: W.nohand, line: why ? why.x.rec.said : Rows.missed(last), bad: true });
      }
      if (last.end === "$press_session" || last.end === "$press_stopped" || c.failed || c.unsure) {
        var words = last.end === "$press_session" ? W.login : last.end === "$press_stopped" ? W.died : B.length > 1 ? W.partly : "";
        var line = words ? fmt(words, { t: t, counts: counts(c) }) : only;
        if (last.end === "$press_stopped" && App.on && last.cli) line += fmt(W.diedApp, { app: last.cli === "$app_cli" ? "$app_copilot" : "$app_claude" });
        return Object.assign(now, { need: true, chip: W.stopped, line: line, bad: true });
      }
      if (c.asked) return Object.assign(now, { need: true, chip: W.asked });
      if (!c.done) return idle();                      // 기다리던 「일정 넣기」를 거두셨다 — 안 맡긴 일이다
      var tell = function (name) { return B.map(function (i) { return i.out.getAttribute(name); }).filter(Boolean)[0] || ""; }, rest = tell("data-rest");
      if (rest) return Object.assign(now, { at: "kept", chip: rest, line: only || closing(u, tell("data-back")), unsent: tell("data-unsent") === "1" });
      var puts = B.every(function (i) { return i.x.cal; }), had = puts && B.every(function (i) { return !Appts.removable(i.out.getAttribute("data-key")); });
      return Object.assign(now, { at: "over", chip: puts ? had ? W.had : W.put : W.over, line: puts ? "" : fmt(W.done, { t: t }), how: puts ? "put" : "" });
    }

    // 대화 · 결재 창으로 넘기신 일 — 못 열었으면 안 넘긴 것이다
    function talkNow(u, now) {
      Handed.takeBack(u);
      var task = talkTask(u), talked = Handed.words(u), failed = task && Handed.failed(task);
      if (talked) {
        var here = talked !== OPENING;
        return Object.assign(now, { at: here ? "kept" : "busy", chip: here ? W.talked : talked, line: here ? talked : "", bad: false, back: function () { Handed.forget(u); } });
      }
      if (failed && now.at === "open") return Object.assign(now, { need: true, chip: failed.chip, line: failed.said, bad: true });
      if (u.kind !== "appr-one") return now;
      var doc = u.go.getAttribute("data-appr"), a = Appr.state(doc);
      if (a.st === "no") return Object.assign(now, { need: true, chip: W.stopped, line: a.said, bad: true });
      if (a.st === "open") return Object.assign(now, { at: "kept", chip: W.apprOpen, line: u.marks ? W.apprLine : "", back: function () { Appr.forget(doc); } });
      return !a.st ? now : Object.assign(now, { at: "busy", chip: a.said, line: "" });
    }

    // 표시로 치우신 일 — 끝난 일 · 내일 다시 · 빼기, 메일이 없는 일은 이 창에서만 넘어가기. 맡긴 일의 말보다 앞선다
    function markNow(u, now) {
      var m = u.marks && Marks.state(u.marks);
      if (u.sheet.hasAttribute("data-off")) return Object.assign(now, { at: "over", need: false, open: false, chip: W.cut, bad: false, how: "cut" });
      if (MARKED[m]) {
        return Object.assign(now, { at: "over", need: false, open: false, chip: MARKED[m], was: MARKED[m], line: Marks.words(u.marks), bad: false, how: m,
                                    back: function () { Marks.press(u.marks, m); } });
      }
      if (!u.skip || !parse(pageKey("gone-" + u.id))) return now;
      return Object.assign(now, { at: "over", need: false, open: false, chip: W.skipped, was: W.skipped, line: "", bad: false, how: "skip",
                                  back: function () { store.removeItem(pageKey("gone-" + u.id)); } });
    }

    function readUnit(u, runs) {
      u.infos = u.outs.map(function (o) { return { out: o, id: o.getAttribute("data-t"), x: Runs.state(o, runs) }; });
      u.now = markNow(u, talkNow(u, runNow(u, runs)));
      u.offers.forEach(function (o) {
        o.i = { out: o.out, id: o.out.getAttribute("data-t"), x: Runs.state(o.out, runs) };
        if (o.i.x.st !== "idle" && o.i.x.st !== "late" && !moved(u) && !u.now.need) u.now.chip = o.i.x.st === "$card_done" ? (o.out.getAttribute("data-kind") === "$meeting_kind" ? W.met : W.offered) : fmt(W.offering, { name: o.out.getAttribute("data-go"), st: PILL[o.i.x.st][0] });
      });
      u.infos.forEach(function (i) {
        i.pick = u.now.open && !(moved(u) && u.now.how) && pickable(i.x.st);
        i.on = i.pick && inList(i.id, i.x.st, u.now.handed);
      });
      u.pool = u.infos.filter(function (i) { return i.pick; });
      u.on = u.pool.filter(function (i) { return i.on; });
      u.infos.forEach(function (i, n) {                 // 글은 앞에 선 회의실이 잡힌다고 쓴 것이다
        var w = u.letters[i.id];
        if (w) w.roomless = u.infos.slice(0, n).some(function (r) { return r.out.getAttribute("data-kind") === "$room_kind" && r.pick && !r.on; });
      });
    }

    // ── 일 하나를 그린다 ──
    // 맡길 일들의 이름을 단추 하나의 말로 — 「…기」로 끝나는 이름은 「…고」로 잇고, 많거나 같은 이름이면 수로 센다
    function goLabel(list) {
      if (list.every(function (i) { return i.x.st !== "idle"; })) return list.length > 1 ? fmt(W.againAll, { n: list.length }) : W.again;
      var names = list.map(function (i) { return i.out.getAttribute("data-go"); });
      if (names.length > JOIN_MAX || names.some(function (x, n) { return names.indexOf(x) !== n; })) return fmt(W.many, { n: names.length });
      return names.map(function (x, n) { return n === names.length - 1 ? x : x.replace(/기$$/, "고"); }).join(" ");
    }

    // 채운 단추 — 안 고르신 말이 있으면 잠기고 그 곁에 그렇다고 선다
    function paintGo(u) {
      if (!u.go) return;
      // 일부만 맡기신 일은 치우신 뒤에도 나머지를 고르시면 단추가 선다
      var more = moved(u) && u.kind === "run-go" && u.on.length > 0, end = !moved(u) && ends(u);
      var show = (more || (!moved(u) && (u.kind !== "run-go" || u.pool.length > 0)));
      var gap = show && !end && missing(u), untold = u.kind === "answer-one" && !gap && !end && !Ask.on;
      var off = show && !gap && !end && loose(u);
      u.hint.hidden = !show || !(gap || untold || off);
      u.hint.textContent = untold ? W.tell : off ? W.loose : u.need;
      u.go.hidden = !show;
      u.go.disabled = gap || untold || (!end && (u.kind === "run-go" ? !u.on.length : u.kind !== "appr-one" && Ask.waiting()));
      u.go.textContent = end ? "$answer_go" : u.kind === "run-go" && u.on.length ? goLabel(u.on)
        : u.kind === "answer-one" && Picks.answer(u.ask) ? W.byTalk : u.goWords;
    }

    // 단추 줄의 나머지 — 넘기신 일이면 지금 어디까지 왔나와 되돌리기가 선다. 표시의 단추는 끝난 일에서만 걷힌다 — 써 두기만 한 일은 보내신 뒤 「끝난 일」로 닫으신다
    function paintActs(u) {
      var now = u.now;
      u.was.hidden = !moved(u);
      u.was.textContent = moved(u) ? now.was || now.chip : "";
      u.back.hidden = !moved(u) || !now.back;
      [u.marks, u.skip].forEach(function (x) { if (x) x.hidden = now.at === "over" && (!!now.back || !!now.how) || now.at === "busy" && !!now.back; });
      u.said.hidden = !now.line;
      u.said.textContent = now.line;
      u.said.classList.toggle("no", now.bad);
      u.off.hidden = !u.ask || !!u.go;
      if (!u.step) return;                              // 「지금까지」의 지금도 같은 답을 댄다 — 넘기신 일이 「하실 차례」로 남지 않는다
      if (moved(u) && (now.was || now.chip)) u.step.textContent = now.was || now.chip;
      else u.step.replaceChildren.apply(u.step, u.steps);
      if (u.step.nextElementSibling) u.step.nextElementSibling.hidden = moved(u);
    }

    function paintRow(u) {
      var words = u.now.chip;
      u.rows.forEach(function (r) {
        if (r.node.hasAttribute("data-appt")) return;    // 약속으로 선 줄 — 일정에 들어 있는 동안 늘 약속이다
        r.node.classList.toggle("done", u.now.at === "over");
        if (r.mark) r.mark.hidden = !undecided(u);
        r.sub.className = u.now.need || (moved(u) && u.now.bad) ? "hot" : u.now.at === "kept" ? "kept" : "";
        if (words) r.sub.textContent = words;
        else r.sub.replaceChildren.apply(r.sub, r.kept);
      });
      u.jumps.forEach(function (j) { j.classList.toggle("done", u.now.at === "over" && u.now.how !== "put"); });   // 넣으신 약속은 이제 일정이다
    }

    // 맡기신 결과 — 하나뿐인 일의 형편은 단추 곁이 말하니, 결과의 글이 있을 때만 선다
    function paintOut(u, i) {
      var chip = i.out.querySelector(".st"), note = i.out.querySelector(".put-note"), box = i.out.querySelector(".run"), pill = PILL[i.x.st] || ["", false];
      chip.textContent = pill[0];
      note.textContent = u.infos.length > 1 ? Rows.note(i.x) : "";
      if (!i.x.cal) Rows.paint(i.out, box, i.x);
      i.out.classList.toggle("hot", pill[1]);
      i.out.hidden = i.x.st === "idle" || (u.infos.length < 2 && !box.childNodes.length);
    }

    function paintPicks(u) {
      if (u.ask) Picks.paint(u.ask, moved(u) || !u.go);
      u.infos.forEach(function (i) {
        (u.picks[i.id] || []).forEach(function (b) { Picks.paint(b, !i.pick || !Letters.has(u.letters[i.id], b)); });   // 맡긴 글은 그 뒤에 안 바뀐다
        seats(u, i.id).forEach(function (b) { b.disabled = !i.pick; });
        var tick = u.sheet.querySelector('.ticks input[data-t="' + i.id + '"]'), letter = u.sheet.querySelector('.letter[data-letter="' + i.id + '"]');
        if (letter) letter.classList.toggle("off", !!tick && i.pick && !i.on);
        if (u.letters[i.id]) Letters.paint(u.letters[i.id], seats(u, i.id), !i.pick);
        if (!tick) return;
        tick.checked = i.on;
        tick.disabled = !i.pick;
        tick.closest(".ticks").hidden = !u.pool.length;
      });
    }

    // 검토가 고쳐 낸 답장 — 이 일에 써 둔 답장이 아직 안 나갔으면 한 번 눌러 그 글로 바꾸신다. 다시 누르시면 바꾸기 전 글이 선다
    function offerLetter(u, o) {
      var words = o.i.x.st === "$card_done" && o.i.x.rec.letter, mine = words && u.infos.filter(function (i) { return i.pick && u.letters[i.id]; })[0];
      if (!o.swap) {
        o.swap = el("p", "run-more");
        o.swap.append(el("span"), button("swap", "", function () { o.flip(); paintTasks(); }));
      }
      if (!mine) return o.swap.remove();
      var w = u.letters[mine.id], on = Letters.swapped(w), run = o.out.querySelector(".run");
      o.flip = function () { if (on) Letters.unswap(w); else Letters.swap(w, words); };
      o.swap.firstChild.textContent = on ? W.swapped + " " : "";
      o.swap.lastChild.textContent = on ? W.unswap : W.swap;
      if (!run.contains(o.swap)) run.appendChild(o.swap);
    }

    // 곁에서 더 해 드리는 일(검토서 · 회의 한 장) — 제 단추로 맡기고, 결과는 이 일의 맨 위에 선다. 맡기셔도 이 일은 안 넘어간다
    function paintOffers(u) {
      u.offers.forEach(function (o) {
        var st = o.i.x.st;
        paintOut({ infos: [o.i, o.i] }, o.i);
        o.out.hidden = st === "idle" || st === "nohand" || st === "late";   // 때가 지난 회의의 권함은 말없이 걷는다
        offerLetter(u, o);
        o.go.hidden = !pickable(st);
        o.go.disabled = false;
        o.note.hidden = st !== "nohand" && st !== "wait";
        o.note.textContent = st === "wait" ? W.busy : Rows.note(o.i.x);
        o.note.classList.toggle("no", st === "nohand");
      });
    }

    // 곁의 의논 — 채운 단추와 따로 대화만 연다. 이 일을 넘기는 것이 아니다
    function paintTalks(u) {
      u.talks.forEach(function (b) {
        var id = b.getAttribute("data-talk"), failed = Handed.failed(id), said = Rows.talkSaid(id) || (failed ? failed.said : ""), note = b.nextElementSibling;
        b.disabled = !Ask.on || Ask.waiting();
        note.hidden = !said;
        note.textContent = said;
        note.classList.toggle("no", !!failed);
      });
    }

    function paintUnit(u) {
      paintGo(u);
      paintActs(u);
      paintRow(u);
      u.infos.forEach(function (i) { paintOut(u, i); });
      paintPicks(u);
      paintOffers(u);
      paintTalks(u);
    }

    // ── 탭과 한마디 ── 남은 수가 탭에 서고, 하실 일을 다 치우시면 한마디가 그렇다고 바뀐다. 되돌리시면 보고의 말로 돌아온다
    var title = document.querySelector("h1"), words = Array.from(title.childNodes), leads = all(".lead:not(.notice)"), TODO = "0";

    function tallyWords(mine) {
      var n = function () { var hows = Array.from(arguments); return mine.filter(function (u) { return hows.indexOf(u.now.how || "") >= 0; }).length; };
      return [[n(""), "맡겨서 끝난 것"], [n("put"), "일정에 넣으신 것"], [n("$mark_done"), "끝내신 것"], [n("$mark_later"), "내일로 미루신 것"], [n("$mark_quiet"), "보고에서 빼신 것"], [n("skip"), "넘어가신 것"], [n("cut"), "일정에서 빼신 것"]]
        .filter(function (p) { return p[0]; }).map(function (p) { return p[1] + " " + p[0] + "건"; }).join(" · ");
    }

    // 마무리만 남은 일 한 줄 — 누르시면 그 일로 간다
    function restRow(u) {
      var li = el("li"), b = button("jump", u.sheet.querySelector("h3").textContent);
      b.setAttribute("data-job", u.id);
      li.append(b, el("span", "", u.now.chip));
      return li;
    }

    function paintTab(tab) {
      var mine = units.filter(function (u) { return u.tab === tab; }), left = mine.filter(function (u) { return !moved(u); }).length;
      var rest = mine.filter(function (u) { return u.now.at === "kept" || u.now.at === "busy"; });
      var empty = document.getElementById("none-" + tab), said = empty.querySelector(".tally"), h = empty.querySelector("h3");
      h.textContent = rest.length ? W.restHead : h.getAttribute("data-done");
      if (said) {
        said.textContent = left ? "" : tallyWords(mine.filter(function (u) { return u.now.at === "over"; }));
        empty.querySelector(".note").textContent = rest.length ? W.restNote : empty.querySelector(".note").getAttribute("data-done");
        empty.querySelector(".rest-list").replaceChildren.apply(empty.querySelector(".rest-list"), rest.map(restRow));
      }
      if (left && Frame.shown() === Frame.emptyOf(tab)) Frame.select(Frame.next(tab, ""), true);   // 못 했거나 되돌리신 일이 생겼다 — 빈 장이 그 일에 자리를 내준다
      if (tab !== TODO || !mine.length) return;
      if (left) title.replaceChildren.apply(title, words);
      else title.textContent = h.textContent;
      leads.forEach(function (p) { p.classList.toggle("past", !left); });
    }

    function byId(of) { return units.reduce(function (out, u) { out[u.id] = of(u); return out; }, {}); }

    function paintTasks() {
      var runs = Runs.list();
      units.forEach(function (u) { readUnit(u, runs); });
      units.forEach(paintUnit);
      Frame.arrange(byId(function (u) { return u.now.at; }), byId(function (u) { return u.now.at === "kept" && u.now.unsent; }));
      all(".none-sheet").forEach(function (s) { paintTab(s.getAttribute("data-tab")); });
      tasksBusy = runs.some(function (r) { return !r.v.ended; }) || units.some(function (u) { return u.infos.some(function (i) { return i.x.st === "wait"; }); });
    }

    // ── 누름 ──
    function unsaved(u) {
      u.said.hidden = false;
      u.said.textContent = "누름을 못 남겼습니다 — 대화에서 말씀해 주세요";
      u.said.classList.add("no");
    }

    // 치우신 일에서 다음 일로 — 목록에 선 차례의 다음, 다 치우셨으면 빈 장
    function moveOn(u) {
      if (!moved(u)) return;
      Frame.select(Frame.next(u.tab, u.id), false, null, u.tab);
      var head = document.querySelector(".item.on h3");
      if (head) head.focus({ preventScroll: true });
    }

    // 「비서에게 부탁하기」에 세울 말 — 보시던 일에 대화로 할 일이 남았으면 그것, 아니면 보고가 추천한 것. 넘기셨거나 치우신 일의 것은 안 권한다
    Ask.suggest(function () {
      var found = [units.filter(function (u) { return u.id === Frame.home(); })[0], units.filter(function (u) { return u.sheet.querySelector(".talk[data-top]"); })[0]];
      var u = found.filter(function (x) { return x && x.now && !moved(x) && x.sheet.querySelector(".talk[data-words]"); })[0];
      var t = u && (u.sheet.querySelector(".talk[data-top]") || u.sheet.querySelector(".talk[data-words]")), of = function (name) { return t.getAttribute("data-" + name); };
      return t ? { id: of("talk"), words: withAnswer(u, of("words")), line: of("line"), card: of("card") } : null;
    });

    function sendTalk(u, text, task) {
      if (Ask.waiting()) return true;
      Ask.send(text, task, "");
      if (!Ask.here()) Handed.mark(u, task);
      paintAll();
      return true;
    }

    function withAnswer(u, text) {
      var said = u.ask ? Picks.answer(u.ask) : "";
      return said ? text.replace("$ask_back", function (back) { return u.ask.node.getAttribute("data-q") + " → " + said + "\n\n" + back; }) : text;
    }

    // 표시한 일들(`list` 를 주면 그 일들만)을 위에서부터 맡긴다. 「일정 넣기」는 제 누름을 남기고, 나머지는 누름 하나에 차례대로 — 한 누름의 일들은 사내 로그인
    // 하나를 함께 쓴다. 못 남기면 거짓이다
    function pressTasks(u, list) {
      var going = list || u.on, ids = [], cal = [], more = {};
      going.forEach(function (i) { (i.x.cal ? cal : ids).push(i.id); });
      if (!going.every(function (i) { return !i.x.cal || Cal.press(i.out); })) return false;
      ids.forEach(function (id) {
        if (u.picks[id]) (more.picks = more.picks || {})[id] = u.picks[id].map(Picks.answer);
        if (u.ask && !list) (more.asks = more.asks || {})[id] = Picks.answer(u.ask);
        if (u.letters[id] && Letters.body(u.letters[id])) (more.words = more.words || {})[id] = Letters.body(u.letters[id]);
        if (edits(u, id)) (more.edits = more.edits || {})[id] = edits(u, id);
      });
      if (!Runs.add(ids, cal, more)) return false;
      going.forEach(function (i) { delete ticked[i.id]; });
      paintAll();
      return true;
    }

    // 채운 단추의 누름 — 못 남긴 누름이면 거짓이다. 대화와 결재 창은 못 남긴 말을 제 자리에 세운다
    var GO = {
      "run-go": function (u) { return pressTasks(u); },
      "talk-go": function (u) { return sendTalk(u, withAnswer(u, talkWords(u).getAttribute("data-words")), talkTask(u)); },
      "answer-one": function (u) { return sendTalk(u, ANSWER_HEAD + "\n1. " + u.ask.node.getAttribute("data-q") + "\n   → " + Picks.answer(u.ask), talkTask(u)); },
      "appr-one": function (u) { Appr.press(u.go.getAttribute("data-appr")); return true; }
    };

    // 그 자리에서 끝나는 답을 고르셨으면 무엇이든 그 답으로 맺는다
    function press(u) {
      var here = !moved(u) && ends(u);
      if (!(here ? Marks.press(u.marks, "$mark_done", Picks.answer(u.ask)) : GO[u.kind](u))) return unsaved(u);
      if (here) paintAll();
      moveOn(u);
    }

    // 빼신 분 · 붙임과 넣으신 분 — 누름이 싣고 가는 꼴 { out, in }. 그대로 두셨으면 null
    function edits(u, id) {
      var out = { out: [], in: [] };
      seats(u, id).forEach(function (b) {
        var side = b.getAttribute("data-side");
        if (isOn(b) === (side === "in")) out[side].push(b.getAttribute("data-ref"));
      });
      return out.out.length || out.in.length ? out : null;
    }

    function seats(u, id) { return all('.who-pick[data-for="' + id + '"]', u.sheet); }

    function wireSeats(u) {
      u.outs.forEach(function (o) {
        var id = o.getAttribute("data-t"), kept = parse(pageKey("seats-" + id)) || {};
        seats(u, id).forEach(function (b) {
          var side = b.getAttribute("data-side");
          if ((kept[side] || []).indexOf(b.getAttribute("data-ref")) >= 0) turn(b, side === "in");
          b.addEventListener("click", function () {
            var on = !isOn(b);
            if (!on && b.hasAttribute("data-main") && all('.who-pick[aria-pressed="true"]', b.closest("dd")).length === 1) return;   // 받는 분이 한 분도 안 남지는 않는다
            turn(b, on);
            keep("seats-" + id, edits(u, id) || {});
            if (u.letters[id] && b.hasAttribute("data-main")) Letters.seat(u.letters[id], b, on);
            paintTasks();
          });
        });
      });
    }

    function keepPicks(u, b) {
      if (!b.task) return keep("ask-" + u.id, { v: Picks.answer(b) });
      keep(b.task, u.picks[b.task].map(function (x) { return { v: Picks.answer(x), own: Picks.own(x) }; }));
    }

    function wirePicks(u) {
      var asked = u.ask && parse(pageKey("ask-" + u.id));
      if (asked && typeof asked.v === "string") Picks.set(u.ask, asked.v, false);
      Object.keys(u.picks).forEach(function (id) {
        var kept = parse(pageKey(id));
        u.picks[id].forEach(function (b, n) { if (Array.isArray(kept) && kept[n] && typeof kept[n].v === "string") Picks.set(b, kept[n].v, kept[n].own === true); });
      });
      askedOf(u).forEach(function (b) { Picks.wire(b, function () { keepPicks(u, b); paintTasks(); }); });
    }

    units.forEach(function (u) {
      Object.keys(u.letters).forEach(function (id) { Letters.wire(u.letters[id], paintTasks); });
      wirePicks(u);
      wireSeats(u);
      if (u.go) u.go.addEventListener("click", function () { press(u); });
      u.back.addEventListener("click", function () {
        if (u.now.back) u.now.back();
        paintAll();
      });
      if (u.skip) u.skip.addEventListener("click", function () { keep("gone-" + u.id, { at: isoNow() }); paintAll(); moveOn(u); });
      u.offers.forEach(function (o) {
        o.go.addEventListener("click", function () {
          if (!pressTasks(u, [o.i])) unsaved(u);
        });
      });
      u.talks.forEach(function (b) {
        b.addEventListener("click", function () { Ask.send(withAnswer(u, b.getAttribute("data-words")), b.getAttribute("data-talk"), ""); });
      });
      all(".ticks input", u.sheet).forEach(function (x) {
        x.addEventListener("change", function () { ticked[x.getAttribute("data-t")] = x.checked; paintTasks(); });
      });
    });

    return { paint: paintTasks, due: function () { return tasksBusy || openingAny(); },
             leave: function (g) { units.forEach(function (u) { if (u.marks === g) moveOn(u); }); } };
  })();

  // ── 다시 그리기 ── 이 차례대로 그린다. 걸린 누름 · 고름 · 부탁의 말은 손의 숨 표와 흐른 때로도 바뀌어 2초마다 다시 본다(`due` 가 그릴 때라고 하면 그린다 · `tick` 은 제가 본다) — 이 창에서 누르신 것이 없으면 안 그린다. 손은 이 탭의 저장소에
  // 바로 쓰는데, 그 쓰기는 이 탭에 storage 사건을 안 일으킨다
  var FEATURES = [Appts, Marks, Times, Lists, Tasks, Away, Way, Ecm, App].concat(Chosen, [Fixes, Kept, Ask, Appr, Mail]);

  function paintAll() { FEATURES.forEach(function (x) { if (x.paint) x.paint(); }); }

  window.addEventListener("storage", paintAll);
  window.addEventListener("focus", paintAll);
  window.setInterval(function () { FEATURES.forEach(function (x) { if (x.tick) x.tick(); else if (x.due && x.due()) x.paint(); }); }, 2000);
  paintAll();
  Frame.select(Frame.next("0", ""), true);             // 다시 연 창은 아직 안 넘긴 첫 일부터
})();
