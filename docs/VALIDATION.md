# Registro de validação

## Diagnóstico inicial
A desenvolvedora confirmou 20 verificações: comunicação USB, MicroPython, acesso aos arquivos, LED interno, três canais RGB, matriz, OLED, três botões, dois eixos do joystick, dois buzzers, microfone, busca Wi-Fi e anúncio BLE. Esses testes não certificam todas as capacidades do dispositivo.

## v0.3 — validação relatada pela desenvolvedora (12/12/2026)
- [x] Alterar cor e brilho.
- [x] Desconectar a alimentação e recuperar preferências ao religar.
- [x] Desligar roteador e manter animações e botões físicos.
- [x] Religar roteador e recuperar conexão automaticamente.

## v0.4 — validação física pendente
- [ ] Inicialização e relógio no OLED.
- [ ] Horário de Brasília correto via NTP e sincronização pelo celular.
- [ ] Navegação de três telas pelo joystick.
- [ ] Interface web e controles do OLED.
- [ ] Três contrastes, modos de visibilidade e despertar temporário.
- [ ] Continuidade do relógio durante perda do Wi-Fi.
- [ ] Regressão de cores, brilho, animações e botões.
- [ ] Preferências de tela preservadas após reinicialização.
- [ ] Comportamento após perda de energia sem internet.

Aguardar pelo menos 5 s após alterar preferências antes de desligar. Registrar versão, data, ambiente, comportamento esperado/observado e evidências. Não confundir teste de host com teste físico.
