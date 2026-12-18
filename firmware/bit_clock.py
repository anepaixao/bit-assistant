# RTC em UTC; interface em UTC-3 (Brasilia). RP2 MicroPython 1.25 (epoch 1970, 32-bit).
import time, socket, struct, os
from machine import RTC

FUSO_BRT_S = 10800
UTC_MIN = 1735689600        # 2025-01-01 00:00:00 UTC
UTC_MAX = 2147483647        # 2038-01-19 03:14:07 UTC (limite int32 no RP2)
NTP_EPOCH_DELTA = 2208988800
NTP_ERA_S = 4294967296
INTERVALO_TENTATIVA_MS = 60000
INTERVALO_SINCRONIZADO_MS = 6 * 60 * 60 * 1000
PRAZO_NTP_MS = 2000
SERVIDORES_NTP = ('216.239.35.0', '216.239.35.4')
DIAS_SEMANA = (
    'Segunda-feira', 'Terca-feira', 'Quarta-feira',
    'Quinta-feira', 'Sexta-feira', 'Sabado', 'Domingo',
)

def extrair_ntp(dados, nonce):
    if not isinstance(dados, (bytes, bytearray)) or len(dados) < 48:
        return None
    if not nonce or dados[24:32] != nonce:
        return None
    li = dados[0] >> 6
    vn = (dados[0] >> 3) & 7
    modo = dados[0] & 7
    estrato = dados[1]
    if li == 3 or vn not in (3, 4) or modo != 4 or not (1 <= estrato <= 15):
        return None
    sec = struct.unpack('!I', dados[40:44])[0]
    if sec == 0:
        return None
    utc = sec - NTP_EPOCH_DELTA
    if utc < 0:
        utc += NTP_ERA_S
    if not (UTC_MIN <= utc <= UTC_MAX):
        return None
    return utc

class Clock:
    def __init__(self):
        self.rtc = RTC()
        try:
            t = time.gmtime()
            agora_utc = int(time.time())
            rtc_ok = t[0] >= 2025 and UTC_MIN <= agora_utc <= UTC_MAX
        except (OverflowError, ValueError, OSError):
            rtc_ok = False
        self.fonte = 'rtc' if rtc_ok else 'pendente'
        self.proxima = None
        self.sock = None
        self.prazo = time.ticks_ms()
        self.nonce = None
        self.servidor = 0

    def valido(self):
        return self.fonte != 'pendente'

    def ajustar(self, utc, fonte):
        if type(utc) is not int or not (UTC_MIN <= utc <= UTC_MAX):
            return False
        try:
            t = time.gmtime(utc)
            # Contrato RP2: (ano, mes, dia, weekday 0..6, hora, min, seg, subseg)
            self.rtc.datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))
        except (OverflowError, ValueError, OSError):
            return False
        self.fonte = fonte
        return True

    def local(self):
        if not self.valido():
            return None
        try:
            return time.gmtime(int(time.time()) - FUSO_BRT_S)
        except (OverflowError, ValueError, OSError):
            return None

    def fechar(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def celular(self, utc, agora=None):
        if self.ajustar(utc, 'celular'):
            self.fechar()
            base = time.ticks_ms() if agora is None else agora
            self.proxima = time.ticks_add(base, INTERVALO_TENTATIVA_MS)
            return True
        return False

    def atualizar(self, agora, conectado):
        if not conectado:
            self.fechar()
            if self.proxima is not None and time.ticks_diff(agora, self.proxima) >= 0:
                self.proxima = None
            return
        if self.sock is not None:
            try:
                dados = self.sock.recv(48)
            except OSError:
                if time.ticks_diff(agora, self.prazo) >= 0:
                    self.fechar()
                    self.proxima = time.ticks_add(agora, INTERVALO_TENTATIVA_MS)
                return
            self.fechar()
            self.proxima = time.ticks_add(agora, INTERVALO_TENTATIVA_MS)
            try:
                utc = extrair_ntp(dados, self.nonce)
            except (ValueError, OverflowError, TypeError):
                utc = None
            if utc is not None and self.ajustar(utc, 'ntp'):
                self.proxima = time.ticks_add(agora, INTERVALO_SINCRONIZADO_MS)
            return
        if self.proxima is not None and time.ticks_diff(agora, self.proxima) < 0:
            return
        self.proxima = time.ticks_add(agora, INTERVALO_TENTATIVA_MS)
        # IPs publicos NTP do Google, evitando DNS bloqueante no loop.
        host = SERVIDORES_NTP[self.servidor]
        self.servidor = 1 - self.servidor
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setblocking(False)
            self.sock.connect((host, 123))
            pacote = bytearray(48); pacote[0] = 0x23
            self.nonce = os.urandom(8); pacote[40:48] = self.nonce
            self.sock.send(pacote)
            self.prazo = time.ticks_add(agora, PRAZO_NTP_MS)
        except OSError:
            self.fechar()

    def status(self):
        t = self.local()
        return {'hora': '%02d:%02d' % (t[3],t[4]) if t else '--:--',
                'data': '%02d/%02d/%04d' % (t[2],t[1],t[0]) if t else '--/--/----',
                'dia': DIAS_SEMANA[t[6]] if t else '',
                'fonte': self.fonte}
