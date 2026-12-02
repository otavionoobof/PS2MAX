#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""PS2MAX - by-OTMS - launcher."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import gi
    gi.require_version("Gtk", "3.0")
except (ImportError, ValueError):
    sys.stderr.write(
        "GTK 3 para Python não encontrado / GTK 3 for Python not found.\n"
        "  Debian/Ubuntu/Mint: sudo apt install python3-gi gir1.2-gtk-3.0\n"
        "  Fedora:             sudo dnf install python3-gobject gtk3\n"
        "  Arch/Manjaro:       sudo pacman -S python-gobject gtk3\n")
    sys.exit(1)

from oplutil.gui import main  # noqa: E402

if __name__ == "__main__":
    main()
