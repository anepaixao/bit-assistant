# Testes automatizados

Execute na raiz do repositório, com Python 3:

    python3 -m unittest discover -s tests -v

Os testes de host (CPython) utilizam *mocks/fakes* para funções de tempo e periféricos do MicroPython e **não acessam nem validam a placa física**:

- `test_state.py`: estado compartilhado, validação de parâmetros, persistência alternada e recuperação de JSON inválido.
- `test_resilience_and_safety.py` (BIT-007.1): degradação graciosa e recuperação do OLED, imposição do limite `MAX_PWM <= 40` em todos os efeitos, operação offline sem `bit_config.py` ou com configuração parcial e preservação das demais funções durante falhas.
- `test_clock.py` (BIT-007.2): contrato `weekday` `0..6` do RP2, limites temporais int32 (2025–2038), validação de pacotes NTP (incluindo Era 1 e rejeição de `sec == 0`/pacotes malformados), tratamento de exceções de socket/RTC e *wraparound* modular de 30 bits de `ticks_ms()`.

Amplie a cobertura do servidor HTTP (`bit_web.py`) nas próximas etapas da v0.4.1 antes da v0.5. Consulte [docs/VALIDATION.md](../docs/VALIDATION.md) para o roteiro físico.
