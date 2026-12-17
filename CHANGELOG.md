# Histórico de versões

## v0.4.1 — estabilização em andamento (sem tag definitiva)
### BIT-007.1 — Isolamento de falhas e segurança elétrica (17/12/2026)
- Degradação graciosa do OLED em `bit_display.py`: ausência de `ssd1306.py`, falha de inicialização I2C e falhas transitórias não interrompem iluminação, botões, relógio ou servidor web; recuperação periódica não bloqueante (30 s) sem excesso de logs e preservação das preferências.
- Indicador de OLED indisponível na interface web (`bit_web.py`) mantendo o design existente.
- Imposição em software do teto `MAX_PWM <= 40` em `bit_lighting.py` (tratando valores inválidos, negativos, booleanos, ausentes ou acima do limite).
- Funcionamento offline seguro na ausência ou preenchimento parcial de `bit_config.py`, mantendo o Wi-Fi desativado sem credenciais válidas (`bit_wifi.py`).
- Cobertura de testes de host ampliada (`tests/test_resilience_and_safety.py`, 14 testes totais).
- Validação física realizada em 17/12/2026 na BitDogLab (incluindo testes reais de ausência de `ssd1306.py` e ausência de `bit_config.py`), com limitações registradas em `docs/VALIDATION.md` (falhas transitórias I2C e limite `MAX_PWM` validados por testes automatizados; sem medição física de corrente).

## v0.4
- Relógio RTC, NTP e sincronização pelo celular.
- Calendário e página de conexão.
- Navegação pelo joystick, contraste e visibilidade do OLED.
- Integração com interface web e persistência da tela.
- Validada fisicamente em 17/12/2026 juntamente com a BIT-007.1.

## v0.3
- Modularização da iluminação, estado, Wi-Fi e servidor.
- Persistência de preferências, reconexão e botões offline.
- Quatro testes de regressão confirmados pela desenvolvedora.

## v0.2
- Troca de cores e transição suave; controle de duração.
- Refinamento visual, novas opções de cores.

## v0.1
- Luminária RGB, animações, brilho e controle pelo navegador.

Este histórico descreve a evolução antes da migração; não representa tags ou releases Git já criadas.
