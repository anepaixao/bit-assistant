"""Testes de host (CPython) para BIT-007.2 (bit_clock): nao validam o hardware fisico."""
import importlib
import socket
import struct
import sys
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

FIRMWARE_DIR = str(Path(__file__).resolve().parents[1] / 'firmware')
if FIRMWARE_DIR not in sys.path:
    sys.path.insert(0, FIRMWARE_DIR)

# Aritmetica modular exata de 30 bits do ticks_ms() no RP2040 (periodo ~12,42 dias)
TICKS_PERIOD = 1 << 30
TICKS_MAX = TICKS_PERIOD - 1
TICKS_HALF = TICKS_PERIOD >> 1


def mp_ticks_add(ticks, delta):
    return (ticks + delta) & TICKS_MAX


def mp_ticks_diff(a, b):
    return ((a - b + TICKS_HALF) & TICKS_MAX) - TICKS_HALF


class FakeRTC:
    fail_on_set = False
    last_instance = None

    def __init__(self):
        self.ultima = None
        self.historico = []
        FakeRTC.last_instance = self

    def datetime(self, val=None):
        if val is not None:
            if FakeRTC.fail_on_set:
                raise OSError('RTC write error')
            self.ultima = val
            self.historico.append(val)
        return self.ultima


class FakeUDPSocket:
    next_response = None
    fail_connect = False
    fail_send = False
    fail_close = False
    instances = []

    def __init__(self, family, stype):
        self.family = family
        self.stype = stype
        self.blocking = True
        self.connected_to = None
        self.sent = []
        self.closed = False
        FakeUDPSocket.instances.append(self)

    def setblocking(self, flag):
        self.blocking = flag

    def connect(self, addr):
        if FakeUDPSocket.fail_connect:
            raise OSError('connect failed')
        self.connected_to = addr

    def send(self, data):
        if FakeUDPSocket.fail_send:
            raise OSError('send failed')
        self.sent.append(bytes(data))
        return len(data)

    def recv(self, size):
        resp = FakeUDPSocket.next_response
        if isinstance(resp, Exception):
            raise resp
        if callable(resp):
            return resp(self)
        return resp

    def close(self):
        self.closed = True
        if FakeUDPSocket.fail_close:
            raise OSError('close failed')


