"""Testes de host (CPython) para BIT-007.1: nao validam o hardware fisico."""
import builtins
import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

FIRMWARE_DIR = str(Path(__file__).resolve().parents[1] / 'firmware')
if FIRMWARE_DIR not in sys.path:
    sys.path.insert(0, FIRMWARE_DIR)


class FakePin:
    IN = 0
    PULL_UP = 1

    def __init__(self, pin, mode=None, pull=None):
        self.pin = pin
        self.mode = mode
        self.pull = pull
        self._value = 1

    def value(self):
        return self._value


class FakeADC:
    def __init__(self, pin):
        self.pin = pin
        self._value = 32768

    def read_u16(self):
        return self._value


class FakeRTC:
    def __init__(self):
        self.ultima = None

    def datetime(self, val=None):
        if val is not None:
            self.ultima = val
        return self.ultima


class FakeI2C:
    fail_init = False

    def __init__(self, bus, sda=None, scl=None, freq=None, timeout=None):
        if FakeI2C.fail_init:
            raise OSError('I2C init error')
        self.bus = bus
        self.sda = sda
        self.scl = scl
        self.freq = freq
        self.timeout = timeout


class FakeSSD1306:
    fail_init = False
    fail_on_show = False
    fail_on_poweroff = False
    fail_on_contrast = False
    instances = []

    def __init__(self, width, height, i2c):
        if FakeSSD1306.fail_init:
            raise OSError('SSD1306 init error')
        self.width = width
        self.height = height
        self.i2c = i2c
        self.powered = True
        self.contrast_val = None
        self.draws = 0
        self.texts = []
        FakeSSD1306.instances.append(self)

    def poweroff(self):
        if FakeSSD1306.fail_on_poweroff:
            raise OSError('I2C poweroff error')
        self.powered = False

    def poweron(self):
        self.powered = True

    def contrast(self, value):
        if FakeSSD1306.fail_on_contrast:
            raise OSError('I2C contrast error')
        self.contrast_val = value

    def fill(self, color):
        self.texts = []

    def text(self, s, x, y):
        self.texts.append((s, x, y))

    def fill_rect(self, x, y, w, h, c):
        pass

    def hline(self, x, y, w, c):
        pass

    def show(self):
        if FakeSSD1306.fail_on_show:
            raise OSError('I2C show error')
        self.draws += 1


class FakeNeoPixel:
    last_instance = None

    def __init__(self, pin, count):
        self.pin = pin
        self.count = count
        self.pixels = [(0, 0, 0)] * count
        self.writes = 0
        self.max_seen = 0
        self.min_seen = 0
        FakeNeoPixel.last_instance = self

    def __setitem__(self, index, value):
        self.pixels[index] = value

    def __getitem__(self, index):
        return self.pixels[index]

    def fill(self, value):
        self.pixels = [value] * self.count

    def write(self):
        self.writes += 1
        for rgb in self.pixels:
            for ch in rgb:
                if ch > self.max_seen:
                    self.max_seen = ch
                if ch < self.min_seen:
                    self.min_seen = ch


class FakeWLAN:
    STA_IF = 0
    last_instance = None

    def __init__(self, iface):
        self.iface = iface
        self.active_calls = []
        self.connect_calls = []
        self.disconnect_calls = 0
        self.connected = False
        self.ip = '192.168.1.50'
        FakeWLAN.last_instance = self

    def active(self, val=None):
        if val is not None:
            self.active_calls.append(val)
        return self.active_calls[-1] if self.active_calls else False

    def isconnected(self):
        return self.connected

    def ifconfig(self):
        return (self.ip, '255.255.255.0', '192.168.1.1', '1.1.1.1')

    def connect(self, ssid, senha):
        self.connect_calls.append((ssid, senha))

    def disconnect(self):
        self.disconnect_calls += 1


