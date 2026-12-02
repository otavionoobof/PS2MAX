# Contribuindo / Contributing

Obrigado pelo interesse! / Thanks for your interest!

- **Bugs e ideias:** abra uma *issue* explicando o que aconteceu (distro, versão do GTK, passos
  para reproduzir e, se possível, o log da aba Formatar).
- **Pull requests:** rode os testes antes de enviar:
  ```bash
  python3 tests/test_core.py && python3 tests/test_gui_smoke.py && python3 tests/test_batch.py
  ```
- A lógica (ISO/UL/ul.cfg) fica em `oplutil/core.py` e não depende de GTK; a interface está em
  `oplutil/gui.py`; temas em `oplutil/theme.py`; textos em `oplutil/i18n.py` (PT-BR e English).
- Novos textos de interface devem ser adicionados nos dois idiomas.
- Ao contribuir, você concorda em licenciar sua contribuição sob a GPL v3 ou posterior.
