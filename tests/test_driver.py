"""TEST-ONLY driver (copied into the throwaway base by run_test.sh) for the usmle_exam_look add-on.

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
    if col.find_notes("tag:usmle_test"):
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

    p = mm.new("Prettify-like Basic")
    for f in ("Front", "Back"):
        mm.add_field(p, mm.new_field(f))
    t = mm.new_template("Card 1")
    t["qfmt"] = "<div class='prettify-flashcard'>{{Front}}</div>"
    t["afmt"] = "<div class='prettify-flashcard'>{{Front}}<hr id=answer>{{Back}}</div>"
    mm.add_template(p, t)
    p["css"] = PRETTIFY_CSS
    mm.add(p)

    med = col.decks.id("Test::Medicine::Cardio")
    other = col.decks.id("Test::Zother")

    def add(model, fields, did):
        n = col.new_note(model)
        for k, v in fields.items():
            n[k] = v
        n.tags = ["usmle_test"]
        col.add_note(n, did)

    add(mm.by_name("AnKing-like Cloze"), {
        "Text": "A 32-year-old woman has a midsystolic click heard best at the apex. "
                "The most likely diagnosis is {{c1::mitral valve prolapse}}, which is associated "
                "with {{c2::Marfan syndrome}}.<br><br><h3>Big heading</h3>Na<sup>+</sup> is 140 mEq/L.",
        "Extra": "Myxomatous degeneration of the mitral leaflets. <i class='fa fa-heart'></i>",
    }, med)
    add(mm.by_name("Prettify-like Basic"), {
        "Front": "Which enzyme is deficient in classic galactosemia?",
        "Back": "Galactose-1-phosphate uridyltransferase",
    }, med)
    add(mm.by_name("Basic"), {"Front": "CONTROL CARD (other deck)", "Back": "should look normal"}, other)
    col.decks.select(col.decks.id("Test"))
    log("built collection")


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
    counts: (document.getElementById('usmle-counts')||{}).innerHTML,
    navRows: document.querySelectorAll('#usmle-nav .usmle-nav-row').length,
    navCurrent: [].map.call(document.querySelectorAll('#usmle-nav .usmle-nav-row'), function(r){return r.classList.contains('current')?1:0}).indexOf(1),
    nav: cs('#usmle-nav',['display']), marked: (document.getElementById('usmle-mark')||{className:''}).className,
    countsColor: cs('#usmle-counts .usmle-c-new',['color']),
    title: (document.getElementById('usmle-title')||{}).textContent,
    time: (document.getElementById('usmle-time')||{}).textContent,
    section: (document.getElementById('usmle-section')||{}).textContent,
    text: cs('#text',P), cloze: cs('.cloze',P), extra: cs('#extra',P), h3: cs('h3',P),
    sup: cs('sup',P), pretty: cs('.prettify-flashcard',P.concat(['boxShadow','borderRadius'])),
    seq: cs('.usmle-seq',P), lab: cs('#usmle-lab',P), calc: cs('#usmle-calc',P),
    pause: cs('#usmle-pause',P), paused: document.documentElement.classList.contains('usmle-paused'), qa: cs('#qa',['visibility','opacity']), op: [getComputedStyle(document.documentElement).opacity, getComputedStyle(document.body).opacity, getComputedStyle(document.body).filter, (document.getElementById('usmle-header')? getComputedStyle(document.getElementById('usmle-header')).opacity : null)], overlays: [].filter.call(document.querySelectorAll('body > *'), function(e){var c=getComputedStyle(e); return c.position==='fixed' && c.display!=='none';}).map(function(e){return e.id||e.className||e.tagName}), fa: cs('.fa',['fontFamily'])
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
    if mw.state != "review":
        RESULTS[name] = {"state": mw.state}
        grab(name)
        then()
        return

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
        ("01-question", lambda: None),
        ("02-answer", lambda: mw.reviewer._getTypedAnswer()),
        ("03-lab", lambda: mw.reviewer.web.eval("USMLE.toggle('lab', true)")),
        ("04-calc", lambda: (mw.reviewer.web.eval("USMLE.toggle('lab', false); USMLE.toggle('calc', true);"
                                                   "document.querySelectorAll('#usmle-calc .usmle-keys button').forEach(function(b){if(['7','×','6','='].indexOf(b.textContent)>=0) b.setAttribute('data-t',b.textContent)});"
                                                   "['7','×','6','='].forEach(function(t){document.querySelector('#usmle-calc button[data-t=\"'+t+'\"]').click()});"))),
        ("05-pause", lambda: (mw.reviewer.web.eval("USMLE.toggle('calc', false)"), mw.reviewer.web.eval("pycmd('usmle:pause')"))),
        ("06-mark", lambda: (mw.reviewer.web.eval("pycmd('usmle:pause')"), mw.reviewer.web.eval("document.getElementById('usmle-mark').click()"))),
        ("06b-star", lambda: mw.reviewer.toggle_mark_on_current_note()),
        ("06c-paused-grade", lambda: (mw.reviewer.web.eval("pycmd('usmle:pause')"), later(400, lambda: mw.reviewer._answerCard(3)))),
        ("06d-resume", lambda: mw.reviewer.web.eval("pycmd('usmle:pause')")),
        ("06e-calc-key", lambda: (mw.reviewer.bottom.web.eval("document.getElementById('ucp-calc').click()"), later(400, lambda: mw.reviewer._answerCard(3)))),
        # calculator still open: a click on Good must still grade
        ("07-q2", lambda: mw.reviewer.bottom.web.eval("document.querySelectorAll('#ucp-mid .ucp-btn')[2].click()")),
        ("07a-calc-closed", lambda: mw.reviewer.web.eval("document.querySelector('[data-close=calc]').click()")),
        ("07u-undo", lambda: (__import__('aqt.operations.collection', fromlist=['undo']).undo(parent=mw), later(800, mw.reviewer.refresh_if_needed))),
        ("07v-answer", lambda: mw.reviewer._getTypedAnswer()),
        ("07w-reanswer", lambda: mw.reviewer._answerCard(3)),
        ("08-a2", lambda: mw.reviewer._getTypedAnswer()),
        ("09-q3", lambda: mw.reviewer._answerCard(3)),
        ("10-a3", lambda: mw.reviewer._getTypedAnswer()),
        ("11-control", lambda: mw.reviewer._answerCard(3)),
        ("13-decks", lambda: mw.reviewer.bottom.web.eval("document.getElementById('ucp-decks').click()")),
        ("14-reenter", lambda: (mw.col.decks.select(mw.col.decks.id("Test")), mw.moveToState("review"))),
    ]

    def run(i):
        if i >= len(seq):
            finish()
            return
        name, action = seq[i]
        action()
        later(2200, lambda: probe(name, lambda: run(i + 1)))

    run(0)


def finish():
    try:
        import importlib
        sd = importlib.import_module("usmle_exam_look.settings_dialog")
        main = importlib.import_module("usmle_exam_look")
        d = sd.SettingsDialog(mw, main.cfg(), sorted(x.name for x in mw.col.decks.all_names_and_ids()))
        log("settings decks listed:", d._list.count(), "chosen:", d._chosen(), "result keys ok:", sorted(d.result_config()) == sorted(main.DEFAULTS))
        d.deleteLater()
    except Exception:
        log("SETTINGS ERROR", traceback.format_exc())
    log("marked notes:", len(mw.col.find_notes("tag:marked")), "| state after Decks:", mw.state)
    log("done")
    later(500, mw.close)


def on_open():
    try:
        mw.resize(int(os.environ.get("USMLE_TEST_WIDTH", "1440")), 900)
        mw.pm.set_theme(Theme.DARK)
        theme_manager.apply_style()
        build_collection()
        cfgd = mw.addonManager.getConfig("usmle_exam_look") or {}
        cfgd["decks"] = ["Test::Medicine"]
        mw.addonManager.writeConfig("usmle_exam_look", cfgd)
        mw.col.decks.select(mw.col.decks.id("Test"))
        later(1500, lambda: (mw.moveToState("review"), later(2500, steps)))
    except Exception:
        log("ERROR", traceback.format_exc())


if OUT:
    gui_hooks.profile_did_open.append(lambda: later(1500, on_open))
