# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""Configurações salvas em ~/.config/ps2max/config.json."""
import copy
import json
import os

DEFAULTS = {
    "language": "pt",
    "notifications": True,
    "auto_art": True,
    "bin_to_iso": True,
    "limit32": True,
    "list_limit": 8000,
    "buffer_mib": 15,
    "art_format": "png8",                  # png8 (padrão OPL Manager) | jpg
    "last_dir": "",
    "theme": {"preset": "default", "colors": {}},     # colors: sobrescritas do usuário
}


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "ps2max", "config.json")


class Config:
    def __init__(self, path=None):
        self.path = path or config_path()
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                saved = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(saved, dict):
            return
        for k, v in saved.items():
            if k not in DEFAULTS:
                continue
            if k == "theme" and isinstance(v, dict):
                self.data["theme"]["preset"] = str(v.get("preset", "default"))
                cols = v.get("colors", {})
                self.data["theme"]["colors"] = {
                    str(a): str(b) for a, b in cols.items()} if isinstance(cols, dict) else {}
            elif isinstance(v, type(DEFAULTS[k])):
                self.data[k] = v

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def __getitem__(self, k):
        return self.data[k]

    def __setitem__(self, k, v):
        self.data[k] = v

    def reset(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.save()
