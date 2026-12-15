import network, time
from bit_config import SSID, SENHA

class Wifi:
    def __init__(self):
        self.wlan = network.WLAN(network.STA_IF)
        self.wlan.active(True)
        self.proxima = time.ticks_ms()
        self.ip = None
        self.tentando = False
        self.inicio = self.proxima

    def atualizar(self, agora):
        if self.wlan.isconnected():
            self.ip = self.wlan.ifconfig()[0]
            self.tentando = False
            self.proxima = agora
            return self.ip
        self.ip = None
        if self.tentando:
            if time.ticks_diff(agora,self.inicio) >= 25000:
                try: self.wlan.disconnect()
                except OSError: pass
                self.tentando = False
                self.proxima = time.ticks_add(agora, 10000)
        elif time.ticks_diff(agora,self.proxima) >= 0:
            if SSID == 'NOME_DO_WIFI' or not SSID:
                self.proxima = time.ticks_add(agora, 30000)
                return None
            try:
                self.wlan.connect(SSID,SENHA)
                self.tentando = True; self.inicio = agora
            except OSError:
                self.proxima = time.ticks_add(agora, 10000)
        return None

    def fechar(self):
        self.wlan.active(False)
