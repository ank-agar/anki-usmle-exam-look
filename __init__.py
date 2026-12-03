"""USMLE Exam Look - makes reviews in chosen decks look like the USMLE exam.

For cards from the decks picked in the settings (subdecks included), the
reviewer is dressed up like the USMLE/NBME testing interface:

  * the blue header: "Exam Section 1" with Anki's card counts, the title,
    a Mark box (Anki's own mark) and a "Time Remaining" countdown;
  * a pane on the left listing the cards answered so far this session;
  * a white page with the card's own content in black Arial 16px, where the
    question stem normally sits (no fake answer choices - it is still the
    flashcard, just in the exam's frame);
  * the blue control bar along the bottom: Decks, Show Answer (then Anki's
    grade buttons), Lab Values (the standard USMLE reference ranges),
    Calculator, More, Help, Pause.

Nothing here touches scheduling: grading still goes through Anki's own
"ease" commands, and Mark is Anki's own mark (the "marked" tag).
"""

import json
import time
from typing import Optional

from aqt import gui_hooks, mw
from aqt.qt import QAction, QWidget, qconnect
from aqt.utils import tooltip
from aqt.reviewer import Reviewer, ReviewerBottomBar

ADDON = __name__
WEB = f"/_addons/{ADDON}/web/"

mw.addonManager.setWebExports(ADDON, r"web/.*\.(css|js|html)")

DEFAULTS = {
    "enabled": True,
    "decks": [],
    "block_size": 40,
    "block_minutes": 60,
    "header_title": "Practice Exam",
    "section_title": "",
    "show_progress_pane": True,
    "hide_anki_top_bar": True,
    "show_item_number": True,
    "uniform_text_size": True,
    "font_size_px": 16,
    "plain_cloze": True,
    "highlight_cloze_answer": False,
}


def cfg() -> dict:
    c = dict(DEFAULTS)
    c.update(mw.addonManager.getConfig(ADDON) or {})
    return c


# ---------------------------------------------------------------------------
# Which cards get the exam look
# ---------------------------------------------------------------------------


def _deck_names_for(card) -> list:
    names = []
    for did in {card.did, card.odid}:
        if did:
            name = mw.col.decks.name_if_exists(did)
            if name:
                names.append(name)
    return names


def is_exam_card(card, c: Optional[dict] = None) -> bool:
    c = c or cfg()
    if not c.get("enabled", True) or card is None:
        return False
    chosen = [d.strip() for d in c.get("decks") or [] if d and d.strip()]
    if not chosen:
        return False
    for name in _deck_names_for(card):
        for d in chosen:
            if name == d or name.startswith(d + "::"):
                return True
    return False


# ---------------------------------------------------------------------------
# Block state: item counter + block timer. Reset each time a study session
# starts, so every session begins at "Exam Section 1 Item: 1".
# ---------------------------------------------------------------------------


class Session:
    def __init__(self) -> None:
        # ids of cards answered this session, in order (bury/suspend/skip
        # never get here, only real answers)
        self.answered: list = []
        self.just_undid = False
        # id of the exam card on screen (a filtered-deck card moves back to
        # its home deck when answered, so re-checking the deck then fails)
        self.shown_exam_cid = None
        self.calc_open = False
        self.allow_click_grade = False
        self.block_start: Optional[float] = None
        self.paused_total = 0.0
        self.paused_since: Optional[float] = None

    @property
    def items_done(self) -> int:
        return len(self.answered)

    def block_size(self) -> int:
        return max(1, int(cfg().get("block_size", 40) or 40))


S = Session()
_toolbar_hidden_by_us = False


def _now_ms() -> float:
    return time.time() * 1000.0