class FakeClock:
    def __init__(self, valido=True):
        self._valido = valido
        self.sync_calls = []

    def valido(self):
        return self._valido

    def celular(self, utc):
        self.sync_calls.append(utc)

    def status(self):
        return {
            'hora': '12:34' if self._valido else '--:--',
            'data': '17/12/2026' if self._valido else '--/--/----',
            'dia': 'Quinta-feira' if self._valido else '',
            'fonte': 'ntp' if self._valido else 'pendente',
        }


def make_fake_modules(include_ssd1306=True, config_attrs=None):
    machine_mod = types.ModuleType('machine')
    machine_mod.Pin = FakePin
    machine_mod.ADC = FakeADC
    machine_mod.I2C = FakeI2C
    machine_mod.RTC = FakeRTC

    neopixel_mod = types.ModuleType('neopixel')
    neopixel_mod.NeoPixel = FakeNeoPixel

    network_mod = types.ModuleType('network')
    network_mod.WLAN = FakeWLAN
    network_mod.STA_IF = FakeWLAN.STA_IF

    mods = {
        'machine': machine_mod,
        'neopixel': neopixel_mod,
        'network': network_mod,
    }
    if include_ssd1306:
        ssd_mod = types.ModuleType('ssd1306')
        ssd_mod.SSD1306_I2C = FakeSSD1306
        mods['ssd1306'] = ssd_mod
    if config_attrs is not None:
        cfg_mod = types.ModuleType('bit_config')
        for k, v in config_attrs.items():
            setattr(cfg_mod, k, v)
        mods['bit_config'] = cfg_mod
    return mods


@contextlib.contextmanager
def blocked_imports(*names):
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in names:
            raise ImportError(f'No module named {name!r}')
        return real_import(name, globals, locals, fromlist, level)

    with patch.object(builtins, '__import__', side_effect=fake_import):
        yield


class HostHardwareTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.now = 0
        self.p1 = patch.object(time, 'ticks_ms', lambda: self.now, create=True)
        self.p2 = patch.object(time, 'ticks_diff', lambda a, b: a - b, create=True)
        self.p3 = patch.object(time, 'ticks_add', lambda a, b: a + b, create=True)
        self.p1.start()
        self.p2.start()
        self.p3.start()
        FakeI2C.fail_init = False
        FakeSSD1306.fail_init = False
        FakeSSD1306.fail_on_show = False
        FakeSSD1306.fail_on_poweroff = False
        FakeSSD1306.fail_on_contrast = False
        FakeSSD1306.instances = []
        FakeNeoPixel.last_instance = None
        FakeWLAN.last_instance = None
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, self.cwd)
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)
        self.addCleanup(self.p3.stop)

    def _fresh_import(self, module_name, fake_mods, block=()):
        to_remove = [
            module_name, 'bit_config', 'ssd1306', 'machine', 'neopixel', 'network',
            'bit_display', 'bit_lighting', 'bit_wifi', 'main',
        ]
        saved = {m: sys.modules[m] for m in to_remove if m in sys.modules}

        def restore():
            for m in to_remove:
                sys.modules.pop(m, None)
            sys.modules.update(saved)

        self.addCleanup(restore)
        for m in to_remove:
            sys.modules.pop(m, None)
        sys.modules.update(fake_mods)
        with blocked_imports(*block):
            return importlib.import_module(module_name)


