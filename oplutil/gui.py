# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""OPLUtil Linux - interface GTK3."""
import os
import shutil
import subprocess
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, GObject, Gtk, Pango  # noqa: E402

from . import core, theme  # noqa: E402
from .config import Config  # noqa: E402
from .i18n import S, get_lang, set_lang, tr  # noqa: E402

APP_NAME = "PS2MAX"
TITLE = "PS2MAX - by-OTMS"

# colunas do ListStore
(C_STATUS, C_ID, C_NAME, C_FTYPE, C_MEDIA, C_SIZE, C_PARTS, C_PROG, C_PATH, C_BYTES,
 C_OBJ) = range(11)
STORE_TYPES = (str, str, str, str, str, str, str, int, str, GObject.TYPE_INT64,
               GObject.TYPE_PYOBJECT)

COLOR_LABELS = {"bg": "col_bg", "surface": "col_surface", "fg": "col_fg",
                "accent": "col_accent", "button": "col_button", "header": "col_header"}


def rgba_to_hex(rgba):
    return theme.rgb_to_hex(rgba.red * 255, rgba.green * 255, rgba.blue * 255)


def hex_to_rgba(h):
    c = Gdk.RGBA()
    c.parse(h)
    return c


class GameView:
    """Tabela de jogos (ListStore + TreeView) e widgets de progresso de uma aba."""

    def __init__(self, app, kind):
        self.app, self.kind = app, kind            # kind: "iso" | "ul" | "bin"
        self.store = Gtk.ListStore(*STORE_TYPES)
        self.tv = Gtk.TreeView(model=self.store)
        self.tv.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
        self.tv.set_grid_lines(Gtk.TreeViewGridLines.BOTH)
        self.tv.set_rubber_banding(True)
        self.dest_entry = Gtk.Entry()
        self.pb_item = Gtk.ProgressBar()
        self.pb_total = Gtk.ProgressBar()
        self.lbl_detail = Gtk.Label()
        self.lbl_detail.set_xalign(0)
        self.lbl_detail.set_line_wrap(True)
        self.info = {}
        for pb in (self.pb_item, self.pb_total):
            pb.set_show_text(True)
        self.reset_progress()

    def reset_progress(self):
        self.pb_item.set_fraction(0)
        self.pb_item.set_text(tr("p_idle"))
        self.pb_total.set_fraction(0)
        self.pb_total.set_text(tr("p_overall") + " 0%")
        self.lbl_detail.set_text("")

    def selected_refs(self):
        model, paths = self.tv.get_selection().get_selected_rows()
        return [Gtk.TreeRowReference.new(model, p) for p in paths]

    def all_refs(self):
        return [Gtk.TreeRowReference.new(self.store, row.path) for row in self.store]

    def count(self):
        return len(self.store)


class OPLUtilWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=TITLE)
        self.cfg = Config()
        set_lang(self.cfg["language"])
        self.db = core.GameDB()
        self.busy = False
        self.cancel = threading.Event()
        self._rt = []                      # callbacks de retradução
        self._updating = False
        self._bars = {}                    # cache: porcentagem -> Pixbuf da barra
        self.ul_entries = []               # entradas do ul.cfg aberto
        self.ul_folder = ""
        self.devs = []

        self.set_default_size(980, 700)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("delete-event", self.on_delete)

        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER)

        hb = Gtk.HeaderBar()
        hb.set_show_close_button(True)
        hb.set_title(TITLE)
        self.set_titlebar(hb)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(outer)
        self.nb = Gtk.Notebook()
        self.nb.set_scrollable(True)
        outer.pack_start(self.nb, True, True, 0)
        self.status = Gtk.Label()
        self.status.set_xalign(0)
        self.status.set_margin_start(10)
        self.status.set_margin_end(10)
        self.status.set_margin_top(3)
        self.status.set_margin_bottom(3)
        self.status.set_ellipsize(Pango.EllipsizeMode.END)
        outer.pack_start(self.status, False, False, 0)

        self.v_iso = GameView(self, "iso")
        self.v_ul = GameView(self, "ul")
        self.v_bin = GameView(self, "bin")
        self.add_page(self.build_files_page(), "tab_files")
        self.add_page(self.build_ul_page(), "tab_ul")
        self.add_page(self.build_bin_page(), "tab_bin")
        self.add_page(self.build_art_page(), "tab_art")
        self.add_page(self.build_fmt_page(), "tab_fmt")
        self.add_page(self.build_cfg_page(), "tab_cfg")
        self.add_page(self.build_about_page(), "tab_about")

        last = self.cfg["last_dir"]
        if last and os.path.isdir(last):
            for v in (self.v_iso, self.v_ul, self.v_bin):
                v.dest_entry.set_text(last)
        if last and os.path.isdir(last):
            self.art_entry.set_text(last)
            self.art_scan()
        self.apply_theme()
        self.refresh_devices()
        for v in (self.v_iso, self.v_ul, self.v_bin):
            self.refresh_info(v)

    # ------------------------------------------------------------------ util UI
    def add_page(self, widget, key):
        self.nb.append_page(widget, Gtk.Label(label=tr(key)))
        self._rt.append(lambda w=widget, k=key: self.nb.set_tab_label_text(w, tr(k)))

    def lbl(self, key, xalign=0.0, bold=False):
        w = Gtk.Label()
        w.set_xalign(xalign)

        def upd():
            w.set_text(tr(key))
        upd()
        self._rt.append(upd)
        return w

    def btn(self, key, cb, *args):
        b = Gtk.Button()

        def upd():
            b.set_label(tr(key))
        upd()
        self._rt.append(upd)
        b.connect("clicked", lambda _b: cb(*args))
        return b

    def frame(self, key):
        f = Gtk.Frame()
        lab = Gtk.Label()
        f.set_label_widget(lab)

        def upd():
            lab.set_text(tr(key))
        upd()
        self._rt.append(upd)
        f.set_margin_top(4)
        return f

    def hbox(self, spacing=6):
        return Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)

    def vbox(self, spacing=6):
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)

    def button_flow(self, buttons):
        fb = Gtk.FlowBox()
        fb.set_selection_mode(Gtk.SelectionMode.NONE)
        fb.set_column_spacing(6)
        fb.set_row_spacing(6)
        fb.set_min_children_per_line(1)
        fb.set_max_children_per_line(8)
        fb.set_homogeneous(False)
        for b in buttons:
            fb.insert(b, -1)
        return fb

    def set_status(self, text):
        self.status.set_text(text)

    def msg(self, text, kind=Gtk.MessageType.INFO):
        dlg = Gtk.MessageDialog(transient_for=self, flags=0, message_type=kind,
                                buttons=Gtk.ButtonsType.OK, text=text)
        dlg.set_title(APP_NAME)
        dlg.run()
        dlg.destroy()

    def err(self, text):
        self.set_status(text)
        self.msg(text, Gtk.MessageType.ERROR)

    def confirm(self, text):
        dlg = Gtk.MessageDialog(transient_for=self, flags=0,
                                message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.YES_NO, text=text)
        dlg.set_title(APP_NAME)
        r = dlg.run()
        dlg.destroy()
        return r == Gtk.ResponseType.YES

    def choose(self, title_key, folder=False, multiple=False, patterns=None, name_key=None):
        action = Gtk.FileChooserAction.SELECT_FOLDER if folder else Gtk.FileChooserAction.OPEN
        dlg = Gtk.FileChooserDialog(title=tr(title_key), transient_for=self, action=action)
        dlg.add_button(tr("b_cancel_btn"), Gtk.ResponseType.CANCEL)
        dlg.add_button(tr("b_select_btn" if folder else "b_open_btn"), Gtk.ResponseType.OK)
        dlg.set_select_multiple(multiple)
        last = self.cfg["last_dir"]
        if last and os.path.isdir(last):
            dlg.set_current_folder(last)
        if patterns:
            f = Gtk.FileFilter()
            f.set_name(name_key or "")
            for p in patterns:
                f.add_pattern(p)
            dlg.add_filter(f)
        res = None
        if dlg.run() == Gtk.ResponseType.OK:
            res = dlg.get_filenames() if multiple else dlg.get_filename()
        dlg.destroy()
        return res

    def notify(self, text):
        self.set_status(text)
        if self.cfg["notifications"] and shutil.which("notify-send"):
            try:
                subprocess.Popen(["notify-send", "-a", "PS2MAX", "PS2MAX", text],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass

    def make_columns(self, view, spec):
        """spec: (chave_i18n, coluna, largura, editável, tipo) tipo: text|combo|progress"""
        for key, col, width, editable, kind in spec:
            if kind == "progress":
                rbar = Gtk.CellRendererPixbuf()
                rbar.set_property("xpad", 4)
                rtxt = Gtk.CellRendererText()
                c = Gtk.TreeViewColumn("")
                c.pack_start(rbar, False)
                c.pack_start(rtxt, True)
                c.set_cell_data_func(rbar, self._bar_cell, col)
                c.set_cell_data_func(rtxt, self._bar_text_cell, col)
            elif kind == "combo":
                r = Gtk.CellRendererCombo()
                m = Gtk.ListStore(str)
                m.append(["CD"])
                m.append(["DVD"])
                r.set_property("model", m)
                r.set_property("text-column", 0)
                r.set_property("has-entry", False)
                r.set_property("editable", True)
                r.connect("edited", self.on_cell_edited, view, col)
                c = Gtk.TreeViewColumn("", r, text=col)
            else:
                r = Gtk.CellRendererText()
                r.set_property("ellipsize", Pango.EllipsizeMode.END)
                if editable:
                    r.set_property("editable", True)
                    r.connect("edited", self.on_cell_edited, view, col)
                c = Gtk.TreeViewColumn("", r, text=col)
            c.set_resizable(True)
            c.set_min_width(40)
            c.set_fixed_width(width)
            view.tv.append_column(c)
            self._rt.append(lambda c=c, k=key: c.set_title(tr(k)))

    def list_widget(self, view):
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        sw.set_min_content_height(160)
        sw.add(view.tv)
        return sw

    def info_widget(self, view):
        g = Gtk.Grid()
        g.set_column_spacing(24)
        g.set_row_spacing(2)
        for i, (key, k2) in enumerate((("i_games", "games"), ("i_total", "total"),
                                       ("i_free", "free"), ("i_disk", "disk"))):
            head = self.lbl(key)
            head.set_xalign(0)
            val = Gtk.Label(label="-")
            val.set_xalign(0)
            val.set_selectable(True)
            g.attach(head, i, 0, 1, 1)
            g.attach(val, i, 1, 1, 1)
            view.info[k2] = val
        g.set_hexpand(True)
        g.set_halign(Gtk.Align.FILL)
        for ch in g.get_children():
            ch.set_hexpand(True)
        return g

    def progress_widget(self, view, title_key):
        box = self.vbox(3)
        head = self.hbox(8)
        title = self.lbl(title_key)
        head.pack_start(title, False, False, 0)
        head.pack_start(view.lbl_detail, True, True, 0)
        box.pack_start(head, False, False, 0)
        box.pack_start(view.pb_item, False, False, 0)
        box.pack_start(view.pb_total, False, False, 0)
        return box

    def dest_row(self, view, key):
        row = self.hbox(6)
        row.pack_start(self.lbl("l_dir"), False, False, 0)
        row.pack_start(view.dest_entry, True, True, 0)
        row.pack_start(self.btn(key, self.pick_dest, view), False, False, 0)
        view.dest_entry.connect("changed", lambda _e: self.refresh_info(view))
        return row

    # ------------------------------------------------------------------ páginas
    def build_files_page(self):
        v = self.v_iso
        self.make_columns(v, [
            ("c_status", C_STATUS, 100, False, "text"),
            ("c_id", C_ID, 105, True, "text"),
            ("c_name", C_NAME, 230, True, "text"),
            ("c_ftype", C_FTYPE, 95, False, "text"),
            ("c_media", C_MEDIA, 60, True, "combo"),
            ("c_size", C_SIZE, 90, False, "text"),
            ("c_parts", C_PARTS, 60, False, "text"),
            ("c_progress", C_PROG, 160, False, "progress"),
            ("c_path", C_PATH, 420, False, "text"),
        ])
        page = self.vbox(6)
        page.set_border_width(8)
        page.pack_start(self.list_widget(v), True, True, 0)
        page.pack_start(self.info_widget(v), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_remove", self.remove_selected, v),
            self.btn("b_clear", self.clear_list, v),
            self.btn("b_art_iso", self.art_selected, v),
            self.btn("b_art_all", self.art_all, v),
            self.btn("b_name_iso", self.name_selected_list, v),
            self.btn("b_name_all_iso", self.name_all_list, v),
        ]), False, False, 0)
        page.pack_start(self.progress_widget(v, "p_creating_ul"), False, False, 0)
        page.pack_start(self.dest_row(v, "b_dest"), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_add", self.add_files, v),
            self.btn("b_reset", self.reset_list, v),
            self.btn("b_cancel", self.cancel_job),
            self.btn("b_convert", self.convert_to_ul),
        ]), False, False, 0)
        return page

    def build_ul_page(self):
        v = self.v_ul
        self.make_columns(v, [
            ("c_status", C_STATUS, 100, False, "text"),
            ("c_id", C_ID, 105, False, "text"),
            ("c_name", C_NAME, 240, True, "text"),
            ("c_media", C_MEDIA, 60, True, "combo"),
            ("c_size", C_SIZE, 90, False, "text"),
            ("c_parts", C_PARTS, 60, False, "text"),
            ("c_progress", C_PROG, 160, False, "progress"),
            ("c_path", C_PATH, 420, False, "text"),
        ])
        page = self.vbox(6)
        page.set_border_width(8)
        page.pack_start(self.list_widget(v), True, True, 0)
        page.pack_start(self.info_widget(v), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_del_one", self.ul_delete, False),
            self.btn("b_del_all", self.ul_delete, True),
            self.btn("b_name_game", self.ul_recover_names, False),
            self.btn("b_name_all", self.ul_recover_names, True),
            self.btn("b_art_game", self.art_selected, v),
            self.btn("b_art_all", self.art_all, v),
            self.btn("b_recover_cfg", self.ul_recover_cfg),
            self.btn("b_clear_games", self.clear_list, v),
        ]), False, False, 0)
        page.pack_start(self.progress_widget(v, "p_creating_iso"), False, False, 0)
        page.pack_start(self.dest_row(v, "b_dest"), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_open_cfg", self.ul_open),
            self.btn("b_one_to_iso", self.ul_to_iso, False),
            self.btn("b_all_to_iso", self.ul_to_iso, True),
            self.btn("b_reset", self.reset_list, v),
            self.btn("b_cancel", self.cancel_job),
        ]), False, False, 0)
        return page

    def build_bin_page(self):
        v = self.v_bin
        self.make_columns(v, [
            ("c_status", C_STATUS, 100, False, "text"),
            ("c_id", C_ID, 105, True, "text"),
            ("c_name", C_NAME, 230, True, "text"),
            ("c_ftype", C_FTYPE, 95, False, "text"),
            ("c_media", C_MEDIA, 60, True, "combo"),
            ("c_size", C_SIZE, 90, False, "text"),
            ("c_parts", C_PARTS, 60, False, "text"),
            ("c_progress", C_PROG, 160, False, "progress"),
            ("c_path", C_PATH, 420, False, "text"),
        ])
        page = self.vbox(6)
        page.set_border_width(8)
        page.pack_start(self.list_widget(v), True, True, 0)
        page.pack_start(self.info_widget(v), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_remove", self.remove_selected, v),
            self.btn("b_clear", self.clear_list, v),
            self.btn("b_art_iso", self.art_selected, v),
            self.btn("b_art_all", self.art_all, v),
            self.btn("b_name_iso", self.name_selected_list, v),
            self.btn("b_name_all_iso", self.name_all_list, v),
        ]), False, False, 0)
        page.pack_start(self.progress_widget(v, "p_creating_iso"), False, False, 0)
        page.pack_start(self.dest_row(v, "b_dest"), False, False, 0)
        page.pack_start(self.button_flow([
            self.btn("b_add", self.add_files, v),
            self.btn("b_reset", self.reset_list, v),
            self.btn("b_cancel", self.cancel_job),
            self.btn("b_all_to_iso", self.convert_bin_to_iso),
        ]), False, False, 0)
        return page

    # ------------------------------------------------------------------ Capas / ART (estilo OPL Manager)
    def build_art_page(self):
        self.art_by_id, self.art_manual, self.art_cur = {}, set(), None
        self.art_slots = {}
        page = self.vbox(6)
        page.set_border_width(8)
        # --- pasta do disco
        row = self.hbox(6)
        row.pack_start(self.lbl("l_art"), False, False, 0)
        self.art_entry = Gtk.Entry()
        self.art_entry.connect("activate", lambda _e: self.art_scan())
        row.pack_start(self.art_entry, True, True, 0)
        row.pack_start(self.btn("b_art_folder", self.art_pick_folder), False, False, 0)
        row.pack_start(self.btn("b_art_reload", self.art_scan), False, False, 0)
        page.pack_start(row, False, False, 0)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        # --- esquerda: lista de jogos
        left = self.vbox(6)
        left.set_size_request(400, -1)
        self.art_search = Gtk.SearchEntry()
        self.art_search.connect("search-changed", lambda _e: self.art_gfilter.refilter())
        self._rt.append(lambda: self.art_search.set_placeholder_text(tr("art_search")))
        self.art_search.set_placeholder_text(tr("art_search"))
        left.pack_start(self.art_search, False, False, 0)
        self.art_games = Gtk.ListStore(str, str, str, str)       # id, nome, origem, artes
        self.art_gfilter = self.art_games.filter_new()
        self.art_gfilter.set_visible_func(self.art_game_visible)
        self.art_tv = Gtk.TreeView(model=self.art_gfilter)
        self.art_tv.set_grid_lines(Gtk.TreeViewGridLines.BOTH)
        for key, col, width in (("c_id", 0, 105), ("c_name", 1, 190), ("c_src", 2, 55),
                                ("c_art", 3, 120)):
            r = Gtk.CellRendererText()
            r.set_property("ellipsize", Pango.EllipsizeMode.END)
            c = Gtk.TreeViewColumn("", r, text=col)
            c.set_resizable(True)
            c.set_fixed_width(width)
            c.set_sort_column_id(col)
            self.art_tv.append_column(c)
            self._rt.append(lambda c=c, k=key: c.set_title(tr(k)))
        self.art_tv.get_selection().connect("changed", self.on_art_game_selected)
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        sw.add(self.art_tv)
        left.pack_start(sw, True, True, 0)
        self.art_count = Gtk.Label(label="")
        self.art_count.set_xalign(0)
        left.pack_start(self.art_count, False, False, 0)
        paned.pack1(left, False, False)

        # --- direita: slots de arte do jogo selecionado
        right = self.vbox(8)
        right.set_border_width(4)
        self.art_title = Gtk.Label()
        self.art_title.set_xalign(0)
        self.art_title.set_line_wrap(True)
        right.pack_start(self.art_title, False, False, 0)
        grid = Gtk.Grid()
        grid.set_column_spacing(10)
        grid.set_row_spacing(10)
        grid.set_column_homogeneous(True)
        for i, kind in enumerate(core.ART_KINDS):
            box = self.vbox(3)
            lab = Gtk.Label()
            self._rt.append(lambda l=lab, k=kind: l.set_text("%s - %s" % (k, tr("artk_" + k))))
            lab.set_text("%s - %s" % (kind, tr("artk_" + kind)))
            img = Gtk.Image()
            b = Gtk.Button()
            b.add(img)
            b.connect("clicked", lambda _b, k=kind: self.art_slot_replace(k))
            ctl = self.hbox(4)
            ctl.pack_start(self.btn("art_slot_dl", self.art_slot_download, kind), True, True, 0)
            ctl.pack_start(self.btn("art_slot_rm", self.art_slot_remove, kind), True, True, 0)
            info = Gtk.Label(label="-")
            box.pack_start(lab, False, False, 0)
            box.pack_start(b, False, False, 0)
            box.pack_start(info, False, False, 0)
            box.pack_start(ctl, False, False, 0)
            grid.attach(box, i % 4, i // 4, 1, 1)
            self.art_slots[kind] = {"img": img, "btn": b, "info": info}
        rsw = Gtk.ScrolledWindow()
        rsw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        inner = self.vbox(8)
        inner.pack_start(grid, False, False, 0)
        rsw.add(inner)
        right.pack_start(rsw, True, True, 0)
        zr = self.hbox(8)
        zr.pack_start(self.lbl("art_zoom"), False, False, 0)
        self.art_zoom = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 60, 200, 10)
        self.art_zoom.set_draw_value(False)
        self.art_zoom.set_value(100)
        self.art_zoom.set_size_request(200, -1)
        self.art_zoom.connect("value-changed", self.on_art_zoom)
        zr.pack_start(self.art_zoom, False, False, 0)
        self.art_resize = Gtk.CheckButton()
        self.art_resize.set_active(True)
        self._rt.append(lambda: self.art_resize.set_label(tr("art_resize")))
        self.art_resize.set_label(tr("art_resize"))
        zr.pack_start(self.art_resize, False, False, 12)
        right.pack_start(zr, False, False, 0)
        paned.pack2(right, True, False)
        page.pack_start(paned, True, True, 0)

        page.pack_start(self.button_flow([
            self.btn("b_art_all_kinds", self.art_download_all_kinds),
            self.btn("b_art_missing", self.art_missing),
            self.btn("b_art_addid", self.art_add_id),
            self.btn("b_art_fix", self.art_fix),
        ]), False, False, 0)
        self.art_pb = Gtk.ProgressBar()
        self.art_pb.set_show_text(True)
        page.pack_start(self.art_pb, False, False, 0)
        self._zoom_src = 0
        self.art_show_game()
        return page

    # ---- dados
    def art_root(self):
        f = self.art_entry.get_text().strip()
        if not f:
            return ""
        f = os.path.abspath(f)
        return os.path.dirname(f) if os.path.basename(f).lower() == "art" else f

    def art_dir(self):
        r = self.art_root()
        return core.art_dir_of(r) if r else ""

    def art_pick_folder(self):
        d = self.choose("b_art_folder", folder=True)
        if d:
            self.art_entry.set_text(d)
            self.cfg["last_dir"] = d
            self.cfg.save()
            self.art_scan()

    def art_summary(self, sid):
        kinds = self.art_by_id.get(sid, {})
        have = [k for k in core.ART_KINDS if k in kinds]
        return "%d/%d  %s" % (len(have), len(core.ART_KINDS), " ".join(have))

    def art_scan(self):
        """Varre o disco: ul.cfg, DVD/, CD/ e a pasta ART; soma jogos das outras listas."""
        root = self.art_root()
        keep = self.art_cur
        games = {}
        if root and os.path.isdir(root):
            for g in core.scan_games(root, self.db):
                games[g["id"]] = g
        for r in list(self.v_iso.store) + list(self.v_bin.store):
            sid = (r[C_ID] or "").upper()
            if core.is_startup(sid) and sid not in games:
                games[sid] = {"id": sid, "name": r[C_NAME], "source": "Lista"}
        for e in self.ul_entries:
            games.setdefault(e.startup, {"id": e.startup, "name": e.name, "source": "UL"})
        for sid in self.art_manual:
            games.setdefault(sid, {"id": sid, "name": self.db.name_for_startup(sid) or "",
                                   "source": "ID"})
        self.art_refresh_files(rebuild_store=False)
        self.art_games.clear()
        for g in sorted(games.values(), key=lambda x: (x["name"] or x["id"]).lower()):
            self.art_games.append([g["id"], g["name"], g["source"], self.art_summary(g["id"])])
        self.art_count.set_text(tr("m_art_games", n=len(games)))
        self.art_cur = None
        if keep:
            for i, row in enumerate(self.art_gfilter):
                if row[0] == keep:
                    self.art_tv.get_selection().select_path(Gtk.TreePath.new_from_indices([i]))
                    break
        self.art_show_game()

    def art_refresh_files(self, rebuild_store=True):
        d = self.art_dir()
        items = core.list_art(d, names=False) if d and os.path.isdir(d) else []
        self.art_by_id = core.art_by_game(items)
        if rebuild_store:
            for row in self.art_games:
                row[3] = self.art_summary(row[0])
        self.art_show_game()

    def art_game_visible(self, model, it, _data=None):
        q = self.art_search.get_text().strip().lower()
        if not q:
            return True
        row = model[it]
        return q in (row[0] or "").lower() or q in (row[1] or "").lower()

    def on_art_game_selected(self, sel):
        model, it = sel.get_selected()
        self.art_cur = model[it][0] if it is not None else None
        self.art_show_game()

    # ---- slots
    def art_slot_size(self):
        w = int(self.art_zoom.get_value())
        return w, int(w * 1.3)

    def on_art_zoom(self, _scale):
        if self._zoom_src:
            GLib.source_remove(self._zoom_src)
        self._zoom_src = GLib.timeout_add(150, self._apply_zoom)

    def _apply_zoom(self):
        self._zoom_src = 0
        self.art_show_game()
        return False

    def art_show_game(self):
        sid = self.art_cur
        w, h = self.art_slot_size()
        if not sid:
            self.art_title.set_text(tr("art_no_game"))
        else:
            name = self.db.name_for_startup(sid) or ""
            for row in self.art_games:
                if row[0] == sid and row[1]:
                    name = row[1]
                    break
            self.art_title.set_text("%s  -  %s" % (sid, name))
        files = self.art_by_id.get(sid, {}) if sid else {}
        for kind, slot in self.art_slots.items():
            slot["btn"].set_size_request(w + 12, h + 12)
            slot["btn"].set_sensitive(bool(sid))
            path = files.get(kind)
            slot["info"].set_text("-")
            if path:
                info = core.art_info(path)
                probs = core.art_problems(info, kind, self.cfg["art_format"])
                if info:
                    fmt = ("PNG-8" if info["indexed"] else "PNG") if info["format"] == "PNG" \
                        else "JPG"
                    slot["info"].set_text("%dx%d %s%s" % (info["width"], info["height"], fmt,
                                                          "  ⚠" if probs else ""))
                tip = os.path.basename(path) + "\n" + (
                    tr("art_tip_bad", probs=", ".join(tr("art_prob_" + x) for x in probs))
                    if probs else tr("art_tip_ok"))
                try:
                    slot["img"].set_from_pixbuf(
                        GdkPixbuf.Pixbuf.new_from_file_at_scale(path, w, h, True))
                    slot["btn"].set_tooltip_text(tip)
                    continue
                except GLib.Error:
                    pass
            slot["img"].set_from_icon_name("insert-image-symbolic", Gtk.IconSize.DIALOG)
            slot["btn"].set_tooltip_text(None)

    def art_need_game(self):
        if not self.art_cur:
            self.err(tr("art_no_game"))
            return False
        if not self.art_dir():
            self.err(tr("e_art_folder"))
            return False
        return True

    def art_slot_replace(self, kind):
        if self.art_need_game():
            self._art_import(self.art_cur, kind)

    def art_slot_download(self, kind):
        if self.art_need_game():
            self._art_job(self.art_dir(), [(self.art_cur, kind)])

    def art_slot_remove(self, kind):
        if not self.art_need_game():
            return
        path = self.art_by_id.get(self.art_cur, {}).get(kind)
        if not path:
            return
        fn = os.path.basename(path)
        if not self.confirm(tr("d_art_remove", file=fn)):
            return
        try:
            os.remove(path)
        except OSError as e:
            return self.err(str(e))
        self.set_status(tr("m_art_removed", file=fn))
        self.art_refresh_files()

    def art_download_all_kinds(self):
        if self.art_need_game():
            self._art_job(self.art_dir(), [(self.art_cur, k) for k in core.ART_KINDS])

    def art_add_id(self):
        dlg = Gtk.Dialog(title=tr("b_art_addid"), transient_for=self)
        dlg.add_button(tr("b_cancel_btn"), Gtk.ResponseType.CANCEL)
        dlg.add_button(tr("b_open_btn"), Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)
        box.pack_start(Gtk.Label(label=tr("art_pick_id"), xalign=0), False, False, 0)
        ent = Gtk.Entry()
        ent.set_activates_default(True)
        box.pack_start(ent, False, False, 0)
        name = Gtk.Label(xalign=0)
        box.pack_start(name, False, False, 0)
        ent.connect("changed", lambda e: name.set_text(
            self.db.name_for_startup(e.get_text().strip().upper()) or ""))
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.show_all()
        sid = ent.get_text().strip().upper() if dlg.run() == Gtk.ResponseType.OK else None
        dlg.destroy()
        if sid is None:
            return
        if not core.is_startup(sid):
            return self.err(tr("e_id_invalid"))
        self.art_manual.add(sid)
        self.art_cur = sid
        self.art_scan()

    def art_missing(self):
        if not self.art_dir():
            return self.err(tr("e_art_folder"))
        ids = [r[0] for r in self.art_games]
        if not ids:
            return self.err(tr("e_art_ids"))
        missing = core.ids_missing_art(ids, self.art_dir(), "COV")
        if not missing:
            return self.msg(tr("m_art_missing_none"))
        self._art_job(self.art_dir(), [(i, "COV") for i in missing])

    # ---- importar imagem
    def art_opts(self):
        """Lido na thread principal: (ajustar ao tamanho do OPL, formato de saída)."""
        return self.art_resize.get_active(), self.cfg["art_format"]

    @staticmethod
    def pix_to_art(pix, kind, resize, fmt):
        """Pixbuf -> (bytes, extensão): tamanho padrão do OPL (cover + corte) e PNG-8 ou JPG."""
        size = core.ART_SIZES.get(kind)
        if kind == "LAB" and pix.get_width() > pix.get_height():      # lombada tem que ser vertical
            pix = pix.rotate_simple(GdkPixbuf.PixbufRotation.CLOCKWISE)
        if resize and size and (pix.get_width(), pix.get_height()) != size:
            tw, th = size
            f = max(tw / float(pix.get_width()), th / float(pix.get_height()))
            sw_ = max(tw, int(round(pix.get_width() * f)))
            sh_ = max(th, int(round(pix.get_height() * f)))
            pix = pix.scale_simple(sw_, sh_, GdkPixbuf.InterpType.BILINEAR)
            pix = pix.new_subpixbuf((sw_ - tw) // 2, (sh_ - th) // 2, tw, th).copy()
        if fmt == "jpg":
            if pix.get_has_alpha():
                pix = pix.composite_color_simple(pix.get_width(), pix.get_height(),
                                                 GdkPixbuf.InterpType.BILINEAR, 255, 1,
                                                 0xFFFFFFFF, 0xFFFFFFFF)
            ok, data = pix.save_to_bufferv("jpeg", ["quality"], ["92"])
            if not ok:
                raise core.OPLError("e_art_img")
            return bytes(data), "jpg"
        return core.encode_png8(pix.get_width(), pix.get_height(), pix.get_pixels(),
                                pix.get_n_channels(), pix.get_rowstride()), "png"

    def art_processor(self):
        """Função (bytes, tipo, ext) -> (bytes, ext) para usar nas threads de download."""
        resize, fmt = self.art_opts()

        def proc(data, kind, _ext):
            loader = GdkPixbuf.PixbufLoader()
            loader.write(data)
            loader.close()
            return OPLUtilWindow.pix_to_art(loader.get_pixbuf(), kind, resize, fmt)
        return proc

    def art_image_bytes(self, img_path, kind):
        """Lê qualquer imagem do disco e devolve (bytes, ext) no padrão do OPL."""
        try:
            pix = GdkPixbuf.Pixbuf.new_from_file(img_path)
        except GLib.Error:
            raise core.OPLError("e_art_img")
        resize, fmt = self.art_opts()
        return self.pix_to_art(pix, kind, resize, fmt)

    def _art_import(self, sid, kind):
        folder = self.art_dir()
        if not folder:
            return self.err(tr("e_art_folder"))
        img = self.choose("art_pick_img", patterns=["*.[jJ][pP][gG]", "*.[jJ][pP][eE][gG]",
                                                    "*.[pP][nN][gG]", "*.[bB][mM][pP]",
                                                    "*.[wW][eE][bB][pP]"], name_key="Images")
        if not img:
            return
        try:
            data, ext = self.art_image_bytes(img, kind)
            dst = core.save_art(folder, sid, kind, data, ext)
        except core.OPLError as e:
            return self.err(tr(e.key, **e.kw))
        self.set_status(tr("m_art_saved", file=os.path.basename(dst)))
        self.art_refresh_files()

    # ---- verificar / corrigir artes fora do padrão (como o "ART Manager" do OPL Manager)
    def art_fix(self):
        folder = self.art_dir()
        if not folder or not os.path.isdir(folder):
            return self.err(tr("e_art_folder"))
        if self.busy:
            return self.err(tr("e_busy"))
        resize, fmt = self.art_opts()
        bad, kinds = [], set()
        for d in core.list_art(folder, names=False):
            probs = core.art_problems(core.art_info(d["path"]), d["kind"], fmt)
            if probs:
                bad.append(d)
                kinds.update(probs)
        if not bad:
            return self.msg(tr("m_art_fix_none"))
        label = tr("artfmt_png8") if fmt == "png8" else "JPG"
        if not self.confirm(tr("d_art_fix", n=len(bad),
                               probs=", ".join(tr("art_prob_" + k) for k in sorted(kinds)),
                               fmt=label)):
            return
        self.busy = True

        def ui(fn, *a):
            GLib.idle_add(fn, *a)

        def thread():
            ok = fail = 0
            for n, d in enumerate(bad):
                ui(self._art_fix_progress, n, len(bad), d["id"])
                try:
                    pix = GdkPixbuf.Pixbuf.new_from_file(d["path"])
                    data, ext = self.pix_to_art(pix, d["kind"], resize, fmt)
                    core.save_art(folder, d["id"], d["kind"], data, ext)
                    ok += 1
                except (GLib.Error, core.OPLError, OSError):
                    fail += 1
            ui(self._art_fix_done, ok, fail)
        threading.Thread(target=thread, daemon=True).start()

    def _art_fix_progress(self, n, total, sid):
        self.art_pb.set_fraction(n / float(max(1, total)))
        self.art_pb.set_text(tr("m_art_fix_prog", n=n + 1, t=total, id=sid))

    def _art_fix_done(self, ok, bad):
        self.busy = False
        self.art_pb.set_fraction(1.0)
        self.art_pb.set_text(tr("m_art_fixed", ok=ok, bad=bad))
        self.notify(tr("m_art_fixed", ok=ok, bad=bad))
        self.art_refresh_files()

    # ---- baixar
    def _art_job(self, folder, pairs):
        if self.busy:
            return self.err(tr("e_busy"))
        self.busy = True
        os.makedirs(folder, exist_ok=True)
        proc = self.art_processor()

        def ui(fn, *a):
            GLib.idle_add(fn, *a)

        def thread():
            ok = bad = 0
            for n, (sid, kind) in enumerate(pairs):
                ui(self._art_progress, n, len(pairs), sid)
                try:
                    core.download_art(sid, folder, kinds=(kind,), process=proc)
                    ok += 1
                except core.OPLError:
                    bad += 1
            ui(self._art_done, ok, bad)
        threading.Thread(target=thread, daemon=True).start()

    def _art_progress(self, n, total, sid):
        self.art_pb.set_fraction(n / float(max(1, total)))
        self.art_pb.set_text(tr("m_art_dl", n=n + 1, t=total, id=sid))

    def _art_done(self, ok, bad):
        self.busy = False
        self.art_pb.set_fraction(1.0)
        self.art_pb.set_text(tr("m_art_done", ok=ok, bad=bad))
        self.notify(tr("m_art_done", ok=ok, bad=bad))
        self.art_refresh_files()

    # ---- Formatar em FAT32
    def build_fmt_page(self):
        page = self.hbox(10)
        page.set_border_width(8)
        left = self.frame("f_options")
        lb = self.vbox(6)
        lb.set_border_width(10)
        left.add(lb)
        lb.pack_start(self.lbl("f_device"), False, False, 0)
        self.cb_dev = Gtk.ComboBoxText()
        self.cb_dev.connect("changed", self.on_dev_changed)
        lb.pack_start(self.cb_dev, False, False, 0)
        lb.pack_start(self.lbl("f_cluster"), False, False, 0)
        self.cb_cluster = Gtk.ComboBoxText()
        for label, _spc in core.CLUSTER_SIZES:
            self.cb_cluster.append_text(label)
        self.cb_cluster.set_active(5)
        lb.pack_start(self.cb_cluster, False, False, 0)
        lb.pack_start(self.lbl("f_scheme"), False, False, 0)
        cb_scheme = Gtk.ComboBoxText()
        cb_scheme.append_text("MBR")
        cb_scheme.set_active(0)
        lb.pack_start(cb_scheme, False, False, 0)
        lb.pack_start(self.lbl("f_pstyle"), False, False, 0)
        self.cb_pstyle = Gtk.ComboBoxText()
        for label, _t in core.PARTITION_STYLES:
            self.cb_pstyle.append_text(label)
        self.cb_pstyle.set_active(1)
        lb.pack_start(self.cb_pstyle, False, False, 0)
        lb.pack_start(self.lbl("f_label"), False, False, 0)
        self.ent_label = Gtk.Entry()
        self.ent_label.set_text("OPL")
        self.ent_label.set_max_length(11)
        lb.pack_start(self.ent_label, False, False, 0)
        self.lbl_fs = Gtk.Label(xalign=0)
        self.lbl_cap = Gtk.Label(xalign=0)
        info = Gtk.Grid()
        info.set_column_spacing(10)
        info.attach(self.lbl("f_fs"), 0, 0, 1, 1)
        info.attach(self.lbl_fs, 1, 0, 1, 1)
        info.attach(self.lbl("f_capacity"), 0, 1, 1, 1)
        info.attach(self.lbl_cap, 1, 1, 1, 1)
        lb.pack_start(info, False, False, 4)
        note = self.lbl("f_note")
        note.set_line_wrap(True)
        note.set_max_width_chars(34)
        lb.pack_start(note, False, False, 0)
        lb.pack_start(self.btn("f_refresh", self.refresh_devices), False, False, 0)
        lb.pack_start(self.btn("f_clearlog", self.clear_fmt_log), False, False, 0)
        self.btn_format = self.btn("f_format", self.do_format)
        lb.pack_start(self.btn_format, False, False, 0)
        page.pack_start(left, False, False, 0)

        right = self.frame("f_log")
        self.fmt_log = Gtk.TextView()
        self.fmt_log.set_editable(False)
        self.fmt_log.set_monospace(True)
        self.fmt_log.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        sw = Gtk.ScrolledWindow()
        sw.add(self.fmt_log)
        sw.set_border_width(8)
        right.add(sw)
        page.pack_start(right, True, True, 0)
        return page

    # ---- Configurações
    def build_cfg_page(self):
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        page = self.vbox(8)
        page.set_border_width(10)
        sw.add(page)

        # ---- Cores (novo)
        fr = self.frame("g_colors")
        box = self.vbox(8)
        box.set_border_width(10)
        fr.add(box)
        row = self.hbox(8)
        row.pack_start(self.lbl("g_style"), False, False, 0)
        self.cb_preset = Gtk.ComboBoxText()
        self.cb_preset.connect("changed", self.on_preset_changed)
        row.pack_start(self.cb_preset, False, False, 0)
        self._rt.append(self.fill_presets)
        self.fill_presets()
        row.pack_start(self.btn("b_reset_colors", self.reset_colors), False, False, 0)
        box.pack_start(row, False, False, 0)
        grid = Gtk.Grid()
        grid.set_column_spacing(12)
        grid.set_row_spacing(8)
        self.color_btns = {}
        for i, key in enumerate(theme.COLOR_KEYS):
            lab = self.lbl(COLOR_LABELS[key])
            cb = Gtk.ColorButton()
            cb.set_use_alpha(False)
            cb.connect("color-set", self.on_color_set, key)
            self._rt.append(lambda c=cb: c.set_title(tr("col_pick")))
            grid.attach(lab, (i % 2) * 2, i // 2, 1, 1)
            grid.attach(cb, (i % 2) * 2 + 1, i // 2, 1, 1)
            lab.set_hexpand(True)
            self.color_btns[key] = cb
        box.pack_start(grid, False, False, 0)
        page.pack_start(fr, False, False, 0)

        # ---- Idioma
        fr = self.frame("g_lang")
        box = self.hbox(20)
        box.set_border_width(10)
        fr.add(box)
        self.rb_pt = Gtk.RadioButton.new_with_label(None, "Português (Brasileiro)")
        self.rb_en = Gtk.RadioButton.new_with_label_from_widget(self.rb_pt,
                                                                "English (United States)")
        (self.rb_en if get_lang() == "en" else self.rb_pt).set_active(True)
        self.rb_pt.connect("toggled", self.on_lang_toggled, "pt")
        self.rb_en.connect("toggled", self.on_lang_toggled, "en")
        box.pack_start(self.rb_pt, False, False, 0)
        box.pack_start(self.rb_en, False, False, 0)
        page.pack_start(fr, False, False, 0)

        # ---- Configurações (switches)
        fr = self.frame("g_opts")
        grid = Gtk.Grid()
        grid.set_border_width(10)
        grid.set_column_spacing(12)
        grid.set_row_spacing(8)
        fr.add(grid)
        for i, (key, cfgkey) in enumerate((("o_notif", "notifications"), ("o_art", "auto_art"),
                                           ("o_bin", "bin_to_iso"), ("o_limit32", "limit32"))):
            sw_ = Gtk.Switch()
            sw_.set_active(bool(self.cfg[cfgkey]))
            sw_.set_halign(Gtk.Align.START)
            sw_.set_valign(Gtk.Align.CENTER)
            sw_.connect("notify::active", self.on_switch, cfgkey)
            grid.attach(sw_, 0, i, 1, 1)
            grid.attach(self.lbl(key), 1, i, 1, 1)
        page.pack_start(fr, False, False, 0)

        # ---- Formato das artes
        fr = self.frame("g_artfmt")
        row = self.hbox(10)
        row.set_border_width(10)
        fr.add(row)
        row.pack_start(self.lbl("o_artfmt"), False, False, 0)
        self.cb_artfmt = Gtk.ComboBoxText()
        self.cb_artfmt.connect("changed", self.on_artfmt)
        self._rt.append(self.fill_artfmt)
        self.fill_artfmt()
        row.pack_start(self.cb_artfmt, False, False, 0)
        page.pack_start(fr, False, False, 0)

        # ---- Tamanho das listas
        fr = self.frame("g_limit")
        row = self.hbox(10)
        row.set_border_width(10)
        fr.add(row)
        row.pack_start(self.lbl("o_list"), False, False, 0)
        self.sp_limit = Gtk.SpinButton.new_with_range(1, 2000000, 100)
        self.sp_limit.set_value(self.cfg["list_limit"])
        row.pack_start(self.sp_limit, False, False, 0)
        row.pack_start(self.btn("o_apply", self.apply_limit), False, False, 0)
        page.pack_start(fr, False, False, 0)

        # ---- Desempenho
        fr = self.frame("g_perf")
        row = self.hbox(10)
        row.set_border_width(10)
        fr.add(row)
        row.pack_start(self.lbl("o_buf"), False, False, 0)
        self.sp_buf = Gtk.SpinButton.new_with_range(1, 1024, 1)
        self.sp_buf.set_value(self.cfg["buffer_mib"])
        self.sp_buf.connect("value-changed", self.on_buf_changed)
        row.pack_start(self.sp_buf, False, False, 0)
        row.pack_start(self.btn("o_buf_test", self.test_buf), False, False, 0)
        page.pack_start(fr, False, False, 0)

        # ---- Restaurar
        fr = self.frame("g_restore")
        row = self.hbox(10)
        row.set_border_width(10)
        fr.add(row)
        row.pack_start(self.btn("o_restore", self.restore_defaults), False, False, 0)
        page.pack_start(fr, False, False, 0)
        return sw

    # ---- Sobre
    def build_about_page(self):
        page = self.vbox(6)
        page.set_border_width(8)
        tv = Gtk.TextView()
        tv.set_editable(False)
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.set_left_margin(8)
        tv.set_right_margin(8)
        buf = tv.get_buffer()
        self._rt.append(lambda: buf.set_text(tr("a_text")))
        buf.set_text(tr("a_text"))
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(150)
        sw.add(tv)
        page.pack_start(sw, False, False, 0)
        inner = Gtk.Notebook()
        for key, fname in (("a_license", "license_notice.txt"),
                           ("a_log_en", "changelog_en.txt"),
                           ("a_log_pt", "changelog_pt.txt")):
            t = Gtk.TextView()
            t.set_editable(False)
            t.set_monospace(True)
            t.set_wrap_mode(Gtk.WrapMode.WORD)
            try:
                with open(os.path.join(core.DATA_DIR, fname), encoding="utf-8") as f:
                    t.get_buffer().set_text(f.read())
            except OSError:
                pass
            s = Gtk.ScrolledWindow()
            s.add(t)
            inner.append_page(s, Gtk.Label(label=tr(key)))
            self._rt.append(lambda w=s, k=key: inner.set_tab_label_text(w, tr(k)))
        page.pack_start(inner, True, True, 0)
        return page

    # ------------------------------------------------------------------ barra de progresso da tabela
    BAR_W, BAR_H = 90, 12

    def bar_pixbuf(self, pct):
        """Barra de progresso desenhada com as cores do tema (não depende do CSS do GTK)."""
        pct = max(0, min(100, int(pct)))
        pix = self._bars.get(pct)
        if pix is None:
            border, trough, fill = (theme.hex_to_rgb(c) for c in
                                    theme.progress_colors(self.current_colors()))
            w, h = self.BAR_W, self.BAR_H
            fillw = int(round((w - 2) * pct / 100.0))
            row_edge = bytes(border) * w
            row_mid = bytes(border) + bytes(fill) * fillw + bytes(trough) * (w - 2 - fillw) \
                + bytes(border)
            data = row_edge + row_mid * (h - 2) + row_edge
            pix = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(data), GdkPixbuf.Colorspace.RGB,
                                                  False, 8, w, h, w * 3)
            self._bars[pct] = pix
        return pix

    def _bar_cell(self, _col, cell, model, it, colno):
        cell.set_property("pixbuf", self.bar_pixbuf(model[it][colno]))

    def _bar_text_cell(self, _col, cell, model, it, colno):
        cell.set_property("text", "%d%%" % model[it][colno])

    # ------------------------------------------------------------------ tema / idioma / config
    def fill_presets(self):
        self._updating = True
        cur = self.cb_preset.get_active()
        self.cb_preset.remove_all()
        for name in theme.PRESET_ORDER:
            self.cb_preset.append_text(tr("preset_" + name))
        self.cb_preset.append_text(tr("preset_custom"))
        if cur >= 0:
            self.cb_preset.set_active(cur)
        self._updating = False

    def current_colors(self):
        t = self.cfg["theme"]
        return theme.resolve(t["preset"], t["colors"])

    def apply_theme(self):
        self._bars = {}
        for v in (self.v_iso, self.v_ul, self.v_bin):
            v.tv.queue_draw()
        base = self.current_colors()
        try:
            self.css.load_from_data(theme.build_css(base).encode("utf-8"))
        except GLib.Error as e:
            self.set_status("CSS: %s" % e.message)
        settings = Gtk.Settings.get_default()
        if settings is not None:
            settings.set_property("gtk-application-prefer-dark-theme", theme.is_dark(base["bg"]))
        self._updating = True
        for key, btn in self.color_btns.items():
            btn.set_rgba(hex_to_rgba(base[key]))
        name = theme.detect_preset(base)
        idx = (theme.PRESET_ORDER.index(name) if name in theme.PRESET_ORDER
               else len(theme.PRESET_ORDER))
        self.cb_preset.set_active(idx)
        self._updating = False

    def on_preset_changed(self, combo):
        if self._updating:
            return
        i = combo.get_active()
        if i < 0 or i >= len(theme.PRESET_ORDER):      # "Personalizado": mantém as cores atuais
            return
        self.cfg["theme"] = {"preset": theme.PRESET_ORDER[i], "colors": {}}
        self.cfg.save()
        self.apply_theme()

    def on_color_set(self, btn, key):
        if self._updating:
            return
        t = self.cfg["theme"]
        colors = dict(t["colors"])
        colors[key] = rgba_to_hex(btn.get_rgba())
        self.cfg["theme"] = {"preset": t["preset"], "colors": colors}
        self.cfg.save()
        self.apply_theme()

    def reset_colors(self):
        t = self.cfg["theme"]
        preset = t["preset"] if t["preset"] in theme.PRESETS else "default"
        self.cfg["theme"] = {"preset": preset, "colors": {}}
        self.cfg.save()
        self.apply_theme()

    def on_lang_toggled(self, rb, lang):
        if self._updating or not rb.get_active():
            return
        self.apply_language(lang)

    def apply_language(self, lang):
        self.cfg["language"] = lang
        self.cfg.save()
        set_lang(lang)
        for fn in self._rt:
            fn()
        for v in (self.v_iso, self.v_ul, self.v_bin):
            if not self.busy:
                v.reset_progress()
            for row in v.store:
                self.retranslate_row(row)

    def retranslate_row(self, row):
        st = row[C_STATUS]
        for key in ("s_ready", "s_working", "s_done", "s_error", "s_cancelled"):
            for idx in (0, 1):
                if st.startswith(S[key][idx]):
                    row[C_STATUS] = tr(key) + st[len(S[key][idx]):]
                    return

    def fill_artfmt(self):
        self._updating = True
        self.cb_artfmt.remove_all()
        self.cb_artfmt.append_text(tr("artfmt_png8"))
        self.cb_artfmt.append_text(tr("artfmt_jpg"))
        self.cb_artfmt.set_active(1 if self.cfg["art_format"] == "jpg" else 0)
        self._updating = False

    def on_artfmt(self, combo):
        if self._updating:
            return
        self.cfg["art_format"] = "jpg" if combo.get_active() == 1 else "png8"
        self.cfg.save()
        if hasattr(self, "art_slots"):
            self.art_show_game()

    def on_switch(self, sw, _pspec, key):
        self.cfg[key] = bool(sw.get_active())
        self.cfg.save()

    def apply_limit(self):
        n = self.sp_limit.get_value_as_int()
        if not self.confirm(tr("m_limit_applied", n=n)):
            return
        self.cfg["list_limit"] = n
        self.cfg.save()
        self.set_status(tr("m_limit_applied", n=n))

    def on_buf_changed(self, sp):
        self.cfg["buffer_mib"] = sp.get_value_as_int()
        self.cfg.save()

    def test_buf(self):
        mb = self.sp_buf.get_value_as_int()
        if core.test_buffer(mb * 1024 * 1024):
            self.msg(tr("m_buf_ok", mb=mb))
        else:
            self.msg(tr("m_buf_bad", mb=mb), Gtk.MessageType.WARNING)

    def restore_defaults(self):
        if not self.confirm(tr("d_restore")):
            return
        self.cfg.reset()
        set_lang(self.cfg["language"])
        self._updating = True
        self.rb_pt.set_active(True)
        self._updating = False
        self.sp_limit.set_value(self.cfg["list_limit"])
        self.sp_buf.set_value(self.cfg["buffer_mib"])
        self.apply_language("pt")
        self.apply_theme()
        self.set_status(tr("m_restored"))
        self.msg(tr("m_restored"))

    def bufsize(self):
        return max(1, int(self.cfg["buffer_mib"])) * 1024 * 1024

    # ------------------------------------------------------------------ helpers de lista
    def dest_of(self, view):
        d = view.dest_entry.get_text().strip()
        if view.kind == "ul" and not d and self.ul_folder:
            d = self.ul_folder
        return d

    def pick_dest(self, view):
        d = self.choose("b_dest", folder=True)
        if d:
            view.dest_entry.set_text(d)
            self.cfg["last_dir"] = d
            self.cfg.save()

    def refresh_info(self, view):
        view.info["games"].set_text(str(view.count()))
        total = sum(r[C_BYTES] for r in view.store)
        view.info["total"].set_text(core.fmt_size(total))
        d = self.dest_of(view)
        if d and os.path.isdir(d):
            tot, free = core.disk_info(d)
            view.info["free"].set_text(core.fmt_size(free))
            view.info["disk"].set_text(core.fmt_size(tot))
        else:
            view.info["free"].set_text("-")
            view.info["disk"].set_text("-")

    def _row_set(self, ref, updates):
        if ref is None or not ref.valid():
            return
        path = ref.get_path()
        if path is None:
            return
        model = ref.get_model()
        r = model[path]
        for col, val in updates.items():
            r[col] = val

    def add_row(self, view, status, gid, name, ftype, media, size, parts, path, obj=None):
        return view.store.append([status, gid, name, ftype, core.media_name(media),
                                  core.fmt_size(size), str(parts), 0, path, size, obj])

    def clamp_name(self, name):
        n = core.ascii_name(name)
        if self.cfg["limit32"]:
            n = n[:core.NAME_MAX].rstrip()
        return n

    def check_limit(self, view):
        if view.count() >= self.cfg["list_limit"]:
            self.err(tr("e_list_limit", n=self.cfg["list_limit"]))
            return False
        return True

    def add_files(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        if view.kind == "bin":
            files = self.choose("b_add", multiple=True, patterns=["*.[bB][iI][nN]"],
                                name_key="BIN")
        else:
            files = self.choose("b_add", multiple=True,
                                patterns=["*.[iI][sS][oO]", "*.[bB][iI][nN]"], name_key="ISO/BIN")
        if not files:
            return
        self.cfg["last_dir"] = os.path.dirname(files[0])
        self.cfg.save()
        have = {r[C_PATH] for r in view.store}
        added = 0
        errors = []
        for f in files:
            if f in have:
                continue
            if not self.check_limit(view):
                break
            ext = os.path.splitext(f)[1].lower()
            if ext not in (".iso", ".bin"):
                continue
            hint_id, base = core.split_iso_filename(f)
            try:
                size = os.path.getsize(f)
            except OSError:
                continue
            gid, status = "", tr("s_ready")
            try:
                gid = core.get_startup(f)
            except core.OPLError as e:
                if hint_id:
                    gid = hint_id
                else:
                    status = tr("s_error")
                    errors.append(tr(e.key, **e.kw))
            media = core.guess_media(f) if gid or ext == ".bin" else core.MEDIA_DVD
            name = self.clamp_name(base)
            self.add_row(view, status, gid, name, ext[1:].upper(), media, size, "-", f, None)
            added += 1
        self.refresh_info(view)
        self.set_status(tr("m_added", n=added))
        if errors:
            self.msg("\n".join(errors[:6]), Gtk.MessageType.WARNING)

    def remove_selected(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        refs = view.selected_refs()
        if not refs:
            return self.err(tr("e_no_sel"))
        for ref in refs:
            p = ref.get_path()
            if p is not None:
                view.store.remove(view.store.get_iter(p))
        self.refresh_info(view)

    def clear_list(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        if view.count() == 0:
            return self.err(tr("e_empty"))
        if not self.confirm(tr("d_clear")):
            return
        view.store.clear()
        if view.kind == "ul":
            self.ul_entries = []
            self.ul_folder = ""
        self.refresh_info(view)

    def reset_list(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        if not self.confirm(tr("d_reset")):
            return
        view.store.clear()
        view.reset_progress()
        if view.kind == "ul":
            self.ul_entries = []
            self.ul_folder = ""
        self.refresh_info(view)

    def cancel_job(self):
        if not self.busy:
            return self.err(tr("e_not_running"))
        if self.confirm(tr("d_cancel")):
            self.cancel.set()

    def on_delete(self, _w, _e):
        if self.busy:
            if not self.confirm(tr("d_quit_busy")):
                return True
            self.cancel.set()
        self.cfg.save()
        Gtk.main_quit()
        return False

    # ------------------------------------------------------------------ edição de células
    def on_cell_edited(self, _renderer, path, new_text, view, col):
        row = view.store[path]
        new_text = new_text.strip()
        if view.kind == "ul":
            return self.ul_cell_edited(view, row, col, new_text)
        if self.busy:
            return self.err(tr("e_busy"))
        if col == C_ID:
            gid = new_text.upper()
            if gid and not core.is_startup(gid):
                return self.err(tr("e_id_invalid"))
            row[C_ID] = gid
        elif col == C_NAME:
            n = core.ascii_name(new_text)
            if len(n) > core.NAME_MAX:
                if self.cfg["limit32"]:
                    n = n[:core.NAME_MAX].rstrip()
                else:
                    return self.err(tr("err_name_len", name=n))
            row[C_NAME] = n
        elif col == C_MEDIA:
            row[C_MEDIA] = new_text

    def ul_cell_edited(self, view, row, col, new_text):
        if self.busy:
            return self.err(tr("e_busy"))
        entry = row[C_OBJ]
        if entry is None or not self.ul_folder:
            return
        try:
            if col == C_NAME:
                if new_text == entry.name:
                    return
                if not self.confirm(tr("d_edit", old=entry.name, new=new_text)):
                    return
                idx = self.ul_entries.index(entry)
                core.rename_ul_game(self.ul_folder, self.ul_entries, idx, new_text)
                row[C_NAME] = entry.name
            elif col == C_MEDIA:
                entry.media = core.media_from_name(new_text)
                core.write_ulcfg(os.path.join(self.ul_folder, "ul.cfg"), self.ul_entries)
                row[C_MEDIA] = core.media_name(entry.media)
        except core.OPLError as e:
            self.err(tr(e.key, **e.kw))

    # ------------------------------------------------------------------ executor de lotes
    def run_batch(self, view, items, work, status_key="s_working", art_dir=None, post=None):
        """
        items: dicts com ref/size/label; work(item, cb) -> (updates, startup_para_art|None).
        Roda em thread; a UI só é tocada via GLib.idle_add.
        """
        if self.busy:
            return self.err(tr("e_busy"))
        self.busy = True
        self.cancel = threading.Event()
        cancel = self.cancel
        view.reset_progress()
        total = sum(max(1, it["size"]) for it in items)
        auto_art = bool(self.cfg["auto_art"]) and art_dir is not None
        art_proc = self.art_processor() if auto_art else None

        def ui(fn, *a):
            GLib.idle_add(fn, *a)

        def thread():
            base = 0
            ok = bad = 0
            errors, art_ids = [], []
            cancelled = False
            last = [0.0]
            for it in items:
                if cancel.is_set():
                    cancelled = True
                    break
                ui(self._row_set, it["ref"], {C_STATUS: tr(status_key) + "…", C_PROG: 0})

                def cb(done, tot, part, it=it, base=base):
                    now = time.monotonic()
                    if now - last[0] < 0.1 and done < tot:
                        return
                    last[0] = now
                    ui(self._ui_progress, view, it, done, tot, part, base, total)
                try:
                    updates, art_id = work(it, cb)
                    d = {C_STATUS: tr("s_done"), C_PROG: 100}
                    d.update(updates or {})
                    ui(self._row_set, it["ref"], d)
                    ok += 1
                    if art_id:
                        art_ids.append(art_id)
                except core.Cancelled:
                    ui(self._row_set, it["ref"], {C_STATUS: tr("s_cancelled"), C_PROG: 0})
                    cancelled = True
                    break
                except core.OPLError as e:
                    bad += 1
                    errors.append("%s: %s" % (it["label"], tr(e.key, **e.kw)))
                    ui(self._row_set, it["ref"], {C_STATUS: tr("s_error"), C_PROG: 0})
                except Exception as e:                  # noqa: BLE001
                    bad += 1
                    errors.append("%s: %s" % (it["label"], e))
                    ui(self._row_set, it["ref"], {C_STATUS: tr("s_error"), C_PROG: 0})
                base += max(1, it["size"])
            art_ok = art_bad = 0
            if auto_art and art_ids and not cancelled:
                for n, sid in enumerate(art_ids):
                    if cancel.is_set():
                        break
                    ui(self._ui_text, view, "%s %d/%d: %s" % (tr("p_art"), n + 1, len(art_ids),
                                                              sid))
                    try:
                        core.download_art(sid, art_dir, kinds=core.AUTO_ART_KINDS, process=art_proc)
                        art_ok += 1
                    except core.OPLError:
                        art_bad += 1
            if post:
                post()
            ui(self._batch_done, view, ok, bad, errors, cancelled, art_ok, art_bad, auto_art)

        threading.Thread(target=thread, daemon=True).start()

    def _ui_progress(self, view, it, done, tot, part, base, total):
        frac = (done / tot) if tot else 1.0
        self._row_set(it["ref"], {C_PROG: int(frac * 100)})
        view.pb_item.set_fraction(min(1.0, frac))
        view.pb_item.set_text("%s  %d%%" % (it["label"], int(frac * 100)))
        overall = min(1.0, (base + frac * max(1, it["size"])) / total)
        view.pb_total.set_fraction(overall)
        view.pb_total.set_text("%s %d%%" % (tr("p_overall"), int(overall * 100)))
        view.lbl_detail.set_text("%s: %s   %s: %s   %s: %s   %s: %d" % (
            tr("p_done"), core.fmt_size(done), tr("p_left"), core.fmt_size(max(0, tot - done)),
            tr("p_total"), core.fmt_size(tot), tr("p_part"), part + 1))

    def _ui_text(self, view, text):
        view.pb_item.set_text(text)

    def _batch_done(self, view, ok, bad, errors, cancelled, art_ok, art_bad, auto_art):
        self.busy = False
        view.pb_item.set_text(tr("p_idle"))
        if not cancelled and ok:
            view.pb_total.set_fraction(1.0)
            view.pb_total.set_text(tr("p_overall") + " 100%")
        self.refresh_info(view)
        if cancelled:
            self.notify(tr("m_cancelled"))
            return
        text = tr("m_done") if not bad else tr("m_done_err", ok=ok, bad=bad)
        if auto_art and (art_ok or art_bad):
            text += "\n" + tr("m_art_done", ok=art_ok, bad=art_bad)
        self.notify(text.replace("\n", " "))
        if errors:
            text += "\n\n" + "\n".join(errors[:8])
            self.msg(text, Gtk.MessageType.WARNING)
        else:
            self.msg(text)

    def make_item(self, view, ref):
        r = view.store[ref.get_path()]
        return {"ref": ref, "size": int(r[C_BYTES]), "label": r[C_NAME] or os.path.basename(r[C_PATH]),
                "path": r[C_PATH], "ftype": r[C_FTYPE], "id": r[C_ID], "name": r[C_NAME],
                "media": core.media_from_name(r[C_MEDIA]), "obj": r[C_OBJ]}

    # ------------------------------------------------------------------ ISO/BIN -> UL
    def convert_to_ul(self):
        v = self.v_iso
        if self.busy:
            return self.err(tr("e_busy"))
        dest = self.dest_of(v)
        if v.count() == 0:
            return self.err(tr("e_empty"))
        if not dest or not os.path.isdir(dest):
            return self.err(tr("e_no_dest"))
        refs = [r for r in v.all_refs()
                if v.store[r.get_path()][C_STATUS] != tr("s_done")]
        if not refs:
            return self.err(tr("e_empty"))
        if any(v.store[r.get_path()][C_FTYPE] == "BIN" for r in refs) and not self.cfg["bin_to_iso"]:
            return self.err(tr("e_bin_off"))
        items = [self.make_item(v, r) for r in refs]
        buf = self.bufsize()
        cancel_holder = self

        def work(it, cb):
            src = it["path"]
            tmp_iso = None
            try:
                if it["ftype"] == "BIN":
                    tmpdir = os.path.join(dest, ".oplutil_tmp")
                    os.makedirs(tmpdir, exist_ok=True)
                    tmp_iso = os.path.join(tmpdir, os.path.splitext(os.path.basename(src))[0]
                                           + ".iso")
                    size = max(1, it["size"])
                    core.bin_to_iso(src, tmp_iso, lambda d, t, p: cb(int(d / max(1, t) * size * 0.5),
                                                                       size, 0),
                                    cancel_holder.cancel, buf)
                    src_iso = tmp_iso
                    off = 0.5
                else:
                    src_iso, off = src, 0.0
                gid = it["id"] or core.get_startup(src_iso)
                name = core.ascii_name(it["name"])
                if self.cfg["limit32"]:
                    name = name[:core.NAME_MAX].rstrip()
                size = max(1, it["size"])
                entry = core.iso_to_ul(
                    src_iso, dest, name, gid, it["media"],
                    lambda d, t, p: cb(int((off + (1 - off) * d / max(1, t)) * size), size, p),
                    cancel_holder.cancel, buf)
                return ({C_ID: gid, C_NAME: entry.name, C_PARTS: str(entry.parts),
                         C_STATUS: tr("s_done")}, gid)
            finally:
                if tmp_iso:
                    try:
                        os.remove(tmp_iso)
                        os.rmdir(os.path.dirname(tmp_iso))
                    except OSError:
                        pass
        self.cfg["last_dir"] = dest
        self.cfg.save()
        self.run_batch(v, items, work, art_dir=dest)

    # ------------------------------------------------------------------ BIN -> ISO
    def convert_bin_to_iso(self):
        v = self.v_bin
        if self.busy:
            return self.err(tr("e_busy"))
        if not self.cfg["bin_to_iso"]:
            return self.err(tr("e_bin_off"))
        dest = self.dest_of(v)
        if v.count() == 0:
            return self.err(tr("e_empty"))
        if not dest or not os.path.isdir(dest):
            return self.err(tr("e_no_dest"))
        refs = [r for r in v.all_refs() if v.store[r.get_path()][C_STATUS] != tr("s_done")]
        if not refs:
            return self.err(tr("e_empty"))
        items = [self.make_item(v, r) for r in refs]
        buf = self.bufsize()

        def work(it, cb):
            base = core.safe_filename(it["name"] or "game")
            fname = ("%s.%s.iso" % (it["id"], base)) if it["id"] else base + ".iso"
            out = os.path.join(dest, fname)
            if os.path.exists(out):
                raise core.OPLError("err_exists", path=out)
            core.bin_to_iso(it["path"], out, cb, self.cancel, buf)
            return ({C_PATH: out, C_FTYPE: "ISO", C_STATUS: tr("s_done")}, it["id"] or None)
        self.cfg["last_dir"] = dest
        self.cfg.save()
        self.run_batch(v, items, work, art_dir=dest)

    # ------------------------------------------------------------------ nomes (ISO/BIN)
    def name_from_db(self, gid):
        n = self.db.name_for_startup(gid) if gid else None
        if not n:
            return None
        return self.clamp_name(n) if self.cfg["limit32"] else core.ascii_name(n)

    def _recover_names_rows(self, view, refs):
        n = 0
        for ref in refs:
            row = view.store[ref.get_path()]
            nm = self.name_from_db(row[C_ID])
            if nm:
                row[C_NAME] = nm
                n += 1
        return n

    def name_selected_list(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        refs = view.selected_refs()
        if not refs:
            return self.err(tr("e_no_sel"))
        r = view.store[refs[0].get_path()]
        if not self.confirm(tr("d_name_one", name=r[C_NAME])):
            return
        if self._recover_names_rows(view, refs) == 0:
            return self.err(tr("e_name_db"))
        self.set_status(tr("m_names_done", n=len(refs)))

    def name_all_list(self, view):
        if self.busy:
            return self.err(tr("e_busy"))
        if view.count() == 0:
            return self.err(tr("e_empty"))
        if not self.confirm(tr("d_name_all")):
            return
        n = self._recover_names_rows(view, view.all_refs())
        self.set_status(tr("m_names_done", n=n))
        if n == 0:
            self.err(tr("e_name_db"))

    # ------------------------------------------------------------------ ART
    def art_targets(self, view, refs):
        dest = self.dest_of(view)
        if not dest or not os.path.isdir(dest):
            self.err(tr("e_no_dest"))
            return None, None
        items = []
        for ref in refs:
            r = view.store[ref.get_path()]
            gid = r[C_OBJ].startup if (view.kind == "ul" and r[C_OBJ]) else r[C_ID]
            if not core.is_startup(gid):
                continue
            items.append({"ref": ref, "size": 1, "label": gid, "id": gid})
        return dest, items

    def _art(self, view, refs, confirm_key, **kw):
        if self.busy:
            return self.err(tr("e_busy"))
        if not refs:
            return self.err(tr("e_empty") if view.count() == 0 else tr("e_no_sel"))
        if not self.confirm(tr(confirm_key, **kw)):
            return
        dest, items = self.art_targets(view, refs)
        if dest is None:
            return
        if not items:
            return self.err(tr("e_no_art_id"))

        def work(it, cb):
            try:
                core.download_art(it["id"], dest)
            except core.OPLError as e:
                if e.key == "err_art_none":
                    return ({C_STATUS: "ART ✗"}, None)
                raise
            return ({C_STATUS: "ART ✓"}, None)
        self.run_batch(view, items, work, status_key="s_art", art_dir=None)

    def art_selected(self, view):
        refs = view.selected_refs()
        name = ""
        if refs:
            r = view.store[refs[0].get_path()]
            name = r[C_NAME]
        self._art(view, refs, "d_art_one", name=name)

    def art_all(self, view):
        self._art(view, view.all_refs(), "d_art_all")

    # ------------------------------------------------------------------ lista UL (ul.cfg)
    def load_ul_rows(self):
        v = self.v_ul
        v.store.clear()
        for e in self.ul_entries:
            size = core.ul_game_size(self.ul_folder, e)
            missing = any(not os.path.isfile(p) for p in core.ul_part_paths(self.ul_folder, e))
            self.add_row(v, tr("s_error") if missing else tr("s_ready"), e.startup, e.name, "UL",
                         e.media, size, e.parts, os.path.join(self.ul_folder, e.part_name(0)), e)
        self.refresh_info(v)

    def ul_open(self):
        if self.busy:
            return self.err(tr("e_busy"))
        path = self.choose("b_open_cfg", patterns=["ul.cfg"], name_key="OPL Game List (ul.cfg)")
        if not path:
            return
        try:
            entries = core.read_ulcfg(path)
        except core.OPLError as e:
            return self.err(tr(e.key, **e.kw))
        self.ul_entries = entries
        self.ul_folder = os.path.dirname(os.path.abspath(path))
        self.cfg["last_dir"] = self.ul_folder
        self.cfg.save()
        self.load_ul_rows()
        self.set_status(tr("m_loaded", n=len(entries), path=path))

    def ul_selected_entries(self, all_games):
        v = self.v_ul
        refs = v.all_refs() if all_games else v.selected_refs()
        out = []
        for ref in refs:
            e = v.store[ref.get_path()][C_OBJ]
            if e is not None:
                out.append((ref, e))
        return out

    def ul_to_iso(self, all_games):
        v = self.v_ul
        if self.busy:
            return self.err(tr("e_busy"))
        if not self.ul_folder:
            return self.err(tr("e_no_ulcfg"))
        pairs = self.ul_selected_entries(all_games)
        if not pairs:
            return self.err(tr("e_empty") if all_games else tr("e_no_sel"))
        dest = v.dest_entry.get_text().strip()
        if not dest or not os.path.isdir(dest):
            return self.err(tr("e_no_dest"))
        folder, buf = self.ul_folder, self.bufsize()
        items = []
        for ref, e in pairs:
            row = v.store[ref.get_path()]
            items.append({"ref": ref, "size": int(row[C_BYTES]), "label": e.name, "entry": e})

        def work(it, cb):
            out = os.path.join(dest, core.iso_filename_for(it["entry"]))
            if os.path.exists(out):
                raise core.OPLError("err_exists", path=out)
            core.ul_to_iso(folder, it["entry"], out, cb, self.cancel, buf)
            return ({C_STATUS: tr("s_done")}, None)
        self.cfg["last_dir"] = dest
        self.cfg.save()
        self.run_batch(v, items, work)

    def ul_delete(self, all_games):
        v = self.v_ul
        if self.busy:
            return self.err(tr("e_busy"))
        if not self.ul_folder:
            return self.err(tr("e_no_ulcfg"))
        pairs = self.ul_selected_entries(all_games)
        if not pairs:
            return self.err(tr("e_empty") if all_games else tr("e_no_sel"))
        q = tr("d_del_all") if all_games else tr("d_del_one", name=pairs[0][1].name)
        if not self.confirm(q):
            return
        if not all_games:
            pairs = pairs[:1]
        n = 0
        try:
            for _ref, e in pairs:
                core.delete_ul_game(self.ul_folder, self.ul_entries, self.ul_entries.index(e))
                n += 1
        except core.OPLError as ex:
            self.err(tr(ex.key, **ex.kw))
        self.load_ul_rows()
        self.set_status(tr("m_deleted", n=n))

    def ul_recover_names(self, all_games):
        if self.busy:
            return self.err(tr("e_busy"))
        if not self.ul_folder:
            return self.err(tr("e_no_ulcfg"))
        pairs = self.ul_selected_entries(all_games)
        if not pairs:
            return self.err(tr("e_empty") if all_games else tr("e_no_sel"))
        if not all_games:
            pairs = pairs[:1]
            q = tr("d_name_one", name=pairs[0][1].name)
        else:
            q = tr("d_name_all")
        if not self.confirm(q):
            return
        n, errors = 0, []
        for _ref, e in pairs:
            new = self.db.name_for_startup(e.startup)
            if not new:
                continue
            new = core.ascii_name(new, core.NAME_MAX)
            try:
                core.rename_ul_game(self.ul_folder, self.ul_entries, self.ul_entries.index(e), new)
                n += 1
            except core.OPLError as ex:
                errors.append("%s: %s" % (e.name, tr(ex.key, **ex.kw)))
        self.load_ul_rows()
        if n == 0 and not errors:
            return self.err(tr("e_name_db"))
        self.set_status(tr("m_names_done", n=n))
        if errors:
            self.msg("\n".join(errors[:8]), Gtk.MessageType.WARNING)

    def ul_recover_cfg(self):
        if self.busy:
            return self.err(tr("e_busy"))
        folder = self.ul_folder or self.v_ul.dest_entry.get_text().strip()
        if not folder or not os.path.isdir(folder):
            folder = self.choose("b_recover_cfg", folder=True)
            if not folder:
                return
        if not self.confirm(tr("d_recover_cfg")):
            return
        try:
            self.ul_entries = core.rebuild_ulcfg(folder, self.db)
        except (core.OPLError, OSError) as e:
            return self.err(tr(e.key, **e.kw) if isinstance(e, core.OPLError) else str(e))
        self.ul_folder = folder
        self.load_ul_rows()
        self.notify(tr("m_cfg_recovered"))
        self.msg(tr("m_cfg_recovered"))

    # ------------------------------------------------------------------ FAT32
    def fmt_write(self, text):
        buf = self.fmt_log.get_buffer()
        buf.insert(buf.get_end_iter(), text + "\n")
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.fmt_log.scroll_to_mark(mark, 0.0, False, 0.0, 0.0)
        buf.delete_mark(mark)

    def clear_fmt_log(self):
        self.fmt_log.get_buffer().set_text("")

    def refresh_devices(self):
        self.devs = [d for d in core.list_block_devices() if d.formattable]
        self.cb_dev.remove_all()
        if not self.devs:
            self.cb_dev.append_text(tr("f_none"))
            self.cb_dev.set_active(0)
            self.lbl_fs.set_text("-")
            self.lbl_cap.set_text("-")
            return
        for d in self.devs:
            self.cb_dev.append_text(d.describe())
        self.cb_dev.set_active(0)

    def on_dev_changed(self, combo):
        i = combo.get_active()
        if i < 0 or i >= len(self.devs):
            return
        d = self.devs[i]
        self.lbl_fs.set_text(d.fstype or "-")
        self.lbl_cap.set_text(core.fmt_size(d.size))

    def do_format(self):
        if self.busy:
            return self.err(tr("e_busy"))
        i = self.cb_dev.get_active()
        if not self.devs or i < 0 or i >= len(self.devs):
            return self.err(tr("f_none"))
        d = self.devs[i]
        if not d.formattable:
            return self.err(tr("err_format_sys", dev=d.path))
        if not self.confirm(tr("d_format", dev=d.path, desc=d.describe())):
            return
        spc = core.CLUSTER_SIZES[max(0, self.cb_cluster.get_active())][1]
        ptype = core.PARTITION_STYLES[max(0, self.cb_pstyle.get_active())][1]
        label = self.ent_label.get_text()
        self.busy = True
        self.btn_format.set_sensitive(False)

        def log(line):
            GLib.idle_add(self.fmt_write, line)

        def thread():
            ok, msg = False, ""
            try:
                ok = core.run_format(d, spc, ptype, label, log)
            except core.OPLError as e:
                msg = tr(e.key, **e.kw)
                log(msg)
            except Exception as e:                      # noqa: BLE001
                msg = str(e)
                log(msg)
            GLib.idle_add(self._format_done, ok, msg)
        threading.Thread(target=thread, daemon=True).start()

    def _format_done(self, ok, detail=""):
        self.busy = False
        self.btn_format.set_sensitive(True)
        text = tr("m_fmt_ok") if ok else tr("m_fmt_fail")
        if not ok and detail:
            text += "\n\n" + detail
        self.notify(tr("m_fmt_ok") if ok else tr("m_fmt_fail"))
        self.msg(text, Gtk.MessageType.INFO if ok else Gtk.MessageType.ERROR)
        self.refresh_devices()


def main():
    GLib.set_prgname("ps2max")
    GLib.set_application_name("PS2MAX")
    win = OPLUtilWindow()
    win.show_all()
    Gtk.main()
