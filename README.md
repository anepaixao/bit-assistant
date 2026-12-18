# Bit — Assistente pessoal embarcada

Projeto pessoal de sistemas embarcados e IoT desenvolvido para a BitDogLab (Raspberry Pi Pico W). A Bit começou como uma luminária inteligente e evolui para uma assistente de mesa modular, com controle local, informação no OLED e alertas luminosos e sonoros.

## Estado do projeto

- **v0.3:** iluminação, sete efeitos, interface web, persistência e reconexão Wi-Fi validados na placa pela desenvolvedora.
- **v0.4:** relógio, calendário e controles do OLED validados fisicamente na placa (17/12/2026).
- **v0.4.1 (em andamento):** ciclo de estabilização antes da v0.5; etapas **BIT-007.1** (isolamento de falhas do OLED, teto `MAX_PWM <= 40` e modo offline sem `bit_config.py`) e **BIT-007.2** (robustez do relógio, limites int32/RP2, validação NTP e proteção contra *wraparound* de `ticks_ms()`) validadas fisicamente (17–18/12/2026) com limitações registradas em [docs/VALIDATION.md](docs/VALIDATION.md).

## Funcionalidades

- Controle pelo navegador na mesma rede Wi-Fi.
- Cores RGB, brilho, modo noturno e animações.
- Controles físicos independentes da rede.
- Preferências persistentes na flash.
- Relógio e calendário com sincronização NTP ou pelo celular (v0.4).

Alarmes, temporizador, Pomodoro e reconhecimento de comandos de voz são funcionalidades planejadas. Não há conversação com IA nem respostas faladas no escopo atual.

## Instalação

1. Use uma BitDogLab com Pico W e MicroPython (ambiente original: v1.25.0).
2. Clone este repositório.
3. Copie `firmware/bit_config.example.py` para `firmware/bit_config.py` e preencha sua rede Wi-Fi de 2,4 GHz localmente. Nunca publique esse arquivo.
4. Obtenha o driver MicroPython SSD1306 conforme as instruções em [hardware](docs/HARDWARE.md). Preserve o driver compatível se já estiver na placa.
5. No Thonny, transfira os módulos de `firmware/` à raiz da Pico W, exceto o arquivo de exemplo. Transfira `main.py` por último e reinicie a alimentação.
6. Acesse pelo navegador o IP mostrado na tela de conexão da Bit.

Para atualizar a v0.3, preserve as credenciais, o driver e os arquivos JSON locais.

## Segurança e limitações

O servidor HTTP local não tem autenticação. Use uma rede confiável; não encaminhe a porta 80 para a internet. O relógio interno não possui bateria de reserva e pode precisar de nova sincronização após perda de energia. O reconhecimento de voz embarcado ainda é experimental. Não ultrapasse o limite de brilho definido no firmware.

## Documentação

- [Visão do projeto](docs/PROJECT.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Hardware](docs/HARDWARE.md)
- [Roadmap](docs/ROADMAP.md)
- [Validação](docs/VALIDATION.md)
- [Histórico de versões](CHANGELOG.md)
- [Orientações para agentes](AGENTS.md)
- [Contribuições](CONTRIBUTING.md)

## Autoria e licenças

Projeto de Ane Paixão. A licença do código próprio será formalizada após revisão; bibliotecas externas não são incluídas nesta importação e mantêm suas respectivas licenças.
