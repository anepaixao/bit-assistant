# Hardware e ambiente

BitDogLab com Raspberry Pi Pico W (RP2040, 264 KB SRAM, 2 MB flash). MicroPython v1.25.0 no ambiente original. Wi-Fi 2,4 GHz. Alimentação USB regulada de 5 V, com cabo e fonte adequados; mantenha o limite de brilho.

## Pinagem verificada nos testes da placa

| Componente | GPIO |
|---|---|
| Matriz 5×5 NeoPixel | 7 |
| LED RGB individual R/G/B | 13 / 11 / 12 |
| OLED I2C1 SDA/SCL | 14 / 15 |
| Botões A/B | 5 / 6 |
| Botão joystick | 22 |
| Eixo X/Y | 27 / 26 |
| Buzzer A/B | 21 / 10 |
| Microfone analógico | 28 |
| LED da Pico W | Pin("LED") |

OLED SSD1306 128×64: I2C 400 kHz, timeout 200000 µs (configuração validada no teste inicial do display).

## Dependência externa
Preserve o ssd1306.py existente na placa, ou obtenha um driver compatível no projeto oficial [micropython-lib](https://github.com/micropython/micropython-lib/tree/master/micropython/drivers/display/ssd1306), verificando licença e compatibilidade antes de redistribuí-lo. Ele não está incluído no repositório nesta etapa.

## Limitações
O microfone analógico foi validado como sensor de variação sonora, não como reconhecedor de voz. Wi-Fi: busca de redes e uso local testados. BLE: anúncio detectado, não uma validação integral de todas as funções Bluetooth. RTC sem bateria dedicada: hora pode ser perdida ao retirar alimentação.