def _state_for(card, side: str, c: dict) -> dict:
    size = S.block_size()
    if S.block_start is None:
        S.block_start = _now_ms()
        S.paused_total = 0.0
        S.paused_since = None
    section_title = (c.get("section_title") or "").strip()
    if not section_title:
        names = _deck_names_for(card)
        section_title = names[0].split("::")[-1] if names else ""
    counts, count_idx = None, None
    try:
        # same numbers Anki normally shows under the card (if "Show remaining
        # card count" is on in Preferences)
        if mw.col.conf.get("dueCounts", True) and getattr(mw.reviewer, "_v3", None):
            count_idx, counts = mw.reviewer._v3.counts()
    except Exception:
        counts, count_idx = None, None
    return {
        "side": side,
        "counts": counts,
        "countIdx": count_idx,
        "item": S.items_done + 1,
        "done": S.items_done,
        "pane": bool(c.get("show_progress_pane", True)),
        "section": S.items_done // size + 1,
        "title": c.get("header_title", ""),
        "sectionTitle": section_title,
        "blockStart": S.block_start,
        "blockMs": float(c.get("block_minutes", 60) or 60) * 60_000.0,
        "pausedTotal": S.paused_total,
        "pausedSince": S.paused_since,
        "marked": card.note().has_tag("marked"),
        "labUrl": WEB + "lab-values.html",
        "uniform": bool(c.get("uniform_text_size", True)),
        "fontSize": int(c.get("font_size_px", 16) or 16),
        "plainCloze": bool(c.get("plain_cloze", True)),
        "highlight": bool(c.get("highlight_cloze_answer", False)),
    }


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------


def on_webview_will_set_content(web_content, context) -> None:
    if isinstance(context, Reviewer):
        web_content.css.append(WEB + "exam.css")
        web_content.js.append(WEB + "exam.js")
    elif isinstance(context, ReviewerBottomBar):
        web_content.css.append(WEB + "bottom.css")
        web_content.js.append(WEB + "icons.js")
        web_content.js.append(WEB + "bottom.js")


def on_card_will_show(text: str, card, kind: str) -> str:
    if kind not in ("reviewQuestion", "reviewAnswer"):
        return text
    if kind == "reviewQuestion" and S.just_undid:
        # An undone answer brings that card back: take it off the list.
        # Checked for every card (not just exam decks) so the flag can't
        # linger and later pop a card that legitimately came back.
        S.just_undid = False
        if S.answered and S.answered[-1] == card.id:
            S.answered.pop()
    c = cfg()
    if not is_exam_card(card, c):
        S.shown_exam_cid = None
        S.calc_open = False
        return text + "<script>window.USMLE&&USMLE.off();</script>"
    side = "q" if kind == "reviewQuestion" else "a"
    S.shown_exam_cid = card.id
    state = _state_for(card, side, c)
    script = f"<script>window.USMLE&&USMLE.card({json.dumps(state)});</script>"
    seq = ""
    if c.get("show_item_number", True):
        seq = f'<div class="usmle-seq">{state["item"]}.&nbsp;&nbsp;</div>'
    return f'{script}<div class="usmle-item">{seq}<div class="usmle-stem">{text}</div></div>'


def _sync_bars(side: str) -> None:
    """Bottom bar + Anki's top toolbar, for the card now on screen."""
    global _toolbar_hidden_by_us
    rev = mw.reviewer
    card = rev.card
    c = cfg()
    on = is_exam_card(card, c)
    try:
        rev.bottom.web.eval(
            f"window.USMLEBottom&&USMLEBottom.set({json.dumps({'on': on, 'side': side, 'paused': S.paused_since is not None})});"
        )
    except Exception:
        pass
    if on and c.get("hide_anki_top_bar", True):
        # Anki's own toolbarWeb.hide() only flags/collapses it with CSS and is
        # undone by its hover logic; hide the widget itself instead.
        if QWidget.isVisible(mw.toolbarWeb):
            QWidget.hide(mw.toolbarWeb)
            _toolbar_hidden_by_us = True
    else:
        _restore_toolbar()


def _restore_toolbar() -> None:
    global _toolbar_hidden_by_us
    if _toolbar_hidden_by_us:
        _toolbar_hidden_by_us = False
        QWidget.show(mw.toolbarWeb)


def on_show_question(card) -> None:
    _sync_bars("q")


def on_show_answer(card) -> None:
    _sync_bars("a")


def will_answer_card(ease_tuple, reviewer, card):
    """Keep grades from landing while the exam UI says they shouldn't:
    paused (the card is hidden), or typing into the calculator (Anki's 1-4
    shortcuts would grade the card). Clicking a grade button still works."""
    proceed, ease = ease_tuple
    if not proceed or S.shown_exam_cid != card.id:
        return ease_tuple
    clicked = S.allow_click_grade
    S.allow_click_grade = False
    if S.paused_since is not None:
        tooltip("Paused. Resume to keep going.")
        return (False, ease)
    if S.calc_open and not clicked:
        tooltip("Close the calculator to grade with the keyboard.")
        return (False, ease)
    return ease_tuple


