"""메인 창: 상단 선택 영역과 던전·위기토벌 카드 목록.

화면 규칙은 services/screen.py가 맡고, 이 파일은 위젯 배치와 표시만 담당합니다.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QLineEdit,
    QPushButton, QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from azur_promilia.models.catalog import Item
from azur_promilia.services.screen import Card, Screen, ScreenRules
from azur_promilia.ui import theme, tooltip
from azur_promilia.ui.flow import FlowLayout
from azur_promilia.ui.set_panel import SetPanel

ATTRS = ("불", "물", "번개", "땅", "바람", "나무", "얼음", "빛", "어둠", "무속성")


def why_text(score: int, eff: str | None) -> str:
    if not eff:
        return "선택한 속성의 장비가 있어요"
    return {
        3: "세트 효과 장비가 있어 가장 먼저 보여요",
        2: "기본 옵션으로 나오는 장비가 있어요",
        1: "성장 옵션으로만 나오는 장비예요",
    }.get(score, "조건에 맞는 장비가 적어요")


class CardWidget(QFrame):
    def __init__(self, card: Card, s: Screen, items: dict[str, Item],
                 options: dict, filtering: bool, why: str | None):
        super().__init__()
        self.setObjectName("card")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._items = items
        self._options = options
        self._filtering = filtering
        self._badges = dict(card.badges)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)
        lay.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        title = QLabel(card.title)
        title.setStyleSheet("font-size: 15px; font-weight: bold;")
        title.setWordWrap(True)
        lay.addWidget(title)

        if why:
            w = QLabel(why)
            w.setObjectName("gold")
            lay.addWidget(w)

        for label, names in card.primary:
            lay.addWidget(self._row(label, names, hit=True))

        if card.more:
            count = sum(len(names) for _, names in card.more)
            toggle = QToolButton()
            toggle.setObjectName("more")
            toggle.setText(f"▸ 더보기 ({count})")
            toggle.setCheckable(True)
            box = QWidget()
            box_lay = QVBoxLayout(box)
            box_lay.setContentsMargins(0, 0, 0, 0)
            box_lay.setSpacing(4)
            for label, names in card.more:
                box_lay.addWidget(self._row(label, names, hit=False))
            box.setVisible(False)
            toggle.toggled.connect(lambda on, b=box, t=toggle, c=count: (
                b.setVisible(on), t.setText("▾ 접기" if on else f"▸ 더보기 ({c})")))
            lay.addWidget(toggle)
            lay.addWidget(box)

        if card.sets:
            sets = QLabel("세트: " + " · ".join(card.sets))
            sets.setObjectName("muted")
            lay.addWidget(sets)

    def _tag(self, name: str, hit: bool) -> QLabel:
        it = self._items.get(name)
        label = QLabel(name + self._badges.get(name, ""))
        label.setObjectName("tag")
        theme.set_prop(
            label,
            hit=hit,
            dim=(not hit and self._filtering),
            attr=(it.attr or "") if it else "",
        )
        if it is not None:
            tooltip.attach(label, tooltip.item_tip(it, self._options.get(name, ())))
        return label

    def _row(self, label: str, names: tuple[str, ...], hit: bool) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(10)
        key = QLabel(label)
        key.setObjectName("muted")
        key.setMinimumWidth(150)
        key.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        key.setWordWrap(True)
        tags = QWidget()
        flow = FlowLayout(tags, 6, 6)
        flow.setContentsMargins(0, 0, 0, 0)
        for n in names:
            flow.addWidget(self._tag(n, hit))
        h.addWidget(key)
        h.addWidget(tags, 1)
        return w


class MainWindow(QWidget):
    def __init__(self, sr: ScreenRules):
        super().__init__()
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.sr = sr
        self.r = sr.r
        self.items = {it.name: it for it in sr.c.items}
        self.options = sr.c.item_options
        self.attr: str | None = None
        self.eff: str | None = None
        self.set_name: str | None = None
        self.text = ""
        self.effect_labels = {code: sr.c.effect_labels[code] for code in sr.c.filter_codes}

        self._build_controls()
        self._build_lists()
        self.refresh()

    # ----- 위젯 구성 -----
    def _build_controls(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 12)
        root.setSpacing(10)

        self.search = QLineEdit()
        self.search.setPlaceholderText("장비, 던전, 세트, 위기토벌 이름 검색")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._on_search)
        root.addWidget(self.search)

        self.attr_group, self.attr_buttons = self._chip_row(
            root, "속성", [("", "선택 안 함")] + [(a, a) for a in ATTRS], self._on_attr)
        self.eff_group, self.eff_buttons = self._chip_row(
            root, "효과", [("", "선택 안 함")] + list(self.effect_labels.items()), self._on_eff)
        set_names = list(self.sr.c.set_names)
        self.set_group, self.set_buttons = self._chip_row(
            root, "세트", [("", "선택 안 함")] + [(s, s) for s in set_names], self._on_set)

        bottom = QHBoxLayout()
        self.set_only = QCheckBox("세트 효과만 강조")
        self.set_only.toggled.connect(lambda _: self.refresh())
        self.hint = QLabel("")
        self.hint.setObjectName("muted")
        bottom.addWidget(self.set_only)
        bottom.addStretch(1)
        bottom.addWidget(self.hint)
        root.addLayout(bottom)
        self.set_panel = SetPanel(dict(self.sr.c.set_bonus))
        root.addWidget(self.set_panel)

    def _chip_row(self, root, title, options, handler):
        row = QHBoxLayout()
        label = QLabel(title)
        label.setMinimumWidth(40)
        label.setStyleSheet("font-weight: bold;")
        row.addWidget(label)
        group = QButtonGroup(self)
        group.setExclusive(True)
        buttons: dict[str, QPushButton] = {}
        cols = QGridLayout()
        cols.setHorizontalSpacing(6)
        cols.setVerticalSpacing(4)
        for i, (key, text) in enumerate(options):
            btn = QPushButton(text)
            btn.setObjectName("chip")
            btn.setProperty("attr", key if key in theme.ATTR_COLORS else "")
            btn.setCheckable(True)
            btn.setMinimumHeight(26)
            btn.clicked.connect(lambda _=False, k=key: handler(k))
            group.addButton(btn)
            buttons[key] = btn
            cols.addWidget(btn, i // 12, i % 12)
        row.addLayout(cols, 1)
        root.addLayout(row)
        return group, buttons

    def _build_lists(self) -> None:
        root = self.layout()
        body = QHBoxLayout()
        body.setSpacing(16)
        self.dungeon_box = self._scroll_column("던전")
        self.reward_box = self._scroll_column("위기토벌")
        body.addLayout(self.dungeon_box[0], 1)
        body.addLayout(self.reward_box[0], 1)
        root.addLayout(body, 1)

    def _scroll_column(self, title: str):
        col = QVBoxLayout()
        header = QLabel(title)
        header.setObjectName("h2")
        col.addWidget(header)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(10)
        lay.addStretch(1)
        scroll.setWidget(content)
        col.addWidget(scroll, 1)
        return col, lay

    # ----- 이벤트 -----
    def _on_search(self, text: str) -> None:
        self.text = text
        self.refresh()

    def _on_attr(self, key: str) -> None:
        self.attr = key or None
        self.refresh()

    def _on_eff(self, key: str) -> None:
        self.eff = key or None
        self.refresh()

    def _on_set(self, key: str) -> None:
        if not key:
            self.set_name = None
        else:
            self.set_name = None if self.set_name == key else key
        self.refresh()

    # ----- 갱신 -----
    def refresh(self) -> None:
        self.eff = self.r.effective_effect(self.attr, self.eff)
        self._sync_buttons()
        dimmed = bool(self.attr) and any(
            not self.r.available(self.attr, k) for k in self.effect_labels)
        self.hint.setText("흐리게 보이는 효과는 이 속성으로 나오지 않아요." if dimmed else "")
        s = Screen(attr=self.attr, eff=self.eff, set_name=self.set_name,
                   set_only=self.set_only.isChecked(), text=self.text)
        self._fill_dungeons(s)
        self._fill_rewards(s)
        self.set_panel.filter_sets(self.sr.r.sets_for(self.attr, self.eff))

    def _sync_buttons(self) -> None:
        for key, btn in self.attr_buttons.items():
            btn.setChecked((key or None) == self.attr)
        for key, btn in self.eff_buttons.items():
            btn.setChecked((key or None) == self.eff)
            off = bool(self.attr) and bool(key) and not self.r.available(self.attr, key)
            btn.setEnabled(not off)
            btn.setToolTip("이 속성으로는 나오는 장비가 없어요" if off else "")
        for key, btn in self.set_buttons.items():
            btn.setChecked((key or None) == self.set_name)

    def _clear(self, lay) -> None:
        while lay.count() > 1:
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _message(self, lay, text: str) -> None:
        msg = QLabel(text)
        msg.setObjectName("empty")
        msg.setWordWrap(True)
        lay.insertWidget(lay.count() - 1, msg)

    def _fill_dungeons(self, s: Screen) -> None:
        lay = self.dungeon_box[1]
        self._clear(lay)
        if not self.sr.dungeon_base(s):
            self._message(lay, self._dungeon_message(s))
            return
        filtering = bool(s.attr or s.eff or s.set_name)
        for card in self.sr.dungeon_cards(s):
            why = why_text(card.score, s.eff) if (s.attr or s.eff) else None
            lay.insertWidget(lay.count() - 1,
                             CardWidget(card, s, self.items, self.options, filtering, why))

    def _fill_rewards(self, s: Screen) -> None:
        lay = self.reward_box[1]
        self._clear(lay)
        if not self.sr.reward_base(s):
            self._message(lay, self._reward_message(s))
            return
        filtering = bool(s.attr or s.eff or s.set_name)
        for card in self.sr.reward_cards(s):
            why = why_text(card.score, s.eff) if (s.attr or s.eff) else None
            lay.insertWidget(lay.count() - 1,
                             CardWidget(card, s, self.items, self.options, filtering, why))

    def _dungeon_message(self, s: Screen) -> str:
        q = s.text.strip()
        if q:
            return f'"{q}"에 맞는 던전이 없어요.'
        if not s.attr and not s.eff and not s.set_name:
            return "속성, 효과, 세트 중 하나를 고르면 던전이 나와요."
        if s.attr and s.eff:
            return f"{s.attr} 속성 · {self.effect_labels.get(s.eff, s.eff)} 조합은 해당 던전이 없어요."
        if s.attr:
            return f"{s.attr} 속성으로 나오는 던전이 없어요."
        if s.eff:
            return f"{self.effect_labels.get(s.eff, s.eff)} 효과로 나오는 던전이 없어요."
        return f"{s.set_name} 세트 장비가 나오는 던전이 없어요."

    def _reward_message(self, s: Screen) -> str:
        q = s.text.strip()
        if q:
            return f'"{q}"에 맞는 위기토벌이 없어요.'
        if s.attr or s.eff or s.set_name:
            return "이 조합으로 나오는 위기토벌이 없어요."
        return "속성, 효과, 세트 중 하나를 고르면 위기토벌이 나와요."