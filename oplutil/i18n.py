# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 OTMS - https://github.com/otavionoobof
# -*- coding: utf-8 -*-
"""Textos da interface: chave -> (português, inglês)."""

_lang = "pt"

S = {
    # ---- abas
    "tab_files": ("Lista de Arquivos", "File List"),
    "tab_ul": ("Lista de jogos UL (ul.cfg)", "UL Game List (ul.cfg)"),
    "tab_bin": ("Lista de jogos BIN", "BIN Game List"),
    "tab_fmt": ("Formatar em FAT32", "Format as FAT32"),
    "tab_cfg": ("Configurações do PS2MAX", "PS2MAX Settings"),
    "tab_about": ("Sobre", "About"),
    # ---- botões
    "b_dest": ("Diretório de destino", "Destination directory"),
    "b_add": ("Adicionar arquivos à Lista", "Add files to List"),
    "b_convert": ("Converter arquivos", "Convert files"),
    "b_reset": ("Resetar Lista de arquivos", "Reset File List"),
    "b_cancel": ("Cancelar Conversão", "Cancel Conversion"),
    "b_clear": ("Limpar lista", "Clear list"),
    "b_remove": ("Excluir da lista", "Remove from list"),
    "b_art_iso": ("Baixar ART para ISO", "Download ART to ISO"),
    "b_art_all": ("Baixar ART para todos os jogos", "Download ART for all games"),
    "b_name_iso": ("Recuperar nome da ISO", "Recover ISO name"),
    "b_name_all_iso": ("Recuperar nome de todas as ISO", "Recover name of all ISOs"),
    "b_open_cfg": ("Abrir Lista de jogos (ul.cfg)", "Open list of games (ul.cfg)"),
    "b_all_to_iso": ("Converter todos em ISO", "Convert all to ISO"),
    "b_one_to_iso": ("Converter jogo em ISO", "Convert game to ISO"),
    "b_del_all": ("Apagar todos os jogos", "Delete all games"),
    "b_del_one": ("Apagar jogo", "Delete game"),
    "b_name_game": ("Recuperar nome do jogo", "Recover game name"),
    "b_art_game": ("Baixar ART para jogo", "Download ART for game"),
    "b_name_all": ("Recuperar nome de todos", "Recover name of all"),
    "b_recover_cfg": ("Recuperar ul.cfg", "Recover ul.cfg"),
    "b_clear_games": ("Limpar lista de jogos", "Clear game list"),
    "b_cancel_btn": ("Cancelar", "Cancel"),
    "b_open_btn": ("Abrir", "Open"),
    "b_select_btn": ("Selecionar", "Select"),
    # ---- colunas
    "c_status": ("Status", "Status"),
    "c_id": ("ID do Jogo", "Game ID"),
    "c_name": ("Nome do jogo", "Game name"),
    "c_ftype": ("Tipo de arquivo", "File type"),
    "c_media": ("Tipo", "Type"),
    "c_size": ("Tamanho", "Size"),
    "c_parts": ("Partes", "Parts"),
    "c_progress": ("Progresso", "Progress"),
    "c_path": ("Caminho completo", "Full path"),
    # ---- informações
    "i_games": ("Total de jogos", "Total games"),
    "i_total": ("Tamanho total dos jogos", "Total size of games"),
    "i_free": ("Espaço livre do Disco", "Free disk space"),
    "i_disk": ("Tamanho total do Disco", "Total disk size"),
    "l_dir": ("Diretório:", "Directory:"),
    "p_creating_ul": ("Criando arquivo UL", "Creating UL file"),
    "p_creating_iso": ("Criando arquivo ISO", "Creating ISO file"),
    "p_done": ("Processado", "Processed"),
    "p_left": ("Restante", "Remaining"),
    "p_total": ("Tamanho total", "Total size"),
    "p_part": ("Parte da escrita", "Write part"),
    "p_art": ("Baixando ART", "Downloading ART"),
    "p_idle": ("Aguardando", "Idle"),
    "p_overall": ("Total", "Overall"),
    # ---- status de linha
    "s_ready": ("Pronto", "Ready"),
    "s_working": ("Convertendo", "Converting"),
    "s_done": ("Concluído", "Done"),
    "s_error": ("Erro", "Error"),
    "s_cancelled": ("Cancelado", "Cancelled"),
    "s_art": ("ART", "ART"),
    # ---- diálogos / confirmações
    "d_cancel": ("Tem certeza de que deseja cancelar a conversão agora?",
                 "Are you sure you want to cancel the conversion now?"),
    "d_reset": ("Tem certeza de que deseja resetar a Lista de arquivos?",
                "Are you sure you want to reset the File List?"),
    "d_clear": ("Tem certeza de que deseja limpar a lista?",
                "Are you sure you want to clear the list?"),
    "d_del_one": ("Tem certeza de que deseja apagar {name}? Os arquivos serão removidos do disco.",
                  "Are you sure you want to delete {name}? The files will be removed from disk."),
    "d_del_all": ("Tem certeza de que deseja apagar todos os jogos? Os arquivos serão removidos do disco.",
                  "Are you sure you want to delete all games? The files will be removed from disk."),
    "d_art_one": ("Tem certeza de que deseja fazer download de ART para {name}?",
                  "Are you sure you want to download ART for {name}?"),
    "d_art_all": ("Tem certeza de que deseja fazer download de ART para todos os jogos da lista?",
                  "Are you sure you want to download ART for all games on the list?"),
    "d_name_one": ("Tem certeza de que deseja recuperar o nome de {name}?",
                   "Are you sure you want to recover the name of {name}?"),
    "d_name_all": ("Tem certeza de que deseja recuperar o nome de todos os jogos?",
                   "Are you sure you want to recover the name of all games?"),
    "d_recover_cfg": ("Tem certeza de que deseja recuperar a Lista de jogos (ul.cfg)?\n"
                      "Ela será recriada a partir dos arquivos de partes (ul.*.*.*) da pasta.",
                      "Are you sure you want to retrieve the Game List (ul.cfg)?\n"
                      "It will be rebuilt from the part files (ul.*.*.*) in the folder."),
    "d_edit": ("Tem certeza de que deseja editar: {old} → {new}?",
               "Are you sure you want to edit: {old} → {new}?"),
    "d_restore": ("Tem certeza de que deseja restaurar as configurações padrão do PS2MAX?",
                  "Are you sure you want to restore the default settings of PS2MAX?"),
    "d_format": ("Aviso: TODOS os dados na unidade {dev} serão APAGADOS!\n\n{desc}\n\n"
                 "Deseja realmente formatar?",
                 "Warning: ALL data on drive {dev} will be ERASED!\n\n{desc}\n\n"
                 "Do you really want to format?"),
    "d_quit_busy": ("Uma conversão está em andamento. Deseja cancelar e sair?",
                    "A conversion is in progress. Cancel it and quit?"),
    # ---- mensagens
    "m_done": ("Conversão concluída com sucesso.", "Conversion completed successfully."),
    "m_done_err": ("Conversão finalizada: {ok} concluído(s), {bad} com erro.",
                   "Conversion finished: {ok} done, {bad} failed."),
    "m_cancelled": ("Conversão cancelada.", "Conversion cancelled."),
    "m_art_done": ("Download de ART concluído: {ok} jogo(s) com capa, {bad} sem capa/falha.",
                   "ART download finished: {ok} game(s) with cover, {bad} missing/failed."),
    "m_names_done": ("{n} nome(s) atualizado(s).", "{n} name(s) updated."),
    "m_cfg_recovered": ("O processo de recuperação da lista de jogos (ul.cfg) foi concluído com sucesso.",
                        "The game list file retrieval process (ul.cfg) was completed successfully."),
    "m_deleted": ("{n} jogo(s) apagado(s).", "{n} game(s) deleted."),
    "m_loaded": ("{n} jogo(s) carregado(s) de {path}", "{n} game(s) loaded from {path}"),
    "m_added": ("{n} arquivo(s) adicionado(s).", "{n} file(s) added."),
    "m_restored": ("Configurações restauradas.", "Settings restored."),
    "m_buf_ok": ("É possível usar essa configuração ({mb} MiB).",
                 "It is possible to use this setting ({mb} MiB)."),
    "m_buf_bad": ("Não foi possível alocar {mb} MiB de memória. Use um valor menor.",
                  "Could not allocate {mb} MiB of memory. Use a smaller value."),
    "m_limit_applied": ("Limite das listas definido para {n} arquivos.",
                        "List limit set to {n} files."),
    "m_fmt_ok": ("Formatação concluída com sucesso.", "Format completed successfully."),
    "m_fmt_fail": ("A formatação falhou. Veja o log.", "Format failed. See the log."),
    "m_busy_art": ("Baixando ART…", "Downloading ART…"),
    # ---- erros de GUI
    "e_busy": ("Erro: Uma operação está em andamento, não é possível fazer isso agora.",
               "Error: An operation is in progress, it is not possible to do this now."),
    "e_no_dest": ("Erro: Selecione o local de destino.", "Error: Select the destination location."),
    "e_no_sel": ("Erro: Nenhum jogo selecionado.", "Error: No game selected."),
    "e_empty": ("Erro: A lista de jogos está vazia. Insira jogos na lista!",
                "Error: The game list is empty. Insert games into the list!"),
    "e_not_running": ("Erro: Nenhuma conversão está sendo realizada.",
                      "Error: The conversion is not being performed."),
    "e_name_db": ("Erro: O nome do jogo não foi encontrado no banco de dados.",
                  "Error: The game name could not be found in the database."),
    "e_no_art_id": ("Erro: Não é possível baixar ART para o jogo selecionado (ID inválido).",
                    "Error: It is not possible to download ART for selected game (invalid ID)."),
    "e_bin_off": ("Erro: Conversão BIN para ISO está desativada nas configurações.",
                  "Error: BIN to ISO conversion is disabled in the settings."),
    "e_no_ulcfg": ("Erro: Abra uma lista de jogos (ul.cfg) primeiro.",
                   "Error: Open a game list (ul.cfg) first."),
    "e_id_invalid": ("Erro: ID inválido. Formato esperado: SLUS_219.38",
                     "Error: Invalid ID. Expected format: SLUS_219.38"),
    "e_list_limit": ("Erro: Limite da lista atingido ({n}).", "Error: List limit reached ({n})."),
    # ---- erros do núcleo
    "err_open_iso": ("Erro: falha ao abrir o arquivo ISO: {path}",
                     "Error: failed to open the ISO file: {path}"),
    "err_open_src": ("Erro: o arquivo de origem não pôde ser aberto: {path}",
                     "Error: The source file could not be opened: {path}"),
    "err_systemcnf_read": ("Erro: falha ao ler SYSTEM.CNF do arquivo ISO: {path}",
                           "Error: failed to read SYSTEM.CNF from ISO file: {path}"),
    "err_systemcnf_parse": ("Erro: falha ao analisar SYSTEM.CNF do arquivo ISO: {path}",
                            "Error: failure to analyze SYSTEM.CNF from the ISO file: {path}"),
    "err_no_boot": ("Erro: falha ao localizar o caminho do ELF no SYSTEM.CNF: {path}",
                    "Error: failed to find the ELF path in SYSTEM.CNF: {path}"),
    "err_bin_mode": ("Erro: O Track Mode não é suportado, não parece ser um BIN de PS2 ou PSX válido: {path}",
                     "Error: Track Mode is not supported, it does not appear to be a valid PS2 or PSX BIN: {path}"),
    "err_read": ("Erro: falha ao ler os dados do arquivo: {path}",
                 "Error: failed to read data from file: {path}"),
    "err_write": ("Erro: falha na gravação em {path}: {detail}",
                  "Error: write failure at {path}: {detail}"),
    "err_no_space": ("Erro: espaço livre insuficiente (necessário {need}, livre {free}).",
                     "Error: not enough free space (need {need}, free {free})."),
    "err_dup_id": ("Erro: um jogo com o mesmo ID já está instalado na unidade: {id}",
                   "Error: a game with the same ID is already installed on the drive: {id}"),
    "err_dup_name": ("Erro: um jogo com o mesmo nome já está instalado na unidade: {name}",
                     "Error: a game with the same name is already installed on the drive: {name}"),
    "err_name_len": ("Erro: você excedeu os 32 caracteres permitidos no nome do jogo: {name}",
                     "Error: You have exceeded the 32 characters allowed in the game name: {name}"),
    "err_name_empty": ("Erro: o nome do jogo não pode ficar vazio.",
                       "Error: the game name cannot be empty."),
    "err_too_big": ("Erro: o jogo é grande demais para o formato UL.",
                    "Error: the game is too large for the UL format."),
    "err_ulcfg_open": ("Erro: ul.cfg não pôde ser aberto em {path}",
                       "Error: ul.cfg cannot be opened in {path}"),
    "err_ulcfg_save": ("Erro: ul.cfg falhou ao ser salvo em {path}: {detail}",
                       "Error: ul.cfg failed to be saved in {path}: {detail}"),
    "err_ulcfg_id": ("Erro: ID do jogo no ul.cfg é inválido! ({name})",
                     "Error: Game ID in ul.cfg is invalid! ({name})"),
    "err_ulcfg_media": ("Erro: Tipo de mídia do jogo no ul.cfg é inválido! ({name})",
                        "Error: Media type of the game in ul.cfg is invalid! ({name})"),
    "err_part_missing": ("Erro: arquivo não encontrado: {path}", "Error: file not found: {path}"),
    "err_rename": ("Erro: o arquivo não pôde ser renomeado: {detail}",
                   "Error: The file could not be renamed: {detail}"),
    "err_rename_exists": ("Erro: o arquivo não pôde ser renomeado, já existe um arquivo com o nome: {path}",
                          "Error: The file could not be renamed. A file with a name already exists: {path}"),
    "err_delete": ("Erro: o arquivo não pôde ser apagado: {path} ({detail})",
                   "Error: The file could not be deleted: {path} ({detail})"),
    "err_exists": ("Erro: o arquivo já existe: {path}", "Error: the file already exists: {path}"),
    "err_art": ("Erro: não foi possível baixar ART ({detail}).",
                "Error: It is not possible to download ART ({detail})."),
    "err_art_none": ("ART não encontrada para {id}.", "ART not found for {id}."),
    "err_format_dev": ("Erro: dispositivo inválido.", "Error: invalid device."),
    "err_format_sys": ("Erro: a unidade {dev} parece ser um disco do sistema ou não removível; "
                       "a formatação não é permitida.",
                       "Error: drive {dev} looks like a system or non-removable disk; "
                       "formatting is not allowed."),
    "err_format_tool": ("Erro: ferramenta ausente: {tool}. Instale dosfstools, util-linux e polkit (pkexec).",
                        "Error: missing tool: {tool}. Install dosfstools/util-linux/polkit."),
    # ---- FAT32
    "f_options": ("Opções", "Options"),
    "f_device": ("Dispositivos e unidades", "Devices and drives"),
    "f_cluster": ("Tamanho da unidade de alocação", "Allocation unit size"),
    "f_label": ("Rótulo do volume", "Volume label"),
    "f_pstyle": ("Estilo da partição", "Partition style"),
    "f_scheme": ("Esquema da partição", "Partition scheme"),
    "f_fs": ("Sistema de arquivos", "File system"),
    "f_capacity": ("Capacidade", "Capacity"),
    "f_refresh": ("Atualizar lista de dispositivos e unidades", "Refresh devices and drives list"),
    "f_clearlog": ("Limpar log", "Clear log"),
    "f_format": ("Formatar em FAT32", "Format as FAT32"),
    "f_log": ("Log da Formatação", "Format log"),
    "f_none": ("(nenhum dispositivo removível encontrado)", "(no removable device found)"),
    "f_note": ("Somente discos removíveis/USB são listados. Requer permissão de administrador (pkexec).",
               "Only removable/USB disks are listed. Requires administrator permission (pkexec)."),
    # ---- configurações
    "g_colors": ("Cores do PS2MAX", "PS2MAX Colors"),
    "g_style": ("Tema", "Theme"),
    "g_lang": ("Idioma do PS2MAX", "PS2MAX language"),
    "g_opts": ("Configurações", "Settings"),
    "g_limit": ("Tamanho da Lista de jogos ISO, BIN e UL", "Size of the ISO, BIN and UL game lists"),
    "g_perf": ("PS2MAX Desempenho de leitura e gravação", "PS2MAX read and write performance"),
    "g_restore": ("Restaurar as configurações padrão do PS2MAX", "Restore PS2MAX default settings"),
    "col_bg": ("Fundo da janela", "Window background"),
    "col_surface": ("Fundo de tabelas e campos", "Tables and fields background"),
    "col_fg": ("Texto", "Text"),
    "col_accent": ("Destaque (seleção, abas, progresso)", "Accent (selection, tabs, progress)"),
    "col_button": ("Botões", "Buttons"),
    "col_header": ("Barra de título, abas e cabeçalhos", "Title bar, tabs and headers"),
    "col_pick": ("Escolha a cor", "Pick a color"),
    "b_reset_colors": ("Restaurar cores do tema", "Reset theme colors"),
    "preset_custom": ("Personalizado", "Custom"),
    "preset_default": ("Padrão (claro)", "Default (light)"),
    "preset_dark": ("Escuro", "Dark"),
    "preset_oxford": ("Azul Oxford", "Oxford Blue"),
    "preset_calypso": ("Calypso", "Calypso"),
    "preset_forest": ("Floresta", "Forest"),
    "preset_sakura": ("Sakura", "Sakura"),
    "preset_neon": ("Roxo Neon", "Neon Purple"),
    "preset_sunset": ("Pôr do sol", "Sunset"),
    "preset_mono": ("Grafite (alto contraste)", "Graphite (high contrast)"),
    "o_notif": ("Notificações", "Notifications"),
    "o_art": ("Download Arte para jogos", "Download Art for games"),
    "o_bin": ("Conversão BIN para ISO", "BIN to ISO conversion"),
    "o_limit32": ("Truncar nomes com mais de 32 caracteres", "Truncate names longer than 32 characters"),
    "o_list": ("Tamanho máximo das listas:", "Maximum list size:"),
    "o_apply": ("Aplicar", "Apply"),
    "o_buf": ("Buffer de leitura e gravação (MiB):", "Read and write buffer (MiB):"),
    "o_buf_test": ("Teste se é possível usar essa configuração", "Test if this setting can be used"),
    "o_restore": ("Restaurar o PS2MAX", "Restore PS2MAX"),
    # ---- sobre
    "a_text": (
        "PS2MAX - by-OTMS\n\n"
        "O PS2MAX é uma ferramenta para Linux que ajuda a organizar jogos de PS2 no Open PS2 "
        "Loader. Com ele você converte ISO e BIN para o formato UL, transforma UL de volta em ISO, "
        "recupera os nomes dos jogos, cuida das capas e artes e formata o pendrive ou HD em "
        "FAT32.\n\n"
        "Ele nasceu da inspiração no OPLUtil, criado por Issei Yoshida "
        "(github.com/IsseiYoshida/OPLUtil). Fica aqui o agradecimento ao autor pelo trabalho, que "
        "serviu de referência para esta versão feita para Linux.\n\n"
        "Detalhes técnicos: o formato UL (ul.cfg com registros de 64 bytes e partes de 1 GiB) e o "
        "cálculo do CRC32 do nome do jogo, usado pelo OPL para localizar as partes, foram "
        "conferidos a partir do executável do OPLUtil original, para seguir o mesmo padrão.\n\n"
        "A ferramenta foi desenvolvida com a ajuda de inteligência artificial (Claude, da "
        "Anthropic).\n\n"
        "Criado por OTMS\n"
        "GitHub: github.com/otavionoobof\n\n"
        "Distribuído sob a licença GNU GPL v3 ou posterior.",
        "PS2MAX - by-OTMS\n\n"
        "PS2MAX is a Linux tool that helps you organize PS2 games for Open PS2 Loader. You can "
        "convert ISO and BIN files to the UL format, turn UL back into ISO, recover game names, "
        "manage covers and artwork, and format your USB drive or HD as FAT32.\n\n"
        "It was inspired by OPLUtil, created by Issei Yoshida "
        "(github.com/IsseiYoshida/OPLUtil). Thanks to the author for the work that served as a "
        "reference for this Linux version.\n\n"
        "Technical details: the UL format (ul.cfg with 64-byte records and 1 GiB parts) and the "
        "CRC32 calculation of the game name, used by OPL to locate the parts, were checked against "
        "the original OPLUtil executable, to follow the same standard.\n\n"
        "The tool was developed with the help of artificial intelligence (Claude, by Anthropic).\n\n"
        "Created by OTMS\n"
        "GitHub: github.com/otavionoobof\n\n"
        "Released under the GNU GPL v3 or later."),
    # ---- aba de artes (estilo OPL Manager)
    "tab_art": ("Capas / ART", "Covers / ART"),
    "l_art": ("Pasta do disco:", "Drive folder:"),
    "b_art_folder": ("Escolher pasta", "Choose folder"),
    "b_art_reload": ("Atualizar", "Refresh"),
    "b_art_missing": ("Baixar capas faltantes (todos os jogos)", "Download missing covers (all games)"),
    "b_art_all_kinds": ("Baixar todas as artes do jogo", "Download all art of the game"),
    "b_art_addid": ("Adicionar jogo por ID…", "Add game by ID…"),
    "art_games": ("Jogos", "Games"),
    "c_src": ("Origem", "Source"),
    "c_art": ("Artes", "Art"),
    "art_search": ("Buscar por nome ou ID…", "Search by name or ID…"),
    "art_zoom": ("Tamanho das artes:", "Art size:"),
    "art_resize": ("Ajustar ao tamanho padrão do OPL", "Fit to the standard OPL size"),
    "art_no_game": ("Selecione um jogo na lista", "Select a game from the list"),
    "art_slot_dl": ("Baixar", "Download"),
    "art_slot_rm": ("Remover", "Remove"),
    "art_pick_id": ("ID do jogo (ex.: SLUS_219.38):", "Game ID (e.g. SLUS_219.38):"),
    "art_pick_img": ("Escolher imagem", "Choose image"),
    "artk_COV": ("Capa (frente)", "Cover (front)"),
    "artk_COV2": ("Capa (verso)", "Cover (back)"),
    "artk_ICO": ("Disco (ícone)", "Disc (icon)"),
    "artk_BG": ("Fundo", "Background"),
    "artk_LGO": ("Logo", "Logo"),
    "artk_LAB": ("Lombada", "Spine"),
    "artk_SCR": ("Captura 1", "Screenshot 1"),
    "artk_SCR2": ("Captura 2", "Screenshot 2"),
    "d_art_remove": ("Remover {file}?", "Remove {file}?"),
    "m_art_games": ("{n} jogo(s) encontrado(s).", "{n} game(s) found."),
    "m_art_saved": ("Imagem salva: {file}", "Image saved: {file}"),
    "m_art_removed": ("Imagem removida: {file}", "Image removed: {file}"),
    "m_art_missing_none": ("Todos os jogos já têm a capa (frente).",
                           "All games already have the front cover."),
    "m_art_dl": ("Baixando {n}/{t}: {id}", "Downloading {n}/{t}: {id}"),
    "e_art_img": ("Erro: não foi possível ler a imagem escolhida.",
                  "Error: could not read the chosen image."),
    "e_art_folder": ("Erro: escolha a pasta do disco (ou a pasta ART).",
                     "Error: choose the drive folder (or the ART folder)."),
    "e_art_ids": ("Erro: a lista de jogos está vazia.", "Error: the game list is empty."),
    "err_art_bad": ("Erro: ID ou tipo de imagem inválido: {id}",
                    "Error: invalid ID or image type: {id}"),
    "g_artfmt": ("Formato das artes", "Art format"),
    "o_artfmt": ("Salvar artes como:", "Save art as:"),
    "artfmt_png8": ("PNG 8 bits indexado (padrão do OPL Manager)", "8-bit indexed PNG (OPL Manager standard)"),
    "artfmt_jpg": ("JPG", "JPG"),
    "b_art_fix": ("Verificar / corrigir artes", "Check / fix art"),
    "d_art_fix": ("{n} arte(s) fora do padrão do OPL ({probs}).\nConverter agora (tamanho certo + {fmt})?",
                  "{n} art file(s) outside the OPL standard ({probs}).\nConvert now (correct size + {fmt})?"),
    "m_art_fixed": ("Correção concluída: {ok} arte(s) corrigida(s), {bad} falha(s).",
                    "Fix finished: {ok} art file(s) fixed, {bad} failure(s)."),
    "m_art_fix_none": ("Todas as artes já estão no padrão do OPL.", "All art is already in the OPL standard."),
    "m_art_fix_prog": ("Corrigindo {n}/{t}: {id}", "Fixing {n}/{t}: {id}"),
    "art_prob_size": ("tamanho", "size"),
    "art_prob_format": ("formato", "format"),
    "art_prob_progressive": ("JPG progressivo", "progressive JPG"),
    "art_prob_unreadable": ("ilegível", "unreadable"),
    "art_tip_ok": ("Arte no padrão do OPL", "Art matches the OPL standard"),
    "art_tip_bad": ("Fora do padrão: {probs}. Use 'Verificar / corrigir artes'.",
                    "Not standard: {probs}. Use 'Check / fix art'."),
    "a_license": ("Licença", "License"),
    "a_log_en": ("Changelog - English", "Changelog - English"),
    "a_log_pt": ("Changelog - Português", "Changelog - Português"),
}

# cópia plana em ordem de definição (para o teste de cobertura)
KEYS = list(S.keys())


def set_lang(lang):
    global _lang
    _lang = "en" if lang == "en" else "pt"


def get_lang():
    return _lang


def tr(key, **kw):
    pair = S.get(key)
    if pair is None:
        return key
    s = pair[1] if _lang == "en" else pair[0]
    if kw:
        try:
            return s.format(**kw)
        except (KeyError, IndexError):
            return s
    return s
