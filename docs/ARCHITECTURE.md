# Arquitetura atual

A v0.4 consolida a base modular v0.3 e a atualização de relógio e display.

| Módulo | Responsabilidade |
|---|---|
| main.py | Inicialização, laço cooperativo, botões, joystick, coordenação de serviços |
| bit_lighting.py | Motor da matriz RGB, sete efeitos e limitação de intensidade |
| bit_state.py | Estado compartilhado, validação de parâmetros e persistência alternada |
| bit_wifi.py | Conexão/reconexão Wi-Fi |
| bit_web.py | Servidor HTTP e interface HTML/CSS/JS embarcada |
| bit_clock.py | RTC UTC, NTP, sincronização pelo celular e apresentação UTC-3 |
| bit_display.py | OLED, páginas, visibilidade, contraste e persistência |
| bit_config.py | Configuração local, ignorada pelo Git |
| ssd1306.py | Driver externo do OLED, instalado separadamente |

## Fluxo
Celular → HTTP local → Sistema.aplicar → estado/display/relógio → hardware. Botões também alteram o estado. O laço principal atualiza serviços cooperativamente; o atendimento HTTP ainda pode bloquear temporariamente, devendo ser medido antes de ampliar funcionalidades.

Rotas atuais: GET / (interface), GET /state (JSON), GET /set (altera parâmetros). A API não possui autenticação. Preferências de luz e tela são salvas após 3 s sem alteração, em arquivos alternados.

## Próximas decisões
Adicionar alarmes sem bloquear a iluminação e a comunicação, separar lógica testável de hardware, definir prioridade entre rotinas, temporizadores e alertas e evitar desgaste da flash. Reconhecimento de voz exige investigação separada de RAM, latência, ruído e precisão.
