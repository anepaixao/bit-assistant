# Testes automatizados

Execute na raiz do repositório, com Python 3:

    python3 -m unittest discover -s tests -v

Os testes de host (CPython) utilizam *mocks/fakes* para funções de tempo e periféricos do MicroPython e **não acessam nem validam a placa física**:

- `test_state.py`: estado compartilhado, validação de parâmetros, persistência alternada e recuperação de JSON inválido.
- `test_resilience_and_safety.py` (BIT-007.1): degradação graciosa e recuperação do OLED, imposição do limite `MAX_PWM <= 40` em todos os efeitos, operação offline sem `bit_config.py` ou com configuração parcial e preservação das demais funções durante falhas.
- `test_clock.py` (BIT-007.2): contrato `weekday` `0..6` do RP2, limites temporais int32 (2025–2038), validação de pacotes NTP (incluindo Era 1 e rejeição de `sec == 0`/pacotes malformados), tratamento de exceções de socket/RTC e *wraparound* modular de 30 bits de `ticks_ms()`.
- `test_web.py` (BIT-007.3): servidor HTTP não bloqueante com `select.poll`, cabeçalhos fragmentados, envio parcial com `EAGAIN`, cliente silencioso (*preconnect*), cliente lento (*slow-loris*), timeouts, desconexões inesperadas, requisições > 2048 B (`431`), `404`/`400`, falhas de socket, limite de conexões, reconexão Wi-Fi, continuidade do laço principal e *wraparound* de 30 bits de `ticks_ms()`.

Consulte [docs/VALIDATION.md](../docs/VALIDATION.md) para os roteiros de validação física na BitDogLab.
