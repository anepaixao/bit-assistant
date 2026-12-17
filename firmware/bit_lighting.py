from machine import Pin
from neopixel import NeoPixel
import time, math, random

LIMITE_PWM = 40
PALETA = ((255,0,0), (0,70,255), (0,255,70), (155,53,255),
          (255,64,136), (255,160,25), (0,210,255), (255,255,255))

def normalizar_pwm(valor):
    if type(valor) is not int or valor <= 0:
        return LIMITE_PWM
    return min(LIMITE_PWM, valor)

def carregar_max_pwm():
    try:
        import bit_config
    except (ImportError, SyntaxError):
        return LIMITE_PWM
    return normalizar_pwm(getattr(bit_config, 'MAX_PWM', LIMITE_PWM))

MAX_PWM = carregar_max_pwm()

def rgb(cor):
    return tuple(int(cor[i:i+2], 16) for i in (0, 2, 4))

def escala(cor, fator=1):
    teto = normalizar_pwm(MAX_PWM)
    brilho = estado.get('brilho', 0)
    if type(brilho) is not int:
        brilho = 0
    brilho = max(0, min(100, brilho))
    k = brilho * teto / (100 * 255) * max(0, min(1, fator))
    return tuple(max(0, min(teto, int(max(0, min(255, v)) * k))) for v in cor)

def roda(pos):
    pos %= 256
    if pos < 85:
        return (255-pos*3, pos*3, 0)
    if pos < 170:
        pos -= 85
        return (0, 255-pos*3, pos*3)
    pos -= 170
    return (pos*3, 0, 255-pos*3)

def iniciar(dados):
    global estado, matriz, fase, estrelas, ultima, inicio_ciclo, chave_ciclo
    estado = dados
    matriz = NeoPixel(Pin(7), 25)
    fase = 0
    estrelas = [random.getrandbits(8) for _ in range(25)]
    ultima = None
    inicio_ciclo = time.ticks_ms()
    chave_ciclo = None
    apagar()

def apagar():
    global ultima
    matriz.fill((0,0,0)); matriz.write(); ultima = None

def desenhar():
    global fase, ultima, inicio_ciclo, chave_ciclo
    fase = (fase + 1) % 65520
    assinatura = (estado['ligada'], estado['brilho'], estado['cor'], estado['modo'])
    chave = (estado['modo'], estado['ligada'], estado['intervalo'], estado['brilho'] > 0)
    agora = time.ticks_ms()
    if chave != chave_ciclo:
        inicio_ciclo = agora
        chave_ciclo = chave
    if not estado['ligada'] or estado['brilho'] == 0:
        if assinatura != ultima:
            matriz.fill((0, 0, 0)); matriz.write()
        ultima = assinatura
        return
    modo = estado['modo']; cor = rgb(estado['cor'])
    if modo == 'fixa':
        if assinatura == ultima:
            return
        matriz.fill(escala(cor))
    elif modo == 'respirar':
        matriz.fill(escala(cor, 0.08 + 0.92*(1-math.cos(fase*2*math.pi/100))/2))
    elif modo == 'arcoiris':
        for i in range(25):
            matriz[i] = escala(roda(i*10 + fase*2))
    elif modo == 'movimento':
        centro = (fase//3) % 25
        for i in range(25):
            d = min((i-centro)%25, (centro-i)%25)
            matriz[i] = escala(cor, max(0.04, 1-d/5))
    elif modo in ('ciclo', 'transicao'):
        periodo = estado['intervalo'] * 1000
        duracao = periodo * len(PALETA)
        decorrido = max(0, time.ticks_diff(agora, inicio_ciclo))
        if decorrido >= duracao:
            decorrido %= duracao
            inicio_ciclo = time.ticks_add(agora, -decorrido)
        indice, passo = divmod(decorrido, periodo)
        cor = PALETA[indice]
        if modo == 'transicao':
            proxima = PALETA[(indice + 1) % len(PALETA)]
            t = (1 - math.cos(math.pi * passo / periodo)) / 2
            cor = tuple(int(x + (y-x)*t) for x, y in zip(cor, proxima))
        matriz.fill(escala(cor))
    elif modo == 'estrelas':
        for i in range(25):
            f = (1+math.sin(fase*0.07 + estrelas[i]*0.15))/2
            matriz[i] = escala(cor, 0.025 + 0.975*f**6)
    matriz.write()
    ultima = assinatura

