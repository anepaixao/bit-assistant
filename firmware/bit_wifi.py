import network, time

def carregar_credenciais():
    try:
        import bit_config
    except (ImportError, SyntaxError):
        return None, None
    ssid = getattr(bit_config, 'SSID', None)
    senha = getattr(bit_config, 'SENHA', None)
    if (isinstance(ssid, str) and ssid.strip() and ssid != 'NOME_DO_WIFI'
            and isinstance(senha, str) and senha and senha != 'SENHA_DO_WIFI'):
        return ssid, senha
    return None, None

class Wifi:
    def __init__(self):
        self.ssid, self.senha = carregar_credenciais()
        self.habilitado = self.ssid is not None
        self.wlan = network.WLAN(network.STA_IF)
        self.proxima = time.ticks_ms()
        self.ip = None
        self.tentando = False
        self.inicio = self.proxima
        if self.habilitado:
            self.wlan.active(True)
        else:
            self.wlan.active(False)
            print('WiFi desativado: configuracao ausente ou incompleta; modo offline ativo')

    def atualizar(self, agora):
        if not self.habilitado:
            self.ip = None
            return None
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
            try:
                self.wlan.connect(self.ssid, self.senha)
                self.tentando = True; self.inicio = agora
            except OSError:
                self.proxima = time.ticks_add(agora, 10000)
        return None

    def fechar(self):
        self.wlan.active(False)
