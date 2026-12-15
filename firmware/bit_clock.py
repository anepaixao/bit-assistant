# RTC em UTC; interface em UTC-3 (Brasilia). RP2 MicroPython 1.25.
import time, socket, struct, os
from machine import RTC

class Clock:
    def __init__(self):
        self.rtc = RTC()
        self.fonte = 'rtc' if time.gmtime()[0] >= 2025 else 'pendente'
        self.proxima = time.ticks_ms()
        self.sock = None
        self.prazo = self.proxima
        self.servidor = 0

    def valido(self):
        return self.fonte != 'pendente'

    def ajustar(self, utc, fonte):
        if not 1735689600 <= utc < 4102444800: # 2025 a 2099
            return False
        t = time.gmtime(utc)
        self.rtc.datetime((t[0], t[1], t[2], t[6]+1, t[3], t[4], t[5], 0))
        self.fonte = fonte
        return True

    def local(self):
        return time.gmtime(time.time()-10800) if self.valido() else None

    def fechar(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def celular(self, utc):
        if self.ajustar(utc, 'celular'):
            self.fechar()
            self.proxima = time.ticks_add(time.ticks_ms(), 60000)

    def atualizar(self, agora, conectado):
        if not conectado:
            self.fechar()
            return
        if self.sock is not None:
            try:
                dados = self.sock.recv(48)
            except OSError:
                if time.ticks_diff(agora, self.prazo) >= 0:
                    self.fechar()
                    self.proxima = time.ticks_add(agora, 60000)
                return
            self.fechar()
            self.proxima = time.ticks_add(agora, 60000)
            if len(dados) >= 48 and dados[0] >> 6 != 3 and dados[0] & 7 == 4 and 1 <= dados[1] <= 15 and dados[24:32] == self.nonce:
                sec = struct.unpack('!I', dados[40:44])[0]
                utc = sec - 2208988800
                if utc < 0: utc += 4294967296
                if self.ajustar(utc, 'ntp'):
                    self.proxima = time.ticks_add(agora, 6*60*60*1000)
            return
        if time.ticks_diff(agora, self.proxima) < 0: return
        self.proxima = time.ticks_add(agora, 60000)
        # IPs publicos NTP do Google, evitando DNS bloqueante no loop.
        host = ('216.239.35.0', '216.239.35.4')[self.servidor]
        self.servidor = 1-self.servidor
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setblocking(False)
            self.sock.connect((host, 123))
            pacote = bytearray(48); pacote[0] = 0x23
            self.nonce = os.urandom(8); pacote[40:48] = self.nonce
            self.sock.send(pacote)
            self.prazo = time.ticks_add(agora, 2000)
        except OSError:
            self.fechar()

    def status(self):
        t = self.local()
        return {'hora': '%02d:%02d' % (t[3],t[4]) if t else '--:--',
                'data': '%02d/%02d/%04d' % (t[2],t[1],t[0]) if t else '--/--/----',
                'dia': ('Segunda-feira','Terca-feira','Quarta-feira','Quinta-feira','Sexta-feira','Sabado','Domingo')[t[6]] if t else '',
                'fonte': self.fonte}
