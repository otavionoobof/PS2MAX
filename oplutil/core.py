# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""
OPLUtil Linux - núcleo (sem dependência de interface gráfica).

Reimplementação para Linux do OPLUtil (Issei Yoshida, GPLv3).
Formato UL / ul.cfg usado pelo Open PS2 Loader (OPL):

  * ul.cfg: registros de 64 bytes
        0x00  nome do jogo (32 bytes, preenchido com 0)
        0x20  "ul." + ID de boot, ex. "ul.SLUS_219.38" (15 bytes)
        0x2F  nº de partes (1 byte)
        0x30  mídia: 0x12 = CD, 0x14 = DVD
        0x35  0x08 (marcador usado pelo USBUtil/OPLUtil)
  * partes: ul.<CRC32-OPL do nome>.<ID de boot>.<NN hex>, de 1 GiB cada.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import unicodedata
import urllib.error
import urllib.request
import zlib

SECTOR = 2048
PART_SIZE = 1 << 30                 # 1 GiB por parte
CD_MAX_BYTES = 360000 * SECTOR      # 80 min de CD
MEDIA_CD = 0x12
MEDIA_DVD = 0x14
ENTRY_SIZE = 64
NAME_MAX = 32
DEFAULT_BUFFER = 15 * 1024 * 1024
ART_URL = "https://archive.org/download/PS2_ART/PS2/ART.zip/ART/"

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class OPLError(Exception):
    """Erro traduzível: `key` é a chave de mensagem (i18n) e `kw` os parâmetros."""

    def __init__(self, key, **kw):
        super().__init__(key)
        self.key = key
        self.kw = kw


class Cancelled(Exception):
    pass


# --------------------------------------------------------------------------
# CRC32 do OPL (idêntico à rotina do OPLUtil original, confirmado por
# desmontagem: valor inicial 0, tabela "invertida" indexada de trás pra
# frente, e o NUL final da string entra no cálculo).
# --------------------------------------------------------------------------
def _build_crc_table():
    M = 0xFFFFFFFF
    tab = [0] * 256
    for t in range(256):
        c = (t << 24) & M
        for _ in range(8):
            top = c & 0x80000000
            c = (c << 1) & M
            if not top:
                c ^= 0x04C11DB7
        tab[255 - t] = c
    return tab


_CRC_TAB = _build_crc_table()


def ul_crc32(name):
    """CRC32 do nome do jogo, como o OPL calcula (str ASCII ou bytes)."""
    if isinstance(name, str):
        name = name.encode("ascii", "replace")
    c = 0
    for b in name + b"\0":
        c = ((c << 8) & 0xFFFFFFFF) ^ _CRC_TAB[((c >> 24) ^ b) & 0xFF]
    return c


# --------------------------------------------------------------------------
# Nomes / IDs
# --------------------------------------------------------------------------
_STARTUP_RE = re.compile(r"^[A-Z]{4}_\d{3}\.\d{2}$")


def is_startup(s):
    return bool(_STARTUP_RE.match(s or ""))


def startup_to_dbid(startup):
    """SLUS_219.38 -> SLUS-21938"""
    m = re.match(r"^([A-Za-z]{4})_(\d{3})\.(\d{2})$", startup or "")
    return "%s-%s%s" % (m.group(1).upper(), m.group(2), m.group(3)) if m else None


def dbid_to_startup(dbid):
    """SLUS-21938 -> SLUS_219.38"""
    m = re.match(r"^([A-Za-z]{4})-(\d{3})(\d{2})$", dbid or "")
    return "%s_%s.%s" % (m.group(1).upper(), m.group(2), m.group(3)) if m else None


def ascii_name(name, limit=None):
    """Remove acentos / caracteres não-ASCII (o CRC do OPL só é seguro em ASCII)."""
    n = unicodedata.normalize("NFKD", name or "")
    n = n.encode("ascii", "ignore").decode("ascii")
    n = "".join(ch for ch in n if ch >= " ").strip()
    if limit:
        n = n[:limit].rstrip()
    return n


def safe_filename(name):
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip() or "game"


_ISO_NAME_RE = re.compile(r"^([A-Z]{4}_\d{3}\.\d{2})\.(.+)$")


def split_iso_filename(path):
    """'SLUS_219.38.Nome.iso' -> ('SLUS_219.38', 'Nome'); outro -> (None, 'basename')."""
    base = os.path.splitext(os.path.basename(path))[0]
    m = _ISO_NAME_RE.match(base)
    return (m.group(1), m.group(2)) if m else (None, base)


class GameDB:
    """Banco de dados ID -> nome (data/gamedb.txt, ~19.800 jogos)."""

    def __init__(self, path=None):
        self.map = {}
        path = path or os.path.join(DATA_DIR, "gamedb.txt")
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    p = line.rstrip("\n").split("  ", 1)
                    if len(p) == 2:
                        self.map[p[0].strip().upper()] = p[1].strip()
        except OSError:
            pass

    def name_for_startup(self, startup):
        return self.map.get(startup_to_dbid(startup) or "")