def on_answer_card(reviewer, card, ease) -> None:
    if card.id != S.shown_exam_cid:
        return
    S.answered.append(card.id)
    if S.items_done % S.block_size() == 0:
        # next card starts a fresh block with a full clock
        S.block_start = None
        S.paused_total = 0.0
        S.paused_since = None


def on_undo(changes) -> None:
    # only an undone answer should take a card back off the list
    try:
        undid_answer = changes.operation == mw.col.tr.actions_answer_card()
    except Exception:
        undid_answer = False
    if mw.state == "review" and undid_answer:
        S.just_undid = True


def on_state_will_change(new_state: str, old_state: str) -> None:
    # state_will_change fires before Anki draws the first card of the
    # session (state_did_change fires after), so reset here
    if new_state == "review" and old_state != "review":
        global S
        S = Session()


def on_state_did_change(new_state: str, old_state: str) -> None:
    if old_state == "review" and new_state != "review":
        _restore_toolbar()


def _toggle_pause() -> None:
    now = _now_ms()
    rev = mw.reviewer
    if S.paused_since is None:
        S.paused_since = now
        try:
            rev._clear_auto_advance_timers()
        except Exception:
            pass
    else:
        paused_ms = now - S.paused_since
        S.paused_total += paused_ms
        S.paused_since = None
        # Anki times each answer from card.timer_started; leave the pause out
        try:
            if rev.card is not None and rev.card.timer_started:
                rev.card.timer_started += paused_ms / 1000.0
        except Exception:
            pass
    paused = S.paused_since is not None
    side = "a" if mw.reviewer.state == "answer" else "q"
    mw.reviewer.bottom.web.eval(
        f"window.USMLEBottom&&USMLEBottom.set({json.dumps({'on': True, 'side': side, 'paused': paused})});"
    )
    mw.reviewer.web.eval(
        "window.USMLE&&USMLE.setPaused(%s,%s,%s);"
        % (json.dumps(paused), json.dumps(S.paused_total), json.dumps(S.paused_since))
    )


def on_js_message(handled, message, context):
    if not isinstance(message, str) or not message.startswith("usmle:"):
        return handled
    if not isinstance(context, (Reviewer, ReviewerBottomBar)):
        return handled
    command = message[len("usmle:"):]
    rev = mw.reviewer
    if command == "decks":
        mw.moveToState("deckBrowser")
        return (True, None)
    if rev.card is None:
        return (True, None)
    if command == "mark":
        # Anki's own Mark (the * shortcut): adds/removes the "marked" tag
        rev.toggle_mark_on_current_note()
    elif command in ("lab", "calc", "help"):
        if command == "calc":
            S.calc_open = not S.calc_open
        rev.web.eval(f"window.USMLE&&USMLE.toggle({json.dumps(command)});")
    elif command == "calc-closed":
        S.calc_open = False
    elif command.startswith("ease") and command[4:].isdigit():
        if rev.state == "answer":
            S.allow_click_grade = True
            rev._answerCard(int(command[4:]))
    elif command == "pause":
        _toggle_pause()
    return (True, None)


gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.reviewer_did_show_question.append(on_show_question)
gui_hooks.reviewer_did_show_answer.append(on_show_answer)
gui_hooks.reviewer_did_answer_card.append(on_answer_card)
gui_hooks.state_will_change.append(on_state_will_change)
gui_hooks.state_did_change.append(on_state_did_change)
gui_hooks.reviewer_will_answer_card.append(will_answer_card)
gui_hooks.state_did_undo.append(on_undo)
gui_hooks.webview_did_receive_js_message.append(on_js_message)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


def open_settings() -> None:
    from .settings_dialog import SettingsDialog

    if mw.col is None:
        tooltip("Open a profile first.")
        return
    dialog = SettingsDialog(mw, cfg(), sorted(d.name for d in mw.col.decks.all_names_and_ids()))
    if dialog.exec():
        mw.addonManager.writeConfig(ADDON, dialog.result_config())


_action = QAction("USMLE Exam Look: Settings...", mw)
qconnect(_action.triggered, open_settings)
mw.form.menuTools.addAction(_action)
mw.addonManager.setConfigAction(ADDON, open_settings)
