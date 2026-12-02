"""Settings: which decks get the exam look, plus block/timer and text options."""

from typing import List

from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    Qt,
    QVBoxLayout,
)

ROLE = Qt.ItemDataRole.UserRole

FLAGS = [
    (0, "None (Mark is visual only)"),
    (1, "Red"),
    (2, "Orange"),
    (3, "Green"),
    (4, "Blue"),
    (5, "Pink"),
    (6, "Turquoise"),
    (7, "Purple"),
]


class SettingsDialog(QDialog):
    def __init__(self, parent, config: dict, deck_names: List[str]) -> None:
        super().__init__(parent)
        self.setWindowTitle("USMLE Exam Look - Settings")
        self.resize(560, 720)
        self._config = dict(config)
        chosen = set(config.get("decks") or [])

        layout = QVBoxLayout(self)

        self._enabled = QCheckBox("Enabled")
        self._enabled.setChecked(bool(config.get("enabled", True)))
        layout.addWidget(self._enabled)

        # -- decks
        decks_box = QGroupBox("Decks that look like the exam (subdecks included)")
        dl = QVBoxLayout(decks_box)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search decks...")
        self._search.setClearButtonEnabled(True)
        dl.addWidget(self._search)
        self._list = QListWidget()
        known = set()
        for name in deck_names:
            depth = name.count("::")
            item = QListWidgetItem("    " * depth + name.split("::")[-1])
            item.setData(ROLE, name)
            item.setToolTip(name)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if name in chosen else Qt.CheckState.Unchecked)
            self._list.addItem(item)
            known.add(name)
        self._missing = sorted(chosen - known)  # renamed/deleted decks: kept, not shown
        dl.addWidget(self._list, 1)
        self._summary = QLabel()
        self._summary.setWordWrap(True)
        dl.addWidget(self._summary)
        layout.addWidget(decks_box, 1)

        # -- exam options
        opts = QGroupBox("Exam")
        form = QFormLayout(opts)
        self._block_size = QSpinBox()
        self._block_size.setRange(1, 400)
        self._block_size.setValue(int(config.get("block_size", 40)))
        form.addRow("Items per block:", self._block_size)
        self._block_minutes = QSpinBox()
        self._block_minutes.setRange(1, 600)
        self._block_minutes.setSuffix(" min")
        self._block_minutes.setValue(int(config.get("block_minutes", 60)))
        form.addRow("Block time:", self._block_minutes)
        self._title = QLineEdit(config.get("header_title", ""))
        form.addRow("Header title:", self._title)
        self._section = QLineEdit(config.get("section_title", ""))
        self._section.setPlaceholderText("(blank = the card's deck name)")
        form.addRow("Line under the title:", self._section)
        self._flag = QComboBox()
        for value, label in FLAGS:
            self._flag.addItem(label, value)
        idx = [v for v, _ in FLAGS].index(int(config.get("mark_flag", 1))) if int(config.get("mark_flag", 1)) in [v for v, _ in FLAGS] else 1
        self._flag.setCurrentIndex(idx)
        form.addRow("Mark sets flag:", self._flag)
        layout.addWidget(opts)

        # -- display options
        disp = QGroupBox("Display")
        dv = QVBoxLayout(disp)
        self._hide_top = QCheckBox("Hide Anki's top toolbar while in exam decks")
        self._hide_top.setChecked(bool(config.get("hide_anki_top_bar", True)))
        self._item_num = QCheckBox('Show the item number before the card ("12.")')
        self._item_num.setChecked(bool(config.get("show_item_number", True)))
        self._uniform = QCheckBox("Same text size everywhere, like the exam")
        self._uniform.setChecked(bool(config.get("uniform_text_size", True)))
        self._plain_cloze = QCheckBox("Cloze deletions in plain black")
        self._plain_cloze.setChecked(bool(config.get("plain_cloze", True)))
        self._highlight = QCheckBox("Highlight the cloze answer in yellow (like the exam's correct answer)")
        self._highlight.setChecked(bool(config.get("highlight_cloze_answer", False)))
        for w in (self._hide_top, self._item_num, self._uniform, self._plain_cloze, self._highlight):
            dv.addWidget(w)
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("Text size:"))
        self._font_size = QSpinBox()
        self._font_size.setRange(10, 40)
        self._font_size.setSuffix(" px")
        self._font_size.setValue(int(config.get("font_size_px", 16)))
        size_row.addWidget(self._font_size)
        size_row.addWidget(QLabel("(the exam uses 16 px)"))
        size_row.addStretch(1)
        dv.addLayout(size_row)
        layout.addWidget(disp)

        note = QLabel("Changes apply from the next card.")
        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._search.textChanged.connect(self._filter)
        self._list.itemChanged.connect(lambda _i: self._update_summary())
        self._update_summary()

    def _filter(self, text: str) -> None:
        needle = text.strip().lower()
        for i in range(self._list.count()):
            item = self._list.item(i)
            item.setHidden(bool(needle) and needle not in item.data(ROLE).lower())

    def _chosen(self) -> List[str]:
        out = []
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                out.append(item.data(ROLE))
        return out

    def _update_summary(self) -> None:
        chosen = self._chosen()
        if not chosen:
            self._summary.setText("No decks chosen - nothing will change yet.")
        else:
            self._summary.setText("Chosen: " + ", ".join(chosen))

    def result_config(self) -> dict:
        c = dict(self._config)
        c.update(
            {
                "enabled": self._enabled.isChecked(),
                "decks": self._chosen() + self._missing,
                "block_size": self._block_size.value(),
                "block_minutes": self._block_minutes.value(),
                "header_title": self._title.text(),
                "section_title": self._section.text(),
                "mark_flag": self._flag.currentData(),
                "hide_anki_top_bar": self._hide_top.isChecked(),
                "show_item_number": self._item_num.isChecked(),
                "uniform_text_size": self._uniform.isChecked(),
                "font_size_px": self._font_size.value(),
                "plain_cloze": self._plain_cloze.isChecked(),
                "highlight_cloze_answer": self._highlight.isChecked(),
            }
        )
        return c
