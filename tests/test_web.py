"""Testes de host (CPython) para BIT-007.3 (bit_web nao bloqueante): nao validam hardware."""
import errno
import json
import select
import socket
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

FIRMWARE_DIR = str(Path(__file__).resolve().parents[1] / 'firmware')
if FIRMWARE_DIR not in sys.path:
    sys.path.insert(0, FIRMWARE_DIR)

import bit_web

# Aritmetica modular de 30 bits do ticks_ms() no RP2040 (confirmada fisicamente: max 1073741823)
TICKS_PERIOD = 1 << 30
TICKS_MAX = TICKS_PERIOD - 1
TICKS_HALF = TICKS_PERIOD >> 1


def mp_ticks_add(ticks, delta):
    return (ticks + delta) & TICKS_MAX


def mp_ticks_diff(a, b):
    return ((a - b + TICKS_HALF) & TICKS_MAX) - TICKS_HALF


class FakeEstado:
    def __init__(self):
        self.dados = {
            'ligada': True,
            'cor': 'ffad60',
            'brilho': 25,
            'modo': 'fixa',
            'intervalo': 3,
            'relogio': {'hora': '10:30', 'data': '18/12/2026', 'dia': 'Sexta-feira', 'fonte': 'ntp'},
            'tela': {'pagina': 'relogio', 'politica': 'sempre', 'contraste': 16, 'disponivel': True, 'ativa': True},
        }
        self.queries = []

    def aplicar(self, query):
        self.queries.append(query)
        for item in query.split('&'):
            k, sep, v = item.partition('=')
            if not sep:
                continue
            if k == 'color':
                self.dados['cor'] = v
            elif k == 'brightness':
                self.dados['brilho'] = int(v)
            elif k == 'page':
                self.dados['tela']['pagina'] = v


class FakeClientSocket:
    """Emula socket TCP nao bloqueante do MicroPython/lwIP."""

    def __init__(self, rx_chunks=None, max_send=1024, send_eagain_every=0,
                 fail_recv=None, fail_send=None, fail_setblocking=False,
                 fail_close=False, return_zero_send=False):
        self.rx_chunks = list(rx_chunks or [])
        self.max_send = max_send
        self.send_eagain_every = send_eagain_every
        self.send_calls = 0
        self.fail_recv = fail_recv
        self.fail_send = fail_send
        self.fail_setblocking = fail_setblocking
        self.fail_close = fail_close
        self.return_zero_send = return_zero_send
        self.blocking = True
        self.closed = False
        self.sent = bytearray()
        self.extra_events = 0

    def setblocking(self, flag):
        if self.fail_setblocking:
            raise OSError(errno.EIO, 'setblocking error')
        self.blocking = flag

    def recv(self, size):
        if self.fail_recv is not None:
            raise self.fail_recv
        if not self.rx_chunks:
            raise OSError(errno.EAGAIN, 'EAGAIN')
        nxt = self.rx_chunks[0]
        if nxt is None:
            self.rx_chunks.pop(0)
            raise OSError(errno.EAGAIN, 'EAGAIN')
        if isinstance(nxt, Exception):
            self.rx_chunks.pop(0)
            raise nxt
        if nxt == b'':
            self.rx_chunks.pop(0)
            return b''
        chunk = nxt[:size]
        rem = nxt[size:]
        if rem:
            self.rx_chunks[0] = rem
        else:
            self.rx_chunks.pop(0)
        return chunk

    def send(self, data):
        if self.fail_send is not None:
            raise self.fail_send
        self.send_calls += 1
        if self.return_zero_send:
            return 0
        if self.send_eagain_every and (self.send_calls % self.send_eagain_every == 0):
            raise OSError(errno.EAGAIN, 'EAGAIN')
        raw = bytes(data)
        n = min(len(raw), self.max_send)
        self.sent.extend(raw[:n])
        return n

    def close(self):
        self.closed = True
        if self.fail_close:
            raise OSError(errno.EIO, 'close error')

    def poll_events(self, mask):
        ev = self.extra_events
        if (mask & select.POLLIN) and (self.rx_chunks or self.fail_recv is not None):
            ev |= select.POLLIN
        if (mask & select.POLLOUT) and not self.closed:
            ev |= select.POLLOUT
        return ev


