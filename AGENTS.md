# Instruções para agentes de desenvolvimento

## Objetivo
Evoluir a Bit como assistente embarcada modular, com baixo custo, controle local e feedback visual/sonoro. O projeto é independente do HackMath, embora os aprendizados possam ser reutilizados.

## Regras obrigatórias
- Leia README, docs/ARCHITECTURE.md, docs/HARDWARE.md, docs/VALIDATION.md e docs/ROADMAP.md antes de alterar o firmware.
- Preserve as funções validadas, a identidade visual escura e harmoniosa da interface e o funcionamento offline dos botões e da iluminação.
- Não implemente conversação com IA, respostas faladas ou dependência de serviços pagos sem autorização. Alertas e lembretes usam os buzzers. Reconhecimento de palavras/comandos em português é uma investigação futura.
- Mantenha compatibilidade com MicroPython 1.25 no RP2040/Pico W. Considere 264 KB de SRAM e 2 MB de flash; não assuma compatibilidade de bibliotecas CPython.
- Não use esperas longas no laço principal; utilize ticks_ms/ticks_diff para intervalos. Preserve o teto MAX_PWM=40 até medir consumo e obter aprovação para alteração.
- Nunca leia, exiba ou versione credenciais reais; bit_config.py, JSON de estado, backups e dados locais ficam fora do Git. Use apenas bit_config.example.py como exemplo.
- O servidor local atual não tem autenticação. Não exponha à internet.
- Não instale firmware, reinicie ou modifique a placa sem autorização explícita para a operação. Use Thonny ou, após validação, mpremote.
- Separe testes de host/simulados de testes físicos. Nunca marque uma funcionalidade como validada em hardware com base só em simulação.
- Faça alterações pequenas, mantenha changelog e documentação coerentes, explique decisões e regressões. Não reescreva o projeto desnecessariamente.
- Antes de commits, execute testes disponíveis, confira sintaxe e examine o diff para segredos. Se não puder testar na placa, registre essa limitação.
- Próxima tarefa: validar v0.4 física e registrar resultados; só então evoluir para alarmes v0.5.
