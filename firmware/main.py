# Bit v0.4 - relogio e calendario, sem alterar o motor de iluminacao.
from machine import Pin, ADC
import time
from bit_state import Estado, MODOS
from bit_wifi import Wifi
from bit_web import Web
from bit_clock import Clock
from bit_display import Display
import bit_lighting as luz

class Sistema:
    def __init__(self, estado, clock, tela):
        self.estado=estado; self.clock=clock; self.tela=tela
    @property
    def dados(self):
        d=self.estado.dados.copy()
        d['relogio']=self.clock.status()
        d['tela']=self.tela.status(time.ticks_ms())
        return d
    def aplicar(self, query):
        self.estado.aplicar(query)
        self.tela.aplicar(query,time.ticks_ms())
        for item in query.split('&'):
            k,sep,v=item.partition('=')
            if k=='sync' and sep:
                try: self.clock.celular(int(v))
                except (ValueError,OverflowError): pass

def main():
    estado=Estado(); luz.iniciar(estado.dados)
    tela=None; clock=None; wifi=None; web=None
    try:
        tela=Display(); clock=Clock(); sistema=Sistema(estado,clock,tela)
        botoes=[Pin(n,Pin.IN,Pin.PULL_UP) for n in (5,6,22)]
        eixo=ADC(Pin(27)); direcao=0
        bruto=[p.value() for p in botoes]; estavel=bruto[:]
        agora=time.ticks_ms(); mudanca=[agora]*3
        wifi=Wifi(); web=Web(); ip_anterior=None
        proximo_servidor=agora; proximo_wifi=agora
        while True:
            agora=time.ticks_ms()
            luz.desenhar()
            for i,pino in enumerate(botoes):
                v=pino.value()
                if v!=bruto[i]: bruto[i]=v; mudanca[i]=agora
                if v!=estavel[i] and time.ticks_diff(agora,mudanca[i])>=40:
                    estavel[i]=v
                    if v==0:
                        if i==0: estado.dados['ligada']=not estado.dados['ligada']
                        elif i==1:
                            estado.dados['modo']=MODOS[(MODOS.index(estado.dados['modo'])+1)%len(MODOS)]
                            estado.dados['ligada']=True
                        else: tela.navegar(agora)
            x=eixo.read_u16()
            if direcao==0:
                if x<11000: direcao=-1; tela.navegar(agora,-1)
                elif x>54500: direcao=1; tela.navegar(agora,1)
            elif 18000<x<47500: direcao=0
            estado.atualizar(agora)
            if time.ticks_diff(agora,proximo_wifi)>=0:
                proximo_wifi=time.ticks_add(agora,500)
                ip=wifi.atualizar(agora)
                if ip!=ip_anterior:
                    web.fechar(); ip_anterior=ip; proximo_servidor=agora
                    print('Abra no celular: http://'+ip if ip else 'WiFi desconectado; botoes ativos')
                if ip and web.servidor is None and time.ticks_diff(agora,proximo_servidor)>=0:
                    try: web.iniciar()
                    except OSError as e:
                        print('Servidor indisponivel:',e); proximo_servidor=time.ticks_add(agora,5000)
            clock.atualizar(agora, bool(ip_anterior))
            tela.atualizar(agora,clock,ip_anterior)
            web.atender(sistema, agora)
            time.sleep_ms(40)
    finally:
        if clock is not None: clock.fechar()
        luz.apagar()
        if web is not None: web.fechar()
        if wifi is not None: wifi.fechar()

if __name__=='__main__': main()
