# Histórico de versões

## v0.4.1 — estabilização em andamento (sem tag definitiva)
### BIT-007.3 — Servidor HTTP não bloqueante (em revisão — validação física pendente)
- Substituído o atendimento síncrono em `firmware/bit_web.py` por máquina de estados cooperativa não bloqueante (`LENDO` → `PROCESSANDO` → `ENVIANDO` → `FECHADA`) usando `socket.setblocking(False)` e `select.poll(0)` (`POLLIN`/`POLLOUT`/`POLLERR`/`POLLHUP`).
- Eliminadas esperas bloqueantes (`settimeout(0.5)`) e envio único de ~12 KB; respostas agora são transmitidas em fatias `memoryview` de até 1024 B sem cópia extra do `HTML`.
- Impostos limites explícitos por conexão e por iteração: `MAX_CONEXOES=3`, `MAX_REQUISICAO=2048` B (`431 Request Header Fields Too Large`), `TIMEOUT_INATIVIDADE_MS=2000` ms, `TIMEOUT_TOTAL_MS=5000` ms, `MAX_PASSOS_ITERACAO=4` e `ORCAMENTO_ITERACAO_MS=10` ms com `ticks_ms`/`ticks_diff`.
- Atualizado `firmware/main.py` para passar `agora` ao `web.atender(sistema, agora)` mantendo compatibilidade e preservando integralmente a interface web atual.
- Criada suíte `tests/test_web.py` (12 testes; 34 testes totais aprovados em host).
- Estado: desenvolvido e testado em host (CPython); validação física pendente.

### BIT-007.2 — Robustez do relógio (18/12/2026)
- Alinhado `RTC.datetime()` em `bit_clock.py` ao contrato da porta RP2 (`weekday` em `0..6`, corrigindo `t[6]+1`).
- Imposto limite temporal compatível com `time.gmtime()` de 32 bits no RP2 (`UTC_MIN` = 2025-01-01 até `UTC_MAX` = 2038-01-19 / `2147483647`), rejeitando tipos/faixas inválidas e protegendo `ajustar()`, `local()`, `fechar()` e `atualizar()` contra `OverflowError`, `ValueError` e `OSError`.
- Extraída e endurecida a validação de pacotes NTP (`extrair_ntp`): valida versão (`VN` 3 ou 4), modo, estrato, `LI`, *nonce*, rejeita *transmit timestamp* zerado (`sec == 0`, evitando salto falso para 2036) e preserva *rollover* de Era 1 até o limite int32.
- Corrigido *wraparound* de `ticks_ms()` (30 bits / ~12,42 dias no RP2040) em períodos offline prolongados (> 6,21 dias), zerando a agenda vencida (`proxima = None`) enquanto desconectado.
- Adicionada suíte de testes de host `tests/test_clock.py` (22 testes totais).
- Validação física realizada em 18/12/2026 na BitDogLab (epoch 1970, limite 2038, máximo de `ticks_ms()` = `1073741823`, NTP, celular, rejeição de `2147483648`/`0`/`abc`, domingo, continuidade offline e regressões); desconexões prolongadas e múltiplos *wraparounds* permanecem validados apenas por simulação.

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
