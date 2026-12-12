# Changelog

## [PS2MAX 1.3.1 - by-OTMS]
### Corrigido
- Barra de progresso das tabelas ficava sem cor/invisível: agora é desenhada com as cores do
  tema escolhido (preenchimento na cor de destaque, borda e fundo com contraste garantido).

## [PS2MAX 1.3 - by-OTMS]
### Corrigido
- Capas não apareciam no OPL: agora seguem o padrão do OPL Manager v24.
  - Artes salvas como **PNG 8 bits indexado** (opção JPG nas Configurações).
  - Tamanhos exatos: ICO 128x128, COV 140x200, COV2 242x344, LAB 18x240, SCR 250x188,
    BG 640x480, LGO 300x125.
  - Download do archive.org por tipo: ICO e LGO são .png (antes pedia .jpg e falhava);
    BG e SCR usam as variantes numeradas quando não há a principal.
  - Download automático após converter: capa (COV) + disco (ICO).
- LAB é a lombada (vertical); ICO é a imagem do disco.
### Adicionado
- Botão "Verificar / corrigir artes": acha artes fora do padrão (tamanho, formato, JPG
  progressivo) e converte tudo. Cada slot mostra tamanho/formato e um aviso se estiver errado.

## [PS2MAX 1.2 - by-OTMS]
### Adicionado
- Aba "Capas / ART" no estilo de gerenciador: lista os jogos do disco (ul.cfg, DVD/, CD/) com
  busca e filtro "sem capa"; ao escolher um jogo, mostra um slot para cada arte (COV, COV2, ICO,
  BG, LGO, LAB, SCR, SCR2) com Escolher / Baixar / Remover e arrastar-e-soltar de imagens.
  Também baixa todas as artes de um jogo ou as capas faltantes de todos.
### Corrigido
- Capas eram baixadas para ART/ART (pasta duplicada).
### Alterado
- Aba Capas / ART refeita no estilo OPL Manager (lista de jogos + slots de arte).
- Página Sobre: crédito de inspiração, ajuda de IA e GitHub do autor.
- Renomeado para PS2MAX - by-OTMS.
### Corrigido
- Formatação FAT32: ferramentas em /usr/sbin e /sbin agora são encontradas por usuário comum,
  `lsblk` antigo é suportado (com plano B via /sys/block), o script espera a nova partição
  aparecer e reduz o cluster em discos pequenos.

## [Port Linux] - 2026-11-29
### Adicionado
- Versão nativa para Linux (GTK3). Não precisa de Wine.
- Seção de cores nas Configurações: 9 temas prontos e 6 cores personalizáveis
  (janela, tabelas/campos, texto, destaque, botões, cabeçalhos), aplicadas na hora e salvas.
- Download de ART, recuperação de nomes, conversões UL <-> ISO e BIN -> ISO reimplementados.
- Formatação FAT32 via sfdisk + mkfs.vfat (pkexec), restrita a discos removíveis/USB.
### Alterado
- "Notificação pop-up" (Windows XP/7) trocada por notificações do desktop (notify-send).
- As configurações ficam em ~/.config/oplutil/config.json.

## OPLUtil original (Issei Yoshida)




## [1.2.1.0] - 2020-05-31
### Adicionado
- Agora e exibido o tipo do drive selecionado na aba de formatação.
### Alterado
- Download de ART foi alterado para melhorar a compatibilidade com Windows XP e 7.
### Fixed
- Corrigido erro de Download de ART de jogos ISO e UL. erro de Imagem inválida em  libeay32.dll e ssleay32.dll. 
- Corrigido erros nos botões "Resetar Lista de arquivos" em "Lista de Arquivos", "Lista de jogos UL (ul.cfg)", "Lista de jogos BIN". erros de resetar a lista.
- Corrigido bug em "Recuperar ul.cfg". a antiga lista de jogos era mantida mesmo com a nova lista criada e os arquivos renomeados.



## [1.2.0.0] - 2020-05-23
### Adicionado
- Nova aba "Lista de jogos BIN"  Conversão de BIN em ISO separada da conversão de ISO em UL.
- Nova guia "Formatar em FAT32" para forçar o FAT32 em pendrive ou HDD USB com capacidade acima de 32 GB, o suporte é de até 2 TB para o HDD USB ou pendrive.
- O estilo padrão do OPLUtil foi adicionado abaixo do estilo 8.
- Desempenho de conversão ISO e UL ajustável com base no desempenho do seu computador. Para ajustar manualmente, acesse a configuração do OPLUtil.
- Verificador de espaço livre no local selecionado para evitar erros de falta de espaço livre no disco rígido ou no pendrive.
- Notificação pop-up para usuários do Windows 7 e Windows XP. A notificação pop-up pode ser desativada nas configurações do OPLUtil.
### Alterado
- O tamanho da lista de arquivos ISO, UL, BIN foi limitado por padrão a 8000 arquivos por lista, mas é possível aumentar o limite além de 8000 na caixa de listagem abaixo do limitador de lista.
- Agora, o indicador do item selecionado acompanha visualmente o processo de conversão da lista de arquivos.
- O desempenho da conversão ISO e UL foi aumentado.
- O desempenho do download de arte foi aprimorado.
### Fixed
- Maximizar no OPLUtil foi corrigido.
- Corrigido erro na conversão de UL para ISO na "Lista de jogos UL" .



## [1.1.1.0] - 2020-04-27
### Alterado
- Uma pasta temporária será criada para a conversão de BIN em ISO quando o processo de conversão em UL terminar a pasta será excluída.



## [1.1.0.0] - 2020-04-26
### Adicionado
- Tradução completa da interface para o inglês.
- Diálogos em inglês.
### Alterado
- Otimização e desempenho de conversão BIN, ISO, UL.
- Agora toda a ART será baixada logo após concluir todo o processo de conversão dos jogos para UL.
### Fixed
- Corrigido erro ao renomear jogos da lista de arquivos UL, os arquivos de jogos na UL foram renomeados, mas o arquivo ul.cfg não estava sendo criado novamente.



## [1.0.0.0] - 2020-04-21
- lançamento inicial.