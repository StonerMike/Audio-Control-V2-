import os, json
DECK_SIZES_FILE = os.path.expanduser("~/.config/dj-cdj-deck-sizes.json")

def load_saved_deck_sizes():
    if os.path.exists(DECK_SIZES_FILE):
        try:
            with open(DECK_SIZES_FILE) as _f:
                d = json.load(_f)
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {}

def save_deck_sizes(d):
    try:
        os.makedirs(os.path.dirname(DECK_SIZES_FILE), exist_ok=True)
        with open(DECK_SIZES_FILE, "w") as _f:
            json.dump(d, _f, indent=2)
    except Exception:
        pass

from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QTimer

def fix_pioneer_deck_b_resize(win):
    """Forces Deck B in Pioneer Decks to mirror Deck A's exact width, jog-wheel size, and layout symmetry."""
    if not (hasattr(win, "cdj_a") and hasattr(win, "cdj_b")):
        return

    cdj_a = win.cdj_a
    cdj_b = win.cdj_b

    def _enforce_exact_deck_symmetry():
        if not (hasattr(win, "cdj_a") and hasattr(win, "cdj_b")):
            return
        tab_cdj = None
        for i in range(win.tabs.count()):
            if "Pioneer" in win.tabs.tabText(i):
                tab_cdj = win.tabs.widget(i)
                break

        if tab_cdj is not None and tab_cdj.layout() and tab_cdj.layout().count() >= 2:
            row_lay = tab_cdj.layout()
            row_lay.setStretch(0, 1)
            row_lay.setStretch(1, 1)

        for deck in (cdj_a, cdj_b):
            deck.setMinimumWidth(0)
            deck.setMaximumWidth(16777215)
            deck.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
            if hasattr(deck, "waveform"):
                deck.waveform.setMinimumWidth(40)
                deck.waveform.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            d_lay = deck.layout()
            if d_lay and d_lay.count() >= 2:
                mid = d_lay.itemAt(1).layout()
                if mid is not None:
                    for idx in range(mid.count()):
                        item = mid.itemAt(idx)
                        w = item.widget()
                        if w is not None and (w.width() == 58 or w.objectName() == "rec_unit_clear_mirror"):
                            mid.setStretch(idx, 0)
                        elif w is not None:
                            w.setMinimumWidth(40)
                            w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
                            mid.setStretch(idx, 1)
                        else:
                            mid.setStretch(idx, 0)

        # Compute exact 50/50 outer deck width
        avail_w = 0
        if tab_cdj is not None and tab_cdj.layout():
            row_lay = tab_cdj.layout()
            m_l, _, m_r, _ = row_lay.getContentsMargins()
            sp = max(0, row_lay.spacing())
            side_dock_w = 0
            if hasattr(win, "left_vol_frame") and win.left_vol_frame.isVisible():
                side_dock_w += max(52, win.left_vol_frame.width()) + 6
            if hasattr(win, "right_vol_frame") and win.right_vol_frame.isVisible():
                side_dock_w += max(52, win.right_vol_frame.width()) + 6
            true_tab_w = max(0, win.width() - 28 - side_dock_w)
            if tab_cdj.width() > 200 and abs(tab_cdj.width() - true_tab_w) < 20:
                base_w = min(tab_cdj.width(), true_tab_w)
            else:
                base_w = true_tab_w
            avail_w = base_w - m_l - m_r - sp
        elif win.width() > 200:
            avail_w = win.width() - 34

        if avail_w > 200:
            half_w = max(260, avail_w // 2)
            cdj_a.setMinimumWidth(0)
            cdj_b.setMinimumWidth(0)
            cdj_a.setMaximumWidth(half_w)
            cdj_b.setMaximumWidth(half_w)

            # Match Deck A & Deck B jog wheel diameter identically so Deck B never appears wider
            if hasattr(cdj_a, "jog") and hasattr(cdj_b, "jog"):
                for jw in (cdj_a.jog, cdj_b.jog):
                    jw.setMinimumSize(210, 210)
                    jw.setMaximumSize(760, 760)
                _sync_jog_diameters()

    def _sync_jog_diameters():
        if hasattr(cdj_a, "jog") and hasattr(cdj_b, "jog"):
            for dk in (cdj_a, cdj_b):
                dl = dk.layout()
                if dl and dl.count() >= 2:
                    ml = dl.itemAt(1).layout()
                    if ml is not None and not getattr(win, "_free_move_decks", False):
                        ml.setAlignment(dk.jog, Qt.AlignmentFlag.AlignCenter)
            is_fs = bool(win.isFullScreen() or win.width() >= 1320)
            mode_key = "fullscreen" if is_fs else "compact"
            saved_sz = getattr(win, "_custom_deck_sizes", None)
            if saved_sz is None:
                saved_sz = load_saved_deck_sizes()
                win._custom_deck_sizes = saved_sz
            _eff_w = cdj_a.width() if cdj_a.width() > 200 else max(430, (win.width() - 34) // 2)
            _eff_h = cdj_a.height() if cdj_a.height() > 260 else max(420, win.height() - 165)
            if mode_key in saved_sz and isinstance(saved_sz[mode_key], int):
                _jd = max(210, min(680, saved_sz[mode_key]))
            elif is_fs:
                _jd = min(680, max(264, min(_eff_w - 140, _eff_h - 140)))
            else:
                _jd = min(264, max(210, _eff_w - 142))
            cdj_a.jog.setFixedSize(_jd, _jd)
            cdj_b.jog.setFixedSize(_jd, _jd)
            m_w = getattr(win, "_rec_unit_mirror", None)
            if m_w is not None and m_w.isVisible():
                ja_x = cdj_a.jog.x()
                jb_x = cdj_b.jog.x()
                target_jb_x = max(0, cdj_b.width() - ja_x - cdj_b.jog.width())
                diff = target_jb_x - jb_x
                if abs(diff) >= 1:
                    m_w.setFixedWidth(max(10, m_w.width() + diff))
            if callable(getattr(win, "_apply_pioneer_jog_offsets", None)):
                win._apply_pioneer_jog_offsets()

    win._enforce_exact_deck_symmetry = _enforce_exact_deck_symmetry
    _enforce_exact_deck_symmetry()
    for delay_ms in (0, 5, 25):
        QTimer.singleShot(delay_ms, _enforce_exact_deck_symmetry)

    if not getattr(win, "_deck_mirror_resize_hooked", False):
        win._deck_mirror_resize_hooked = True
        orig_re = win.resizeEvent
        def _mirrored_resize_event(ev):
            orig_re(ev)
            _enforce_exact_deck_symmetry()
            QTimer.singleShot(25, _enforce_exact_deck_symmetry)
        win.resizeEvent = _mirrored_resize_event

        orig_se = win.showEvent
        def _mirrored_show_event(ev):
            orig_se(ev)
            QTimer.singleShot(15, _enforce_exact_deck_symmetry)
        win.showEvent = _mirrored_show_event

        if hasattr(win, "tabs"):
            win.tabs.currentChanged.connect(lambda _idx: QTimer.singleShot(10, _enforce_exact_deck_symmetry))
        for _ti in range(win.tabs.count()):
            if "Pioneer" in win.tabs.tabText(_ti):
                _tc = win.tabs.widget(_ti)
                if _tc is not None and not getattr(_tc, "_pioneer_re_hooked", False):
                    _tc._pioneer_re_hooked = True
                    _orig_tcre = _tc.resizeEvent
                    def _tcre(ev, _o=_orig_tcre):
                        _o(ev)
                        _enforce_exact_deck_symmetry()
                    _tc.resizeEvent = _tcre
                break
        from PyQt6.QtWidgets import QPushButton as _QPB
        for _b in win.findChildren(_QPB):
            if "side vols" in _b.text().strip().lower():
                _b.toggled.connect(lambda _c=False: (_enforce_exact_deck_symmetry(), QTimer.singleShot(0, _enforce_exact_deck_symmetry), QTimer.singleShot(30, _enforce_exact_deck_symmetry)))
