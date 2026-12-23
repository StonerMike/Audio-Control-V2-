from PyQt6.QtCore import QObject as _QOJ, QEvent as _QEJ
import os
import json
from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt, QSize
from dj_ui_widgets import LineDial, load_saved_theme

DECK_POS_FILE = os.path.expanduser("~/.config/dj-cdj-jog-offsets.json")

def _borderless_eq_knob(label_txt, initial_raw, cb, label_below=False):
    col = QVBoxLayout()
    col.setAlignment(Qt.AlignmentFlag.AlignCenter)
    col.setSpacing(2)

    lbl = QLabel(label_txt)
    lbl.setStyleSheet("font-size: 9px; border: none; background: transparent;")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

    dial = LineDial()
    dial.setRange(-150, 150)
    dial.setValue(initial_raw)
    dial.setFixedSize(36, 36)
    dial.setStyleSheet("border: none; background: transparent;")

    val_lbl = QLabel(f"{initial_raw / 10.0:+.1f}")
    val_lbl.setStyleSheet("font-size: 9px; border: none; background: transparent;")
    val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def on_change(v):
        val_lbl.setText(f"{v / 10.0:+.1f}")
        if cb:
            cb(v)

    dial.valueChanged.connect(on_change)

    col._knob_widgets = (lbl, dial, val_lbl)
    if label_below:
        col.addWidget(dial, alignment=Qt.AlignmentFlag.AlignCenter)
        col.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignCenter)
        col.addWidget(val_lbl, alignment=Qt.AlignmentFlag.AlignCenter)
    else:
        col.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignCenter)
        col.addWidget(dial, alignment=Qt.AlignmentFlag.AlignCenter)
        col.addWidget(val_lbl, alignment=Qt.AlignmentFlag.AlignCenter)
    return col, dial

def _corner_pitch_knob(label_txt, pitch_slider):
    col = QVBoxLayout()
    col.setAlignment(Qt.AlignmentFlag.AlignCenter)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(1)

    lbl = QLabel(label_txt)
    lbl.setStyleSheet("font-size: 9px; border: none; background: transparent;")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

    dial = LineDial()
    dial.setRange(-160, 160)
    dial.setSingleStep(1)
    dial.setPageStep(2)
    dial.setNotchesVisible(False)
    dial.setValue(pitch_slider.value() if pitch_slider else 0)
    dial.setFixedSize(36, 36)
    dial.setStyleSheet("border: none; background: transparent;")

    val_lbl = QLabel("+0.0%")
    val_lbl.setStyleSheet("font-size: 8px; border: none; background: transparent;")
    val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

    class _SmoothPitchFilter(_QOJ):
        def __init__(self, d_w, p_s):
            super().__init__(d_w)
            self.d_w = d_w
            self.p_s = p_s
            self._drag_y = None
            self._drag_val = 0.0
        def eventFilter(self, obj, ev):
            et = ev.type()
            if et == _QEJ.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
                self._drag_y = ev.position().y()
                self._drag_val = float(self.d_w.value())
                return True
            elif et == _QEJ.Type.MouseMove and self._drag_y is not None:
                dy = self._drag_y - ev.position().y()
                nv = int(round(max(-160.0, min(160.0, self._drag_val + (dy * 0.65)))))
                if self.d_w.value() != nv:
                    self.d_w.setValue(nv)
                return True
            elif et == _QEJ.Type.MouseButtonRelease and self._drag_y is not None:
                self._drag_y = None
                return True
            elif et == _QEJ.Type.MouseButtonDblClick:
                self.d_w.setValue(0)
                return True
            elif et == _QEJ.Type.Wheel:
                delta = 2 if ev.angleDelta().y() > 0 else (-2 if ev.angleDelta().y() < 0 else 0)
                if delta:
                    self.d_w.setValue(max(-160, min(160, self.d_w.value() + delta)))
                return True
            return False

    dial._smooth_pitch_filter = _SmoothPitchFilter(dial, pitch_slider)
    dial.installEventFilter(dial._smooth_pitch_filter)

    if pitch_slider is not None:
        def _on_dial_v(v):
            val_lbl.setText(f"{v / 10.0:+.1f}%")
            if pitch_slider.value() != v:
                pitch_slider.setValue(v)
        def _on_slider_v(v):
            val_lbl.setText(f"{v / 10.0:+.1f}%")
            if dial.value() != v:
                dial.blockSignals(True)
                dial.setValue(v)
                dial.blockSignals(False)
                dial.update()
        dial.valueChanged.connect(_on_dial_v)
        pitch_slider.valueChanged.connect(_on_slider_v)

    col._knob_widgets = (lbl, dial, val_lbl)
    col.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignCenter)
    col.addWidget(dial, alignment=Qt.AlignmentFlag.AlignCenter)
    col.addWidget(val_lbl, alignment=Qt.AlignmentFlag.AlignCenter)
    return col, dial

