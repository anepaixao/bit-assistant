"""Testes de host (CPython): não validam o hardware."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware'))
from bit_state import Estado, PADRAO, valido


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.p1 = patch.object(time, 'ticks_ms', lambda: 0, create=True)
        self.p2 = patch.object(time, 'ticks_diff', lambda a, b: a-b, create=True)
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, self.cwd)
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)

    def test_defaults(self):
        self.assertEqual(Estado().dados, PADRAO)
        self.assertTrue(valido(PADRAO))

    def test_limits(self):
        state = Estado()
        state.aplicar('on=0&color=ABCDEF&mode=ciclo&brightness=120&interval=0')
        self.assertEqual(state.dados, dict(ligada=False, cor='abcdef',
                             modo='ciclo', brilho=100, intervalo=1))
        state.aplicar('mode=invalid&color=oops&brightness=xyz')
        self.assertTrue(valido(state.dados))

    def test_save_and_recover(self):
        state = Estado()
        state.aplicar('brightness=34')
        state.atualizar(0)
        state.atualizar(2999)
        self.assertEqual(Estado().dados, PADRAO)
        state.atualizar(3000)
        self.assertEqual(Estado().dados['brilho'], 34)
        state.aplicar('brightness=45')
        state.atualizar(4000)
        state.atualizar(7000)
        self.assertEqual(Estado().dados['brilho'], 45)
        Path('bit_estado_1.json').write_text('{invalid')
        self.assertEqual(Estado().dados['brilho'], 34)


if __name__ == '__main__':
    unittest.main()
