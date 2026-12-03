"""Screenshot driver for the README (copied into a throwaway base by make_screenshots.sh).

Lives only in a throwaway Anki base folder (anki -b temp/test-base), never in
the real addons21. Builds a fake collection, puts Anki in night mode, walks
the reviewer through every state, saves window grabs + computed styles to
temp/test-out, then quits.
"""

import json
import os
import traceback

from aqt import gui_hooks, mw
from aqt.theme import Theme, theme_manager

OUT = os.environ.get("USMLE_TEST_OUT", "")
LOG = []


def log(*a):
    LOG.append(" ".join(str(x) for x in a))
    with open(os.path.join(OUT, "log.txt"), "w") as f:
        f.write("\n".join(LOG))


ANKING_CSS = """
.card { font-family: "Times New Roman"; font-size: 20px; text-align: center;
        color: black; background-color: #D1CFCE; }
.card.nightMode, .night_mode .card, .nightMode.card { background-color: #272828 !important;
        color: #FFFAFA !important; }
#text { font-size: 28px; }
.cloze { font-weight: bold; color: blue; }
.nightMode .cloze { color: #4297F9 !important; }
#extra { font-size: 18px; color: navy; font-style: italic; }
.nightMode #extra { color: magenta !important; }
h3 { font-size: 30px; }
"""

PRETTIFY_CSS = """
.card { --card-bg: #282a36; --text-fg: #f8f8f2; --font-family: "Courier New";
        background: #1e1f29; }
.prettify-flashcard { background: var(--card-bg); color: var(--text-fg);
        font-family: var(--font-family); border-radius: 12px; padding: 24px;
        box-shadow: 0 6px 20px rgba(0,0,0,.6); max-width: 640px; margin: 30px auto;
        font-size: 22px; text-align: center; }
"""


def build_collection():
    col = mw.col
    if col.find_notes("tag:usmle_demo"):
        return
    mm = col.models
    m = mm.new("AnKing-like Cloze")
    m["type"] = 1
    for f in ("Text", "Extra"):
        mm.add_field(m, mm.new_field(f))
    t = mm.new_template("Cloze")
    t["qfmt"] = "<div id='text'>{{cloze:Text}}</div>"
    t["afmt"] = "<div id='text'>{{cloze:Text}}</div><hr id=answer><div id='extra'>{{Extra}}</div>"
    mm.add_template(m, t)
    m["css"] = ANKING_CSS
    mm.add(m)
    did = col.decks.id("Step 2 CK::Hematology")
    n = col.new_note(mm.by_name("AnKing-like Cloze"))
    n["Text"] = ("A 26-year-old woman comes to the office because of fatigue for 3 months. "
                 "Her menstrual periods have been heavy. Hemoglobin is 9.8 g/dL and mean corpuscular "
                 "volume is 72 fL. The most likely cause of her anemia is {{c1::iron deficiency}}.")
    n["Extra"] = ("Microcytic anemia with decreased ferritin and increased TIBC. "
                  "Heavy menstrual bleeding is the most common cause in premenopausal women.")
    n.tags = ["usmle_demo"]
    col.add_note(n, did)
    col.decks.select(did)
    log("built demo collection")


def grab(name):
    try:
        mw.grab().save(os.path.join(OUT, name + ".png"))
        log("grab", name)
    except Exception as e:
        log("grab failed", name, e)


