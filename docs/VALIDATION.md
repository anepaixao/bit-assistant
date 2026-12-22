# Registro de validação

## Diagnóstico inicial
A desenvolvedora confirmou 20 verificações: comunicação USB, MicroPython, acesso aos arquivos, LED interno, três canais RGB, matriz, OLED, três botões, dois eixos do joystick, dois buzzers, microfone, busca Wi-Fi e anúncio BLE. Esses testes não certificam todas as capacidades do dispositivo.

## v0.3 — validação relatada pela desenvolvedora (12/12/2026)
- [x] Alterar cor e brilho.
- [x] Desconectar a alimentação e recuperar preferências ao religar.
- [x] Desligar roteador e manter animações e botões físicos.
- [x] Religar roteador e recuperar conexão automaticamente.

## v0.4 + v0.4.1 / BIT-007.1 — validação física relatada pela desenvolvedora (17/12/2026)

**Ambiente:** Ubuntu 24.04.5 LTS, Raspberry Pi Pico W / BitDogLab, MicroPython v1.25.0, `mpremote 1.29.0` (`.venv`), porta `/dev/ttyACM0`. Backup local prévio mantido fora do Git (`backups/v0.3_20261217_143330/`).

### Testes físicos aprovados
- [x] Inicialização limpa na placa.
- [x] Relógio e calendário no OLED.
- [x] Navegação pelo joystick.
- [x] Interface web.
- [x] Iluminação, cores, brilho e sete animações.
- [x] Botões físicos.
- [x] Configurações do OLED (páginas, visibilidade e contrastes).
- [x] Persistência das preferências.
- [x] Funcionamento offline.
- [x] Reconexão Wi-Fi.
- [x] **P1 (driver OLED ausente):** `ssd1306.py` renomeado temporariamente; o OLED permaneceu congelado na última tela de conexão enquanto as demais funcionalidades seguiram operando normalmente e a interface web indicou a indisponibilidade do OLED. Após restaurar `ssd1306.py` e reiniciar, o display voltou ao normal.
- [x] **P7 (ausência de `bit_config.py`):** `bit_config.py` renomeado temporariamente; o OLED exibiu `OFFLINE` e todas as funções independentes da rede permaneceram operacionais. Após restaurar `bit_config.py` e reiniciar, o funcionamento normal foi recuperado.

### Testes de host (CPython, simulado — não equivale à placa)
- Validados 14 testes automatizados (`tests/test_state.py` e `tests/test_resilience_and_safety.py`), cobrindo persistência, ausência de `ssd1306.py`, falha de inicialização e falha transitória I2C com recuperação em 30 s, preservação de preferências, imposição de `MAX_PWM <= 40` em todos os efeitos e ausência/incompletude de `bit_config.py`.

### Pendências e limitações conhecidas da validação física
- [ ] Recuperação de falhas transitórias reais no barramento I2C (validada apenas por simulação; nenhuma falha elétrica foi provocada no hardware).
- [ ] Validação física do comportamento com `MAX_PWM > 40` (limite `MAX_PWM <= 40` validado apenas nos testes automatizados).
- [ ] Medição física de corrente USB com instrumento dedicado antes de qualquer revisão futura do teto de brilho.
- [ ] Registro explícito de perda de energia sem internet (se ainda não coberto separadamente).

## v0.4.1 / BIT-007.2 — validação física relatada pela desenvolvedora (18/12/2026)

**Backup local prévio (fora do Git):** `backups/bit-007.1_20261218_005649/`.

### Testes físicos aprovados
- [x] Epoch POSIX de 1970 confirmado fisicamente no RP2040 / MicroPython v1.25.0.
- [x] Limite temporal int32 de 2038 confirmado fisicamente (`2147483647` / rejeição segura acima do limite).
- [x] Contador `ticks_ms()` com valor máximo de `1073741823` ($2^{30}-1$) confirmado fisicamente.
- [x] Sincronização automática NTP funcional.
- [x] Sincronização manual pelo celular funcional.
- [x] Rejeição segura de timestamps inválidos (`2147483648`, `0` e `abc`) sem interromper a placa.
- [x] Calendário e representação do domingo funcionando corretamente.
- [x] Continuidade do relógio durante desconexão da rede.
- [x] Reconexão Wi-Fi funcional.
- [x] Preservação das funcionalidades anteriores (regressão aprovada).

### Testes de host (CPython, simulado — não equivale à placa)
- 22 testes automatizados aprovados (`tests/test_state.py`, `tests/test_resilience_and_safety.py`, `tests/test_clock.py`), incluindo validação de pacotes NTP, Era 1, exceções de socket/RTC e simulação de *wraparound* modular de 30 bits de `ticks_ms()` em cenários offline de 10 e 15 dias.

### Limitações conhecidas da validação física
- [ ] Desconexões prolongadas (> 6,21 dias) e múltiplos *wraparounds* reais de `ticks_ms()` permanecem validados apenas por simulação em host.

## v0.4.1 / BIT-007.3 — servidor HTTP não bloqueante (testes de host executados; validação física pendente)
- **Host (CPython, simulado — não equivale à placa):** validados 34 testes automatizados (incluindo 12 novos em `tests/test_web.py`), cobrindo rotas `/`, `/state` e `/set`, cabeçalhos fragmentados, envio parcial com `EAGAIN`, cliente silencioso (*preconnect*, timeout 2 s), cliente lento (*slow-loris*, timeout total 5 s), travamento no envio, EOF/reset/`POLLHUP`, erro `431` (> 2048 B), `404`, `400`, falhas de socket, limite de 3 conexões, queda/reconexão Wi-Fi, continuidade do laço principal e *wraparound* de 30 bits de `ticks_ms()`.
- [ ] Carregar `http://<IP>/` no celular durante animações (`Arco-íris` e `Respiração`) e verificar entrega integral do HTML sem engasgos perceptíveis na matriz RGB nem atraso nos botões físicos.
- [ ] Testar múltiplos recarregamentos consecutivos e abas simultâneas no celular, conferindo estabilidade sem esgotamento de sockets ou `MemoryError`.
- [ ] Testar cliente silencioso (`nc <IP> 80` sem enviar dados) e cliente lento/requisição grande (> 2048 B -> `431`), confirmando que animações, botões e outro navegador continuam responsivos e a conexão expira em ~2 s / ~5 s.
- [ ] Medir em bancada o tempo máximo de `web.atender()` por iteração (`ticks_diff`, meta <= 10 ms) e `gc.mem_free()` antes/durante/após `GET /`.
- [ ] Validar queda e retorno do roteador durante acesso web, confirmando liberação de sockets e recuperação automática do servidor.

Aguardar pelo menos 5 s após alterar preferências antes de desligar. Registrar versão, data, ambiente, comportamento esperado/observado e evidências. Não confundir teste de host com teste físico.