class FakeServerSocket:
    fail_bind = False
    fail_accept = False
    last_instance = None

    def __init__(self):
        self.options = []
        self.bound = None
        self.backlog = None
        self.blocking = True
        self.closed = False
        self.pending_clients = []
        self.extra_events = 0
        FakeServerSocket.last_instance = self

    def setsockopt(self, level, optname, value):
        self.options.append((level, optname, value))

    def bind(self, addr):
        if FakeServerSocket.fail_bind:
            raise OSError(errno.EADDRINUSE, 'address in use')
        self.bound = addr

    def listen(self, backlog):
        self.backlog = backlog

    def setblocking(self, flag):
        self.blocking = flag

    def accept(self):
        if FakeServerSocket.fail_accept:
            raise OSError(errno.EAGAIN, 'EAGAIN')
        if not self.pending_clients:
            raise OSError(errno.EAGAIN, 'EAGAIN')
        cli = self.pending_clients.pop(0)
        return cli, ('192.168.1.99', 54321)

    def close(self):
        self.closed = True

    def poll_events(self, mask):
        ev = self.extra_events
        if (mask & select.POLLIN) and self.pending_clients:
            ev |= select.POLLIN
        return ev


class FakePoll:
    fail_register_client = False
    fail_modify = False
    fail_poll = False
    last_instance = None

    def __init__(self):
        self.registered = {}
        FakePoll.last_instance = self

    def register(self, obj, mask):
        if FakePoll.fail_register_client and isinstance(obj, FakeClientSocket):
            raise OSError(errno.ENOMEM, 'register failed')
        self.registered[obj] = mask

    def modify(self, obj, mask):
        if FakePoll.fail_modify:
            raise OSError(errno.ENOENT, 'modify failed')
        if obj not in self.registered:
            raise OSError(errno.ENOENT, 'not registered')
        self.registered[obj] = mask

    def unregister(self, obj):
        if obj not in self.registered:
            raise KeyError(obj)
        del self.registered[obj]

    def poll(self, timeout=0):
        if FakePoll.fail_poll:
            raise OSError(errno.EIO, 'poll failed')
        out = []
        for obj, mask in list(self.registered.items()):
            ev = obj.poll_events(mask)
            if ev:
                out.append((obj, ev))
        return out


class NonBlockingWebTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        FakeServerSocket.fail_bind = False
        FakeServerSocket.fail_accept = False
        FakeServerSocket.last_instance = None
        FakePoll.fail_register_client = False
        FakePoll.fail_modify = False
        FakePoll.fail_poll = False
        FakePoll.last_instance = None

        self.patches = [
            patch.object(time, 'ticks_ms', lambda: self.now, create=True),
            patch.object(time, 'ticks_add', mp_ticks_add, create=True),
            patch.object(time, 'ticks_diff', mp_ticks_diff, create=True),
            patch.object(socket, 'socket', FakeServerSocket),
            patch.object(select, 'poll', FakePoll),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

        self.estado = FakeEstado()
        self.web = bit_web.Web()
        self.web.iniciar()

    def tearDown(self):
        self.web.fechar()

    def _run_until_closed(self, cliente, max_ticks=50, step_ms=40):
        ticks = 0
        while not cliente.closed and ticks < max_ticks:
            self.web.atender(self.estado, self.now)
            self.now = mp_ticks_add(self.now, step_ms)
            ticks += 1
        return ticks

    def test_valid_routes_state_set_and_root_html_intact(self):
        # 1) GET /state
        c_state = FakeClientSocket([b'GET /state HTTP/1.1\r\nHost: bit\r\n\r\n'])
        FakeServerSocket.last_instance.pending_clients.append(c_state)
        self._run_until_closed(c_state)
        self.assertTrue(c_state.closed)
        head, _, body = bytes(c_state.sent).partition(b'\r\n\r\n')
        self.assertIn(b'HTTP/1.1 200 OK', head)
        self.assertIn(b'application/json', head)
        payload = json.loads(body.decode('utf-8'))
        self.assertEqual(payload['cor'], 'ffad60')
        self.assertTrue(payload['tela']['disponivel'])

        # 2) GET /set?color=0044ff&brightness=50&page=calendario
        c_set = FakeClientSocket([b'GET /set?color=0044ff&brightness=50&page=calendario HTTP/1.1\r\nHost: bit\r\n\r\n'])
        FakeServerSocket.last_instance.pending_clients.append(c_set)
        self._run_until_closed(c_set)
        head, _, body = bytes(c_set.sent).partition(b'\r\n\r\n')
        self.assertIn(b'HTTP/1.1 200 OK', head)
        payload = json.loads(body.decode('utf-8'))
        self.assertEqual(payload['cor'], '0044ff')
        self.assertEqual(payload['brilho'], 50)
        self.assertEqual(payload['tela']['pagina'], 'calendario')

        # 3) GET / (HTML completo ~12 KB entregue intacto sem truncamento)
        c_root = FakeClientSocket([b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'])
        FakeServerSocket.last_instance.pending_clients.append(c_root)
        self._run_until_closed(c_root)
        head, _, body = bytes(c_root.sent).partition(b'\r\n\r\n')
        self.assertIn(b'HTTP/1.1 200 OK', head)
        self.assertIn(('Content-Length: %d' % len(bit_web.HTML)).encode(), head)
        self.assertEqual(body, bit_web.HTML)
        self.assertEqual(len(self.web.conexoes), 0)

    def test_fragmented_headers_and_partial_sends_with_eagain(self):
        # Cabecalho chega em fragmentos separados por EAGAIN (None) e envio aceita apenas 300 B com EAGAIN alternado
        req_chunks = [b'GET ', None, b'/ HTTP/', b'1.1\r\n', None, b'Host: bit\r\n', b'\r\n']
        c = FakeClientSocket(rx_chunks=req_chunks, max_send=300, send_eagain_every=3)
        FakeServerSocket.last_instance.pending_clients.append(c)

        ticks = self._run_until_closed(c, max_ticks=120, step_ms=40)
        self.assertTrue(c.closed)
        self.assertGreater(ticks, 3)
        head, _, body = bytes(c.sent).partition(b'\r\n\r\n')
        self.assertIn(b'HTTP/1.1 200 OK', head)
        self.assertEqual(body, bit_web.HTML)
        self.assertEqual(len(self.web.conexoes), 0)
        self.assertNotIn(c, FakePoll.last_instance.registered)

    def test_silent_client_preconnect_times_out_without_blocking(self):
        # Cliente abre TCP e nao envia nada (comum em preconnect de navegador movel)
        silent = FakeClientSocket(rx_chunks=[])
        FakeServerSocket.last_instance.pending_clients.append(silent)

        self.web.atender(self.estado, self.now)
        self.assertEqual(len(self.web.conexoes), 1)
        self.assertFalse(silent.closed)

        # Durante 1960 ms permanece aberto mas nao bloqueia atendimento de outros clientes
        self.now = 1960
        self.web.atender(self.estado, self.now)
        self.assertFalse(silent.closed)

        # Aos 2000 ms (TIMEOUT_INATIVIDADE_MS) e fechado e liberado
        self.now = 2000
        self.web.atender(self.estado, self.now)
        self.assertTrue(silent.closed)
        self.assertEqual(len(self.web.conexoes), 0)
        self.assertNotIn(silent, FakePoll.last_instance.registered)

    def test_slow_loris_client_closed_by_total_timeout(self):
        # Cliente lento envia 1 byte a cada 500 ms tentando manter a conexao viva indefinidamente
        slow = FakeClientSocket(rx_chunks=[])
        FakeServerSocket.last_instance.pending_clients.append(slow)
        self.web.atender(self.estado, self.now)
        self.assertEqual(len(self.web.conexoes), 1)

        for t in range(500, 5000, 500):
            self.now = t
            slow.rx_chunks.append(b'A')
            self.web.atender(self.estado, self.now)
            self.assertFalse(slow.closed)

        # Ao atingir TIMEOUT_TOTAL_MS (5000 ms), e encerrado mesmo tendo enviado dados recentemente
        self.now = 5000
        self.web.atender(self.estado, self.now)
        self.assertTrue(slow.closed)
        self.assertEqual(len(self.web.conexoes), 0)

    def test_send_stall_timeout_closes_connection(self):
        # Socket aceita leitura mas trava no envio (send retorna 0 sempre)
        stalled = FakeClientSocket(
            rx_chunks=[b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'],
            return_zero_send=True,
        )
        FakeServerSocket.last_instance.pending_clients.append(stalled)
        self.web.atender(self.estado, 0)
        self.assertFalse(stalled.closed)

        self.now = bit_web.TIMEOUT_INATIVIDADE_MS
        self.web.atender(self.estado, self.now)
        self.assertTrue(stalled.closed)
        self.assertEqual(len(self.web.conexoes), 0)

    def test_unexpected_disconnections_and_poll_errors_release_resources(self):
        # 1) EOF durante leitura antes de completar cabecalho
        c_eof = FakeClientSocket(rx_chunks=[b'GET /st', b''])
        FakeServerSocket.last_instance.pending_clients.append(c_eof)
        self._run_until_closed(c_eof)
        self.assertTrue(c_eof.closed)
        self.assertEqual(bytes(c_eof.sent), b'')

        # 2) OSError (ECONNRESET) durante envio parcial
        c_rst = FakeClientSocket(
            rx_chunks=[b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'],
            fail_send=OSError(errno.ECONNRESET, 'reset'),
        )
        FakeServerSocket.last_instance.pending_clients.append(c_rst)
        self._run_until_closed(c_rst)
        self.assertTrue(c_rst.closed)

        # 3) POLLHUP / POLLERR em conexao ativa
        c_hup = FakeClientSocket(rx_chunks=[])
        FakeServerSocket.last_instance.pending_clients.append(c_hup)
        self.web.atender(self.estado, self.now)
        c_hup.extra_events = select.POLLHUP
        self.web.atender(self.estado, self.now)
        self.assertTrue(c_hup.closed)
        self.assertEqual(len(self.web.conexoes), 0)

    def test_oversized_request_returns_431_and_frees_buffer(self):
        grande = b'GET / HTTP/1.1\r\nX-Pad: ' + (b'x' * (bit_web.MAX_REQUISICAO + 200))
        c = FakeClientSocket(rx_chunks=[grande])
        FakeServerSocket.last_instance.pending_clients.append(c)
        self._run_until_closed(c)
        self.assertTrue(c.closed)
        self.assertIn(b'431 Request Header Fields Too Large', bytes(c.sent))
        self.assertEqual(len(self.web.conexoes), 0)

    def test_not_found_and_invalid_requests(self):
        casos = [
            (b'GET /nao-existe HTTP/1.1\r\nHost: bit\r\n\r\n', b'404 Not Found'),
            (b'POST /set?on=0 HTTP/1.1\r\nHost: bit\r\n\r\n', b'400 Bad Request'),
            (b'INVALID\r\n\r\n', b'400 Bad Request'),
            (b'GET /state BADPROTO\r\n\r\n', b'400 Bad Request'),
            (b'GET /caf\xe9 HTTP/1.1\r\n\r\n', b'400 Bad Request'),
        ]
        for req, esperado in casos:
            c = FakeClientSocket(rx_chunks=[req])
            FakeServerSocket.last_instance.pending_clients.append(c)
            self._run_until_closed(c)
            self.assertTrue(c.closed)
            self.assertIn(esperado, bytes(c.sent), msg=f'Falhou para req={req!r}')
        self.assertEqual(len(self.web.conexoes), 0)

    def test_socket_failures_and_max_connections_limit(self):
        # 1) Limite MAX_CONEXOES (3): 4a conexao permanece pendente na fila ate uma vaga abrir
        clientes = [FakeClientSocket(rx_chunks=[]) for _ in range(bit_web.MAX_CONEXOES + 1)]
        FakeServerSocket.last_instance.pending_clients.extend(clientes)
        self.web.atender(self.estado, 0)
        self.assertEqual(len(self.web.conexoes), bit_web.MAX_CONEXOES)
        self.assertEqual(len(FakeServerSocket.last_instance.pending_clients), 1)

        # Quando as 3 expiram, a 4a e aceita normalmente
        self.now = bit_web.TIMEOUT_INATIVIDADE_MS
        self.web.atender(self.estado, self.now)
        self.assertEqual(len(self.web.conexoes), 1)
        self.assertEqual(len(FakeServerSocket.last_instance.pending_clients), 0)
        self.web.fechar()

        # 2) Falha em bind fecha socket e propaga OSError (tratado pelo main.py)
        FakeServerSocket.fail_bind = True
        with self.assertRaises(OSError):
            self.web.iniciar()
        self.assertIsNone(self.web.servidor)
        self.assertTrue(FakeServerSocket.last_instance.closed)

        # 3) Falha em setblocking / poll.register / poll.modify / poll.poll nao derruba servidor
        FakeServerSocket.fail_bind = False
        self.web.iniciar()
        c_bad = FakeClientSocket(fail_setblocking=True)
        FakeServerSocket.last_instance.pending_clients.append(c_bad)
        self.web.atender(self.estado, self.now)
        self.assertTrue(c_bad.closed)
        self.assertEqual(len(self.web.conexoes), 0)

        FakePoll.fail_register_client = True
        c_reg = FakeClientSocket(rx_chunks=[b'GET /state HTTP/1.1\r\n\r\n'])
        FakeServerSocket.last_instance.pending_clients.append(c_reg)
        self.web.atender(self.estado, self.now)
        self.assertTrue(c_reg.closed)
        FakePoll.fail_register_client = False

        FakePoll.fail_poll = True
        self.assertEqual(self.web.atender(self.estado, self.now), 0)
        FakePoll.fail_poll = False

    def test_wifi_drop_and_reconnect_closes_inflight_and_resumes(self):
        # Cliente no meio de um download de HTML quando Wi-Fi cai
        c1 = FakeClientSocket(rx_chunks=[b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'], max_send=512)
        FakeServerSocket.last_instance.pending_clients.append(c1)
        self.web.atender(self.estado, 0)
        self.assertEqual(len(self.web.conexoes), 1)
        self.assertFalse(c1.closed)

        # Queda do Wi-Fi -> main.py chama web.fechar()
        srv_antigo = FakeServerSocket.last_instance
        self.web.fechar()
        self.assertTrue(c1.closed)
        self.assertTrue(srv_antigo.closed)
        self.assertEqual(len(self.web.conexoes), 0)
        self.assertIsNone(self.web.servidor)

        # Reconexao Wi-Fi -> main.py chama web.iniciar() e servidor volta a responder
        self.web.iniciar()
        c2 = FakeClientSocket(rx_chunks=[b'GET /state HTTP/1.1\r\nHost: bit\r\n\r\n'])
        FakeServerSocket.last_instance.pending_clients.append(c2)
        self._run_until_closed(c2)
        self.assertTrue(c2.closed)
        self.assertIn(b'HTTP/1.1 200 OK', bytes(c2.sent))

    def test_main_loop_continuity_and_per_iteration_bounds(self):
        # Simula laco principal executando animacao + botoes junto com 1 download grande + 1 cliente mudo
        c_html = FakeClientSocket(rx_chunks=[b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'], max_send=1024)
        c_mudo = FakeClientSocket(rx_chunks=[])
        FakeServerSocket.last_instance.pending_clients.extend([c_html, c_mudo])

        frames_animacao = 0
        leituras_botoes = 0
        max_passos_observado = 0

        while not c_html.closed and frames_animacao < 30:
            frames_animacao += 1
            leituras_botoes += 1
            passos = self.web.atender(self.estado, self.now)
            if passos > max_passos_observado:
                max_passos_observado = passos
            self.now = mp_ticks_add(self.now, 40)

        self.assertTrue(c_html.closed)
        self.assertLessEqual(max_passos_observado, bit_web.MAX_PASSOS_ITERACAO)
        self.assertGreaterEqual(frames_animacao, 4)
        self.assertEqual(frames_animacao, leituras_botoes)
        _, _, body = bytes(c_html.sent).partition(b'\r\n\r\n')
        self.assertEqual(body, bit_web.HTML)

    def test_30bit_ticks_wraparound_timeouts_work_across_rollover(self):
        # Conecta 500 ms antes do limite 2^30 - 1 (1073741823)
        self.now = mp_ticks_add(TICKS_MAX, -500)
        c_idle = FakeClientSocket(rx_chunks=[])
        FakeServerSocket.last_instance.pending_clients.append(c_idle)
        self.web.atender(self.estado, self.now)
        self.assertEqual(len(self.web.conexoes), 1)

        # 1500 ms depois (ja apos rollover em ~999 ms): ainda nao expirou
        self.now = mp_ticks_add(self.now, 1500)
        self.web.atender(self.estado, self.now)
        self.assertFalse(c_idle.closed)

        # +600 ms (total 2100 ms >= 2000 ms): expira corretamente atraves do rollover
        self.now = mp_ticks_add(self.now, 600)
        self.web.atender(self.estado, self.now)
        self.assertTrue(c_idle.closed)
        self.assertEqual(len(self.web.conexoes), 0)

        # Tambem valida limite de orcamento de tempo por iteracao atraves do rollover
        c_big = FakeClientSocket(rx_chunks=[b'GET / HTTP/1.1\r\nHost: bit\r\n\r\n'], max_send=512)
        FakeServerSocket.last_instance.pending_clients.append(c_big)
        relogio_passo = {'t': mp_ticks_add(TICKS_MAX, -3)}

        def avanca_ticks():
            val = relogio_passo['t']
            relogio_passo['t'] = mp_ticks_add(val, 6)  # +6 ms por chamada -> excede 10 ms apos 1 passo
            return val

        with patch.object(time, 'ticks_ms', side_effect=avanca_ticks):
            passos = self.web.atender(self.estado, relogio_passo['t'])
        self.assertLessEqual(passos, 2)


if __name__ == '__main__':
    unittest.main()
