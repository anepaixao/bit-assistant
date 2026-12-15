# Testes automatizados

Execute na raiz do repositório, com Python 3:

    python3 -m unittest discover -s tests -v

Os testes iniciais cobrem estado, validação de parâmetros, persistência e recuperação de um JSON inválido. Eles simulam as funções de tempo do MicroPython no computador e não acessam a placa. Amplie a cobertura de iluminação, relógio e comunicação antes da v0.5. Consulte docs/VALIDATION.md para o roteiro físico.
