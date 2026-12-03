/* USMLE Exam Look - main reviewer page.
 *
 * Loaded once into Anki's reviewer page. Each card then calls either
 * USMLE.card(state) (card is from a chosen deck) or USMLE.off() from a tiny
 * inline script the add-on appends to the card HTML, so the frame is in
 * place before the card fades in.
 */
(function () {
  "use strict";
  if (window.USMLE) return;

  var U = {
    on: false,
    st: null,
    removedHtmlNight: false,
    tick: null,
  };
  window.USMLE = U;

  var NIGHT_BODY = ["nightMode", "night_mode"];
  var html = document.documentElement;

  function send(cmd) {
    if (typeof window.pycmd === "function") window.pycmd("usmle:" + cmd);
  }

  // ---- forced light page ------------------------------------------------
  // Anki re-applies the body class (with nightMode) on every card, after the
  // card's scripts run, so a one-off removal isn't enough. Watch for it.
  function stripNight() {
    if (!U.on) return;
    var b = document.body;
    if (b) {
      NIGHT_BODY.forEach(function (c) {
        if (b.classList.contains(c)) b.classList.remove(c);
      });
    }
    if (html.classList.contains("night-mode")) {
      U.removedHtmlNight = true;
      html.classList.remove("night-mode");
    }
  }
  var observer = new MutationObserver(stripNight);
  function observe() {
    observer.observe(html, { attributes: true, attributeFilter: ["class"] });
    if (document.body) {
      observer.observe(document.body, { attributes: true, attributeFilter: ["class"] });
    }
  }

  // ---- chrome -------------------------------------------------------------
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  var CHROME_HTML =
    '<div id="usmle-header" role="banner">' +
    '  <div id="usmle-qnum"><span id="usmle-qtext"></span><span id="usmle-counts"></span></div>' +
    '  <div id="usmle-title"></div>' +
    '  <div id="usmle-timer">Time Remaining:<br><span id="usmle-time"></span></div>' +
    '  <div id="usmle-mark" role="checkbox" aria-checked="false" title="Mark for Review">' +
    '    <div class="usmle-markbox"><span>&#10003;</span></div><div class="usmle-marktext">Mark</div>' +
    "  </div>" +
    '  <div id="usmle-section"></div>' +
    "</div>" +
    '<div id="usmle-nav" aria-label="Cards done this session"></div>' +
    '<div id="usmle-lab" class="usmle-panel">' +
    '  <div class="usmle-panel-bar"><span>Lab Values</span><button class="usmle-panel-x" data-close="lab">&#10005;</button></div>' +
    "  <iframe></iframe>" +
    "</div>" +
    '<div id="usmle-calc" class="usmle-panel">' +
    '  <div class="usmle-panel-bar"><span>Calculator</span><button class="usmle-panel-x" data-close="calc">&#10005;</button></div>' +
    '  <div class="usmle-calc-body"><div id="usmle-calc-display">0</div><div class="usmle-keys"></div></div>' +
    "</div>" +
    '<div id="usmle-help" class="usmle-panel">' +
    '  <div class="usmle-panel-bar"><span>Help</span><button class="usmle-panel-x" data-close="help">&#10005;</button></div>' +
    '  <div class="usmle-help-body"><table>' +
    "    <tr><td>Space / Enter</td><td>Show the answer</td></tr>" +
    "    <tr><td>1 / 2 / 3 / 4</td><td>Again / Hard / Good / Easy</td></tr>" +
    "    <tr><td>Mark (top left)</td><td>Anki's Mark (same as *). Find marked cards in the Browser with tag:marked</td></tr>" +
    "    <tr><td>Lab Values</td><td>The standard USMLE reference ranges</td></tr>" +
    "    <tr><td>Pause</td><td>Stops the block timer and hides the card</td></tr>" +
    "    <tr><td>More</td><td>Anki's More menu (bury, suspend, flag...)</td></tr>" +
    "    <tr><td>Decks</td><td>Back to the deck list (same as D)</td></tr>" +
    "    <tr><td>E / U</td><td>Edit card / Undo, as usual</td></tr>" +
    "  </table></div>" +
    "</div>" +
    '<div id="usmle-pause" class="usmle-panel">' +
    '  <div class="usmle-pause-box">' +
    '    <div class="usmle-panel-bar" style="cursor:default"><span>Pause</span></div>' +
    '    <div class="usmle-pause-body">The exam is paused. Block time is stopped.<br>' +
    '      <button class="usmle-resume">Resume</button></div>' +
    "  </div>" +
    "</div>";

  function $(id) {
    return document.getElementById(id);
  }

  function build() {
    if ($("usmle-chrome")) return;
    var wrap = document.createElement("div");
    wrap.id = "usmle-chrome";
    wrap.innerHTML = CHROME_HTML;
    document.body.appendChild(wrap);

    $("usmle-mark").addEventListener("click", function () {
      setMarked(!$("usmle-mark").classList.contains("marked"));
      send("mark");
    });
    wrap.querySelectorAll("[data-close]").forEach(function (b) {
      b.addEventListener("click", function () {
        var name = b.getAttribute("data-close");
        U.toggle(name, false);
        if (name === "calc") send("calc-closed");
      });
    });
    wrap.querySelector(".usmle-resume").addEventListener("click", function () {
      send("pause");
    });
    buildCalc();
    makeDraggable($("usmle-calc"));
    makeDraggable($("usmle-help"));
  }

  function makeDraggable(panel) {
    var bar = panel.querySelector(".usmle-panel-bar");
    bar.addEventListener("mousedown", function (e) {
      if (e.target.closest("button")) return;
      var r = panel.getBoundingClientRect();
      var dx = e.clientX - r.left;
      var dy = e.clientY - r.top;
      function move(ev) {
        panel.style.left = Math.max(0, ev.clientX - dx) + "px";
        panel.style.top = Math.max(53, ev.clientY - dy) + "px";
        panel.style.right = "auto";
        panel.style.marginLeft = "0";
      }
      function up() {
        document.removeEventListener("mousemove", move);
        document.removeEventListener("mouseup", up);
      }
      document.addEventListener("mousemove", move);
      document.addEventListener("mouseup", up);
      e.preventDefault();
    });
  }

  // ---- calculator ---------------------------------------------------------
  var calc = { cur: "0", acc: null, op: null, fresh: true };
  function fmtNum(v) {
    if (!isFinite(v)) return "Error";
    var s = String(parseFloat(v.toPrecision(12)));
    return s.length > 16 ? v.toExponential(8) : s;
  }
  function calcApply() {
    var v = parseFloat(calc.cur);
    if (calc.op !== null && calc.acc !== null) {
      var a = calc.acc;
      if (calc.op === "+") a = a + v;
      else if (calc.op === "-") a = a - v;
      else if (calc.op === "*") a = a * v;
      else if (calc.op === "/") a = v === 0 ? NaN : a / v;
      calc.acc = a;
    } else {
      calc.acc = v;
    }
    calc.cur = fmtNum(calc.acc);
  }
  function calcPress(k) {
    if (calc.cur === "Error" && k !== "C") return;
    if (/^[0-9]$/.test(k) || k === ".") {
      if (calc.fresh) {
        calc.cur = k === "." ? "0." : k;
        calc.fresh = false;
      } else if (k === "." && calc.cur.indexOf(".") !== -1) {
        return;
      } else if (calc.cur.length < 16) {
        calc.cur = calc.cur === "0" && k !== "." ? k : calc.cur + k;
      }
    } else if ("+-*/".indexOf(k) !== -1) {
      if (!(calc.fresh && calc.op !== null)) calcApply();
      calc.op = k;
      calc.fresh = true;
    } else if (k === "=") {
      calcApply();
      calc.op = null;
      calc.acc = null;
      calc.fresh = true;
    } else if (k === "C") {
      calc = { cur: "0", acc: null, op: null, fresh: true };
    } else if (k === "CE") {
      calc.cur = "0";
      calc.fresh = true;
    } else if (k === "sqrt") {
      calc.cur = fmtNum(Math.sqrt(parseFloat(calc.cur)));
      calc.fresh = true;
    } else if (k === "neg") {
      if (calc.cur !== "0") calc.cur = calc.cur.charAt(0) === "-" ? calc.cur.slice(1) : "-" + calc.cur;
    } else if (k === "back") {
      if (!calc.fresh) calc.cur = calc.cur.length > 1 ? calc.cur.slice(0, -1) : "0";
    }
    $("usmle-calc-display").textContent = calc.cur;
  }
  function buildCalc() {
    var keys = [
      ["C", "C"], ["CE", "CE"], ["←", "back"], ["√", "sqrt"],
      ["7", "7"], ["8", "8"], ["9", "9"], ["÷", "/"],
      ["4", "4"], ["5", "5"], ["6", "6"], ["×", "*"],
      ["1", "1"], ["2", "2"], ["3", "3"], ["−", "-"],
      ["±", "neg"], ["0", "0"], [".", "."], ["+", "+"],
    ];
    var box = document.querySelector("#usmle-calc .usmle-keys");
    keys.forEach(function (kv) {
      var b = document.createElement("button");
      b.textContent = kv[0];
      if (/^[^0-9.]/.test(kv[1]) && kv[1].length) b.className = "op";
      b.addEventListener("click", function () {
        calcPress(kv[1]);
      });
      box.appendChild(b);
    });
    var eq = document.createElement("button");
    eq.textContent = "=";
    eq.className = "op";
    eq.style.gridColumn = "1 / span 4";
    eq.addEventListener("click", function () {
      calcPress("=");
    });
    box.appendChild(eq);
  }

  // ---- header ------------------------------------------------------------
  function fmtTime(ms) {
    var t = Math.max(0, Math.floor(ms / 1000));
    var h = Math.floor(t / 3600);
    var m = Math.floor((t % 3600) / 60);
    var s = t % 60;
    return h + " hr " + m + " min " + s + " sec";
  }
  function remainingMs() {
    var st = U.st;
    if (!st) return 0;
    var now = Date.now();
    var paused = st.pausedTotal + (st.pausedSince ? now - st.pausedSince : 0);
    return st.blockMs - (now - st.blockStart - paused);
  }
  function renderTime() {
    var el = $("usmle-time");
    if (el && U.st) el.textContent = fmtTime(remainingMs());
  }
  function setMarked(m) {
    var el = $("usmle-mark");
    if (!el) return;
    el.classList.toggle("marked", !!m);
    el.setAttribute("aria-checked", m ? "true" : "false");
  }

  // ---- progress pane: one row per card answered this session, plus the
  // current card. Not clickable (Anki can't jump back to a card). ----------
  function renderNav(st) {
    var nav = $("usmle-nav");
    html.classList.toggle("usmle-nav-on", !!st.pane);
    if (!nav || !st.pane) return;
    var rows = nav.children.length;
    var want = st.done + 1;
    while (rows > want) { nav.removeChild(nav.lastChild); rows--; }
    while (rows < want) {
      var r = document.createElement("div");
      r.className = "usmle-nav-row";
      r.textContent = String(rows + 1);
      nav.appendChild(r);
      rows++;
    }
    for (var i = 0; i < nav.children.length; i++) {
      nav.children[i].classList.toggle("current", i === st.done);
    }
    var cur = nav.children[st.done];
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  }

  // ---- public API (called from the card script and from Python) ------------
  U.card = function (st) {
    U.on = true;
    U.st = st;
    build();
    html.classList.add("usmle-on");
    html.classList.toggle("usmle-q", st.side === "q");
    html.classList.toggle("usmle-a", st.side === "a");
    html.classList.toggle("usmle-uniform", !!st.uniform);
    html.classList.toggle("usmle-plain-cloze", !!st.plainCloze);
    html.classList.toggle("usmle-highlight", !!st.highlight);
    html.style.setProperty("--usmle-font-size", (st.fontSize || 16) + "px");
    observe();
    stripNight();
    // Anki redraws its own mark star via _drawMark (the * shortcut, More >
    // Mark); keep the header's Mark box in step with it.
    if (typeof window._drawMark === "function" && !window._drawMark.usmleWrapped) {
      var origDrawMark = window._drawMark;
      window._drawMark = function (marked) {
        origDrawMark.apply(this, arguments);
        if (U.on) setMarked(marked);
      };
      window._drawMark.usmleWrapped = true;
    }

    $("usmle-qtext").textContent = "Exam Section " + st.section;
    renderNav(st);
    var countsEl = $("usmle-counts");
    if (st.counts && st.counts.length === 3) {
      var cls = ["usmle-c-new", "usmle-c-learn", "usmle-c-review"];
      countsEl.innerHTML = st.counts
        .map(function (n, i) {
          return '<span class="' + cls[i] + (i === st.countIdx ? " usmle-c-cur" : "") + '">' + n + "</span>";
        })
        .join('<span class="usmle-c-plus"> + </span>');
      countsEl.style.display = "";
    } else {
      countsEl.innerHTML = "";
      countsEl.style.display = "none";
    }
    $("usmle-title").innerHTML = esc(st.title).replace(/®/g, "<sup>&reg;</sup>");
    $("usmle-section").textContent = st.sectionTitle || "";
    setMarked(st.marked);
    U.setPaused(!!st.pausedSince, st.pausedTotal, st.pausedSince);
    if (st.labUrl) {
      var frame = document.querySelector("#usmle-lab iframe");
      if (frame && !frame.getAttribute("src")) frame.setAttribute("data-src", st.labUrl);
    }
    renderTime();
    if (!U.tick) U.tick = setInterval(renderTime, 1000);
  };

  U.off = function () {
    if (!U.on) return;
    U.on = false;
    ["usmle-on", "usmle-nav-on", "usmle-q", "usmle-a", "usmle-uniform", "usmle-plain-cloze", "usmle-highlight", "usmle-paused"].forEach(function (c) {
      html.classList.remove(c);
    });
    if (U.removedHtmlNight) {
      html.classList.add("night-mode");
      U.removedHtmlNight = false;
    }
    ["lab", "calc", "help", "pause"].forEach(function (p) {
      var el = $("usmle-" + p);
      if (el) el.classList.remove("open");
    });
    if (U.tick) {
      clearInterval(U.tick);
      U.tick = null;
    }
  };

  U.toggle = function (name, force) {
    if (!U.on) return;
    var el = $("usmle-" + name);
    if (!el) return;
    var open = force === undefined ? !el.classList.contains("open") : !!force;
    if (open && name === "lab") {
      var frame = el.querySelector("iframe");
      if (!frame.getAttribute("src") && frame.getAttribute("data-src")) {
        frame.setAttribute("src", frame.getAttribute("data-src"));
      }
    }
    el.classList.toggle("open", open);
  };

  U.setPaused = function (paused, pausedTotal, pausedSince) {
    if (U.st) {
      U.st.pausedTotal = pausedTotal || 0;
      U.st.pausedSince = paused ? pausedSince : null;
    }
    html.classList.toggle("usmle-paused", !!paused && U.on);
    var el = $("usmle-pause");
    if (el) el.classList.toggle("open", !!paused && U.on);
    renderTime();
  };

  U.setMarked = setMarked;
})();
