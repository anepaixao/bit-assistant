# Arquitetura atual

A v0.4 consolida a base modular v0.3 e a atualização de relógio e display.

| Módulo | Responsabilidade |
|---|---|
| main.py | Inicialização protegida, laço cooperativo, botões, joystick, coordenação de serviços |
| bit_lighting.py | Motor da matriz RGB, sete efeitos e imposição em software do teto `MAX_PWM <= 40` |
| bit_state.py | Estado compartilhado, validação de parâmetros e persistência alternada |
| bit_wifi.py | Conexão/reconexão Wi-Fi e desativação segura sem configuração válida |
| bit_web.py | Servidor HTTP, interface HTML/CSS/JS embarcada e indicador de disponibilidade do OLED |
| bit_clock.py | RTC UTC, NTP, sincronização pelo celular e apresentação UTC-3 |
| bit_display.py | OLED, páginas, visibilidade, contraste, persistência e degradação graciosa com recuperação a cada 30 s |
| bit_config.py | Configuração local (`SSID`, `SENHA`, `MAX_PWM`), opcional para operação offline e ignorada pelo Git |
| ssd1306.py | Driver externo do OLED, instalado separadamente (ausência degradada graciosamente) |

## Fluxo
Celular → HTTP local → Sistema.aplicar → estado/display/relógio → hardware. Botões também alteram o estado. O laço principal atualiza serviços cooperativamente; o atendimento HTTP ainda pode bloquear temporariamente, devendo ser medido antes de ampliar funcionalidades.

Rotas atuais: GET / (interface), GET /state (JSON, incluindo `tela.disponivel`), GET /set (altera parâmetros). A API não possui autenticação. Preferências de luz e tela são salvas após 3 s sem alteração, em arquivos alternados, inclusive quando o OLED estiver indisponível.

## Isolamento de falhas e segurança elétrica (v0.4.1 / BIT-007.1 e BIT-007.2)
- **OLED opcional em runtime:** erros de importação de `ssd1306.py` ou `OSError` no I2C isolam apenas o display, preservando iluminação, botões, relógio e HTTP; quando há driver, o firmware tenta reconectar a cada 30 s via `ticks_ms`/`ticks_diff`.
- **Teto de PWM por software:** `bit_lighting.py` normaliza e limita `MAX_PWM` a `1..40` (fallback seguro em `40` para valores ausentes, booleanos, negativos ou inválidos) e limita cada canal RGB em `escala()`. Essa trava não substitui a medição física de corrente.
- **Modo offline sem `bit_config.py`:** ausência do arquivo ou credenciais incompletas/de exemplo mantêm `WLAN(STA_IF)` desativado e operam iluminação e botões normalmente. Ausência de `ssd1306.py` e ausência de `bit_config.py` validadas fisicamente em 17/12/2026; falhas transitórias I2C e teto `MAX_PWM` validados em testes de host (sem medição física de corrente).
- **Robustez temporal do relógio (BIT-007.2):** `bit_clock.py` usa `weekday` `0..6` no `RTC.datetime()` da porta RP2 (epoch 1970, `time.gmtime` int32 até `2147483647`), valida pacotes NTP em `extrair_ntp()` (incluindo proteção contra `sec == 0` e timestamps > 2038) e evita *wraparound* de `ticks_ms()` após longos períodos offline marcando prazos vencidos como `proxima = None`. Validada fisicamente em 18/12/2026 (com desconexões prolongadas e múltiplos *wraparounds* validados por simulação).

## Próximas decisões
Adicionar alarmes sem bloquear a iluminação e a comunicação, separar lógica testável de hardware, definir prioridade entre rotinas, temporizadores e alertas e evitar desgaste da flash. Reconhecimento de voz exige investigação separada de RAM, latência, ruído e precisão.