def _enable_free_jog_drag(win):
    """Allows dragging Deck A & Deck B jog wheels freely inside their deck box area when toggled ON."""
    win._free_move_decks = False
    offsets = {"A": [0, 2], "B": [0, 2]}  # Default slight upward lift (-10px Y)
    if os.path.exists(DECK_POS_FILE):
        try:
            with open(DECK_POS_FILE) as f:
                saved = json.load(f)
            if isinstance(saved.get("A"), list):
                offsets["A"] = saved["A"]
            if isinstance(saved.get("B"), list):
                offsets["B"] = saved["B"]
        except Exception:
            pass

    def save_offsets():
        try:
            os.makedirs(os.path.dirname(DECK_POS_FILE), exist_ok=True)
            with open(DECK_POS_FILE, "w") as f:
                json.dump(offsets, f, indent=2)
        except Exception:
            pass

    def _freeze_deck_mid_layout(deck, freeze=True):
        d_lay = deck.layout()
        if d_lay and d_lay.count() >= 2:
            mid = d_lay.itemAt(1).layout()
            if mid is not None:
                mid.setEnabled(not freeze)

    def apply_offsets():
        side_on = (hasattr(win, "left_vol_frame") and win.left_vol_frame.isVisible()) or (hasattr(win, "right_vol_frame") and win.right_vol_frame.isVisible())
        if list(offsets.get("A", [])) in ([0, 2], [105, 78]):
            offsets["A"] = [105, 78] if side_on else [0, 2]
        if list(offsets.get("B", [])) in ([0, 2], [-39, 0]):
            offsets["B"] = [0, 2]
        for role, deck in (("A", win.cdj_a), ("B", win.cdj_b)):
            jog = deck.jog
            ox, oy = offsets[role]
            if isinstance(ox, (int, float)) and isinstance(oy, (int, float)) and (ox > 10 or oy > 10):
                _freeze_deck_mid_layout(deck, True)
                nx = max(4, min(max(4, deck.width() - jog.width() - 4), int(ox)))
                ny = max(4, min(max(4, deck.height() - jog.height() - 4), int(oy)))
                jog.move(nx, ny)
                jog.raise_()
            else:
                _freeze_deck_mid_layout(deck, False)

    for role, deck in (("A", win.cdj_a), ("B", win.cdj_b)):
            jog = deck.jog
            ox, oy = offsets[role]
            if isinstance(ox, (int, float)) and isinstance(oy, (int, float)) and (ox > 10 or oy > 10):
                _freeze_deck_mid_layout(deck, True)
                nx = max(4, min(max(4, deck.width() - jog.width() - 4), int(ox)))
                ny = max(4, min(max(4, deck.height() - jog.height() - 4), int(oy)))
                jog.move(nx, ny)
                jog.raise_()

    for role, deck in (("A", win.cdj_a), ("B", win.cdj_b)):
        jog = deck.jog
        orig_press = jog.mousePressEvent
        orig_move = jog.mouseMoveEvent
        orig_rel = jog.mouseReleaseEvent
        jog._move_start = None

        def make_handlers(j_obj, r_key, dk_obj, op, om, orel):
            def on_press(ev):
                if getattr(win, "_resize_decks_mode", False) and ev.button() == Qt.MouseButton.LeftButton:
                    j_obj._resize_start_x = ev.globalPosition().toPoint().x()
                    j_obj._resize_start_d = j_obj.width()
                    ev.accept()
                    return
                if getattr(win, "_free_move_decks", False) and ev.button() == Qt.MouseButton.LeftButton:
                    _freeze_deck_mid_layout(dk_obj, True)
                    j_obj._move_start = ev.globalPosition().toPoint() - j_obj.pos()
                    ev.accept()
                    return
                op(ev)

            def on_move(ev):
                if getattr(win, "_resize_decks_mode", False) and getattr(j_obj, "_resize_start_x", None) is not None:
                    dx = ev.globalPosition().toPoint().x() - j_obj._resize_start_x
                    if r_key == "B":
                        dx = -dx
                    new_d = max(210, min(680, int(j_obj._resize_start_d + dx * 1.4)))
                    is_fs = bool(win.isMaximized() or win.isFullScreen() or win.width() >= 1320)
                    m_key = "fullscreen" if is_fs else "compact"
                    sz_map = getattr(win, "_custom_deck_sizes", {})
                    sz_map[m_key] = new_d
                    win._custom_deck_sizes = sz_map
                    if callable(getattr(win, "_enforce_exact_deck_symmetry", None)):
                        win._enforce_exact_deck_symmetry()
                    from PyQt6.QtWidgets import QToolTip as _QTT
                    _QTT.showText(ev.globalPosition().toPoint(), f"Deck Diameter ({m_key.upper()}): {new_d} x {new_d} px", j_obj)
                    ev.accept()
                    return
                if getattr(win, "_free_move_decks", False) and j_obj._move_start is not None:
                    parent_w = j_obj.parentWidget()
                    nx = ev.globalPosition().toPoint().x() - j_obj._move_start.x()
                    ny = ev.globalPosition().toPoint().y() - j_obj._move_start.y()
                    if parent_w is not None:
                        nx = max(4, min(parent_w.width() - j_obj.width() - 4, nx))
                        ny = max(4, min(parent_w.height() - j_obj.height() - 4, ny))
                    j_obj.move(nx, ny)
                    j_obj.raise_()
                    offsets[r_key] = [int(nx), int(ny)]
                    ev.accept()
                    return
                om(ev)

            def on_rel(ev):
                if getattr(win, "_resize_decks_mode", False) and getattr(j_obj, "_resize_start_x", None) is not None:
                    j_obj._resize_start_x = None
                    from dj_cdj_resize_fix import save_deck_sizes
                    save_deck_sizes(getattr(win, "_custom_deck_sizes", {}))
                    ev.accept()
                    return
                if getattr(win, "_free_move_decks", False) and j_obj._move_start is not None:
                    j_obj._move_start = None
                    save_offsets()
                    ev.accept()
                    return
                orel(ev)

            return on_press, on_move, on_rel

        jog.mousePressEvent, jog.mouseMoveEvent, jog.mouseReleaseEvent = make_handlers(jog, role, deck, orig_press, orig_move, orig_rel)

        # Re-apply saved offset whenever deck resizes
        orig_resize = deck.resizeEvent
        def make_resize(d_obj, orig_r):
            def on_res(ev):
                orig_r(ev)
                d_obj.jog._base_pos = d_obj.jog.pos()
                apply_offsets()
            return on_res
        deck.resizeEvent = make_resize(deck, orig_resize)

    # Add "Free Move Decks" & "Reset Deck Position" actions inside the top "DJ" menu
    for btn in win.findChildren(QPushButton):
        if btn.text().strip() == "DJ" and btn.menu():
            dj_menu = btn.menu()
            dj_menu.addSeparator()
            act_resize_dk = QAction("Resize Pioneer Decks (Drag Edge)", dj_menu)
            act_resize_dk.setCheckable(True)
            def toggle_resize_dk(checked):
                win._resize_decks_mode = bool(checked)
                if checked:
                    win._free_move_decks = False
                    act_free.setChecked(False)
                cur = Qt.CursorShape.SizeHorCursor if checked else Qt.CursorShape.ArrowCursor
                win.cdj_a.jog.setCursor(cur)
                win.cdj_b.jog.setCursor(cur)
            act_resize_dk.toggled.connect(toggle_resize_dk)
            dj_menu.addAction(act_resize_dk)

            act_rst_sz = QAction("Reset Pioneer Deck Sizes", dj_menu)
            def reset_dk_sizes():
                win._custom_deck_sizes = {}
                from dj_cdj_resize_fix import save_deck_sizes
                save_deck_sizes({})
                if callable(getattr(win, "_enforce_exact_deck_symmetry", None)):
                    win._enforce_exact_deck_symmetry()
            act_rst_sz.triggered.connect(reset_dk_sizes)
            dj_menu.addAction(act_rst_sz)

            act_free = QAction("Free Move Pioneer Decks (Drag Mode)", dj_menu)
            act_free.setCheckable(True)
            def toggle_free(checked):
                win._free_move_decks = checked
                cur = Qt.CursorShape.OpenHandCursor if checked else Qt.CursorShape.ArrowCursor
                win.cdj_a.jog.setCursor(cur)
                win.cdj_b.jog.setCursor(cur)
            act_free.toggled.connect(toggle_free)
            win._act_pioneer_free_move = act_free
            dj_menu.addAction(act_free)

            act_rst_pos = QAction("Center / Reset Pioneer Deck Position", dj_menu)
            def reset_pos():
                _freeze_deck_mid_layout(win.cdj_a, False)
                _freeze_deck_mid_layout(win.cdj_b, False)
                offsets["A"] = [0, 2]
                offsets["B"] = [0, 2]
                save_offsets()
                apply_offsets()
            act_rst_pos.triggered.connect(reset_pos)
            dj_menu.addAction(act_rst_pos)
            break

