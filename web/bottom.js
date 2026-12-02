/* USMLE Exam Look - Anki's bottom bar.
 *
 * Anki keeps drawing its own buttons into #middle (Show Answer, or
 * Again/Hard/Good/Easy). That table is hidden while the exam look is on and
 * an exam-style control panel is drawn on top. The grade buttons are copied
 * from Anki's own (labels + next intervals) every time Anki redraws them, and
 * clicking one sends the same command Anki's button would.
 */
(function () {
  "use strict";
  if (window.USMLEBottom) return;

  var B = { on: false, side: "q" };
  window.USMLEBottom = B;
  var html = document.documentElement;
  var ICONS = window.USMLE_ICONS || {};

  function cmd(c) {
    if (typeof window.pycmd === "function") window.pycmd(c);
  }

  function gradeIcon(n) {
    var id = "G_ease" + n;
    return (
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 27 27">' +
      '<radialGradient id="' + id + '" cx="7.9574" cy="4.117" r="15.5698" ' +
      'gradientTransform="matrix(0.5862 0.8102 -1.0844 0.7846 7.7578 -5.5601)" gradientUnits="userSpaceOnUse">' +
      '<stop offset="0" stop-color="rgb(218, 222, 234)"></stop><stop offset="1" stop-color="rgb(91, 100, 149)"></stop>' +
      "</radialGradient>" +
      '<circle cx="13.5" cy="13.5" r="13" fill="url(#' + id + ')" stroke="rgb(26, 4, 58)" stroke-width="1px"></circle>' +
      '<text x="13.5" y="18.6" text-anchor="middle" font-family="Arial, sans-serif" font-weight="bold" font-size="14" fill="rgb(17, 15, 77)">' +
      n + "</text></svg>"
    );
  }

  function button(id, icon, label, onClick) {
    var b = document.createElement("button");
    b.className = "ucp-btn";
    b.id = id;
    b.title = label;
    b.innerHTML = (ICONS[icon] || "") + "<span>" + label + "</span>";
    b.addEventListener("click", function () {
      if (!b.classList.contains("disabled")) onClick();
    });
    return b;
  }

  function build() {
    if (document.getElementById("usmle-cp")) return;
    var cp = document.createElement("div");
    cp.id = "usmle-cp";
    cp.innerHTML = '<div id="ucp-left"></div><div id="ucp-mid"></div><div id="ucp-right"></div>';
    document.body.appendChild(cp);

    var left = cp.querySelector("#ucp-left");
    left.appendChild(button("ucp-prev", "Previous", "Previous", function () {}));
    left.appendChild(
      button("ucp-next", "Next", "Next", function () {
        if (B.side === "q") cmd("ans");
      })
    );

    var right = cp.querySelector("#ucp-right");
    right.appendChild(button("ucp-lab", "LabValues", "Lab Values", function () { cmd("usmle:lab"); }));
    right.appendChild(button("ucp-calc", "Calculator", "Calculator", function () { cmd("usmle:calc"); }));
    right.appendChild(button("ucp-review", "Review", "Review", function () { cmd("more"); }));
    right.appendChild(button("ucp-help", "Help", "Help", function () { cmd("usmle:help"); }));
    right.appendChild(button("ucp-pause", "Pause", "Pause", function () { cmd("usmle:pause"); }));

    var middle = document.getElementById("middle");
    if (middle) {
      new MutationObserver(syncGrades).observe(middle, { childList: true, subtree: true, characterData: true });
    }
  }

  function syncGrades() {
    var mid = document.getElementById("ucp-mid");
    if (!mid) return;
    mid.innerHTML = "";
    if (!B.on || B.side !== "a") return;
    var src = document.querySelectorAll("#middle button[data-ease]");
    src.forEach(function (orig) {
      var n = orig.getAttribute("data-ease");
      var ivlEl = orig.querySelector(".nobold");
      var ivl = ivlEl ? ivlEl.textContent.trim() : "";
      var label = "";
      orig.childNodes.forEach(function (node) {
        if (node.nodeType === 3) label += node.textContent;
      });
      label = label.trim() || ("Grade " + n);
      var b = document.createElement("button");
      b.className = "ucp-btn";
      b.title = (orig.getAttribute("title") || "") + (ivl ? "  (" + ivl + ")" : "");
      b.innerHTML = gradeIcon(n) + "<span>" + label + (ivl ? '<span class="ucp-ivl">' + ivl + "</span>" : "") + "</span>";
      b.addEventListener("click", function () {
        cmd("ease" + n);
      });
      mid.appendChild(b);
    });
  }

  B.set = function (s) {
    B.on = !!s.on;
    B.side = s.side || "q";
    html.classList.toggle("usmle-on", B.on);
    if (!B.on) return;
    build();
    var cp = document.getElementById("usmle-cp");
    if (cp) cp.classList.toggle("paused", !!s.paused);
    var next = document.getElementById("ucp-next");
    if (next) next.classList.toggle("disabled", B.side !== "q");
    var prev = document.getElementById("ucp-prev");
    if (prev) prev.classList.toggle("disabled", (s.item || 1) <= 1);
    syncGrades();
  };
})();
