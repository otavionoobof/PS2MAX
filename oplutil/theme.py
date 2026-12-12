# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""
Temas do OPLUtil. O usuário escolhe um preset e/ou troca cada uma das 6 cores
base; todo o resto (hover, bordas, texto sobre destaque...) é derivado delas.
Este módulo é Python puro (sem GTK) para poder ser testado; gera o CSS do GTK3.
"""
import re

COLOR_KEYS = ["bg", "surface", "fg", "accent", "button", "header"]

PRESETS = {
    "default": dict(bg="#f2f3f5", surface="#ffffff", fg="#1f2328", accent="#2f6fd6",
                    button="#e3e6ea", header="#d9dde3"),
    "dark":    dict(bg="#1e1f22", surface="#2b2d31", fg="#e6e6e6", accent="#5b8def",
                    button="#3a3d42", header="#35373c"),
    "oxford":  dict(bg="#0f1b33", surface="#16264a", fg="#e8eefc", accent="#3d7bff",
                    button="#22366a", header="#1b2d57"),
    "calypso": dict(bg="#0e3b43", surface="#134e5a", fg="#e6fbfd", accent="#19c3c3",
                    button="#1d6674", header="#175764"),
    "forest":  dict(bg="#17231a", surface="#1f3024", fg="#e5f0e6", accent="#4caf6a",
                    button="#2b4430", header="#243a29"),
    "sakura":  dict(bg="#fdf1f5", surface="#ffffff", fg="#3a2230", accent="#e0588f",
                    button="#f6d9e4", header="#f0c6d6"),
    "neon":    dict(bg="#1a1030", surface="#261746", fg="#f1e9ff", accent="#b56cff",
                    button="#3a2468", header="#31205a"),
    "sunset":  dict(bg="#2a1a14", surface="#3a251c", fg="#fbeee4", accent="#ff8a3d",
                    button="#55372a", header="#48301f"),
    "mono":    dict(bg="#000000", surface="#0d0d0d", fg="#ffffff", accent="#ffd400",
                    button="#262626", header="#1a1a1a"),
}
PRESET_ORDER = ["default", "dark", "oxford", "calypso", "forest", "sakura", "neon", "sunset",
                "mono"]
CUSTOM = "custom"

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def valid_hex(s):
    return isinstance(s, str) and bool(_HEX.match(s))


def hex_to_rgb(h):
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def rgb_to_hex(r, g, b):
    c = lambda v: max(0, min(255, int(round(v))))
    return "#%02x%02x%02x" % (c(r), c(g), c(b))


def mix(a, b, t):
    """t=0 -> a, t=1 -> b"""
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return rgb_to_hex(ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t)


def luminance(h):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def readable_on(bg):
    """Preto ou branco, o que tiver mais contraste sobre `bg`."""
    return "#000000" if contrast(bg, "#000000") >= contrast(bg, "#ffffff") else "#ffffff"


def is_dark(h):
    return luminance(h) < 0.4


def resolve(preset, overrides=None):
    """Cores base finais: preset + sobrescritas válidas do usuário."""
    base = dict(PRESETS.get(preset, PRESETS["default"]))
    for k, v in (overrides or {}).items():
        if k in COLOR_KEYS and valid_hex(v):
            base[k] = v.lower()
    return base


def derive(c):
    """Cores derivadas a partir das 6 base."""
    shift = "#ffffff" if is_dark(c["bg"]) else "#000000"
    d = dict(c)
    d["muted"] = mix(c["fg"], c["bg"], 0.45)
    d["border"] = mix(c["bg"], shift, 0.22)
    d["btn_fg"] = readable_on(c["button"])
    d["btn_hover"] = mix(c["button"], shift, 0.12)
    d["header_fg"] = readable_on(c["header"])
    d["header_hover"] = mix(c["header"], shift, 0.12)
    d["accent_fg"] = readable_on(c["accent"])
    d["accent_hover"] = mix(c["accent"], shift, 0.12)
    d["row_alt"] = mix(c["surface"], c["fg"], 0.05)
    d["trough"] = mix(c["surface"], shift, 0.10)
    d["scroll"] = mix(c["bg"], c["fg"], 0.35)
    # texto do botão sobre o fundo de superfície e sobre o fundo da janela
    d["fg_on_surface"] = c["fg"] if contrast(c["fg"], c["surface"]) >= 3 else readable_on(c["surface"])
    d["fg_on_bg"] = c["fg"] if contrast(c["fg"], c["bg"]) >= 3 else readable_on(c["bg"])
    return d


def detect_preset(colors):
    """Se as cores batem exatamente com um preset devolve o nome, senão 'custom'."""
    for name, p in PRESETS.items():
        if all(colors.get(k, "").lower() == p[k] for k in COLOR_KEYS):
            return name
    return CUSTOM


def progress_colors(base):
    """(borda, fundo, preenchimento) da barra de progresso; o preenchimento sempre contrasta."""
    d = derive(base)
    trough = mix(base["surface"], base["fg"], 0.18)
    border = mix(base["surface"], base["fg"], 0.55)
    fill = base["accent"]
    if contrast(fill, trough) < 2.0:                     # destaque parecido com o fundo da barra
        fill = base["fg"] if contrast(base["fg"], trough) >= 2.0 else readable_on(trough)
    return border, trough, fill


def build_css(base):
    """CSS do GTK3 (>= 3.20) para as cores base dadas."""
    d = derive(base)
    css = """
window, dialog, .background {{ background-color: {bg}; color: {fg_on_bg}; }}
label {{ color: {fg_on_bg}; }}
label:disabled {{ color: {muted}; }}
.dim-label {{ color: {muted}; }}
frame > border {{ border-color: {border}; }}
frame > label {{ font-weight: bold; }}
separator {{ background-color: {border}; min-width: 1px; min-height: 1px; }}

