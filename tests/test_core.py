# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
import hashlib
import os
import random
import struct
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from oplutil import core  # noqa: E402

S = 2048


def make_iso(path, boot="SLUS_219.38", sectors=300, boot_key="BOOT2", seed=1, udf=False):
    """ISO9660 mínima: PVD no setor 16, raiz no 18, SYSTEM.CNF no 19."""
    rnd = random.Random(seed)
    img = bytearray(rnd.randbytes(sectors * S))
    for lba in (16, 17, 18, 19):
        img[lba * S:(lba + 1) * S] = bytes(S)
    pvd = bytearray(S)
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    root = bytearray(34)
    root[0] = 34
    struct.pack_into("<I", root, 2, 18)
    struct.pack_into(">I", root, 6, 18)
    struct.pack_into("<I", root, 10, S)
    struct.pack_into(">I", root, 14, S)
    root[25] = 2
    root[32] = 1
    pvd[156:190] = root
    img[16 * S:17 * S] = pvd
    cnf = ("%s = cdrom0:\\%s;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n" % (boot_key, boot)).encode()
    fid = b"SYSTEM.CNF;1"
    rec = bytearray(33 + len(fid))
    rec[0] = len(rec)
    struct.pack_into("<I", rec, 2, 19)
    struct.pack_into("<I", rec, 10, len(cnf))
    rec[32] = len(fid)
    rec[33:] = fid
    d = bytearray(S)
    d[0:34] = root
    d[34:68] = root
    d[68:68 + len(rec)] = rec
    img[18 * S:19 * S] = d
    img[19 * S:19 * S + len(cnf)] = cnf
    if udf:
        img[256 * S:256 * S + 2] = struct.pack("<H", 2)
    with open(path, "wb") as f:
        f.write(img)
    return bytes(img)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class TestCRC(unittest.TestCase):
    def test_regression(self):
        # valor obtido com a rotina desmontada do OPLUtil original
        self.assertEqual(core.ul_crc32("Ben 10 Ultimate Alien: Cosmic De"), 0x548E0ED6)

    def test_nul_counts(self):
        self.assertNotEqual(core.ul_crc32(""), 0xFFFFFFFF)
        self.assertEqual(core.ul_crc32(""), 0)      # init 0, NUL: tab[255]... começa em 0 -> 0
        self.assertEqual(core.ul_crc32("A"), core.ul_crc32(b"A"))


