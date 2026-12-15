import time, json
from machine import Pin, I2C
from ssd1306 import SSD1306_I2C
PAGINAS = ('relogio','calendario','rede')
POLITICAS = ('sempre','auto','off')
CONTRASTES = (16,64,160)
SEG = ('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')

class Display:
    def __init__(self):
        self.oled = SSD1306_I2C(128,64,I2C(1,sda=Pin(14),scl=Pin(15),freq=400000,timeout=200000))
        self.dados = {'pagina':'relogio','politica':'sempre','contraste':16}
        self.seq = -1
        for i in range(2):
            try:
                with open('bit_tela_%d.json'%i) as f: d = json.load(f)
                if (type(d['seq']) is int and d['seq'] > self.seq and d['pagina'] in PAGINAS and d['politica'] in POLITICAS and d['contraste'] in CONTRASTES):
                    self.seq = d['seq']
                    self.dados = {k:d[k] for k in self.dados}
            except (OSError,ValueError,KeyError,TypeError): pass
        self.salvo = self.dados.copy(); self.observado = self.dados.copy()
        self.alterado = time.ticks_ms(); self.ate = None
        self.ultima = None; self.ativo = True; self.contraste = None
        if self.dados['politica'] == 'auto': self.acordar(self.alterado)

    def acordar(self, agora):
        self.ate = time.ticks_add(agora,20000)

    def visivel(self, agora):
        if self.ate is not None and time.ticks_diff(self.ate,agora)<=0: self.ate=None
        return self.dados['politica'] == 'sempre' or self.ate is not None

    def navegar(self, agora, passo=1):
        if self.visivel(agora):
            self.dados['pagina'] = PAGINAS[(PAGINAS.index(self.dados['pagina'])+passo)%3]
        self.acordar(agora)

    def aplicar(self, query, agora):
        for item in query.split('&'):
            k,sep,v = item.partition('=')
            if not sep: continue
            if k == 'page' and v in PAGINAS:
                self.dados['pagina']=v; self.acordar(agora)
            elif k == 'screen' and v in POLITICAS:
                self.dados['politica']=v
                if v == 'off': self.ate=None
                else: self.acordar(agora)
            elif k == 'contrast':
                try:
                    n=int(v)
                    if n in CONTRASTES: self.dados['contraste']=n
                except ValueError: pass
            elif k == 'wake' and v == '1': self.acordar(agora)

    def salvar(self, agora):
        if self.observado != self.dados:
            self.observado=self.dados.copy(); self.alterado=agora
        if self.salvo == self.dados or time.ticks_diff(agora,self.alterado)<3000: return
        seq=self.seq+1
        try:
            with open('bit_tela_%d.json'%(seq%2),'w') as f:
                obj=self.dados.copy(); obj['seq']=seq; json.dump(obj,f)
            self.seq=seq; self.salvo=self.dados.copy()
        except OSError as e:
            print('Falha ao salvar tela:',e); self.alterado=agora

    def digito(self, ch, x, y):
        o=self.oled
        if ch==':':
            o.fill_rect(x+2,y+8,3,3,1); o.fill_rect(x+2,y+19,3,3,1); return
        if ch=='-': o.fill_rect(x+3,y+14,15,3,1); return
        for s in SEG[int(ch)]:
            dx,dy,w,h={'a':(3,0,15,3),'b':(18,3,3,11),'c':(18,17,3,11),'d':(3,28,15,3),'e':(0,17,3,11),'f':(0,3,3,11),'g':(3,14,15,3)}[s]
            o.fill_rect(x+dx,y+dy,w,h,1)

    def atualizar(self, agora, clock, ip):
        self.salvar(agora)
        o=self.oled
        visivel=self.visivel(agora)
        if not visivel:
            if self.ativo: o.poweroff(); self.ativo=False; self.ultima=None
            return
        if not self.ativo: o.poweron(); self.ativo=True
        if self.contraste != self.dados['contraste']:
            self.contraste=self.dados['contraste']; o.contrast(self.contraste)
        s=clock.status(); pagina=self.dados['pagina']
        chave=(pagina,s['hora'],s['data'],s['fonte'],ip)
        if chave==self.ultima: return
        o.fill(0)
        if pagina=='relogio':
            o.text('BIT',0,0); o.text('WiFi OK' if ip else 'OFFLINE',72,0)
            for ch,x in zip(s['hora'],(8,33,58,73,98)): self.digito(ch,x,13)
            o.text(s['data'],24,46)
            if not clock.valido(): o.text('Sincronize hora',4,56)
        elif pagina=='calendario':
            o.text('CALENDARIO',0,0); o.hline(0,12,128,1)
            o.text(s['dia'][:16] or 'Sem horario',0,21); o.text(s['data'],0,36); o.text(s['hora'],0,52)
        else:
            o.text('CONEXAO / BIT',0,0); o.hline(0,12,128,1)
            o.text('Abra no celular' if ip else 'WiFi aguardando',0,20)
            o.text(ip or 'Botoes ativos',0,34); o.text('JOY: proxima',0,52)
        o.show(); self.ultima=chave

    def status(self, agora):
        d=self.dados.copy(); d['ativa']=self.visivel(agora); return d
