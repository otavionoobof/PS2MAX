# PS2MAX - by-OTMS

🇧🇷 Português | [🇺🇸 English](#english)

Ferramenta para Linux (GTK3) que ajuda a organizar jogos de PS2 no **Open PS2 Loader (OPL)**:
converte ISO/BIN para o formato UL, recupera nomes, gerencia capas/artes e formata o pendrive
ou HD em FAT32.
<img width="997" height="744" alt="PS2MAXS" src="https://github.com/user-attachments/assets/f1caceaa-8ccd-4c39-9975-c6738733b742" />
<img width="993" height="741" alt="PS2MAXR" src="https://github.com/user-attachments/assets/9d0c8c14-5bdf-4414-ba9a-b5a416d2a4eb" />

## Recursos

- **Lista de Arquivos** – converte ISO/BIN para o formato UL (`ul.cfg` + partes de 1 GiB), com
  barra de progresso, cancelamento e download automático da capa.
- **Lista de jogos UL** – abre o `ul.cfg`, converte UL de volta para ISO, renomeia (edite a
  célula), apaga jogos e recupera o `ul.cfg` a partir das partes da pasta.
- **Lista de jogos BIN** – converte BIN (2352 bytes/setor) para ISO.
- **Capas / ART** (estilo OPL Manager) – lista de jogos do disco (`ul.cfg`, `DVD/`, `CD/`) e os
  8 slots de arte de cada jogo (capa frente/verso, ícone, fundo, logo, rótulo, capturas):
  clique para trocar, baixar ou remover. As artes seguem o padrão do OPL Manager (PNG 8 bits e tamanhos exatos) e o botão *Verificar / corrigir artes* arruma as que estiverem fora do padrão.
- **Formatar em FAT32** – só mostra discos removíveis/USB; usa `sfdisk` + `mkfs.vfat` via `pkexec`.
- **Configurações** – temas e cores personalizáveis ao vivo, idioma (PT-BR / English),
  notificações, tamanho de buffer e limite das listas.
- Banco com ~19.800 jogos para recuperar nomes pelo ID.

## Instalação

Debian / Ubuntu / Mint:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0
sudo apt install dosfstools util-linux pkexec libnotify-bin   # formatação e notificações (opcional)
```

Fedora: `sudo dnf install python3-gobject gtk3` · Arch: `sudo pacman -S python-gobject gtk3`

```bash
git clone https://github.com/otavionoobof/<nome-do-repositorio>.git
cd <nome-do-repositorio>
./ps2max.py          # ou ./install.sh para criar o atalho no menu
```

## Uso rápido

1. **Lista de Arquivos** → *Adicionar arquivos à Lista* → escolha o *Diretório de destino*
   (raiz do pendrive/HD) → *Converter arquivos*.
2. **Capas / ART** → escolha a pasta do disco → selecione um jogo → clique em um slot.
3. **Configurações** → *Cores* para mudar o tema.

As configurações ficam em `~/.config/ps2max/config.json`.

## ⚠️ Aviso sobre a formatação

Formatar apaga **todos** os dados da unidade. O programa recusa discos do sistema e pede
confirmação, mas confira sempre o dispositivo escolhido. Teste primeiro com um pendrive vazio.

## Testes

```bash
python3 tests/test_core.py && python3 tests/test_gui_smoke.py && python3 tests/test_batch.py
```

## Detalhes técnicos

- `ul.cfg`: registros de 64 bytes (nome de 32 bytes, `ul.<ID>`, nº de partes, tipo CD/DVD).
- Partes: `ul.<CRC32>.<ID>.<NN>`, de 1 GiB cada.
- O CRC32 do nome do jogo (usado pelo OPL para localizar as partes) e o formato UL foram
  conferidos a partir do executável do OPLUtil original, para seguir o mesmo padrão.

## Créditos

Inspirado no [OPLUtil](https://github.com/IsseiYoshida/OPLUtil), de Issei Yoshida, a quem
agradecemos pelo trabalho que serviu de referência para esta versão feita para Linux.

O banco de IDs/nomes de jogos vem do OPLUtil (GPLv3); as capas são baixadas do acervo público
[PS2_ART no archive.org](https://archive.org/details/PS2_ART).

Desenvolvido com a ajuda de inteligência artificial (Claude, da Anthropic).
Criado por **OTMS** – [github.com/otavionoobof](https://github.com/otavionoobof)

## Licença

GNU GPL v3 ou posterior (`GPL-3.0-or-later`). Veja o arquivo [LICENSE](LICENSE).

---

## English

A Linux (GTK3) tool that helps you organize PS2 games for **Open PS2 Loader (OPL)**: convert
ISO/BIN to the UL format, recover game names, manage covers/artwork and format your USB drive
or HD as FAT32.

### Features

- **File List** – ISO/BIN → UL (`ul.cfg` + 1 GiB parts), with progress, cancel and automatic cover download.
- **UL game list** – open `ul.cfg`, convert UL back to ISO, rename (edit the cell), delete games and rebuild `ul.cfg` from the parts in the folder.
- **BIN game list** – BIN (2352 bytes/sector) → ISO.
- **Covers / ART** (OPL Manager style) – game list from the drive (`ul.cfg`, `DVD/`, `CD/`) and the 8 art slots per game (front/back cover, icon, background, logo, label, screenshots): click to replace, download or remove. Art follows the OPL Manager standard (8-bit PNG, exact sizes) and *Check / fix art* repairs non-standard files.
- **Format as FAT32** – only lists removable/USB disks; uses `sfdisk` + `mkfs.vfat` through `pkexec`.
- **Settings** – live custom themes and colors, language (PT-BR / English), notifications, buffer size and list limit.
- Database of ~19,800 games to recover names by ID.

### Install

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0
sudo apt install dosfstools util-linux pkexec libnotify-bin   # optional: formatting, notifications
./ps2max.py          # or ./install.sh to add a menu entry
```

### ⚠️ Formatting warning

Formatting erases **all** data on the drive. The program refuses system disks and asks for
confirmation, but always double-check the selected device. Try a blank USB stick first.

### Credits

Inspired by [OPLUtil](https://github.com/IsseiYoshida/OPLUtil) by Issei Yoshida, thanks to the
author for the work that served as a reference for this Linux version.
Developed with the help of artificial intelligence (Claude, by Anthropic).
Created by **OTMS** – [github.com/otavionoobof](https://github.com/otavionoobof)

### License

GNU GPL v3 or later. See [LICENSE](LICENSE).
