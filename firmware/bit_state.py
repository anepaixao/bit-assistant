# Estado compartilhado e persistencia com duas copias alternadas.
import json, time
MODOS = ('fixa', 'respirar', 'arcoiris', 'movimento', 'estrelas', 'ciclo', 'transicao')
PADRAO = {'ligada': True, 'cor': 'ffad60', 'brilho': 25, 'modo': 'fixa', 'intervalo': 3}
ARQUIVOS = ('bit_estado_0.json', 'bit_estado_1.json')

def valido(d):
    return (isinstance(d, dict) and set(d) == set(PADRAO)
        and type(d['ligada']) is bool and isinstance(d['cor'], str)
        and len(d['cor']) == 6 and all(c in '0123456789abcdef' for c in d['cor'])
        and type(d['brilho']) is int and 0 <= d['brilho'] <= 100
        and d['modo'] in MODOS and type(d['intervalo']) is int and 1 <= d['intervalo'] <= 15)

class Estado:
    def __init__(self):
        self.dados = PADRAO.copy()
        self.seq = -1
        for caminho in ARQUIVOS:
            try:
                with open(caminho) as f: obj = json.load(f)
                if type(obj['seq']) is int and obj['seq'] >= 0 and obj['seq'] > self.seq and valido(obj['dados']):
                    self.seq = obj['seq']; self.dados.update(obj['dados'])
            except (OSError, ValueError, KeyError, TypeError):
                pass
        self.salvo = self.dados.copy()
        self.observado = self.dados.copy()
        self.alterado = time.ticks_ms()

    def atualizar(self, agora):
        if self.dados != self.observado:
            self.observado = self.dados.copy(); self.alterado = agora
        if self.dados == self.salvo or time.ticks_diff(agora, self.alterado) < 3000:
            return
        seq = self.seq + 1
        try:
            with open(ARQUIVOS[seq % 2], 'w') as f:
                json.dump({'seq': seq, 'dados': self.dados}, f)
            self.seq = seq; self.salvo = self.dados.copy()
        except OSError as e:
            print('Falha ao salvar preferencias:', e)
            self.alterado = agora

    def aplicar(self, query):
        for item in query.split('&'):
            k, sep, v = item.partition('=')
            if not sep: continue
            if k == 'on' and v in ('0','1'): self.dados['ligada'] = v == '1'
            elif k == 'color' and len(v) == 6 and all(c in '0123456789abcdefABCDEF' for c in v): self.dados['cor'] = v.lower()
            elif k == 'mode' and v in MODOS: self.dados['modo'] = v
            elif k in ('interval','brightness'):
                try:
                    n = int(v)
                    if k == 'interval': self.dados['intervalo'] = max(1, min(15,n))
                    else: self.dados['brilho'] = max(0,min(100,n))
                except ValueError: pass