def montar_pacote_ntp(utc, nonce, li=0, vn=4, modo=4, estrato=1, sec_bruto=None):
    pacote = bytearray(48)
    pacote[0] = ((li & 3) << 6) | ((vn & 7) << 3) | (modo & 7)
    pacote[1] = estrato
    pacote[24:32] = nonce
    if sec_bruto is None:
        sec = (utc + 2208988800) % 4294967296
    else:
        sec = sec_bruto
    pacote[40:44] = struct.pack('!I', sec)
    return bytes(pacote)


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.now_ticks = 0
        self.fake_utc = 1609459200  # 2021-01-01 00:00:00 UTC (cold boot RP2040)
        FakeRTC.fail_on_set = False
        FakeRTC.last_instance = None
        FakeUDPSocket.next_response = OSError('EAGAIN')
        FakeUDPSocket.fail_connect = False
        FakeUDPSocket.fail_send = False
        FakeUDPSocket.fail_close = False
        FakeUDPSocket.instances = []

        real_gmtime = time.gmtime

        def rp2_gmtime(secs=None):
            if secs is None:
                secs = self.fake_utc
            # Emula limite int32 da porta RP2 (Y2038)
            if secs > 2147483647 or secs < -2147483648:
                raise OverflowError('overflow converting long int to machine word')
            return real_gmtime(secs)

        self.patches = [
            patch.object(time, 'ticks_ms', lambda: self.now_ticks, create=True),
            patch.object(time, 'ticks_add', mp_ticks_add, create=True),
            patch.object(time, 'ticks_diff', mp_ticks_diff, create=True),
            patch.object(time, 'time', lambda: self.fake_utc),
            patch.object(time, 'gmtime', side_effect=rp2_gmtime),
            patch.object(socket, 'socket', FakeUDPSocket),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

        saved_machine = sys.modules.get('machine')
        saved_clock = sys.modules.get('bit_clock')

        def restore_mods():
            if saved_machine is None:
                sys.modules.pop('machine', None)
            else:
                sys.modules['machine'] = saved_machine
            if saved_clock is None:
                sys.modules.pop('bit_clock', None)
            else:
                sys.modules['bit_clock'] = saved_clock

        self.addCleanup(restore_mods)
        machine_mod = types.ModuleType('machine')
        machine_mod.RTC = FakeRTC
        sys.modules['machine'] = machine_mod
        sys.modules.pop('bit_clock', None)
        self.bit_clock = importlib.import_module('bit_clock')

    def test_cold_boot_starts_pending_and_valid_rtc_boot_starts_rtc(self):
        c1 = self.bit_clock.Clock()
        self.assertEqual(c1.fonte, 'pendente')
        self.assertFalse(c1.valido())
        self.assertEqual(c1.status()['hora'], '--:--')

        self.fake_utc = 1797508800  # 2026-12-17 12:00:00 UTC
        c2 = self.bit_clock.Clock()
        self.assertEqual(c2.fonte, 'rtc')
        self.assertTrue(c2.valido())

    def test_p5_rp2_weekday_contract_0_to_6_including_sunday_and_brt_rollover(self):
        clk = self.bit_clock.Clock()

        # Segunda-feira: 2026-12-14 15:00:00 UTC -> weekday 0
        seg_utc = 1797260400
        self.assertTrue(clk.ajustar(seg_utc, 'ntp'))
        self.assertEqual(FakeRTC.last_instance.ultima, (2026, 12, 14, 0, 15, 0, 0, 0))

        # Domingo: 2026-12-20 12:00:00 UTC -> weekday 6 (nao 7!)
        dom_utc = 1797768000
        self.assertTrue(clk.ajustar(dom_utc, 'ntp'))
        self.assertEqual(FakeRTC.last_instance.ultima, (2026, 12, 20, 6, 12, 0, 0, 0))
        self.fake_utc = dom_utc
        st = clk.status()
        self.assertEqual(st['dia'], 'Domingo')
        self.assertEqual(st['data'], '20/12/2026')
        self.assertEqual(st['hora'], '09:00')

        # Virada de dia/ano em UTC-3: 2027-01-01 01:30:00 UTC -> 31/12/2026 22:30 (Quinta)
        ano_novo_utc = 1798767000
        self.assertTrue(clk.ajustar(ano_novo_utc, 'celular'))
        self.fake_utc = ano_novo_utc
        st = clk.status()
        self.assertEqual(st['data'], '31/12/2026')
        self.assertEqual(st['hora'], '22:30')
        self.assertEqual(st['dia'], 'Quinta-feira')

    def test_p3_timestamp_bounds_and_invalid_inputs_never_raise(self):
        clk = self.bit_clock.Clock()

        # Limites validos exatos: UTC_MIN (2025) e UTC_MAX (2038 int32)
        self.assertTrue(clk.ajustar(self.bit_clock.UTC_MIN, 'ntp'))
        self.assertTrue(clk.ajustar(self.bit_clock.UTC_MAX, 'ntp'))

        # Entradas invalidas, fora de faixa (> 2038 / < 2025) e tipos errados
        for invalido in (
            self.bit_clock.UTC_MIN - 1,
            self.bit_clock.UTC_MAX + 1,
            4102444799,
            0,
            -100,
            True,
            False,
            None,
            '1797508800',
            1797508800.5,
        ):
            self.assertFalse(clk.ajustar(invalido, 'celular'), msg=f'Deveria rejeitar {invalido!r}')

        # Erro no hardware RTC nao derruba a aplicacao
        FakeRTC.fail_on_set = True
        self.assertFalse(clk.ajustar(1797508800, 'celular'))

    def test_p3_ntp_packet_validation_era1_and_hostile_packets(self):
        nonce = b'12345678'

        # Pacote valido VN=4 e VN=3
        valido_2026 = 1797508800
        self.assertEqual(
            self.bit_clock.extrair_ntp(montar_pacote_ntp(valido_2026, nonce, vn=4), nonce),
            valido_2026,
        )
        self.assertEqual(
            self.bit_clock.extrair_ntp(montar_pacote_ntp(valido_2026, nonce, vn=3), nonce),
            valido_2026,
        )

        # Era 1 (apos fev/2036 e antes de jan/2038): 2037-01-01 00:00:00 UTC
        era1_2037 = 2114380800
        self.assertEqual(
            self.bit_clock.extrair_ntp(montar_pacote_ntp(era1_2037, nonce), nonce),
            era1_2037,
        )

        # Casos invalidos que devem retornar None sem excecao
        casos_invalidos = [
            None,
            b'',
            b'\x00' * 47,
            montar_pacote_ntp(valido_2026, b'WRONGNON'),             # nonce incorreto
            montar_pacote_ntp(valido_2026, nonce, li=3),             # relogio nao sincronizado
            montar_pacote_ntp(valido_2026, nonce, vn=0),             # versao invalida
            montar_pacote_ntp(valido_2026, nonce, modo=3),           # modo cliente, nao servidor
            montar_pacote_ntp(valido_2026, nonce, estrato=0),        # kiss-o-death
            montar_pacote_ntp(valido_2026, nonce, estrato=16),       # estrato invalido
            montar_pacote_ntp(0, nonce, sec_bruto=0),                # sec=0 nao pode virar 2036!
            montar_pacote_ntp(1700000000, nonce),                    # anterior a 2025
            montar_pacote_ntp(2208988800, nonce),                    # 2040 (> Y2038 int32)
        ]
        for pkt in casos_invalidos:
            self.assertIsNone(self.bit_clock.extrair_ntp(pkt, nonce))

    def test_p3_ntp_runtime_handles_post_2038_and_socket_errors_without_crash(self):
        clk = self.bit_clock.Clock()

        # Envio NTP e resposta com timestamp de 2040 (causaria OverflowError no codigo anterior)
        clk.atualizar(0, True)
        self.assertEqual(len(FakeUDPSocket.instances), 1)
        FakeUDPSocket.next_response = montar_pacote_ntp(2208988800, clk.nonce)
        clk.atualizar(100, True)
        self.assertEqual(clk.fonte, 'pendente')
        self.assertIsNone(clk.sock)

        # Timeout de 2s fecha socket e reagenda em 60s
        FakeUDPSocket.next_response = OSError('EAGAIN')
        clk.atualizar(60100, True)
        self.assertIsNotNone(clk.sock)
        clk.atualizar(61500, True)
        self.assertIsNotNone(clk.sock)
        clk.atualizar(62100, True)
        self.assertIsNone(clk.sock)

        # Falha em connect/send/close nao derruba o laco
        FakeUDPSocket.fail_connect = True
        clk.atualizar(122100, True)
        self.assertIsNone(clk.sock)

        FakeUDPSocket.fail_connect = False
        FakeUDPSocket.fail_close = True
        clk.atualizar(182100, True)
        FakeUDPSocket.next_response = montar_pacote_ntp(1797508800, clk.nonce)
        clk.atualizar(182200, True)
        self.assertEqual(clk.fonte, 'ntp')
        self.assertIsNone(clk.sock)

    def test_p4_ticks_wraparound_after_prolonged_offline_and_rollover(self):
        clk = self.bit_clock.Clock()

        # 1) Boot offline por 10 dias (> 6,21 dias de meio periodo de ticks_ms 30-bit)
        t = 0
        dez_dias_ms = 10 * 24 * 60 * 60 * 1000
        passo_ms = 60 * 60 * 1000  # 1 hora por passo simulado
        for _ in range(dez_dias_ms // passo_ms):
            t = mp_ticks_add(t, passo_ms)
            clk.atualizar(t, False)

        # Ao reconectar no dia 10, NTP deve disparar imediatamente
        clk.atualizar(t, True)
        self.assertEqual(len(FakeUDPSocket.instances), 1)
        FakeUDPSocket.next_response = montar_pacote_ntp(1797508800, clk.nonce)
        t = mp_ticks_add(t, 100)
        clk.atualizar(t, True)
        self.assertEqual(clk.fonte, 'ntp')

        # 2) Queda breve de Wi-Fi (30s) nao deve disparar novo NTP imediatamente
        t = mp_ticks_add(t, 30000)
        clk.atualizar(t, False)
        t = mp_ticks_add(t, 30000)
        clk.atualizar(t, True)
        self.assertEqual(len(FakeUDPSocket.instances), 1)

        # 3) Ficar offline por 15 dias (atravessando o rollover completo de 12,42 dias / 2^30)
        quinze_dias_ms = 15 * 24 * 60 * 60 * 1000
        for _ in range(quinze_dias_ms // passo_ms):
            t = mp_ticks_add(t, passo_ms)
            clk.atualizar(t, False)

        # Ao reconectar no dia 25, NTP dispara imediatamente sem ficar travado pelo wraparound
        clk.atualizar(t, True)
        self.assertEqual(len(FakeUDPSocket.instances), 2)

    def test_p4_ntp_timeout_and_retry_across_30bit_boundary(self):
        clk = self.bit_clock.Clock()

        # Inicia 500 ms antes do rollover de 30 bits (TICKS_MAX -> 0)
        t = mp_ticks_add(TICKS_MAX, -500)
        FakeUDPSocket.next_response = OSError('EAGAIN')
        clk.atualizar(t, True)
        self.assertIsNotNone(clk.sock)

        # 1,5s depois (ja apos o rollover, t ~ 999): ainda dentro do prazo de 2s
        t = mp_ticks_add(t, 1500)
        clk.atualizar(t, True)
        self.assertIsNotNone(clk.sock)

        # 600ms depois (total 2,1s): prazo expira corretamente atraves do rollover
        t = mp_ticks_add(t, 600)
        clk.atualizar(t, True)
        self.assertIsNone(clk.sock)

        # Apos 60s do vencimento, nova tentativa dispara
        t = mp_ticks_add(t, 60000)
        clk.atualizar(t, True)
        self.assertIsNotNone(clk.sock)

    def test_phone_sync_cancels_pending_ntp_and_survives_offline_wraparound(self):
        clk = self.bit_clock.Clock()
        FakeUDPSocket.next_response = OSError('EAGAIN')
        clk.atualizar(1000, True)
        self.assertIsNotNone(clk.sock)

        self.assertTrue(clk.celular(1797508800, agora=1500))
        self.assertEqual(clk.fonte, 'celular')
        self.assertIsNone(clk.sock)

        # Fica offline por 8 dias apos sincronizacao manual
        t = 1500
        for _ in range(8 * 24):
            t = mp_ticks_add(t, 60 * 60 * 1000)
            clk.atualizar(t, False)

        # Quando o Wi-Fi retorna, pode ressincronizar imediatamente
        clk.atualizar(t, True)
        self.assertEqual(len(FakeUDPSocket.instances), 2)


if __name__ == '__main__':
    unittest.main()