def attach_cdj_knobs(win, set_props_fn):
    """Raises the Pioneer decks slightly, moves Set Cue out of the Deck header into 9. DJ FX & Loops,
       enables optional Free-Move drag positioning inside each deck box, and keeps bottom buttons edge-to-edge.
    """
    if not (hasattr(win, "cdj_a") and hasattr(win, "cdj_b")):
        return

    decks = [
        (win.cdj_a, "PITCH A", "#00e5ff", False),
        (win.cdj_b, "PITCH B", "#ff1e27", True),
    ]

    all_eq_dials = {"high": [], "mid": [], "low": []}
    win._cdj_knob_widgets = []
    win._cdj_tempo_widgets = []
    syncing = {"flag": False}

    def update_master_eq(band, raw_val):
        if syncing["flag"]:
            return
        syncing["flag"] = True
        set_props_fn([(f"{band}:Gain", raw_val / 10.0)])
        if hasattr(win, "master_dials") and band in win.master_dials:
            if win.master_dials[band].value() != raw_val:
                win.master_dials[band].setValue(raw_val)
        for d in all_eq_dials[band]:
            if d.value() != raw_val:
                d.setValue(raw_val)
        syncing["flag"] = False

    for deck_widget, pitch_title, accent_hex, is_right_deck in decks:
        deck_lay = deck_widget.layout()
        if deck_lay is None or deck_lay.count() < 2:
            continue

        deck_lay.setContentsMargins(8, 0, 8, 12)
        deck_lay.setSpacing(2)

        hdr_row = deck_lay.itemAt(0).layout()
        mid_row = deck_lay.itemAt(1).layout()
        if mid_row is None:
            continue

        if hdr_row is not None:
            hdr_row.setContentsMargins(0, 0, 0, 0)
            for i in range(hdr_row.count()):
                w = hdr_row.itemAt(i).widget()
                if isinstance(w, QLabel):
                    if "CDJ-3000" in w.text():
                        w.setStyleSheet(f"color: {accent_hex}; font-size: 13px; border: none; background: transparent; padding: 0px;")
                    else:
                        w.setStyleSheet("font-size: 11px; border: none; background: transparent; padding: 0px;")

        # Remove old cue_row & hide Set Cue / Jump Cue from the Deck header
        cue_row = deck_lay.itemAt(deck_lay.count() - 1).layout()
        if cue_row is not None:
            while cue_row.count():
                it = cue_row.takeAt(0)
                if it.widget():
                    it.widget().setParent(None)
            deck_lay.removeItem(cue_row)

        if hasattr(deck_widget, "jump_cue_btn"):
            deck_widget.jump_cue_btn.hide()

        p_col, _ = _corner_pitch_knob(pitch_title, getattr(deck_widget, "pitch_slider", None))
        win._cdj_knob_widgets.extend(getattr(p_col, "_knob_widgets", ()))
        if hasattr(deck_widget, "pitch_slider"):
            if is_right_deck and deck_widget.pitch_slider.parentWidget() and deck_widget.pitch_slider.parentWidget().layout():
                def _lift_deck_b_tempo(lay, target_s):
                    if lay is None:
                        return False
                    for _idx in range(lay.count()):
                        _it = lay.itemAt(_idx)
                        if _it.widget() is target_s:
                            lay.addSpacing(48)
                            return True
                        if _it.layout() is not None and _lift_deck_b_tempo(_it.layout(), target_s):
                            return True
                    return False
                _lift_deck_b_tempo(deck_widget.pitch_slider.parentWidget().layout(), deck_widget.pitch_slider)
            win._cdj_tempo_widgets.append(deck_widget.pitch_slider)
            for _lbl in deck_widget.findChildren(QLabel):
                if _lbl.text().strip().upper() == "TEMPO":
                    win._cdj_tempo_widgets.append(_lbl)
        if hdr_row is not None:
            if not is_right_deck:
                hdr_row.insertLayout(0, p_col)
            else:
                hdr_row.addLayout(p_col)

        mid_row.setContentsMargins(0, 0, 0, 12)

        eq_col = QVBoxLayout()
        eq_col.setContentsMargins(4, 0, 4, 8)
        eq_col.setSpacing(6)
        eq_col.setAlignment(Qt.AlignmentFlag.AlignCenter)

        for lbl_txt, band_key, below in [
            ("TREBLE", "high", False),
            ("MEDIUM", "mid",  False),
            ("BASS",   "low",  True),
        ]:
            init_raw = win.master_dials[band_key].value() if (hasattr(win, "master_dials") and band_key in win.master_dials) else 0
            k_col, d_obj = _borderless_eq_knob(
                lbl_txt, init_raw,
                lambda v, b=band_key: update_master_eq(b, v),
                label_below=below
            )
            all_eq_dials[band_key].append(d_obj)
            win._cdj_knob_widgets.extend(getattr(k_col, "_knob_widgets", ()))
            eq_col.addLayout(k_col)

        if not is_right_deck:
            mid_row.insertLayout(0, eq_col)
        else:
            mid_row.addLayout(eq_col)

    # Relocate Set Cue A & Set Cue B cleanly into Tab 9 (9. DJ FX & Loops) instead of the Deck header
    for idx in range(win.tabs.count()):
        if "FX & Loops" in win.tabs.tabText(idx):
            fx_tab = win.tabs.widget(idx)
            if fx_tab and fx_tab.layout() and fx_tab.layout().count() > 0:
                loop_frame = fx_tab.layout().itemAt(0).widget()
                if loop_frame and loop_frame.layout():
                    ctrl_row = loop_frame.layout().itemAt(loop_frame.layout().count() - 1).layout()
                    if ctrl_row is not None:
                        win.cdj_a.set_cue_btn.setText("Set Cue A")
                        win.cdj_b.set_cue_btn.setText("Set Cue B")
                        win.cdj_a.set_cue_btn.setFixedHeight(26)
                        win.cdj_b.set_cue_btn.setFixedHeight(26)
                        ctrl_row.insertWidget(0, win.cdj_a.set_cue_btn)
                        ctrl_row.addWidget(win.cdj_b.set_cue_btn)
            break

    # Enable Free-Move dragging & slight upward lift on both Pioneer jog wheels
    _enable_free_jog_drag(win)

    # Expand bottom dock buttons edge-to-edge: [Spin] [CUE] [PLAY] [SYNC] | [Crossfader] | [SYNC] [PLAY] [CUE] [Spin]
    root_lay = win.layout()
    bottom_dock = root_lay.itemAt(root_lay.count() - 1).layout()
    if bottom_dock is not None:
        if bottom_dock.count() >= 5:
            bottom_dock.takeAt(bottom_dock.count() - 1)
            bottom_dock.takeAt(0)

        bottom_dock.setSpacing(6)
        left_grp = bottom_dock.itemAt(0).layout()
        xf_item = bottom_dock.itemAt(1).widget()
        right_grp = bottom_dock.itemAt(2).layout()

        bottom_dock.setStretch(0, 3)
        if xf_item is not None:
            xf_item.setMinimumWidth(120)
            xf_item.setMaximumWidth(230)
            bottom_dock.setStretch(1, 2)
        bottom_dock.setStretch(2, 3)

        win.cdj_a.backspin_btn.setText("Spin")
        win.cdj_b.backspin_btn.setText("Spin")

        if left_grp is not None:
            left_grp.setSpacing(5)
            while left_grp.count():
                left_grp.takeAt(0)
            for b in (win.cdj_a.backspin_btn, win.cdj_a.cue_btn, win.cdj_a.play_btn, win.cdj_a.sync_btn):
                b.setMinimumSize(0, 28)
                b.setMaximumSize(16777215, 28)
                b.setIconSize(QSize(15, 15))
                b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                left_grp.addWidget(b, stretch=1)

        if right_grp is not None:
            right_grp.setSpacing(5)
            while right_grp.count():
                right_grp.takeAt(0)
            for b in (win.cdj_b.sync_btn, win.cdj_b.play_btn, win.cdj_b.cue_btn, win.cdj_b.backspin_btn):
                b.setMinimumSize(0, 28)
                b.setMaximumSize(16777215, 28)
                b.setIconSize(QSize(15, 15))
                b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                right_grp.addWidget(b, stretch=1)

    for btn in win.findChildren(QPushButton):
        if btn.text().strip().lower().startswith("theme"):
            from dj_suite_v2 import apply_full_theme_sync
            apply_full_theme_sync(win, getattr(win, "_tray_ref", None), load_saved_theme(), btn)
            btn.setText("Theme")
            break

    for deck_widget in (win.cdj_a, win.cdj_b):
        for lbl in deck_widget.findChildren(QLabel):
            if "CDJ-3000" in lbl.text():
                cur_style = lbl.styleSheet()
                if "border: none;" not in cur_style:
                    lbl.setStyleSheet(cur_style + " border: none; background: transparent;")

    if hasattr(win, "master_dials"):
        for band_key in ("high", "mid", "low"):
            if band_key in win.master_dials:
                win.master_dials[band_key].valueChanged.connect(lambda v, b=band_key: [d.setValue(v) for d in all_eq_dials[b] if d.value() != v])


    # Build "Show Pioneer Decks (Knobs, Tempo)" submenu inside DJ Context Menu with red laser dot indicator
    vis_cfg_path = os.path.expanduser("~/.config/dj-pioneer-controls-vis.json")
    vis_state = {"knobs": True, "tempo": True}
    if os.path.exists(vis_cfg_path):
        try:
            with open(vis_cfg_path) as _vf:
                _loaded = json.load(_vf)
            vis_state["knobs"] = bool(_loaded.get("knobs", True))
            vis_state["tempo"] = bool(_loaded.get("tempo", True))
        except Exception:
            pass

    def _save_vis_state():
        try:
            os.makedirs(os.path.dirname(vis_cfg_path), exist_ok=True)
            with open(vis_cfg_path, "w") as _vf:
                json.dump(vis_state, _vf, indent=2)
        except Exception:
            pass

    def _set_stealth_hidden(w, hidden):
        from PyQt6.QtWidgets import QGraphicsOpacityEffect
        eff = w.graphicsEffect()
        if not isinstance(eff, QGraphicsOpacityEffect):
            eff = QGraphicsOpacityEffect(w)
            w.setGraphicsEffect(eff)
        eff.setOpacity(0.0 if hidden else 1.0)
        w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, bool(hidden))
        w.setEnabled(not hidden)
        w.update()

    def _set_stealth_hidden(w, hidden):
        from PyQt6.QtWidgets import QGraphicsOpacityEffect
        eff = w.graphicsEffect()
        if not isinstance(eff, QGraphicsOpacityEffect):
            eff = QGraphicsOpacityEffect(w)
            w.setGraphicsEffect(eff)
        eff.setOpacity(0.0 if hidden else 1.0)
        w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, bool(hidden))
        w.setEnabled(not hidden)
        w.update()

    def _apply_cdj_controls_vis():
        import re as _re
        from dj_ui_widgets import LineDial
        for _dk in (win.cdj_a, win.cdj_b):
            for _d in _dk.findChildren(LineDial):
                if _d.isVisible():
                    _set_stealth_hidden(_d, not vis_state["knobs"])
            for _lbl in _dk.findChildren(QLabel):
                _t = _lbl.text().strip()
                if _t in ("TREBLE", "MEDIUM", "BASS", "PITCH A", "PITCH B") or _re.match(r"^[+-]\d+\.\d+%?$", _t):
                    if _lbl.isVisible():
                        _set_stealth_hidden(_lbl, not vis_state["knobs"])
                elif _t == "TEMPO":
                    _set_stealth_hidden(_lbl, not vis_state["tempo"])
            if hasattr(_dk, "pitch_slider"):
                _set_stealth_hidden(_dk.pitch_slider, not vis_state["tempo"])
            _dk.update()

    _apply_cdj_controls_vis()

    def _build_cdj_vis_submenu():
        from PyQt6.QtCore import QTimer
        from dj_pioneer_rec import RightEndRecDotMenu, _get_tiny_red_rec_dot
        red_dot = _get_tiny_red_rec_dot()
        for btn in win.findChildren(QPushButton):
            if btn.text().strip() == "DJ" and btn.menu():
                dj_menu = btn.menu()
                sub = RightEndRecDotMenu(
                    "Show Pioneer Decks (Knobs, Tempo)", dj_menu,
                    _get_tiny_red_rec_dot, lambda a: a.isChecked()
                )
                if hasattr(win, "_act_hover_info") and win._act_hover_info is not None:
                    sub.addAction(win._act_hover_info)
                    sub.addSeparator()
                act_knobs = QAction("Show Pioneer Deck Knobs", sub)
                act_knobs.setCheckable(True)
                act_knobs.setChecked(vis_state["knobs"])

                act_tempo = QAction("Show Pioneer Tempo Sliders", sub)
                act_tempo.setCheckable(True)
                act_tempo.setChecked(vis_state["tempo"])

                def _on_knobs(c):
                    vis_state["knobs"] = bool(c)
                    _apply_cdj_controls_vis()
                    _save_vis_state()
                    sub.update()

                def _on_tempo(c):
                    vis_state["tempo"] = bool(c)
                    _apply_cdj_controls_vis()
                    _save_vis_state()
                    sub.update()

                act_knobs.toggled.connect(_on_knobs)
                act_tempo.toggled.connect(_on_tempo)
                sub.addAction(act_knobs)
                sub.addAction(act_tempo)
                dj_menu.addSeparator()
                dj_menu.addMenu(sub)
                if hasattr(win, "_sync_all_mini_svgs_state"):
                    win._sync_all_mini_svgs_state(True)
                break

    from PyQt6.QtCore import QTimer as _QT
    _QT.singleShot(320, _build_cdj_vis_submenu)


    # Build "KDE Audio & OSD Controls" submenu inside DJ Context Menu with red laser dot indicator + theme-synced mini SVGs
    def _build_kde_audio_osd_submenu():
        import subprocess as _sp
        from PyQt6.QtCore import QTimer as _T
        from dj_pioneer_rec import RightEndRecDotMenu, _get_tiny_red_rec_dot

        def _read_kcfg(file_name, grp, key, default_val):
            try:
                out = _sp.check_output(
                    ["kreadconfig6", "--file", file_name, "--group", grp, "--key", key, "--default", default_val],
                    text=True
                ).strip().lower()
                return out in ("true", "1", "yes", "on")
            except Exception:
                return default_val.lower() == "true"

        osd_on = _read_kcfg("plasmarc", "OSD", "Enabled", "false")
        beep_on = _read_kcfg("plasmaparc", "General", "AudioFeedback", "true")

        red_dot = _get_tiny_red_rec_dot()
        for btn in win.findChildren(QPushButton):
            if btn.text().strip() == "DJ" and btn.menu():
                dj_menu = btn.menu()
                kde_sub = RightEndRecDotMenu(
                    "KDE Audio & OSD Controls", dj_menu,
                    _get_tiny_red_rec_dot, lambda a: a.isChecked()
                )

                act_osd = QAction("Show KDE Volume Bar Slider (OSD)", kde_sub)
                act_osd.setCheckable(True)
                act_osd.setChecked(osd_on)

                act_beep = QAction("Volume Beep Sound (Feedback)", kde_sub)
                act_beep.setCheckable(True)
                act_beep.setChecked(beep_on)

                def _set_plasma_vol_applet_prop(prop_key, bool_val):
                    js_val = "true" if bool_val else "false"
                    js = (
                        "var ps = panels();"
                        "for (var i = 0; i < ps.length; i++) {"
                        "  var ws = ps[i].widgets();"
                        "  for (var j = 0; j < ws.length; j++) {"
                        "    if (ws[j].type === 'org.kde.plasma.systemtray') {"
                        "      var contId = ws[j].readConfig('SystrayContainmentId');"
                        "      if (contId) {"
                        "        var tray = desktopById(contId);"
                        "        if (tray) {"
                        "          var tws = tray.widgets();"
                        "          for (var k = 0; k < tws.length; k++) {"
                        "            if (tws[k].type === 'org.kde.plasma.volume') {"
                        "              tws[k].currentConfigGroup = ['Configuration', 'General'];"
                        "              tws[k].writeConfig('" + prop_key + "', " + js_val + ");"
                        "              tws[k].reloadConfig();"
                        "            }"
                        "          }"
                        "        }"
                        "      }"
                        "    }"
                        "  }"
                        "}"
                    )
                    _sp.Popen(["qdbus6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)

                def _toggle_kde_osd(checked):
                    val = "true" if checked else "false"
                    _sp.run(["kwriteconfig6", "--notify", "--file", "plasmarc", "--group", "OSD", "--key", "Enabled", val], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                    _sp.run(["kwriteconfig6", "--notify", "--file", "plasmaparc", "--group", "General", "--key", "VolumeOsd", val], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                    _set_plasma_vol_applet_prop("volumeOsd", checked)
                    kde_sub.update()
                    _sp.Popen(["true", "notify-send", "-i", os.path.expanduser("~/.local/share/icons/audio.control.v3.svg"), "KDE Audio & OSD Controls", f"KDE Volume Bar Slider (OSD): {'ON' if checked else 'OFF'}"])

                def _toggle_kde_beep(checked):
                    val = "true" if checked else "false"
                    _sp.run(["kwriteconfig6", "--notify", "--file", "plasmaparc", "--group", "General", "--key", "AudioFeedback", val], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                    _set_plasma_vol_applet_prop("volumeFeedback", checked)
                    kde_sub.update()
                    _sp.Popen(["true", "notify-send", "-i", os.path.expanduser("~/.local/share/icons/audio.control.v3.svg"), "KDE Audio & OSD Controls", f"Volume Beep Sound: {'ON' if checked else 'OFF'}"])

                act_osd.toggled.connect(_toggle_kde_osd)
                act_beep.toggled.connect(_toggle_kde_beep)
                kde_sub.addAction(act_osd)
                kde_sub.addAction(act_beep)
                dj_menu.addMenu(kde_sub)
                if hasattr(win, "_sync_all_mini_svgs_state"):
                    win._sync_all_mini_svgs_state(True)
                break

    from PyQt6.QtCore import QTimer as _QT2
    _QT2.singleShot(380, _build_kde_audio_osd_submenu)


    # Add 1-click "Reset All Knobs & Dials (0 Position)" at the bottom of the Knob Layout Presets submenu
    def _build_reset_all_knobs_action():
        import subprocess as _sp
        from PyQt6.QtWidgets import QDial
        for btn in win.findChildren(QPushButton):
            if btn.text().strip() == "DJ" and btn.menu():
                dj_menu = btn.menu()
                target_menu = dj_menu
                for top_act in dj_menu.actions():
                    if top_act.menu() and ("knob" in top_act.text().lower() or "slider layout" in top_act.text().lower()):
                        target_menu = top_act.menu()
                        break

                target_menu.addSeparator()
                act_rst_dials = QAction("Reset All Knobs & Dials (0 Position)", target_menu)

                def _reset_every_dial():
                    if hasattr(win, "q_dial"):
                        win.q_dial.setValue(12)
                    if hasattr(win, "sweep_dial"):
                        win.sweep_dial.setValue(0)
                    if hasattr(win, "param_bands"):
                        for b_key, default_hz in (("low", 110), ("mid", 1000), ("high", 8000)):
                            if b_key in win.param_bands and hasattr(win.param_bands[b_key], "f_dial"):
                                win.param_bands[b_key].f_dial.setValue(default_hz)
                    skip_dials = set()
                    if hasattr(win, "q_dial"):
                        skip_dials.add(win.q_dial)
                    if hasattr(win, "param_bands"):
                        for b_obj in win.param_bands.values():
                            if hasattr(b_obj, "f_dial"):
                                skip_dials.add(b_obj.f_dial)
                    for d in win.findChildren(QDial):
                        if d not in skip_dials:
                            d.setValue(0)
                    if hasattr(win, "set_active_mode_indicator"):
                        win.set_active_mode_indicator("0.0 dB Flat")
                    _sp.Popen(["true", "notify-send", "-i", os.path.expanduser("~/.local/share/icons/audio.control.v3.svg"), "Audio Control V2", "All Knobs & Dials reset to 0 Position!"])

                act_rst_dials.triggered.connect(_reset_every_dial)
                target_menu.addAction(act_rst_dials)
                if hasattr(win, "_sync_all_mini_svgs_state"):
                    win._sync_all_mini_svgs_state(True)
                break

    from PyQt6.QtCore import QTimer as _QT3
    _QT3.singleShot(420, _build_reset_all_knobs_action)


    # Move "Quick Jump: DJ Crate & Playlist" to the very top of the DJ Context Menu
    def _move_playlist_quick_jump_to_top():
        for btn in win.findChildren(QPushButton):
            if btn.text().strip() == "DJ" and btn.menu():
                dj_menu = btn.menu()
                acts = dj_menu.actions()
                target_act = None
                for a in acts:
                    if not a.isSeparator() and "quick jump" in a.text().lower() and ("playlist" in a.text().lower() or "crate" in a.text().lower()):
                        target_act = a
                        break
                if target_act is not None:
                    try:
                        target_act.triggered.disconnect()
                    except Exception:
                        pass
                    def _jump_to_playlist_tab():
                        for _ti in range(win.tabs.count()):
                            _tl = (win.tabs.tabText(_ti) + " " + win.tabs.tabToolTip(_ti)).lower()
                            if "playlist" in _tl or "crate" in _tl:
                                win.tabs.setCurrentIndex(_ti)
                                return
                    target_act.triggered.connect(_jump_to_playlist_tab)
                    dj_menu.removeAction(target_act)
                    # Clean up any leading/double separators left behind
                    rem = dj_menu.actions()
                    while rem and rem[0].isSeparator():
                        dj_menu.removeAction(rem[0])
                        rem = dj_menu.actions()
                    first_act = rem[0] if rem else None
                    if first_act is not None:
                        dj_menu.insertAction(first_act, target_act)
                        dj_menu.insertSeparator(first_act)
                    else:
                        dj_menu.addAction(target_act)
                break

    from PyQt6.QtCore import QTimer as _QT4
    _QT4.singleShot(520, _move_playlist_quick_jump_to_top)


    # Build "DJ Menu Size" submenu: keeps exact menu styling while hiding unnecessary items & rearranging remaining items
    def _build_dj_menu_size_submenu():
        import subprocess as _sp
        from dj_pioneer_rec import RightEndRecDotMenu, _get_tiny_red_rec_dot

        size_cfg_file = os.path.expanduser("~/.config/dj-menu-size.json")
        # Priority keyword lists: items matching earlier keywords appear first; unmatched items are hidden in compact modes
        mode_orders = {
            "Wide (Default Mode)": None,
            "Compact Mode": [
                "quick jump: dj crate",
                "pioneer decks",
                "cross dj",
                "live waveforms",
                "show pioneer decks",
                "rec & platter",
                "waveform grid",
                "waveform style",
                "hercules dj console",
                "knob layout",
                "kde audio",
            ],
            "Mini Compact Mode": [
                "quick jump: dj crate",
                "show pioneer decks",
                "rec & platter",
                "waveform grid",
                "hercules dj console",
                "kde audio",
            ],
            "Ultra Mini Mode": [
                "quick jump: dj crate",
                "rec & platter",
                "hercules dj console",
            ],
        }

        cur_state = {"mode": "Wide (Default Mode)"}
        if os.path.exists(size_cfg_file):
            try:
                saved_m = json.load(open(size_cfg_file)).get("mode", "Wide (Default Mode)")
                if saved_m in mode_orders:
                    cur_state["mode"] = saved_m
            except Exception:
                pass

        for btn in win.findChildren(QPushButton):
            if btn.text().strip() == "DJ" and btn.menu():
                dj_menu = btn.menu()
                red_dot = _get_tiny_red_rec_dot()
                sz_sub = RightEndRecDotMenu(
                    "DJ Menu Size", dj_menu,
                    _get_tiny_red_rec_dot, lambda a: a.text().strip() == cur_state["mode"]
                )

                for p_lbl in ("Wide (Default Mode)", "Compact Mode", "Mini Compact Mode", "Ultra Mini Mode"):
                    act_s = QAction(p_lbl, sz_sub)
                    act_s.triggered.connect(lambda _c=False, mn=p_lbl: _apply_menu_layout(mn, True))
                    sz_sub.addAction(act_s)

                dj_menu.addSeparator()
                dj_menu.addMenu(sz_sub)

                # Capture snapshot of all original non-separator actions in Wide (Default Mode) order
                orig_items = [a for a in dj_menu.actions() if not a.isSeparator() and a.menu() is not sz_sub]
                sz_menu_act = [a for a in dj_menu.actions() if a.menu() is sz_sub][0]

                def _apply_menu_layout(mode_name, notify_user=False):
                    if mode_name not in mode_orders:
                        mode_name = "Wide (Default Mode)"
                    cur_state["mode"] = mode_name
                    try:
                        os.makedirs(os.path.dirname(size_cfg_file), exist_ok=True)
                        with open(size_cfg_file, "w") as _sf:
                            json.dump({"mode": mode_name}, _sf, indent=2)
                    except Exception:
                        pass

                    # Clear current actions from dj_menu without deleting QAction objects
                    for a in list(dj_menu.actions()):
                        dj_menu.removeAction(a)

                    order_keys = mode_orders[mode_name]
                    if order_keys is None:
                        # Wide (Default Mode): restore every original item in its exact original order
                        for idx, a in enumerate(orig_items):
                            a.setVisible(True)
                            dj_menu.addAction(a)
                            if idx == 0:
                                dj_menu.addSeparator()
                        dj_menu.addSeparator()
                        dj_menu.addAction(sz_menu_act)
                    else:
                        # Compact / Mini / Ultra Mini: filter & rearrange matching items by chosen priority order
                        used = set()
                        ordered = []
                        for kw in order_keys:
                            for a in orig_items:
                                if a in used:
                                    continue
                                if kw in a.text().strip().lower():
                                    ordered.append(a)
                                    used.add(a)
                        for idx, a in enumerate(ordered):
                            a.setVisible(True)
                            dj_menu.addAction(a)
                            if idx == 0:
                                dj_menu.addSeparator()
                        dj_menu.addSeparator()
                        dj_menu.addAction(sz_menu_act)

                    sz_sub.update()
                    if notify_user:
                        _sp.Popen(["true", "notify-send", "-i", os.path.expanduser("~/.local/share/icons/audio.control.v3.svg"), "DJ Context Menu Layout", f"Active Mode: {mode_name}"])

                # Apply saved mode after all late timers finish registering items
                from PyQt6.QtCore import QTimer as _QT_INIT
                _QT_INIT.singleShot(250, lambda: _apply_menu_layout(cur_state["mode"], False))

                if hasattr(win, "_sync_all_mini_svgs_state"):
                    win._sync_all_mini_svgs_state(True)
                break

    from PyQt6.QtCore import QTimer as _QT5
    _QT5.singleShot(680, _build_dj_menu_size_submenu)
