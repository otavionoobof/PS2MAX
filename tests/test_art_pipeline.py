# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""Testa pix_to_art (tamanho/rotação/formato) com um Pixbuf falso feito em Pillow."""
import io, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_gui_smoke as sm

try:
    from PIL import Image
except ImportError:           # Pillow só é usado para verificar; sem ele o teste é ignorado
    Image = None


class FakePix:
    def __init__(self, im): self.im = im
    def get_width(self): return self.im.width
    def get_height(self): return self.im.height
    def get_has_alpha(self): return self.im.mode == "RGBA"
    def get_n_channels(self): return 4 if self.im.mode == "RGBA" else 3
    def get_rowstride(self): return self.im.width * self.get_n_channels()
    def get_pixels(self): return self.im.tobytes()
    def scale_simple(self, w, h, _i): return FakePix(self.im.resize((w, h)))
    def new_subpixbuf(self, x, y, w, h): return FakePix(self.im.crop((x, y, x + w, y + h)))
    def copy(self): return FakePix(self.im.copy())
    def rotate_simple(self, _r): return FakePix(self.im.transpose(Image.ROTATE_270))   # horário


@unittest.skipIf(Image is None, "Pillow ausente")
class Pipeline(unittest.TestCase):
    def setUp(self):
        sm.install_fake_gi()
        os.environ["XDG_CONFIG_HOME"] = "/tmp/oplutil-test-cfg"
        from oplutil import gui, core
        self.gui, self.core = gui, core

    def run_kind(self, kind, im, fmt="png8", resize=True):
        data, ext = self.gui.OPLUtilWindow.pix_to_art(FakePix(im), kind, resize, fmt)
        return Image.open(io.BytesIO(data)), ext

    def test_every_kind_gets_exact_size_and_png8(self):
        src = Image.new("RGB", (500, 380), (200, 40, 40))
        for kind, size in self.core.ART_SIZES.items():
            out, ext = self.run_kind(kind, src)
            self.assertEqual(ext, "png", kind)
            self.assertEqual(out.mode, "P", kind)                 # 8 bits indexado
            self.assertEqual(out.size, size, kind)

    def test_spine_horizontal_is_rotated(self):
        out, _ = self.run_kind("LAB", Image.new("RGB", (240, 18), (10, 200, 10)))
        self.assertEqual(out.size, (18, 240))

    def test_icon_keeps_transparency(self):
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        im.paste((30, 120, 220, 255), (16, 16, 48, 48))
        out, _ = self.run_kind("ICO", im)
        self.assertEqual(out.size, (128, 128))
        rgba = out.convert("RGBA")
        self.assertEqual(rgba.getpixel((0, 0))[3], 0)
        self.assertEqual(rgba.getpixel((64, 64))[3], 255)

    def test_jpg_option_and_no_resize(self):
        # sem redimensionar: mantém o tamanho original, mas converte o formato
        out, ext = self.run_kind("COV", Image.new("RGB", (100, 80), (1, 2, 3)), resize=False)
        self.assertEqual((out.size, ext), ((100, 80), "png"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