# --------------------------------------------------------------------------
# ISO 9660: leitura do SYSTEM.CNF para descobrir o ID de boot
# (funciona em ISO de 2048 bytes/setor e em BIN de 2352 bytes/setor)
# --------------------------------------------------------------------------
def _read_sector(f, lba, count=1, layout=(SECTOR, 0)):
    """Lê `count` setores lógicos de 2048 bytes (considerando o layout do arquivo)."""
    ssize, off = layout
    f.seek(lba * ssize)
    raw = f.read(ssize * count)
    if ssize == SECTOR:
        return raw
    return b"".join(raw[i * ssize + off:i * ssize + off + SECTOR]
                    for i in range(len(raw) // ssize))


def _detect_layout(path):
    try:
        with open(path, "rb") as f:
            f.seek(16 * SECTOR)
            if f.read(6)[1:6] == b"CD001":
                return (SECTOR, 0)
    except OSError:
        raise OPLError("err_open_iso", path=path)
    return bin_layout(path)


def read_system_cnf(path):
    try:
        layout = _detect_layout(path)
    except OPLError as e:
        if e.key == "err_bin_mode" and not path.lower().endswith(".bin"):
            raise OPLError("err_systemcnf_read", path=path)
        raise
    try:
        f = open(path, "rb")
    except OSError:
        raise OPLError("err_open_iso", path=path)
    with f:
        pvd = _read_sector(f, 16, 1, layout)
        if len(pvd) < SECTOR or pvd[1:6] != b"CD001":
            raise OPLError("err_systemcnf_read", path=path)
        root = pvd[156:190]
        lba = struct.unpack_from("<I", root, 2)[0]
        size = struct.unpack_from("<I", root, 10)[0]
        data = _read_sector(f, lba, (size + SECTOR - 1) // SECTOR, layout)[:size]
        pos = 0
        while pos < len(data):
            rl = data[pos]
            if rl == 0:                      # preenchimento até o fim do setor
                pos = (pos // SECTOR + 1) * SECTOR
                continue
            rec = data[pos:pos + rl]
            fid = rec[33:33 + rec[32]].decode("latin1").upper()
            if fid.startswith("SYSTEM.CNF"):
                flba = struct.unpack_from("<I", rec, 2)[0]
                fsize = struct.unpack_from("<I", rec, 10)[0]
                return _read_sector(f, flba, (fsize + SECTOR - 1) // SECTOR,
                                    layout)[:fsize].decode("latin1")
            pos += rl
    raise OPLError("err_systemcnf_read", path=path)


def parse_startup(cnf_text, path=""):
    """Extrai 'SLUS_219.38' de 'BOOT2 = cdrom0:\\SLUS_219.38;1'."""
    for line in cnf_text.splitlines():
        m = re.match(r"^\s*BOOT2?\s*=\s*(.+)$", line, re.I)
        if not m:
            continue
        exe = re.split(r"[\\/:]", m.group(1).strip())[-1]
        exe = exe.split(";")[0].strip().upper()
        if is_startup(exe):
            return exe
        raise OPLError("err_systemcnf_parse", path=path)
    raise OPLError("err_no_boot", path=path)


def get_startup(iso_path):
    return parse_startup(read_system_cnf(iso_path), iso_path)


def guess_media(iso_path):
    """CD ou DVD: tamanho <= 80min E sem âncora UDF (setor 256) => CD."""
    try:
        layout = _detect_layout(iso_path)
        size = os.path.getsize(iso_path) // layout[0] * SECTOR     # bytes lógicos
    except OPLError:
        layout, size = (SECTOR, 0), os.path.getsize(iso_path)
    if size > CD_MAX_BYTES:
        return MEDIA_DVD
    try:
        with open(iso_path, "rb") as f:
            tag = _read_sector(f, 256, 1, layout)[:2]
            if len(tag) == 2 and struct.unpack("<H", tag)[0] == 2:
                return MEDIA_DVD
    except OSError:
        pass
    return MEDIA_CD


def media_name(m):
    return "CD" if m == MEDIA_CD else "DVD"


def media_from_name(s):
    return MEDIA_CD if str(s).upper() == "CD" else MEDIA_DVD


# --------------------------------------------------------------------------
# BIN (2352 bytes/setor) -> ISO (2048)
# --------------------------------------------------------------------------
_SYNC = b"\x00" + b"\xff" * 10 + b"\x00"


def bin_layout(path):
    """Retorna (tamanho_do_setor, offset_dos_dados) de um BIN de uma faixa de dados."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(24)
    except OSError:
        raise OPLError("err_open_src", path=path)
    if len(head) >= 16 and head[:12] == _SYNC and size % 2352 == 0:
        mode = head[15]
        if mode == 1:
            return 2352, 16
        if mode == 2:
            return 2352, 24
    if size % 2048 == 0 and size > 17 * 2048:        # já é uma ISO "crua"
        with open(path, "rb") as f:
            f.seek(16 * 2048)
            if f.read(6)[1:6] == b"CD001":
                return 2048, 0
    raise OPLError("err_bin_mode", path=path)


def bin_to_iso(src, dst, progress=None, cancel=None, bufsize=DEFAULT_BUFFER):
    ssize, off = bin_layout(src)
    total_sectors = os.path.getsize(src) // ssize
    total = total_sectors * SECTOR
    _check_space(os.path.dirname(os.path.abspath(dst)), total)
    chunk = max(1, bufsize // ssize)
    done = 0
    try:
        with open(src, "rb") as fi, open(dst, "wb") as fo:
            s = 0
            while s < total_sectors:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                n = min(chunk, total_sectors - s)
                raw = fi.read(n * ssize)
                if len(raw) < n * ssize:
                    raise OPLError("err_read", path=src)
                if ssize == 2048:
                    out = raw
                else:
                    out = b"".join(raw[i * ssize + off:i * ssize + off + SECTOR] for i in range(n))
                fo.write(out)
                s += n
                done += len(out)
                if progress:
                    progress(done, total, 0)
    except (Cancelled, OPLError):
        _silent_remove(dst)
        raise
    except OSError as e:
        _silent_remove(dst)
        raise OPLError("err_write", path=dst, detail=str(e))
    return dst


# --------------------------------------------------------------------------
# ul.cfg
# --------------------------------------------------------------------------
class ULEntry:
    def __init__(self, name, startup, parts, media):
        self.name = name
        self.startup = startup
        self.parts = parts
        self.media = media

    def to_bytes(self):
        b = bytearray(ENTRY_SIZE)
        nb = self.name.encode("ascii", "replace")[:NAME_MAX]
        b[0:len(nb)] = nb
        img = ("ul." + self.startup).encode("ascii")[:14]
        b[0x20:0x20 + len(img)] = img
        b[0x2F] = self.parts & 0xFF
        b[0x30] = self.media & 0xFF
        b[0x35] = 0x08
        return bytes(b)

    @property
    def crc(self):
        return ul_crc32(self.name)

    def part_name(self, i, crc=None):
        return "ul.%08X.%s.%02x" % (self.crc if crc is None else crc, self.startup, i)


def read_ulcfg(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except FileNotFoundError:
        return []
    except OSError:
        raise OPLError("err_ulcfg_open", path=path)
    entries = []
    for i in range(0, len(data) - ENTRY_SIZE + 1, ENTRY_SIZE):
        rec = data[i:i + ENTRY_SIZE]
        name = rec[0:32].split(b"\0")[0].decode("latin1")
        img = rec[0x20:0x2F].split(b"\0")[0].decode("latin1")
        if not img.startswith("ul.") or not is_startup(img[3:]):
            raise OPLError("err_ulcfg_id", name=name)
        media = rec[0x30]
        if media not in (MEDIA_CD, MEDIA_DVD):
            raise OPLError("err_ulcfg_media", name=name)
        entries.append(ULEntry(name, img[3:], rec[0x2F], media))
    return entries


def write_ulcfg(path, entries):
    tmp = path + ".tmp"
    try:
        with open(tmp, "wb") as f:
            for e in entries:
                f.write(e.to_bytes())
        os.replace(tmp, path)
    except OSError as e:
        _silent_remove(tmp)
        raise OPLError("err_ulcfg_save", path=path, detail=str(e))


def ul_dir_of(ulcfg_path):
    return os.path.dirname(os.path.abspath(ulcfg_path))


def ul_part_paths(folder, entry):
    return [os.path.join(folder, entry.part_name(i)) for i in range(entry.parts)]


def ul_game_size(folder, entry):
    total = 0
    for p in ul_part_paths(folder, entry):
        try:
            total += os.path.getsize(p)
        except OSError:
            pass
    return total


# --------------------------------------------------------------------------
# Operações
# --------------------------------------------------------------------------
def _silent_remove(p):
    try:
        os.remove(p)
    except OSError:
        pass


def _check_space(folder, needed):
    try:
        free = shutil.disk_usage(folder).free
    except OSError:
        return
    if free < needed:
        raise OPLError("err_no_space", need=fmt_size(needed), free=fmt_size(free))


def disk_info(folder):
    try:
        u = shutil.disk_usage(folder)
        return u.total, u.free
    except OSError:
        return 0, 0


def fmt_size(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.2f %s" % (n, unit))
        n /= 1024.0


def iso_to_ul(src, dest_dir, name, startup, media, progress=None, cancel=None,
              bufsize=DEFAULT_BUFFER, part_size=PART_SIZE):
    """
    Divide a ISO em partes de 1 GiB (ul.CRC.ID.NN) e atualiza o ul.cfg.
    `progress(feito, total, parte)`. Devolve o ULEntry criado.
    """
    name = ascii_name(name)
    if not name:
        raise OPLError("err_name_empty")
    if len(name) > NAME_MAX:
        raise OPLError("err_name_len", name=name)
    size = os.path.getsize(src)
    parts = max(1, (size + part_size - 1) // part_size)
    if parts > 255:
        raise OPLError("err_too_big")
    cfg = os.path.join(dest_dir, "ul.cfg")
    entries = read_ulcfg(cfg)
    for e in entries:
        if e.startup == startup:
            raise OPLError("err_dup_id", id=startup)
        if e.name.lower() == name.lower():
            raise OPLError("err_dup_name", name=name)
    _check_space(dest_dir, size)

    entry = ULEntry(name, startup, parts, media)
    written = []
    done = 0
    try:
        with open(src, "rb") as fi:
            for i in range(parts):
                pp = os.path.join(dest_dir, entry.part_name(i))
                written.append(pp)
                remaining = min(part_size, size - i * part_size)
                with open(pp, "wb") as fo:
                    left = remaining
                    while left > 0:
                        if cancel is not None and cancel.is_set():
                            raise Cancelled()
                        buf = fi.read(min(bufsize, left))
                        if not buf:
                            raise OPLError("err_read", path=src)
                        fo.write(buf)
                        left -= len(buf)
                        done += len(buf)
                        if progress:
                            progress(done, size, i)
        entries.append(entry)
        write_ulcfg(cfg, entries)
    except (Cancelled, OPLError):
        for p in written:
            _silent_remove(p)
        raise
    except OSError as e:
        for p in written:
            _silent_remove(p)
        raise OPLError("err_write", path=dest_dir, detail=str(e))
    return entry


def ul_to_iso(folder, entry, dst, progress=None, cancel=None, bufsize=DEFAULT_BUFFER):
    paths = ul_part_paths(folder, entry)
    for p in paths:
        if not os.path.isfile(p):
            raise OPLError("err_part_missing", path=p)
    total = sum(os.path.getsize(p) for p in paths)
    _check_space(os.path.dirname(os.path.abspath(dst)), total)
    done = 0
    try:
        with open(dst, "wb") as fo:
            for i, p in enumerate(paths):
                with open(p, "rb") as fi:
                    while True:
                        if cancel is not None and cancel.is_set():
                            raise Cancelled()
                        buf = fi.read(bufsize)
                        if not buf:
                            break
                        fo.write(buf)
                        done += len(buf)
                        if progress:
                            progress(done, total, i)
    except (Cancelled, OPLError):
        _silent_remove(dst)
        raise
    except OSError as e:
        _silent_remove(dst)
        raise OPLError("err_write", path=dst, detail=str(e))
    return dst


def iso_filename_for(entry):
    return safe_filename("%s.%s" % (entry.startup, entry.name)) + ".iso"


def rename_ul_game(folder, entries, index, new_name):
    """Renomeia o jogo: renomeia as partes (CRC muda) e regrava o ul.cfg."""
    new_name = ascii_name(new_name)
    e = entries[index]
    if not new_name:
        raise OPLError("err_name_empty")
    if len(new_name) > NAME_MAX:
        raise OPLError("err_name_len", name=new_name)
    for j, o in enumerate(entries):
        if j != index and o.name.lower() == new_name.lower():
            raise OPLError("err_dup_name", name=new_name)
    if new_name == e.name:
        return e
    new_crc = ul_crc32(new_name)
    moves = []
    for i in range(e.parts):
        old = os.path.join(folder, e.part_name(i))
        new = os.path.join(folder, e.part_name(i, new_crc))
        if not os.path.isfile(old):
            raise OPLError("err_part_missing", path=old)
        if os.path.exists(new) and os.path.abspath(new) != os.path.abspath(old):
            raise OPLError("err_rename_exists", path=new)
        moves.append((old, new))
    done = []
    try:
        for old, new in moves:
            os.rename(old, new)
            done.append((old, new))
        e.name = new_name
        write_ulcfg(os.path.join(folder, "ul.cfg"), entries)
    except OSError as ex:
        for old, new in reversed(done):
            try:
                os.rename(new, old)
            except OSError:
                pass
        raise OPLError("err_rename", detail=str(ex))
    return e


def delete_ul_game(folder, entries, index):
    e = entries[index]
    for p in ul_part_paths(folder, e):
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
        except OSError as ex:
            raise OPLError("err_delete", path=p, detail=str(ex))
    del entries[index]
    write_ulcfg(os.path.join(folder, "ul.cfg"), entries)


_PART_RE = re.compile(r"^ul\.([0-9A-Fa-f]{8})\.([A-Z]{4}_\d{3}\.\d{2})\.([0-9a-fA-F]{2})$")


def rebuild_ulcfg(folder, db=None):
    """
    "Recuperar ul.cfg": varre a pasta atrás de partes ul.CRC.ID.NN e recria o
    ul.cfg. Mantém o nome do ul.cfg antigo quando o CRC confere; senão usa o
    nome do banco de dados (renomeando as partes) ou o próprio ID.
    """
    db = db or GameDB()
    groups = {}
    for fn in sorted(os.listdir(folder)):
        m = _PART_RE.match(fn)
        if m:
            crc, st, part = m.group(1).upper(), m.group(2), int(m.group(3), 16)
            groups.setdefault((crc, st), set()).add(part)
    try:
        old = read_ulcfg(os.path.join(folder, "ul.cfg"))
    except OPLError:
        old = []
    known = {"%08X" % o.crc: o.name for o in old}
    result, used = [], set()
    for (crc, st), parts in groups.items():
        if 0 not in parts:
            continue
        n = 0
        while n in parts:
            n += 1
        name = known.get(crc)
        total = sum(os.path.getsize(os.path.join(folder, "ul.%s.%s.%02x" % (crc, st, i)))
                    for i in range(n))
        media = MEDIA_CD if (total <= CD_MAX_BYTES and n == 1) else MEDIA_DVD
        if name is None:
            name = ascii_name(db.name_for_startup(st) or st, NAME_MAX) or st
        base = name
        k = 2
        while name.lower() in used:
            suffix = " (%d)" % k
            name = base[:NAME_MAX - len(suffix)] + suffix
            k += 1
        used.add(name.lower())
        entry = ULEntry(name, st, n, media)
        if "%08X" % entry.crc != crc:                    # CRC do nome mudou: renomear
            for i in range(n):
                os.rename(os.path.join(folder, "ul.%s.%s.%02x" % (crc, st, i)),
                          os.path.join(folder, entry.part_name(i)))
        result.append(entry)
    result.sort(key=lambda x: x.name.lower())
    write_ulcfg(os.path.join(folder, "ul.cfg"), result)
    return result


# --------------------------------------------------------------------------
# ART (capas) - archive.org
# --------------------------------------------------------------------------
# Nomes remotos por tipo (iguais aos usados pelo OPLUtil original): ICO e LGO são PNG, o
# resto é JPG; BG e SCR têm variantes numeradas usadas como alternativa.
ART_REMOTE = {
    "COV": ["COV.jpg"], "COV2": ["COV2.jpg"], "ICO": ["ICO.png"], "LAB": ["LAB.jpg"],
    "LGO": ["LGO.png"],
    "BG": ["BG.jpg", "BG_00.jpg", "BG_01.jpg", "BG_02.jpg"],
    "SCR": ["SCR.jpg"] + ["SCR_%02d.jpg" % i for i in range(6)],
    "SCR2": ["SCR2.jpg"],
}
AUTO_ART_KINDS = ("COV", "ICO")        # baixados automaticamente após converter


def sniff_image(data):
    """'png' | 'jpg' | None pelos bytes iniciais."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:2] == b"\xff\xd8":
        return "jpg"
    return None


def _http_get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "PS2MAX/1.2"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def download_art(startup, dest_dir, timeout=25, kinds=("COV",), process=None):
    """
    Baixa as artes `kinds` do jogo para <dest>/ART. `process(data, kind, ext) -> (data, ext)`
    permite converter/redimensionar antes de gravar. Retorna quantas foram salvas.
    """
    art_dir = art_dir_of(dest_dir)
    os.makedirs(art_dir, exist_ok=True)
    startup = startup.upper()
    got = 0
    for k in kinds:
        k = k.upper()
        for suffix in ART_REMOTE.get(k, []):
            try:
                data = _http_get(ART_URL + "%s_%s" % (startup, suffix), timeout)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
                raise OPLError("err_art", detail="HTTP %d" % e.code)
            except (urllib.error.URLError, OSError) as e:
                raise OPLError("err_art", detail=str(getattr(e, "reason", e)))
            ext = sniff_image(data)
            if not ext:
                continue
            if process is not None:
                try:
                    data, ext = process(data, k, ext)
                except Exception:                       # noqa: BLE001 - mantém o original
                    pass
            save_art(art_dir, startup, k, data, ext)
            got += 1
            break
    if not got:
        raise OPLError("err_art_none", id=startup)
    return got


# --------------------------------------------------------------------------
# PNG 8 bits indexado (formato padrão do OPL Manager) - Python puro
# --------------------------------------------------------------------------
def _png_chunk(tag, payload):
    c = struct.pack(">I", len(payload)) + tag + payload
    return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)


def _median_cut(entries, max_colors):
    """entries: {chave: [n, soma_canais...]} -> lista de caixas (listas de chaves)."""
    nch = len(next(iter(entries)))
    boxes = [list(entries)]
    while len(boxes) < max_colors:
        best, best_score = None, 0
        for bi, box in enumerate(boxes):
            if len(box) < 2:
                continue
            rng = max(max(k[c] for k in box) - min(k[c] for k in box) for c in range(nch))
            score = rng * (1 + sum(entries[k][0] for k in box) ** 0.25)
            if rng > 0 and score > best_score:
                best, best_score = bi, score
        if best is None:
            break
        box = boxes.pop(best)
        ch = max(range(nch), key=lambda c: max(k[c] for k in box) - min(k[c] for k in box))
        box.sort(key=lambda k: k[ch])
        total = sum(entries[k][0] for k in box)
        acc, cut = 0, 1
        for i, k in enumerate(box):
            acc += entries[k][0]
            if acc * 2 >= total:
                cut = min(max(i + 1, 1), len(box) - 1)
                break
        boxes.append(box[:cut])
        boxes.append(box[cut:])
    return boxes


def encode_png8(width, height, data, channels=3, rowstride=None):
    """
    Codifica pixels RGB/RGBA (8 bits por canal) como PNG 8 bits indexado (paleta de até 256
    cores, com transparência via tRNS quando houver alfa). Devolve os bytes do PNG.
    """
    if channels not in (3, 4):
        raise ValueError("channels")
    rowstride = rowstride or width * channels
    rows = [memoryview(data)[y * rowstride:y * rowstride + width * channels]
            for y in range(height)]
    has_alpha = False
    if channels == 4:
        has_alpha = any(min(r[3::4]) < 255 for r in rows)
    nch = 4 if has_alpha else 3
    acc = {}                                  # chave reduzida -> [n, sr, sg, sb, (sa)]
    row_keys = []
    for r in rows:
        rr, gg, bb = r[0::channels], r[1::channels], r[2::channels]
        if has_alpha:
            aa = r[3::4]
            keys = [(a_ >> 3, b_ >> 3, c_ >> 3, d_ >> 4) for a_, b_, c_, d_ in zip(rr, gg, bb, aa)]
            vals = zip(keys, rr, gg, bb, aa)
        else:
            keys = [(a_ >> 3, b_ >> 3, c_ >> 3) for a_, b_, c_ in zip(rr, gg, bb)]
            vals = zip(keys, rr, gg, bb)
        row_keys.append(keys)
        for v in vals:
            e = acc.get(v[0])
            if e is None:
                acc[v[0]] = [1] + list(v[1:])
            else:
                e[0] += 1
                for i in range(1, len(v)):
                    e[i] += v[i]
    boxes = _median_cut({k: [v[0]] for k, v in acc.items()}, 256)
    index, palette, alpha = {}, [], []
    for bi, box in enumerate(boxes):
        n = sum(acc[k][0] for k in box)
        sums = [sum(acc[k][i] for k in box) for i in range(1, nch + 1)]
        col = [int(round(s / n)) for s in sums]
        palette.append(bytes(col[:3]))
        alpha.append(col[3] if has_alpha else 255)
        for k in box:
            index[k] = bi
    raw = bytearray()
    for keys in row_keys:
        raw.append(0)
        raw.extend(bytes([index[k] for k in keys]))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0)
    out = [b"\x89PNG\r\n\x1a\n", _png_chunk(b"IHDR", ihdr),
           _png_chunk(b"PLTE", b"".join(palette))]
    if has_alpha:
        last = max(i for i, a in enumerate(alpha) if a < 255)
        out.append(_png_chunk(b"tRNS", bytes(alpha[:last + 1])))
    out.append(_png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
    out.append(_png_chunk(b"IEND", b""))
    return b"".join(out)


def art_info(path):
    """Lê só o cabeçalho: {format, width, height, indexed, progressive} ou None se ilegível."""
    try:
        with open(path, "rb") as f:
            head = f.read(33)
            if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
                w, h, depth, ctype = struct.unpack(">IIBB", head[16:26])
                return {"format": "PNG", "width": w, "height": h,
                        "indexed": ctype == 3 and depth == 8, "progressive": False}
            if head[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    b = f.read(1)
                    while b and b != b"\xff":
                        b = f.read(1)
                    m = f.read(1)
                    while m == b"\xff":
                        m = f.read(1)
                    if not m:
                        return None
                    mk = m[0]
                    if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                        seg = f.read(7)
                        h, w = struct.unpack(">HH", seg[3:7])
                        return {"format": "JPEG", "width": w, "height": h, "indexed": False,
                                "progressive": mk in (0xC2, 0xC6, 0xCA, 0xCE)}
                    if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7:
                        continue
                    ln = struct.unpack(">H", f.read(2))[0]
                    f.seek(ln - 2, 1)
    except (OSError, struct.error):
        return None
    return None


def art_problems(info, kind, want="png8"):
    """Lista de problemas ('unreadable','size','format','progressive') de uma arte."""
    if not info:
        return ["unreadable"]
    out = []
    size = ART_SIZES.get(kind.upper())
    if size and (info["width"], info["height"]) != size:
        out.append("size")
    if want == "png8" and not (info["format"] == "PNG" and info["indexed"]):
        out.append("format")
    if info["progressive"]:
        out.append("progressive")
    return out


# --------------------------------------------------------------------------
# Gerenciador de ART (pasta ART/ do OPL)
# --------------------------------------------------------------------------
ART_KINDS = ["COV", "COV2", "ICO", "BG", "LGO", "LAB", "SCR", "SCR2"]
# tamanhos do OPL Manager v24 (ICO subiu de 64x64 para 128x128; LAB é a lombada, vertical)
ART_SIZES = {"ICO": (128, 128), "COV": (140, 200), "COV2": (242, 344), "LAB": (18, 240),
             "SCR": (250, 188), "SCR2": (250, 188), "BG": (640, 480), "LGO": (300, 125)}
_ART_RE = re.compile(r"^([A-Za-z]{4}_\d{3}\.\d{2})_(COV2|COV|ICO|BG|LGO|LAB|SCR2|SCR)\.(jpg|jpeg|png)$",
                     re.I)


def art_dir_of(folder):
    """Aceita a raiz do disco ou a própria pasta ART."""
    folder = os.path.abspath(folder)
    return folder if os.path.basename(folder).lower() == "art" else os.path.join(folder, "ART")


def list_art(art_dir, db=None, names=True):
    """Lista as imagens de ART: dicts id/kind/path/size/name (ordenado por nome do jogo)."""
    db = (db or GameDB()) if names else None
    out = []
    try:
        names = os.listdir(art_dir)
    except OSError:
        return out
    for fn in names:
        m = _ART_RE.match(fn)
        if not m:
            continue
        sid = m.group(1).upper()
        path = os.path.join(art_dir, fn)
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        out.append({"id": sid, "kind": m.group(2).upper(), "path": path, "size": size,
                    "name": (db.name_for_startup(sid) or "") if db else ""})
    out.sort(key=lambda d: ((d["name"] or d["id"]).lower(), d["kind"]))
    return out


def scan_drive_games(root, db=None, read_ids=True):
    """
    Lista os jogos de um disco do OPL: ul.cfg (UL) e as pastas DVD/ e CD/ (ISO).
    Cada item: dict id/name/fmt/media/path. ISO sem ID no nome tem o ID lido do SYSTEM.CNF.
    """
    db = db or GameDB()
    out = []
    try:
        for e in read_ulcfg(os.path.join(root, "ul.cfg")):
            out.append({"id": e.startup, "name": e.name, "fmt": "UL", "media": media_name(e.media),
                        "path": os.path.join(root, e.part_name(0))})
    except OPLError:
        pass
    try:
        top = os.listdir(root)
    except OSError:
        return out
    for sub, media in (("DVD", "DVD"), ("CD", "CD")):
        for entry in top:
            if entry.upper() != sub:
                continue
            folder = os.path.join(root, entry)
            try:
                files = sorted(os.listdir(folder))
            except OSError:
                continue
            for fn in files:
                if not fn.lower().endswith(".iso"):
                    continue
                path = os.path.join(folder, fn)
                sid, name = split_iso_filename(fn)
                if not sid and read_ids:
                    try:
                        sid = get_startup(path)
                    except OPLError:
                        sid = None
                if not sid:
                    continue
                out.append({"id": sid, "name": name if name != sid else (db.name_for_startup(sid) or sid),
                            "fmt": "ISO", "media": media, "path": path})
    return out


def art_filename(startup, kind, ext="jpg"):
    return "%s_%s.%s" % (startup.upper(), kind.upper(), ext)


def save_art(art_dir, startup, kind, data, ext="jpg"):
    """Grava a imagem (bytes) de forma atômica e remove variante com outra extensão."""
    if not is_startup(startup.upper()) or kind.upper() not in ART_KINDS:
        raise OPLError("err_art_bad", id=startup)
    os.makedirs(art_dir, exist_ok=True)
    dst = os.path.join(art_dir, art_filename(startup, kind, ext))
    tmp = dst + ".part"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, dst)
    except OSError as e:
        _silent_remove(tmp)
        raise OPLError("err_write", path=dst, detail=str(e))
    for other in ("jpg", "jpeg", "png"):
        if other != ext:
            _silent_remove(os.path.join(art_dir, art_filename(startup, kind, other)))
    return dst


def art_by_game(items):
    """[{id,kind,path}] -> {id: {kind: path}}"""
    out = {}
    for d in items:
        out.setdefault(d["id"], {})[d["kind"]] = d["path"]
    return out


def scan_games(root, db=None):
    """
    Jogos de um disco/pasta do OPL: ul.cfg, ISOs em DVD/ e CD/, e IDs que só têm ART.
    Retorna lista de dicts {id, name, source} ordenada por nome.
    """
    db = db or GameDB()
    games = {}

    def add(sid, name, src):
        sid = sid.upper()
        if sid not in games:
            games[sid] = {"id": sid, "name": name or db.name_for_startup(sid) or "",
                          "source": src}

    try:
        for e in read_ulcfg(os.path.join(root, "ul.cfg")):
            add(e.startup, e.name, "UL")
    except OPLError:
        pass
    for sub in ("DVD", "CD"):
        d = os.path.join(root, sub)
        try:
            files = sorted(os.listdir(d))
        except OSError:
            continue
        for fn in files:
            if not fn.lower().endswith(".iso"):
                continue
            sid, name = split_iso_filename(fn)
            if not sid:
                try:
                    sid = get_startup(os.path.join(d, fn))
                except OPLError:
                    continue
            add(sid, name, "ISO")
    for it in list_art(art_dir_of(root), names=False):
        add(it["id"], "", "ART")
    return sorted(games.values(), key=lambda g: (g["name"] or g["id"]).lower())


def ids_missing_art(ids, art_dir, kind="COV"):
    have = {(d["id"], d["kind"]) for d in list_art(art_dir, names=False)}
    seen, out = set(), []
    for i in ids:
        i = (i or "").upper()
        if is_startup(i) and i not in seen:
            seen.add(i)
            if (i, kind) not in have:
                out.append(i)
    return out


# --------------------------------------------------------------------------
# Formatar em FAT32 (Linux)
# --------------------------------------------------------------------------
CLUSTER_SIZES = [("512 bytes", 1), ("2K", 4), ("4K", 8), ("8K", 16), ("16K", 32),
                 ("32K", 64), ("64K", 128)]                     # (rótulo, setores/cluster)
PARTITION_STYLES = [("FAT32 for DOS, Win95", "b"), ("FAT32 LBA - OPL", "c")]
_PROTECTED_MOUNTS = ("/", "/boot", "/boot/efi", "/home", "/usr", "/var", "/etc", "/opt")
SBIN_PATHS = "/usr/local/sbin:/usr/sbin:/sbin"       # usuário comum NÃO tem isso no PATH


def find_tool(name):
    """which() que também procura em /sbin e /usr/sbin."""
    return shutil.which(name, path=os.environ.get("PATH", "") + ":" + SBIN_PATHS)


class BlockDev:
    def __init__(self, path, name, size, model, tran, removable, mounts, fstype, label,
                 children):
        self.path, self.name, self.size = path, name, size
        self.model, self.tran, self.removable = model, tran, removable
        self.mounts, self.fstype, self.label, self.children = mounts, fstype, label, children

    @property
    def system(self):
        return any(m in _PROTECTED_MOUNTS or m.startswith(("/boot", "/usr", "/var", "/home"))
                   for m in self.mounts)

    @property
    def formattable(self):
        return (self.removable or self.tran == "usb") and not self.system

    def describe(self):
        kind = (self.tran or "disk").upper()
        return "%s  -  %s %s  [%s]" % (self.path, fmt_size(self.size), self.model or "", kind)


def _truthy(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def _lsblk_tree():
    """Tenta conjuntos de colunas do mais novo ao mais antigo (compatível com util-linux velho)."""
    sets = [
        "NAME,PATH,SIZE,TYPE,RM,HOTPLUG,TRAN,MODEL,FSTYPE,LABEL,MOUNTPOINTS",
        "NAME,PATH,SIZE,TYPE,RM,HOTPLUG,TRAN,MODEL,FSTYPE,LABEL,MOUNTPOINT",
        "NAME,SIZE,TYPE,RM,TRAN,MODEL,FSTYPE,LABEL,MOUNTPOINT",
        "NAME,SIZE,TYPE,RM,MODEL,FSTYPE,LABEL,MOUNTPOINT",
    ]
    lsblk = find_tool("lsblk") or "lsblk"
    for cols in sets:
        try:
            r = subprocess.run([lsblk, "-J", "-b", "-o", cols], capture_output=True, text=True,
                               timeout=15)
            if r.returncode == 0 and r.stdout.strip():
                return json.loads(r.stdout)["blockdevices"]
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            continue
    return None


def _sysfs_devices():
    """Plano B sem lsblk: /sys/block + /proc/mounts."""
    mounts = {}
    try:
        with open("/proc/mounts") as f:
            for line in f:
                p = line.split()
                if len(p) > 1 and p[0].startswith("/dev/"):
                    mounts.setdefault(p[0], []).append(p[1].replace("\\040", " "))
    except OSError:
        pass
    devs = []
    try:
        names = sorted(os.listdir("/sys/block"))
    except OSError:
        return devs
    for n in names:
        if n.startswith(("loop", "ram", "zram", "dm-", "sr", "md", "fd")):
            continue
        base = "/sys/block/" + n

        def rd(rel, default=""):
            try:
                with open(os.path.join(base, rel)) as fh:
                    return fh.read().strip()
            except OSError:
                return default
        size = int(rd("size", "0") or 0) * 512
        removable = rd("removable", "0") == "1"
        try:
            usb = "/usb" in os.path.realpath(base)
        except OSError:
            usb = False
        mts = list(mounts.get("/dev/" + n, []))
        kids = []
        for k in os.listdir(base):
            if k.startswith(n):
                kids.append("/dev/" + k)
                mts += mounts.get("/dev/" + k, [])
        devs.append(BlockDev("/dev/" + n, n, size, rd("device/model"), "usb" if usb else "",
                             removable, mts, None, None, kids))
    return devs


def list_block_devices():
    """Discos inteiros (lsblk; se falhar, /sys/block). Retorna lista de BlockDev."""
    tree = _lsblk_tree()
    if tree is None:
        return _sysfs_devices()
    devs = []

    def collect(n, acc):
        mp = n.get("mountpoints")
        if mp is None:
            mp = [n.get("mountpoint")]
        acc.extend(m for m in (mp or []) if m)
        for c in n.get("children") or []:
            collect(c, acc)

    for n in tree:
        if n.get("type") != "disk":
            continue
        mounts = []
        collect(n, mounts)
        rm = _truthy(n.get("rm")) or _truthy(n.get("hotplug"))
        path = n.get("path") or "/dev/" + n["name"]
        kids = ["/dev/" + c["name"] for c in n.get("children") or [] if c.get("name")]
        devs.append(BlockDev(path, n["name"], int(n.get("size") or 0),
                             (n.get("model") or "").strip(), n.get("tran") or "", rm, mounts,
                             n.get("fstype"), n.get("label"), kids))
    return devs


def partition_path(disk_path):
    return disk_path + ("p1" if disk_path[-1].isdigit() else "1")


def shlex_quote(s):
    import shlex
    return shlex.quote(s)


def safe_cluster(disk_size, spc):
    """FAT32 exige >= 65525 clusters: reduz setores/cluster se o disco for pequeno."""
    while spc > 1 and (disk_size // 512) // spc < 66000:
        spc //= 2
    return spc


def build_format_script(disk_path, sectors_per_cluster, ptype_hex, label):
    """Script de shell: desmonta, cria tabela MBR + 1 partição FAT32 e formata."""
    if not re.match(r"^/dev/[A-Za-z0-9_/-]+$", disk_path):
        raise OPLError("err_format_dev")
    label = re.sub(r"[^A-Z0-9_ -]", "", (label or "OPL").upper())[:11] or "OPL"
    part = partition_path(disk_path)
    q = shlex_quote
    return "\n".join([
        "set -e",
        'export PATH="$PATH:%s"' % SBIN_PATHS,
        "echo '== desmontando =='",
        "lsblk -ln -o NAME %s | tail -n +2 | while read n; do umount \"/dev/$n\" 2>/dev/null"
        " || true; done" % q(disk_path),
        "wipefs -a %s >/dev/null 2>&1 || true" % q(disk_path),
        "echo '== criando tabela de partições (MBR) =='",
        "printf 'label: dos\\n,,%s\\n' | sfdisk %s" % (ptype_hex, q(disk_path)),
        "partprobe %s >/dev/null 2>&1 || blockdev --rereadpt %s >/dev/null 2>&1 || true"
        % (q(disk_path), q(disk_path)),
        "udevadm settle >/dev/null 2>&1 || true",
        "i=0; while [ ! -b %s ] && [ $i -lt 20 ]; do sleep 1; i=$((i+1)); done" % q(part),
        "[ -b %s ] || { echo 'ERRO: particao %s nao apareceu'; exit 1; }" % (q(part), part),
        "umount %s >/dev/null 2>&1 || true" % q(part),
        "echo '== formatando FAT32 =='",
        "mkfs.vfat -F 32 -s %d -n %s %s" % (sectors_per_cluster, q(label), q(part)),
        "sync",
        "echo OK",
    ])


def run_format(disk, sectors_per_cluster, ptype_hex, label, log=None):
    """Executa o script (via pkexec se não for root). Retorna True se sucesso."""
    if not disk.formattable:
        raise OPLError("err_format_sys", dev=disk.path)
    for tool in ("sfdisk", "mkfs.vfat", "lsblk"):
        if find_tool(tool) is None:
            raise OPLError("err_format_tool", tool=tool)
    spc = safe_cluster(disk.size, sectors_per_cluster)
    if spc != sectors_per_cluster and log:
        log("AVISO: disco pequeno, cluster reduzido para %d setores" % spc)
    script = build_format_script(disk.path, spc, ptype_hex, label)
    fd, spath = tempfile.mkstemp(prefix="ps2max-fmt-", suffix=".sh")
    try:
        with os.fdopen(fd, "w") as f:
            f.write("#!/bin/sh\n" + script + "\n")
        os.chmod(spath, 0o755)
        cmd = ["/bin/sh", spath]
        if os.geteuid() != 0:
            pk = shutil.which("pkexec")
            if pk is None:
                raise OPLError("err_format_tool", tool="pkexec")
            cmd = [pk] + cmd
        if log:
            log(script)
            log("-" * 40)
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             errors="replace")
        for line in p.stdout:
            if log:
                log(line.rstrip("\n"))
        rc = p.wait()
        if rc in (126, 127) and log:
            log("pkexec retornou %d: autenticação cancelada ou nenhum agente do polkit ativo." % rc)
        elif rc != 0 and log:
            log("Falhou (código %d)." % rc)
        return rc == 0
    finally:
        _silent_remove(spath)


# --------------------------------------------------------------------------
# Teste de desempenho (botão "Teste se é possível usar essa configuração")
# --------------------------------------------------------------------------
def test_buffer(size):
    try:
        b = bytearray(size)
        del b
        return True
    except (MemoryError, OverflowError, ValueError):
        return False
