# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
import os, sys, tempfile, threading, time, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_gui_smoke as sm
from test_core import make_iso


class Batch(unittest.TestCase):
    def test_convert_and_cancel(self):
        sm.install_fake_gi()
        import oplutil.gui as gui
        from oplutil import core
        gui.GLib.idle_add = lambda fn, *a: fn(*a)
        os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
        w = gui.OPLUtilWindow()
        w.cfg["auto_art"] = False
        done = threading.Event(); out = {}
        sets = []
        w._row_set = lambda ref, u: sets.append((ref, dict(u)))
        w.msg = lambda *a, **k: None; w.notify = lambda t: out.setdefault("note", t)
        orig = w._batch_done
        def bd(*a):
            orig(*a); out["args"] = a; done.set()
        w._batch_done = bd
        tmp = tempfile.mkdtemp(); dest = os.path.join(tmp, "o"); os.mkdir(dest)
        a = os.path.join(tmp, "a.iso"); b = os.path.join(tmp, "b.iso")
        make_iso(a, seed=1); make_iso(b, boot="SLES_500.01", seed=2)
        items = [{"ref": i, "size": os.path.getsize(p), "label": n, "path": p}
                 for i, (n, p) in enumerate((("Um", a), ("Dois", b)))]
        def work(it, cb):
            gid = core.get_startup(it["path"])
            e = core.iso_to_ul(it["path"], dest, it["label"], gid, core.MEDIA_CD, cb, w.cancel, 4096)
            return ({gui.C_PARTS: str(e.parts)}, gid)
        w.run_batch(w.v_iso, items, work, art_dir=dest)
        self.assertTrue(done.wait(10))
        ok, bad = out["args"][1], out["args"][2]
        self.assertEqual((ok, bad), (2, 0))
        self.assertEqual(len(core.read_ulcfg(os.path.join(dest, "ul.cfg"))), 2)
        self.assertFalse(w.busy)
        # duplicado => erro reportado, sem travar
        done.clear(); sets.clear()
        w.run_batch(w.v_iso, items[:1], work)
        self.assertTrue(done.wait(10))
        self.assertEqual(out["args"][2], 1)
        self.assertTrue(any(u.get(gui.C_STATUS) == gui.tr("s_error") for _, u in sets))
        # cancelamento
        done.clear()
        d2 = os.path.join(tmp, "o2"); os.mkdir(d2)
        def slow(it, cb):
            w.cancel.set()
            return work_to(it, cb)
        def work_to(it, cb):
            return core.iso_to_ul(it["path"], d2, "X", "SLUS_219.38", core.MEDIA_CD, cb, w.cancel, 4096), None
        w.run_batch(w.v_iso, items[:1], slow)
        self.assertTrue(done.wait(10))
        self.assertTrue(out["args"][4])          # cancelled
        self.assertEqual(os.listdir(d2), [])

if __name__ == "__main__": unittest.main(verbosity=2)