class DisplayResilienceTests(HostHardwareTestCase):
    def test_missing_ssd1306_driver_degrades_gracefully_and_persists_prefs(self):
        fake_mods = make_fake_modules(include_ssd1306=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bit_display = self._fresh_import('bit_display', fake_mods, block=('ssd1306',))
            disp = bit_display.Display()
            clock = FakeClock()

            self.assertFalse(disp.disponivel)
            self.assertEqual(disp.status(0)['disponivel'], False)
            self.assertEqual(disp.status(0)['ativa'], False)

            disp.aplicar('page=calendario&contrast=64&screen=auto', 1000)
            disp.atualizar(1000, clock, '192.168.1.50')
            disp.atualizar(4000, clock, '192.168.1.50')
            disp.atualizar(60000, clock, '192.168.1.50')

        # Log de indisponibilidade deve ocorrer uma unica vez (sem spam)
        self.assertEqual(buf.getvalue().count('OLED indisponivel'), 1)
        # Preferencias continuam persistidas mesmo sem driver
        saved = json.loads(Path('bit_tela_0.json').read_text())
        self.assertEqual(saved['pagina'], 'calendario')
        self.assertEqual(saved['contraste'], 64)
        self.assertEqual(saved['politica'], 'auto')

    def test_i2c_init_failure_recovers_periodically_without_log_spam(self):
        FakeI2C.fail_init = True
        fake_mods = make_fake_modules(include_ssd1306=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bit_display = self._fresh_import('bit_display', fake_mods)
            disp = bit_display.Display()
            clock = FakeClock()

            self.assertFalse(disp.disponivel)
            self.assertEqual(len(FakeSSD1306.instances), 0)

            # Antes de 30s nao tenta reconectar
            disp.aplicar('page=rede&contrast=160', 5000)
            disp.atualizar(15000, clock, '192.168.1.50')
            self.assertFalse(disp.disponivel)

            # Aos 30s tenta reconectar e continua falhando sem duplicar log
            disp.atualizar(30000, clock, '192.168.1.50')
            self.assertFalse(disp.disponivel)
            self.assertEqual(buf.getvalue().count('OLED indisponivel'), 1)

            # Aos 60s o barramento volta e o display recupera automaticamente
            FakeI2C.fail_init = False
            disp.atualizar(60000, clock, '192.168.1.50')

        self.assertTrue(disp.disponivel)
        self.assertEqual(len(FakeSSD1306.instances), 1)
        self.assertEqual(FakeSSD1306.instances[0].contrast_val, 160)
        self.assertEqual(FakeSSD1306.instances[0].draws, 1)
        self.assertEqual(disp.dados['pagina'], 'rede')
        self.assertIn('OLED recuperado', buf.getvalue())

    def test_transient_i2c_failure_during_update_and_recovery(self):
        fake_mods = make_fake_modules(include_ssd1306=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bit_display = self._fresh_import('bit_display', fake_mods)
            disp = bit_display.Display()
            clock = FakeClock()

            self.assertTrue(disp.disponivel)
            disp.atualizar(100, clock, '192.168.1.50')
            self.assertEqual(FakeSSD1306.instances[0].draws, 1)

            # Falha transitoria no proximo show()
            FakeSSD1306.fail_on_show = True
            disp.aplicar('page=calendario', 200)
            disp.atualizar(200, clock, '192.168.1.50')
            self.assertFalse(disp.disponivel)
            self.assertFalse(disp.status(200)['ativa'])

            # Continua operando e salvando preferencias durante a queda
            disp.atualizar(3500, clock, '192.168.1.50')
            self.assertTrue(Path('bit_tela_0.json').exists())

            # Recuperacao apos intervalo de 30s
            FakeSSD1306.fail_on_show = False
            disp.atualizar(30200, clock, '192.168.1.50')

        self.assertTrue(disp.disponivel)
        self.assertTrue(disp.status(30200)['ativa'])
        self.assertEqual(FakeSSD1306.instances[-1].draws, 1)
        self.assertIn('Falha I2C no OLED', buf.getvalue())
        self.assertIn('OLED recuperado', buf.getvalue())

    def test_oled_normal_operation_and_poweroff_recovery_regression(self):
        fake_mods = make_fake_modules(include_ssd1306=True)
        with contextlib.redirect_stdout(io.StringIO()):
            bit_display = self._fresh_import('bit_display', fake_mods)
            disp = bit_display.Display()
            clock = FakeClock()

            self.assertTrue(disp.disponivel)
            disp.atualizar(100, clock, '192.168.1.50')
            self.assertEqual(FakeSSD1306.instances[0].contrast_val, 16)
            self.assertTrue(disp.status(100)['disponivel'])
            self.assertTrue(disp.status(100)['ativa'])

            # Falha ao desligar tela em modo off degrada graciosamente e recupera respeitando off
            FakeSSD1306.fail_on_poweroff = True
            disp.aplicar('screen=off', 200)
            disp.atualizar(200, clock, '192.168.1.50')
            self.assertFalse(disp.disponivel)

            FakeSSD1306.fail_on_poweroff = False
            disp.atualizar(30200, clock, '192.168.1.50')
            self.assertTrue(disp.disponivel)
            self.assertFalse(FakeSSD1306.instances[-1].powered)
            self.assertFalse(disp.status(30200)['ativa'])


class ElectricalSafetyLightingTests(HostHardwareTestCase):
    def test_normalizar_pwm_valid_and_invalid_values(self):
        fake_mods = make_fake_modules(config_attrs={'MAX_PWM': 40})
        bit_lighting = self._fresh_import('bit_lighting', fake_mods)

        self.assertEqual(bit_lighting.normalizar_pwm(1), 1)
        self.assertEqual(bit_lighting.normalizar_pwm(25), 25)
        self.assertEqual(bit_lighting.normalizar_pwm(40), 40)

        # Acima do limite seguro e limitado a 40
        self.assertEqual(bit_lighting.normalizar_pwm(41), 40)
        self.assertEqual(bit_lighting.normalizar_pwm(255), 40)
        self.assertEqual(bit_lighting.normalizar_pwm(9999), 40)

        # Valores invalidos, negativos, zero e booleanos caem no padrao seguro (40)
        for invalido in (0, -1, -100, True, False, None, '40', 30.5, [40]):
            self.assertEqual(bit_lighting.normalizar_pwm(invalido), 40)

    def test_all_effects_respect_pwm_ceiling_even_with_unsafe_config(self):
        fake_mods = make_fake_modules(config_attrs={'MAX_PWM': 255})
        bit_lighting = self._fresh_import('bit_lighting', fake_mods)
        self.assertEqual(bit_lighting.MAX_PWM, 40)

        from bit_state import MODOS
        dados = {'ligada': True, 'cor': 'ffffff', 'brilho': 100, 'modo': 'fixa', 'intervalo': 1}
        bit_lighting.iniciar(dados)

        # Mesmo se MAX_PWM for sobrescrito indevidamente em runtime, escala() limita a 40
        bit_lighting.MAX_PWM = 255
        for modo in MODOS:
            dados['modo'] = modo
            for passo in range(12):
                self.now += 250
                bit_lighting.desenhar()

        self.assertLessEqual(FakeNeoPixel.last_instance.max_seen, 40)
        self.assertGreaterEqual(FakeNeoPixel.last_instance.min_seen, 0)
        self.assertGreater(FakeNeoPixel.last_instance.max_seen, 0)

    def test_lower_valid_max_pwm_is_respected(self):
        fake_mods = make_fake_modules(config_attrs={'MAX_PWM': 20})
        bit_lighting = self._fresh_import('bit_lighting', fake_mods)
        self.assertEqual(bit_lighting.MAX_PWM, 20)

        dados = {'ligada': True, 'cor': 'ffffff', 'brilho': 100, 'modo': 'fixa', 'intervalo': 3}
        bit_lighting.iniciar(dados)
        bit_lighting.desenhar()

        self.assertEqual(FakeNeoPixel.last_instance.max_seen, 20)


class OfflineAndConfigFallbackTests(HostHardwareTestCase):
    def test_missing_bit_config_allows_lighting_and_disables_wifi(self):
        fake_mods = make_fake_modules(include_ssd1306=True, config_attrs=None)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bit_lighting = self._fresh_import('bit_lighting', fake_mods, block=('bit_config',))
            bit_wifi = self._fresh_import('bit_wifi', fake_mods, block=('bit_config',))

            self.assertEqual(bit_lighting.MAX_PWM, 40)
            dados = {'ligada': True, 'cor': 'ffad60', 'brilho': 50, 'modo': 'fixa', 'intervalo': 3}
            bit_lighting.iniciar(dados)
            bit_lighting.desenhar()
            self.assertGreater(FakeNeoPixel.last_instance.writes, 0)
            self.assertLessEqual(FakeNeoPixel.last_instance.max_seen, 40)

            wifi = bit_wifi.Wifi()
            self.assertFalse(wifi.habilitado)
            self.assertEqual(FakeWLAN.last_instance.active_calls, [False])
            self.assertIsNone(wifi.atualizar(0))
            self.assertIsNone(wifi.atualizar(60000))
            self.assertEqual(FakeWLAN.last_instance.connect_calls, [])

    def test_partial_configs_handle_missing_fields_safely(self):
        # 1) Apenas MAX_PWM presente (sem SSID/SENHA) -> luz usa 25, Wi-Fi desativado
        fake_mods = make_fake_modules(config_attrs={'MAX_PWM': 25})
        with contextlib.redirect_stdout(io.StringIO()):
            bit_lighting = self._fresh_import('bit_lighting', fake_mods)
            bit_wifi = self._fresh_import('bit_wifi', fake_mods)
            self.assertEqual(bit_lighting.MAX_PWM, 25)
            wifi = bit_wifi.Wifi()
            self.assertFalse(wifi.habilitado)
            self.assertEqual(FakeWLAN.last_instance.active_calls, [False])

        # 2) SSID presente mas SENHA ausente ou placeholder -> Wi-Fi desativado
        for cfg in (
            {'SSID': 'RedeTeste'},
            {'SSID': 'RedeTeste', 'SENHA': ''},
            {'SSID': 'RedeTeste', 'SENHA': 'SENHA_DO_WIFI'},
            {'SSID': 'NOME_DO_WIFI', 'SENHA': 'segredo123'},
            {'SSID': '   ', 'SENHA': 'segredo123'},
        ):
            fake_mods = make_fake_modules(config_attrs=cfg)
            with contextlib.redirect_stdout(io.StringIO()):
                bit_wifi = self._fresh_import('bit_wifi', fake_mods)
                wifi = bit_wifi.Wifi()
                self.assertFalse(wifi.habilitado, msg=f'Falhou para cfg={cfg}')
                self.assertEqual(FakeWLAN.last_instance.connect_calls, [])

        # 3) SSID e SENHA validos sem MAX_PWM -> Wi-Fi ativo e MAX_PWM seguro = 40
        fake_mods = make_fake_modules(config_attrs={'SSID': 'RedeTeste', 'SENHA': 'senha_valida'})
        bit_lighting = self._fresh_import('bit_lighting', fake_mods)
        bit_wifi = self._fresh_import('bit_wifi', fake_mods)
        self.assertEqual(bit_lighting.MAX_PWM, 40)
        wifi = bit_wifi.Wifi()
        self.assertTrue(wifi.habilitado)
        self.assertEqual(FakeWLAN.last_instance.active_calls, [True])
        wifi.atualizar(0)
        self.assertEqual(FakeWLAN.last_instance.connect_calls, [('RedeTeste', 'senha_valida')])


class IntegratedResilienceTests(HostHardwareTestCase):
    def test_system_lighting_clock_and_web_work_while_oled_is_unavailable(self):
        FakeI2C.fail_init = True
        fake_mods = make_fake_modules(include_ssd1306=True, config_attrs=None)
        with contextlib.redirect_stdout(io.StringIO()):
            main_mod = self._fresh_import('main', fake_mods, block=('bit_config',))
            from bit_state import Estado
            import bit_web

            estado = Estado()
            main_mod.luz.iniciar(estado.dados)
            tela = main_mod.Display()
            clock = FakeClock()
            sistema = main_mod.Sistema(estado, clock, tela)

            self.assertFalse(tela.disponivel)

            # Comandos web continuam funcionando para iluminacao, relogio e preferencias de tela
            sistema.aplicar('color=0044ff&brightness=80&mode=respirar&page=calendario&sync=1766000000')
            main_mod.luz.desenhar()
            tela.atualizar(100, clock, None)

            dados = sistema.dados
            self.assertEqual(dados['cor'], '0044ff')
            self.assertEqual(dados['brilho'], 80)
            self.assertEqual(dados['modo'], 'respirar')
            self.assertEqual(dados['tela']['disponivel'], False)
            self.assertEqual(dados['tela']['ativa'], False)
            self.assertEqual(dados['tela']['pagina'], 'calendario')
            self.assertEqual(clock.sync_calls, [1766000000])
            self.assertLessEqual(FakeNeoPixel.last_instance.max_seen, 40)
            self.assertGreater(FakeNeoPixel.last_instance.writes, 0)

            # Interface web contem o indicador de indisponibilidade do OLED
            html = bit_web.HTML.decode('utf-8')
            self.assertIn('screensummary', html)
            self.assertIn('Indisponível', html)
            self.assertIn('Display OLED · indisponível', html)

            # Servidor HTTP responde /state normalmente informando tela indisponivel
            class FakeClient:
                def __init__(self, req):
                    self._req = req
                    self.sent = b''

                def settimeout(self, t):
                    pass

                def recv(self, n):
                    out, self._req = self._req[:n], self._req[n:]
                    return out

                def write(self, data):
                    self.sent += data
                    return len(data)

            cliente = FakeClient(b'GET /state HTTP/1.1\r\nHost: bit\r\n\r\n')
            bit_web.atender(cliente, sistema)
            _, _, body = cliente.sent.partition(b'\r\n\r\n')
            payload = json.loads(body.decode('utf-8'))
            self.assertEqual(payload['cor'], '0044ff')
            self.assertFalse(payload['tela']['disponivel'])
            self.assertFalse(payload['tela']['ativa'])
            self.assertEqual(payload['tela']['pagina'], 'calendario')

    def test_main_loop_buttons_and_animations_survive_oled_failure_and_missing_config(self):
        FakeI2C.fail_init = True
        fake_mods = make_fake_modules(include_ssd1306=False, config_attrs=None)
        pins_created = {}
        orig_pin_init = FakePin.__init__

        def track_pin(self_pin, pin, mode=None, pull=None):
            orig_pin_init(self_pin, pin, mode, pull)
            pins_created[pin] = self_pin

        class StopLoop(Exception):
            pass

        ticks = {'step': 0}

        def fake_sleep_ms(ms):
            ticks['step'] += 1
            self.now += ms
            # Pressiona Botao B (GP6) no passo 1 para trocar modo de animacao
            if ticks['step'] == 1:
                pins_created[6]._value = 0
            elif ticks['step'] == 3:
                pins_created[6]._value = 1
                # Pressiona Botao A (GP5) para desligar luz
                pins_created[5]._value = 0
            elif ticks['step'] >= 5:
                raise StopLoop()

        with contextlib.redirect_stdout(io.StringIO()):
            main_mod = self._fresh_import('main', fake_mods, block=('bit_config', 'ssd1306'))
            with patch.object(FakePin, '__init__', track_pin), \
                 patch.object(time, 'sleep_ms', fake_sleep_ms, create=True):
                with self.assertRaises(StopLoop):
                    main_mod.main()

        # Wi-Fi ficou desativado durante toda a execucao
        self.assertEqual(FakeWLAN.last_instance.connect_calls, [])
        self.assertIn(False, FakeWLAN.last_instance.active_calls)
        self.assertNotIn(True, FakeWLAN.last_instance.active_calls)
        # Matriz desenhou animacoes dentro do teto seguro e foi apagada no finally
        self.assertGreater(FakeNeoPixel.last_instance.writes, 2)
        self.assertLessEqual(FakeNeoPixel.last_instance.max_seen, 40)
        self.assertEqual(FakeNeoPixel.last_instance.pixels[0], (0, 0, 0))
        # Botoes fisicos GP5 (A) e GP6 (B) foram lidos e alteraram estado
        self.assertIn(5, pins_created)
        self.assertIn(6, pins_created)
        self.assertIn(22, pins_created)


if __name__ == '__main__':
    unittest.main()
