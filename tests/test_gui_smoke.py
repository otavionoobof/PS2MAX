# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""Teste de fumaça: constrói a janela com um GTK simulado (sem display/GTK real)."""
import os, re, sys, types, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Anything:
    def __init__(self, *a, **k): pass
    def __getattr__(self, n): return mock.MagicMock()


def install_fake_gi():
    gi = types.ModuleType("gi"); gi.require_version = lambda *a, **k: None
    repo = types.ModuleType("gi.repository")
    for name in ("Gtk", "Gdk", "GdkPixbuf", "GLib", "GObject", "Pango"):
        m = mock.MagicMock(name=name); setattr(repo, name, m)
    repo.Gtk.Window = Anything
    repo.Gtk.ComboBoxText = lambda *a, **k: mock.MagicMock(get_active=lambda: 0)
    repo.GObject.TYPE_INT64 = int; repo.GObject.TYPE_PYOBJECT = object
    repo.GLib.Error = type("GErr", (Exception,), {})
    gi.repository = repo
    sys.modules["gi"] = gi; sys.modules["gi.repository"] = repo


class Smoke(unittest.TestCase):
    def test_build_and_keys(self):
        install_fake_gi()
        os.environ["XDG_CONFIG_HOME"] = "/tmp/oplutil-test-cfg"
        from oplutil import gui, i18n
        w = gui.OPLUtilWindow()
        self.assertGreater(len(w._rt), 50)
        for fn in w._rt: fn()                       # retradução não pode falhar
        w.apply_language("en"); w.apply_language("pt")
        w.on_preset_changed(mock.MagicMock(get_active=lambda: 2))
        self.assertEqual(w.cfg["theme"]["preset"], "oxford")
        btn = mock.MagicMock(); btn.get_rgba.return_value = gui.hex_to_rgba("#112233")
        gui.rgba_to_hex = lambda c: "#112233"
        w.on_color_set(btn, "accent")
        self.assertEqual(w.cfg["theme"]["colors"]["accent"], "#112233")
        w.reset_colors(); self.assertEqual(w.cfg["theme"]["colors"], {})

    def test_art_filter(self):
        install_fake_gi()
        os.environ["XDG_CONFIG_HOME"] = "/tmp/oplutil-test-cfg"
        from oplutil import gui
        w = gui.OPLUtilWindow()
        model = {(0,): ["SLUS_219.38", "Ben 10 Alien", "UL", ""], (1,): ["SLES_500.01", "Outro", "ISO", ""]}
        w.art_search.get_text = lambda: ""
        self.assertTrue(w.art_game_visible(model, (0,)) and w.art_game_visible(model, (1,)))
        w.art_search.get_text = lambda: "ben"
        self.assertTrue(w.art_game_visible(model, (0,))); self.assertFalse(w.art_game_visible(model, (1,)))
        w.art_search.get_text = lambda: "sles_5"
        self.assertTrue(w.art_game_visible(model, (1,))); self.assertFalse(w.art_game_visible(model, (0,)))
        w.art_by_id = {"SLUS_219.38": {"COV": "x", "ICO": "y"}}
        self.assertEqual(w.art_summary("SLUS_219.38"), "2/8  COV ICO")
        self.assertEqual(w.art_summary("nada"), "0/8  ")

    def test_progress_bar_uses_theme_colors(self):
        install_fake_gi()
        os.environ["XDG_CONFIG_HOME"] = "/tmp/oplutil-test-cfg2"
        from oplutil import gui, theme
        gui.GLib.Bytes.new = staticmethod(lambda b: b)
        gui.GdkPixbuf.Pixbuf.new_from_bytes = staticmethod(
            lambda data, cs, alpha, bits, w, h, rs: (data, w, h, rs))
        w = gui.OPLUtilWindow()
        w.cfg["theme"] = {"preset": "oxford", "colors": {"accent": "#ff8800"}}
        w._bars = {}
        border, trough, fill = (theme.hex_to_rgb(c) for c in theme.progress_colors(w.current_colors()))
        data, bw, bh, rs = w.bar_pixbuf(50)
        self.assertEqual(len(data), bw * bh * 3)
        self.assertEqual(rs, bw * 3)
        mid = data[(bh // 2) * rs:(bh // 2 + 1) * rs]
        px = lambda i: tuple(mid[i * 3:i * 3 + 3])
        self.assertEqual(px(0), border)                      # borda esquerda
        self.assertEqual(px(2), fill)                        # começo = preenchido (cor do tema)
        self.assertEqual(px(bw - 3), trough)                 # fim = vazio
        self.assertEqual(px(bw - 1), border)
        self.assertNotEqual(fill, trough)
        d0, _, _, _ = w.bar_pixbuf(0); d100, _, _, _ = w.bar_pixbuf(100)
        self.assertEqual(d0.count(bytes(fill)), 0)
        self.assertEqual(d100.count(bytes(trough)), 0)       # 100% sem fundo vazio
        self.assertIs(w.bar_pixbuf(50), w._bars[50])         # cache
        w.apply_theme(); self.assertEqual(w._bars, {})       # trocar tema limpa o cache

    def test_all_i18n_keys_exist(self):
        from oplutil import i18n
        src = open(os.path.join(os.path.dirname(__file__), "..", "oplutil", "gui.py"), encoding="utf-8").read()
        src += open(os.path.join(os.path.dirname(__file__), "..", "oplutil", "core.py"), encoding="utf-8").read()
        used = set(re.findall(r'(?:tr|lbl|btn|frame|add_page|make_columns|OPLError)\(\s*"([a-z0-9_]+)"', src))
        used |= set(re.findall(r'\(\s*"((?:c|b|d|e|m|f|g|o|p|s|a|col|preset|tab|err)_[a-z0-9_]+)"', src))
        used |= set(re.findall(r'"(err_[a-z0-9_]+|c_[a-z]+|tab_[a-z]+|s_[a-z]+)"', src))
        missing = sorted(k for k in used if k not in i18n.S and k not in ('preset_', 'artk_', 'art_prob_'))
        self.assertEqual(missing, [])
        for k, (pt, en) in i18n.S.items():
            self.assertEqual(sorted(re.findall(r"\{(\w+)\}", pt)), sorted(re.findall(r"\{(\w+)\}", en)), k)

if __name__ == "__main__": unittest.main(verbosity=2)