headerbar, .titlebar {{ background-image: none; background-color: {header}; color: {header_fg};
  border-color: {border}; box-shadow: none; text-shadow: none; }}
headerbar label, .titlebar label {{ color: {header_fg}; }}
headerbar button, .titlebar button {{ background-image: none; background-color: transparent;
  color: {header_fg}; border: 1px solid transparent; box-shadow: none; }}
headerbar button:hover, .titlebar button:hover {{ background-color: {header_hover}; }}

notebook {{ background-color: {bg}; }}
notebook > header {{ background-color: {header}; border-color: {border}; box-shadow: none; }}
notebook > header > tabs > tab {{ background-image: none; background-color: {header};
  border: none; border-radius: 0; box-shadow: none; padding: 7px 14px; }}
notebook > header > tabs > tab label {{ color: {header_fg}; }}
notebook > header > tabs > tab:hover {{ background-color: {header_hover}; }}
notebook > header > tabs > tab:checked {{ background-color: {accent}; }}
notebook > header > tabs > tab:checked label {{ color: {accent_fg}; }}
notebook > stack {{ background-color: {bg}; }}

button {{ background-image: none; background-color: {button}; color: {btn_fg};
  border: 1px solid {border}; border-radius: 5px; box-shadow: none; text-shadow: none;
  padding: 4px 12px; }}
button label {{ color: {btn_fg}; }}
button:hover {{ background-color: {btn_hover}; }}
button:active, button:checked {{ background-color: {accent}; color: {accent_fg}; }}
button:active label, button:checked label {{ color: {accent_fg}; }}
button:disabled {{ opacity: 0.5; }}

entry, spinbutton {{ background-image: none; background-color: {surface}; color: {fg_on_surface};
  border: 1px solid {border}; border-radius: 4px; box-shadow: none; caret-color: {fg_on_surface}; }}
entry:focus, spinbutton:focus {{ border-color: {accent}; }}
spinbutton button {{ border-radius: 0; }}
selection, entry selection, textview text selection, label selection {{
  background-color: {accent}; color: {accent_fg}; }}

combobox arrow, spinbutton arrow {{ color: {btn_fg}; }}
menu, .menu, .popup, popover {{ background-color: {surface}; color: {fg_on_surface};
  border: 1px solid {border}; }}
menuitem, modelbutton {{ color: {fg_on_surface}; }}
menuitem:hover, modelbutton:hover {{ background-color: {accent}; color: {accent_fg}; }}
menuitem label {{ color: {fg_on_surface}; }}
menuitem:hover label {{ color: {accent_fg}; }}

scrolledwindow {{ border: 1px solid {border}; }}
scrolledwindow viewport, textview, textview text {{ background-color: {surface};
  color: {fg_on_surface}; }}
treeview, treeview.view {{ background-color: {surface}; color: {fg_on_surface}; }}
treeview.view:hover {{ background-color: {row_alt}; }}
treeview.view:selected, treeview.view:selected:focus {{ background-color: {accent};
  color: {accent_fg}; }}
treeview header button {{ background-image: none; background-color: {header}; color: {header_fg};
  border: none; border-right: 1px solid {border}; border-bottom: 1px solid {border};
  border-radius: 0; box-shadow: none; padding: 4px 8px; font-weight: bold; }}
treeview header button label {{ color: {header_fg}; }}
treeview header button:hover {{ background-color: {header_hover}; }}

iconview, iconview.view {{ background-color: {surface}; color: {fg_on_surface}; }}
iconview:hover {{ background-color: {row_alt}; }}
iconview:selected, iconview:selected:focus {{ background-color: {accent}; color: {accent_fg}; }}
paned > separator {{ background-color: {border}; }}

scrollbar {{ background-color: transparent; }}
scrollbar slider {{ background-color: {scroll}; border-radius: 6px; min-width: 8px;
  min-height: 8px; border: 1px solid transparent; }}
scrollbar slider:hover {{ background-color: {accent}; }}

progressbar trough {{ background-image: none; background-color: {trough};
  border: 1px solid {border}; border-radius: 4px; min-height: 16px; }}
progressbar progress, progressbar trough progress {{ background-image: none; background-color: {accent}; border-radius: 4px;
  border: none; min-height: 16px; }}
progressbar text {{ color: {fg_on_surface}; }}

switch {{ background-image: none; background-color: {trough}; border: 1px solid {border};
  border-radius: 14px; color: {fg_on_surface}; box-shadow: none; }}
switch:checked {{ background-color: {accent}; color: {accent_fg}; }}
switch slider {{ background-image: none; background-color: {button}; border: 1px solid {border};
  border-radius: 14px; box-shadow: none; }}

scale trough {{ background-image: none; background-color: {trough}; border-radius: 4px; }}
scale highlight {{ background-image: none; background-color: {accent}; border-radius: 4px; }}
scale slider {{ background-image: none; background-color: {button}; border: 1px solid {border}; }}

check, radio {{ background-image: none; background-color: {surface}; border: 1px solid {border};
  color: {accent_fg}; box-shadow: none; }}
check:checked, radio:checked {{ background-color: {accent}; }}
checkbutton label, radiobutton label {{ color: {fg_on_bg}; }}

tooltip, .tooltip {{ background-color: {surface}; color: {fg_on_surface};
  border: 1px solid {border}; }}
tooltip label {{ color: {fg_on_surface}; }}
""".format(**d)
    return css


def css_rgb_ok(css):
    """Verificação simples: chaves balanceadas e nenhum placeholder sobrando."""
    return css.count("{") == css.count("}") and "{" + "}" not in css and not re.search(
        r"\{[a-z_]+\}", css)
