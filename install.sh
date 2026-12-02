#!/bin/sh
# Instala o PS2MAX em ~/.local/share/ps2max e cria atalho no menu.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="${HOME}/.local/share/ps2max"
mkdir -p "$DEST" "${HOME}/.local/share/applications" "${HOME}/.local/bin"
cp -r "$DIR/oplutil" "$DIR/data" "$DIR/ps2max.py" "$DIR/LICENSE" "$DEST/"
sed "s#@INSTALL_DIR@#$DEST#" "$DIR/ps2max.desktop" > "${HOME}/.local/share/applications/ps2max.desktop"
ln -sf "$DEST/ps2max.py" "${HOME}/.local/bin/ps2max"
chmod +x "$DEST/ps2max.py"
echo "Instalado. Rode 'ps2max' ou procure PS2MAX no menu de aplicativos."