PROBE = r"""
(function(){
  function cs(sel, props){ var e=document.querySelector(sel); if(!e) return null;
    var c=getComputedStyle(e), r=e.getBoundingClientRect(), o={rect:[r.x|0,r.y|0,r.width|0,r.height|0]};
    props.forEach(function(p){o[p]=c[p];}); return o; }
  var P=['backgroundColor','color','fontFamily','fontSize','fontWeight','textAlign','display'];
  return JSON.stringify({
    htmlClass: document.documentElement.className, bodyClass: document.body.className,
    body: cs('body',P), header: cs('#usmle-header',P), qnum: cs('#usmle-qnum',P),
    qnumText: (document.getElementById('usmle-qnum')||{}).textContent,
    title: (document.getElementById('usmle-title')||{}).textContent,
    time: (document.getElementById('usmle-time')||{}).textContent,
    section: (document.getElementById('usmle-section')||{}).textContent,
    text: cs('#text',P), cloze: cs('.cloze',P), extra: cs('#extra',P), h3: cs('h3',P),
    sup: cs('sup',P), pretty: cs('.prettify-flashcard',P.concat(['boxShadow','borderRadius'])),
    seq: cs('.usmle-seq',P), lab: cs('#usmle-lab',P), calc: cs('#usmle-calc',P),
    pause: cs('#usmle-pause',P), qa: cs('#qa',['visibility','opacity']), op: [getComputedStyle(document.documentElement).opacity, getComputedStyle(document.body).opacity, getComputedStyle(document.body).filter, (document.getElementById('usmle-header')? getComputedStyle(document.getElementById('usmle-header')).opacity : null)], overlays: [].filter.call(document.querySelectorAll('body > *'), function(e){var c=getComputedStyle(e); return c.position==='fixed' && c.display!=='none';}).map(function(e){return e.id||e.className||e.tagName}), fa: cs('.fa',['fontFamily'])
  });
})()
"""

BOTTOM_PROBE = r"""
(function(){
  var cp=document.getElementById('usmle-cp');
  var b=[].map.call(document.querySelectorAll('#usmle-cp .ucp-btn'), function(x){var r=x.getBoundingClientRect(); return [x.id||'grade', x.textContent.trim(), r.x|0, r.y|0, r.width|0, r.height|0, x.className];});
  return JSON.stringify({htmlClass: document.documentElement.className, h: window.innerHeight, w: window.innerWidth,
     cpBg: cp? getComputedStyle(cp).backgroundColor : null, cpDisplay: cp? getComputedStyle(cp).display:null, buttons: b});
})()
"""

RESULTS = {}


def probe(name, then):
    def got_main(res):
        RESULTS[name] = {"main": json.loads(res) if res else None}

        def got_bottom(res2):
            RESULTS[name]["bottom"] = json.loads(res2) if res2 else None
            from aqt.qt import QWidget
            RESULTS[name]["toolbarVisible"] = QWidget.isVisible(mw.toolbarWeb)
            RESULTS[name]["bottomWebHeight"] = mw.reviewer.bottom.web.height()
            with open(os.path.join(OUT, "probe.json"), "w") as f:
                json.dump(RESULTS, f, indent=1)
            grab(name)
            then()

        mw.reviewer.bottom.web.evalWithCallback(BOTTOM_PROBE, got_bottom)

    mw.reviewer.web.evalWithCallback(PROBE, got_main)


def later(ms, fn):
    def run():
        try:
            fn()
        except Exception:
            log("ERROR", traceback.format_exc())
            finish()
    mw.progress.single_shot(ms, run, False)


def steps():
    seq = [
        ("question", lambda: None),
        ("answer", lambda: mw.reviewer._getTypedAnswer()),
        ("lab-values", lambda: mw.reviewer.web.eval("USMLE.toggle('lab', true)")),
    ]

    def run(i):
        if i >= len(seq):
            finish()
            return
        name, action = seq[i]
        action()
        later(2500, lambda: probe(name, lambda: run(i + 1)))

    run(0)


def finish():
    log("done")
    later(500, mw.close)


def on_open():
    try:
        mw.resize(int(os.environ.get("USMLE_TEST_WIDTH", "1440")), 900)
        mw.pm.set_theme(Theme.DARK)
        theme_manager.apply_style()
        build_collection()
        cfgd = mw.addonManager.getConfig("usmle_exam_look") or {}
        cfgd["decks"] = ["Step 2 CK"]
        mw.addonManager.writeConfig("usmle_exam_look", cfgd)
        later(1500, lambda: (mw.moveToState("review"), later(2500, steps)))
    except Exception:
        log("ERROR", traceback.format_exc())


if OUT:
    gui_hooks.profile_did_open.append(lambda: later(1500, on_open))