class TestNames(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(core.startup_to_dbid("SLUS_219.38"), "SLUS-21938")
        self.assertEqual(core.dbid_to_startup("SLUS-21938"), "SLUS_219.38")
        self.assertIsNone(core.startup_to_dbid("foo"))

    def test_split(self):
        self.assertEqual(core.split_iso_filename("/x/SLUS_219.38.Ben 10.iso"),
                         ("SLUS_219.38", "Ben 10"))
        self.assertEqual(core.split_iso_filename("/x/Game.iso"), (None, "Game"))

    def test_ascii(self):
        self.assertEqual(core.ascii_name("Pokémon Ação"), "Pokemon Acao")
        self.assertEqual(len(core.ascii_name("x" * 50, 32)), 32)

    def test_db(self):
        db = core.GameDB()
        self.assertGreater(len(db.map), 19000)
        self.assertEqual(db.name_for_startup("SLUS_219.38"),
                         "Ben 10 Ultimate Alien: Cosmic Destruction")


class TestISO(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, *a):
        return os.path.join(self.d, *a)

    def test_startup(self):
        make_iso(self.p("a.iso"))
        self.assertEqual(core.get_startup(self.p("a.iso")), "SLUS_219.38")
        make_iso(self.p("b.iso"), boot="SLPS_250.35", boot_key="BOOT")
        self.assertEqual(core.get_startup(self.p("b.iso")), "SLPS_250.35")

    def test_not_iso(self):
        with open(self.p("x.iso"), "wb") as f:
            f.write(os.urandom(100 * S))
        with self.assertRaises(core.OPLError) as c:
            core.get_startup(self.p("x.iso"))
        self.assertEqual(c.exception.key, "err_systemcnf_read")

    def test_media(self):
        make_iso(self.p("a.iso"))
        self.assertEqual(core.guess_media(self.p("a.iso")), core.MEDIA_CD)
        make_iso(self.p("b.iso"), sectors=300, udf=False)
        make_iso(self.p("c.iso"), sectors=300, udf=True)
        self.assertEqual(core.guess_media(self.p("c.iso")), core.MEDIA_DVD)

    def test_roundtrip_ul(self):
        make_iso(self.p("g.iso"), sectors=300)         # 614400 bytes
        out = self.p("out")
        os.mkdir(out)
        ps = 200 * S                                    # parte de 400 KiB p/ teste
        seen = []
        e = core.iso_to_ul(self.p("g.iso"), out, "Meu Jogo", "SLUS_219.38", core.MEDIA_DVD,
                           progress=lambda d, t, i: seen.append((d, t, i)), part_size=ps,
                           bufsize=64 * 1024)
        self.assertEqual(e.parts, 2)
        self.assertEqual(seen[-1][0], seen[-1][1])
        crc = core.ul_crc32("Meu Jogo")
        self.assertTrue(os.path.isfile(os.path.join(out, "ul.%08X.SLUS_219.38.00" % crc)))
        self.assertTrue(os.path.isfile(os.path.join(out, "ul.%08X.SLUS_219.38.01" % crc)))
        self.assertEqual(os.path.getsize(os.path.join(out, "ul.%08X.SLUS_219.38.00" % crc)), ps)
        # ul.cfg binário
        with open(os.path.join(out, "ul.cfg"), "rb") as fh:
            raw = fh.read()
        self.assertEqual(len(raw), 64)
        self.assertEqual(raw[:8], b"Meu Jogo")
        self.assertEqual(raw[0x20:0x2F], b"ul.SLUS_219.38\0")
        self.assertEqual((raw[0x2F], raw[0x30], raw[0x35]), (2, 0x14, 0x08))
        ents = core.read_ulcfg(os.path.join(out, "ul.cfg"))
        self.assertEqual((ents[0].name, ents[0].startup, ents[0].parts), ("Meu Jogo", "SLUS_219.38", 2))
        # UL -> ISO idêntica
        core.ul_to_iso(out, ents[0], self.p("back.iso"))
        self.assertEqual(sha(self.p("g.iso")), sha(self.p("back.iso")))

    def test_duplicates_and_limits(self):
        make_iso(self.p("g.iso"))
        make_iso(self.p("h.iso"), boot="SLUS_200.01", seed=2)
        out = self.p("out")
        os.mkdir(out)
        core.iso_to_ul(self.p("g.iso"), out, "A", "SLUS_219.38", core.MEDIA_CD)
        with self.assertRaises(core.OPLError) as c:
            core.iso_to_ul(self.p("g.iso"), out, "B", "SLUS_219.38", core.MEDIA_CD)
        self.assertEqual(c.exception.key, "err_dup_id")
        with self.assertRaises(core.OPLError) as c:
            core.iso_to_ul(self.p("h.iso"), out, "a", "SLUS_200.01", core.MEDIA_CD)
        self.assertEqual(c.exception.key, "err_dup_name")
        with self.assertRaises(core.OPLError) as c:
            core.iso_to_ul(self.p("h.iso"), out, "x" * 33, "SLUS_200.01", core.MEDIA_CD)
        self.assertEqual(c.exception.key, "err_name_len")
        # nada sobrou da tentativa que falhou
        self.assertEqual(len(core.read_ulcfg(os.path.join(out, "ul.cfg"))), 1)

    def test_cancel_cleans_up(self):
        make_iso(self.p("g.iso"), sectors=300)
        out = self.p("out")
        os.mkdir(out)
        ev = threading.Event()

        def prog(d, t, i):
            ev.set()
        with self.assertRaises(core.Cancelled):
            core.iso_to_ul(self.p("g.iso"), out, "X", "SLUS_219.38", core.MEDIA_CD,
                           progress=prog, bufsize=4096, cancel=ev)
        self.assertEqual(os.listdir(out), [])

    def test_rename_delete_rebuild(self):
        out = self.p("out")
        os.mkdir(out)
        make_iso(self.p("g.iso"), seed=1)
        make_iso(self.p("h.iso"), boot="SLES_500.01", seed=2)
        ps = 150 * S
        core.iso_to_ul(self.p("g.iso"), out, "Jogo Um", "SLUS_219.38", core.MEDIA_DVD, part_size=ps)
        core.iso_to_ul(self.p("h.iso"), out, "Jogo Dois", "SLES_500.01", core.MEDIA_CD, part_size=ps)
        cfg = os.path.join(out, "ul.cfg")
        ents = core.read_ulcfg(cfg)
        self.assertEqual(len(ents), 2)
        # renomear
        core.rename_ul_game(out, ents, 0, "Nome Novo Ação")
        ents = core.read_ulcfg(cfg)
        self.assertEqual(ents[0].name, "Nome Novo Acao")
        for p in core.ul_part_paths(out, ents[0]):
            self.assertTrue(os.path.isfile(p))
        self.assertEqual(sum(1 for f in os.listdir(out) if f.startswith("ul.")), 4 + 1 + 0)
        # duplicado
        with self.assertRaises(core.OPLError):
            core.rename_ul_game(out, ents, 0, "jogo dois")
        # reconstruir: apaga ul.cfg e recria
        os.remove(cfg)
        res = core.rebuild_ulcfg(out)
        self.assertEqual(len(res), 2)
        names = {r.startup: r.name for r in res}
        db = core.GameDB()
        self.assertEqual(names["SLUS_219.38"], core.ascii_name(db.name_for_startup("SLUS_219.38"), 32))
        for r in core.read_ulcfg(cfg):
            for p in core.ul_part_paths(out, r):
                self.assertTrue(os.path.isfile(p), p)
        # conteúdo preservado após renomeações
        ents = core.read_ulcfg(cfg)
        e = [x for x in ents if x.startup == "SLUS_219.38"][0]
        core.ul_to_iso(out, e, self.p("r.iso"))
        self.assertEqual(sha(self.p("r.iso")), sha(self.p("g.iso")))
        # apagar
        idx = [i for i, x in enumerate(ents) if x.startup == "SLUS_219.38"][0]
        core.delete_ul_game(out, ents, idx)
        self.assertEqual(len(core.read_ulcfg(cfg)), 1)
        self.assertEqual(sum(1 for f in os.listdir(out) if f.startswith("ul.") and f != "ul.cfg"), 2)

    def test_bad_ulcfg(self):
        p = self.p("ul.cfg")
        e = core.ULEntry("X", "SLUS_219.38", 1, core.MEDIA_CD)
        b = bytearray(e.to_bytes())
        b[0x30] = 0x99
        with open(p, "wb") as fh:
            fh.write(b)
        with self.assertRaises(core.OPLError) as c:
            core.read_ulcfg(p)
        self.assertEqual(c.exception.key, "err_ulcfg_media")
        b[0x30] = 0x12
        b[0x20:0x24] = b"xx.S"
        with open(p, "wb") as fh:
            fh.write(b)
        with self.assertRaises(core.OPLError) as c:
            core.read_ulcfg(p)
        self.assertEqual(c.exception.key, "err_ulcfg_id")


class TestBIN(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, n):
        return os.path.join(self.d, n)

    def to_bin(self, iso, mode):
        out = bytearray()
        for i in range(len(iso) // S):
            sec = bytearray(2352)
            sec[0:12] = b"\x00" + b"\xff" * 10 + b"\x00"
            sec[12:15] = b"\x00\x02\x00"
            sec[15] = mode
            if mode == 1:
                sec[16:16 + S] = iso[i * S:(i + 1) * S]
            else:
                sec[16:24] = b"\x00\x00\x08\x00\x00\x00\x08\x00"
                sec[24:24 + S] = iso[i * S:(i + 1) * S]
            out += sec
        return bytes(out)

    def test_modes(self):
        iso = make_iso(self.p("o.iso"), sectors=100)
        for mode in (1, 2):
            with open(self.p("m%d.bin" % mode), "wb") as fh:
                fh.write(self.to_bin(iso, mode))
            core.bin_to_iso(self.p("m%d.bin" % mode), self.p("c%d.iso" % mode), bufsize=5000)
            self.assertEqual(sha(self.p("c%d.iso" % mode)), sha(self.p("o.iso")), mode)
            self.assertEqual(core.get_startup(self.p("c%d.iso" % mode)), "SLUS_219.38")

    def test_startup_from_bin(self):
        iso = make_iso(self.p("o.iso"), sectors=100, boot="SLES_523.64")
        for mode in (1, 2):
            with open(self.p("s%d.bin" % mode), "wb") as fh:
                fh.write(self.to_bin(iso, mode))
            self.assertEqual(core.get_startup(self.p("s%d.bin" % mode)), "SLES_523.64")
            self.assertEqual(core.guess_media(self.p("s%d.bin" % mode)), core.MEDIA_CD)

    def test_invalid(self):
        with open(self.p("bad.bin"), "wb") as fh:
            fh.write(os.urandom(2352 * 20))
        with self.assertRaises(core.OPLError) as c:
            core.bin_to_iso(self.p("bad.bin"), self.p("bad.iso"))
        self.assertEqual(c.exception.key, "err_bin_mode")
        self.assertFalse(os.path.exists(self.p("bad.iso")))


class TestArt(unittest.TestCase):
    def test_art_manager(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(core.art_dir_of(d).endswith("ART"))
            self.assertEqual(core.art_dir_of(os.path.join(d, "ART")), os.path.join(d, "ART"))
            art = core.art_dir_of(d)
            core.save_art(art, "slus_219.38", "COV", b"\xff\xd8abc")
            core.save_art(art, "SLES_500.01", "ico", b"\x89PNG", ext="png")
            open(os.path.join(art, "lixo.txt"), "w").close()
            items = core.list_art(art)
            self.assertEqual({(i["id"], i["kind"]) for i in items},
                             {("SLUS_219.38", "COV"), ("SLES_500.01", "ICO")})
            self.assertEqual([i for i in items if i["id"] == "SLUS_219.38"][0]["name"],
                             "Ben 10 Ultimate Alien: Cosmic Destruction")
            # trocar extensão remove a antiga
            core.save_art(art, "SLUS_219.38", "COV", b"\x89PNG", ext="png")
            self.assertFalse(os.path.exists(os.path.join(art, "SLUS_219.38_COV.jpg")))
            self.assertEqual(core.ids_missing_art(["SLUS_219.38", "SLES_500.01", "SLPS_250.35", "x"], art),
                             ["SLES_500.01", "SLPS_250.35"])
            with self.assertRaises(core.OPLError):
                core.save_art(art, "foo", "COV", b"x")
            with self.assertRaises(core.OPLError):
                core.save_art(art, "SLUS_219.38", "XXX", b"x")


class TestDrive(unittest.TestCase):
    def test_scan_and_download_paths(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "DVD")); os.makedirs(os.path.join(d, "CD"))
            make_iso(os.path.join(d, "g.iso"), boot="SLUS_219.38")
            core.iso_to_ul(os.path.join(d, "g.iso"), d, "Jogo UL", "SLUS_219.38", core.MEDIA_DVD)
            os.remove(os.path.join(d, "g.iso"))
            make_iso(os.path.join(d, "DVD", "SLES_500.01.Com Nome.iso"), boot="SLES_500.01", seed=2)
            make_iso(os.path.join(d, "CD", "semid.iso"), boot="SLPS_250.35", seed=3)
            open(os.path.join(d, "DVD", "lixo.iso"), "wb").write(b"x" * 100)
            games = core.scan_drive_games(d)
            got = {(g["id"], g["fmt"], g["media"]) for g in games}
            self.assertEqual(got, {("SLUS_219.38", "UL", "DVD"), ("SLES_500.01", "ISO", "DVD"),
                                   ("SLPS_250.35", "ISO", "CD")})
            self.assertEqual([g["name"] for g in games if g["id"] == "SLES_500.01"], ["Com Nome"])
            # download cai em <raiz>/ART nos dois casos (sem ART/ART)
            class R:
                def __enter__(s): return s
                def __exit__(s, *a): return False
                def read(s): return b"\xff\xd8jpg"
            with mock.patch.object(core.urllib.request, "urlopen", lambda *a, **k: R()):
                core.download_art("SLUS_219.38", d)
                core.download_art("SLES_500.01", os.path.join(d, "ART"))
            self.assertEqual(sorted(os.listdir(os.path.join(d, "ART"))),
                             ["SLES_500.01_COV.jpg", "SLUS_219.38_COV.jpg"])


class TestArtFormat(unittest.TestCase):
    def test_png8_encoder(self):
        w, h = 64, 48
        px = bytearray()
        for y in range(h):
            for x in range(w):
                px += bytes((x * 4 % 256, y * 5 % 256, 128))
        png = core.encode_png8(w, h, bytes(px), 3)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(png[12:16], b"IHDR")
        self.assertEqual(struct.unpack(">IIBB", png[16:26]), (w, h, 8, 3))   # 8 bits, indexado
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.png")
            with open(p, "wb") as fh:
                fh.write(png)
            info = core.art_info(p)
            self.assertEqual((info["format"], info["indexed"]), ("PNG", True))
            try:
                from PIL import Image
            except ImportError:
                return
            im = Image.open(p)
            im.load()
            self.assertEqual((im.mode, im.size), ("P", (w, h)))
            got = im.convert("RGB").getpixel((0, 0))
            self.assertTrue(all(abs(a - b) <= 16 for a, b in zip(got, (0, 0, 128))), got)

    def test_png8_alpha_and_solid(self):
        px = bytes([255, 255, 255, 255] * 4 + [0, 0, 0, 0] * 4)
        png = core.encode_png8(8, 1, px, 4)
        self.assertIn(b"tRNS", png)
        solid = core.encode_png8(4, 1, bytes([255, 255, 255] * 4), 3)
        self.assertNotIn(b"tRNS", solid)

    def test_problems(self):
        ok = {"format": "PNG", "width": 140, "height": 200, "indexed": True, "progressive": False}
        self.assertEqual(core.art_problems(ok, "COV"), [])
        self.assertEqual(core.art_problems(ok, "ICO"), ["size"])           # ICO é 128x128
        rgb = dict(ok, indexed=False)
        self.assertEqual(core.art_problems(rgb, "COV"), ["format"])
        self.assertEqual(core.art_problems(rgb, "COV", "jpg"), [])
        self.assertEqual(core.art_problems(dict(ok, format="JPEG", progressive=True), "COV", "jpg"),
                         ["progressive"])
        self.assertEqual(core.art_problems(None, "COV"), ["unreadable"])
        self.assertEqual(core.ART_SIZES["ICO"], (128, 128))
        self.assertEqual(core.ART_SIZES["LAB"], (18, 240))

    def test_download_names_and_formats(self):
        JPG, PNG = b"\xff\xd8\xff\xe0fake", b"\x89PNG\r\n\x1a\nfake"
        base = core.ART_URL + "SLUS_219.38_"
        remote = {base + "COV.jpg": JPG, base + "ICO.png": PNG, base + "BG_00.jpg": JPG,
                  base + "LGO.png": b"<html>erro</html>"}
        asked = []

        def fake_get(url, timeout):
            asked.append(url)
            if url in remote:
                return remote[url]
            import urllib.error
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        old = core._http_get
        core._http_get = fake_get
        try:
            with tempfile.TemporaryDirectory() as d:
                n = core.download_art("slus_219.38", d, kinds=("COV", "ICO", "BG", "LGO", "LAB"))
                self.assertEqual(n, 3)
                files = sorted(os.listdir(os.path.join(d, "ART")))
                self.assertEqual(files, ["SLUS_219.38_BG.jpg", "SLUS_219.38_COV.jpg",
                                         "SLUS_219.38_ICO.png"])
                self.assertIn(base + "BG.jpg", asked)       # tentou o principal antes da variante
                self.assertLess(asked.index(base + "BG.jpg"), asked.index(base + "BG_00.jpg"))
                # process() troca dados e extensão
                calls = []

                def proc(data, kind, ext):
                    calls.append((kind, ext))
                    return b"\x89PNG\r\n\x1a\nconv", "png"
                core.download_art("SLUS_219.38", d, kinds=("COV",), process=proc)
                self.assertEqual(calls, [("COV", "jpg")])
                self.assertTrue(os.path.exists(os.path.join(d, "ART", "SLUS_219.38_COV.png")))
                self.assertFalse(os.path.exists(os.path.join(d, "ART", "SLUS_219.38_COV.jpg")))
                with self.assertRaises(core.OPLError) as c:
                    core.download_art("SLUS_219.38", d, kinds=("LAB",))
                self.assertEqual(c.exception.key, "err_art_none")
        finally:
            core._http_get = old


class TestScan(unittest.TestCase):
    def test_scan_games(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "DVD")); os.makedirs(os.path.join(d, "CD"))
            make_iso(os.path.join(d, "DVD", "SLUS_219.38.Ben 10.iso"))
            make_iso(os.path.join(d, "CD", "SemNome.iso"), boot="SLES_500.01", seed=3)
            make_iso(os.path.join(d, "CD", "lixo.iso"), seed=4)
            os.truncate(os.path.join(d, "CD", "lixo.iso"), 10)
            core.iso_to_ul(os.path.join(d, "DVD", "SLUS_219.38.Ben 10.iso"), d, "Jogo UL",
                           "SLPS_250.35", core.MEDIA_CD)
            core.save_art(core.art_dir_of(d), "SCES_123.45", "COV", b"\xff\xd8")
            g = {x["id"]: x for x in core.scan_games(d)}
            self.assertEqual(set(g), {"SLUS_219.38", "SLES_500.01", "SLPS_250.35", "SCES_123.45"})
            self.assertEqual((g["SLPS_250.35"]["source"], g["SLPS_250.35"]["name"]), ("UL", "Jogo UL"))
            self.assertEqual(g["SLUS_219.38"]["name"], "Ben 10")
            self.assertEqual(g["SLES_500.01"]["source"], "ISO")
            self.assertEqual(g["SCES_123.45"]["source"], "ART")
            by = core.art_by_game(core.list_art(core.art_dir_of(d), names=False))
            self.assertEqual(list(by["SCES_123.45"]), ["COV"])
            # funciona apontando para a própria pasta ART
            self.assertIn("SCES_123.45", {x["id"] for x in core.scan_games(d)})


class TestFormat(unittest.TestCase):
    def test_script(self):
        s = core.build_format_script("/dev/sdb", 64, "c", "meu opl")
        self.assertIn("sfdisk /dev/sdb", s)
        self.assertIn("mkfs.vfat -F 32 -s 64 -n 'MEU OPL' /dev/sdb1", s)
        self.assertIn(",,c", s)
        s = core.build_format_script("/dev/mmcblk0", 8, "b", "x")
        self.assertIn("/dev/mmcblk0p1", s)

    def test_rejects_weird_path(self):
        with self.assertRaises(core.OPLError):
            core.build_format_script("/dev/sdb; rm -rf /", 64, "c", "x")

    def test_protected(self):
        d = core.BlockDev("/dev/sda", "sda", 10 ** 11, "SSD", "sata", False, ["/", "/boot/efi"],
                          None, None, [])
        self.assertFalse(d.formattable)
        u = core.BlockDev("/dev/sdb", "sdb", 10 ** 10, "USB", "usb", True, ["/media/u/OPL"],
                          None, None, [])
        self.assertTrue(u.formattable)
        # disco removível mas com / montado nunca pode
        r = core.BlockDev("/dev/sdc", "sdc", 10 ** 10, "USB", "usb", True, ["/"], None, None, [])
        self.assertFalse(r.formattable)


if __name__ == "__main__":
    unittest.main(verbosity=2)
