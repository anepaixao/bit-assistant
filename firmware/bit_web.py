import socket, select, json, time
try:
    import errno
    _EAGAIN = (errno.EAGAIN, getattr(errno, 'EWOULDBLOCK', errno.EAGAIN))
except ImportError:
    _EAGAIN = (11,)

MAX_CONEXOES = 3
MAX_REQUISICAO = 2048
TAM_LEITURA = 512
TAM_ENVIO = 1024
TIMEOUT_INATIVIDADE_MS = 2000
TIMEOUT_TOTAL_MS = 5000
MAX_PASSOS_ITERACAO = 4
ORCAMENTO_ITERACAO_MS = 10

ESTADO_LENDO = 'LENDO'
ESTADO_PROCESSANDO = 'PROCESSANDO'
ESTADO_ENVIANDO = 'ENVIANDO'
ESTADO_FECHADA = 'FECHADA'
HTML = '''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#14141d"><title>Bit | Assistente pessoal</title><style>
*{box-sizing:border-box}body{margin:0;background:#14141d;color:#f3f0f8;font:15px system-ui,sans-serif}main{max-width:480px;margin:auto;padding:28px 18px 12px}header{padding:4px 4px 10px}.eyebrow{font-size:10px;letter-spacing:2px;color:#b6acd0;font-weight:650}h1{font-size:32px;letter-spacing:-1.2px;margin:8px 0 4px;font-weight:700}p{color:#b8b3c7;font-size:13px;line-height:1.5;margin:6px 0}section{background:#1d1d29;border:1px solid #30303f;border-radius:20px;padding:17px;margin:12px 0}h2{font-size:15px;margin:0 0 12px;font-weight:650}.row{display:flex;align-items:center;justify-content:space-between;gap:12px}.row h2{margin:0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}button{min-height:44px;background:#282837;color:#ece9f4;border:1px solid #3a394b;border-radius:12px;padding:11px 10px;font:inherit;font-size:13px;cursor:pointer;transition:background .15s,border-color .15s;text-align:center}button.active{border-color:#b9a6ff;background:#3b3456;color:#f4eeff}button:active{transform:scale(.98)}button:focus-visible,input:focus-visible{outline:2px solid #c1afff;outline-offset:3px}#power{width:100%;font-size:14px;font-weight:700;background:#c4b3fa;color:#252039;border:0;margin-top:16px}#power.off{background:#30303f;color:#e6e0f4}input[type=color]{width:54px;height:38px;border:0;padding:2px;background:transparent;cursor:pointer}input[type=range]{width:100%;accent-color:#c4b3fa;margin:15px 0 3px}#preview{width:52px;height:52px;flex-shrink:0;border:1px solid #ffffff30;border-radius:50%;background:#ffad60;box-shadow:0 0 20px #ffad6040}#preview.multi{background:conic-gradient(#ff536d,#ffb85e,#54e6b2,#6591ff,#c783ff,#ff536d)!important;box-shadow:0 0 20px #b9a6ff35!important}.sw{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:7px;background:var(--c);border:1px solid #ffffff40;vertical-align:-1px}#presets button{text-align:left}#presets #night{text-align:left}.value{font-size:13px;color:#d5c8ff;font-weight:650;font-variant-numeric:tabular-nums}.hint{font-size:12px;color:#a9a4b9;margin:9px 0 0}.status{display:flex;align-items:center;gap:7px;font-size:12px;color:#b8b3c7}.dot{width:7px;height:7px;border-radius:50%;background:#8b8499}.dot.ok{background:#8cdeb4}.hero-title{font-size:17px;font-weight:650;margin:0 0 5px}.effect{text-align:left}.effect span{display:block;font-weight:600}.effect small{display:block;font-size:11px;color:#b8b3c7;margin-top:3px;line-height:1.35}#timing{margin-top:15px;padding-top:14px;border-top:1px solid #373645}#timing[hidden]{display:none}footer{text-align:center;color:#9a94ac;font-size:11px;margin:18px 0 8px}#msg{margin:0}.chip{font-size:10px;letter-spacing:.4px;color:#bfb3d7;border:1px solid #454055;border-radius:20px;padding:5px 9px} @media(max-width:340px){main{padding:20px 12px}section{padding:13px}button{padding:10px 7px;font-size:12px}}@media(prefers-reduced-motion:reduce){button{transition:none}}
.clock{font-size:56px;letter-spacing:-3px;font-weight:350;line-height:1.1;font-variant-numeric:tabular-nums;margin:10px 0 4px}.subhead{font-size:11px;letter-spacing:1.5px;text-transform:uppercase;color:#b6acd0}.clockbox{background:linear-gradient(135deg,#252234,#1d1d29)}.screen-options{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 15px}.screen-options button{flex:1 1 80px}.divider{border-top:1px solid #373645;padding-top:14px;margin-top:14px}.full{width:100%;margin-top:9px}summary{cursor:pointer;font-weight:650;min-height:44px;display:flex;align-items:center}details[open] summary{margin-bottom:12px}</style></head><body><main>
<header><div class="row"><span class="eyebrow">BITDOGLAB / PICO W</span><span class="chip">V 0.4</span></div><h1>Bit<span style="color:#c4b3fa">.</span></h1><p>Sua assistente pessoal, do seu jeito.</p></header>
<section class="clockbox"><div class="row"><span class="subhead">Horário de Brasília</span><span class="chip" id="clocksource">Aguardando</span></div><div class="clock" id="clocktime">--:--</div><p id="clockdate">Aguardando sincronização</p><button class="full" id="clocksync">Sincronizar com o celular</button><p class="hint">O relógio continua funcionando sem Wi-Fi enquanto a Bit estiver ligada.</p></section>
<section><details><summary id="screensummary">Display OLED · configurações</summary><div class="row"><h2>Informação exibida</h2><span class="value" id="screenstatus">—</span></div><div class="screen-options"><button data-page="relogio">Relógio</button><button data-page="calendario">Calendário</button><button data-page="rede">Conexão</button></div><div class="divider"><h2>Visibilidade da tela</h2><div class="screen-options"><button data-screen="sempre">Sempre ligada</button><button data-screen="auto">20 segundos</button><button data-screen="off">Desligada</button></div></div><div class="divider"><h2>Contraste do OLED</h2><div class="screen-options"><button data-contrast="16">Noturno</button><button data-contrast="64">Suave</button><button data-contrast="160">Forte</button></div></div><button class="full" id="screenwake">Acender por 20 segundos</button><p class="hint">Use o joystick para acordar a tela ou navegar entre as três páginas.</p></details></section>
<section><div class="row"><div><div class="hero-title">Sua iluminação</div><div class="status"><i class="dot" id="dot"></i><span id="msg" role="status">Conectando...</span></div></div><div id="preview" aria-hidden="true"></div></div><button id="power">Carregando...</button></section>
<section><div class="row"><h2>Brilho</h2><span class="value" id="pct">25%</span></div><input aria-label="Brilho" id="brightness" type="range" min="0" max="100" value="25"><div class="row hint"><span>Suave</span><span>Intenso</span></div></section>
<section><div class="row"><h2>Paleta de cores</h2><input aria-label="Cor personalizada" id="color" type="color" value="#ffad60"></div><div class="grid" id="presets">
<button data-color="ffffff"><i class="sw" style="--c:#fff"></i>Branco frio</button><button data-color="ffad60"><i class="sw" style="--c:#ffad60"></i>Branco quente</button><button data-color="0044ff"><i class="sw" style="--c:#0044ff"></i>Azul</button><button data-color="ff0000"><i class="sw" style="--c:#ff0000"></i>Vermelho</button><button data-color="00ff33"><i class="sw" style="--c:#00ff33"></i>Verde</button><button data-color="9b35ff"><i class="sw" style="--c:#9b35ff"></i>Roxo</button><button data-color="ff4088"><i class="sw" style="--c:#ff4088"></i>Rosa</button><button data-color="00d2ff"><i class="sw" style="--c:#00d2ff"></i>Ciano</button><button data-color="ffa019"><i class="sw" style="--c:#ffa019"></i>Âmbar</button><button id="night"><i class="sw" style="--c:#ff4400"></i>Modo noturno</button></div><p class="hint">Escolha uma cor ou use o seletor personalizado.</p></section>
<section><h2>Atmosferas e animações</h2><div class="grid" id="effects"><button class="effect" data-mode="fixa"><span>Luz fixa</span><small>Uma cor constante</small></button><button class="effect" data-mode="respirar"><span>Respiração</span><small>Pulsos suaves</small></button><button class="effect" data-mode="arcoiris"><span>Arco-íris</span><small>Cores simultâneas</small></button><button class="effect" data-mode="movimento"><span>Movimento</span><small>Luz em percurso</small></button><button class="effect" data-mode="estrelas"><span>Céu estrelado</span><small>Brilhos individuais</small></button><button class="effect" data-mode="ciclo"><span>Troca de cores</span><small>Toda a matriz muda</small></button><button class="effect" data-mode="transicao"><span>Transição suave</span><small>Cores em degradê temporal</small></button></div><div id="timing" hidden><div class="row"><h2 id="timingLabel">Tempo por cor</h2><span class="value" id="secs">3 s</span></div><input aria-label="Intervalo de troca ou transição" id="interval" type="range" min="1" max="15" value="3"><div class="row hint"><span>Rápido</span><span>Lento</span></div></div></section><footer>Controle local · preferências salvas automaticamente · brilho limitado para USB</footer></main><script>
const $=id=>document.getElementById(id);let state=null,chain=Promise.resolve(),pending=0,editing=false;
function drawClock(s){let c=s.relogio,t=s.tela;if(!c||!t)return;$('clocktime').textContent=c.hora;$('clockdate').textContent=c.fonte==='pendente'?'Aguardando sincronização':(c.dia.replace('Terca','Terça').replace('Sabado','Sábado')+' · '+c.data);$('clocksource').textContent=({pendente:'Aguardando',ntp:'NTP',celular:'Celular',rtc:'RTC'})[c.fonte]||'RTC';$('screensummary').textContent=t.disponivel===false?'Display OLED · indisponível':'Display OLED · configurações';$('screenstatus').textContent=t.disponivel===false?'Indisponível':(t.ativa?'Ligado':'Desligado');for(const [key,val] of [['page',t.pagina],['screen',t.politica],['contrast',String(t.contraste)]])document.querySelectorAll('[data-'+key+']').forEach(b=>{const active=b.dataset[key]===val;b.classList.toggle('active',active);b.setAttribute('aria-pressed',active);});}
function draw(s){state=s;drawClock(s);$('power').textContent=s.ligada?'Desligar luz':'Ligar luz';$('power').classList.toggle('off',!s.ligada);$('power').setAttribute('aria-pressed',s.ligada);$('brightness').value=s.brilho;$('pct').textContent=s.brilho+'%';$('color').value='#'+s.cor;let lit=s.ligada&&s.brilho>0,multi=['arcoiris','ciclo','transicao'].includes(s.modo);$('preview').classList.toggle('multi',lit&&multi);$('preview').style.background=lit?'#'+s.cor:'#14141d';$('preview').style.boxShadow=lit?'0 0 20px #'+s.cor+'40':'none';document.querySelectorAll('[data-mode]').forEach(b=>{let active=b.dataset.mode===s.modo;b.classList.toggle('active',active);b.setAttribute('aria-pressed',active);});document.querySelectorAll('[data-color]').forEach(b=>{let active=s.modo==='fixa'&&b.dataset.color===s.cor;b.classList.toggle('active',active);b.setAttribute('aria-pressed',active);});$('night').classList.toggle('active',s.modo==='fixa'&&s.cor==='ff4400'&&s.brilho===8);$('timing').hidden=!['ciclo','transicao'].includes(s.modo);$('timingLabel').textContent=s.modo==='transicao'?'Duração da transição':'Tempo por cor';$('interval').value=s.intervalo;$('secs').textContent=s.intervalo+' s';}
function request(q){pending++;chain=chain.then(async()=>{try{let r=await fetch(q?'/set?'+new URLSearchParams(q):'/state',{cache:'no-store'});if(!r.ok)throw Error();draw(await r.json());$('msg').textContent='Placa conectada';$('dot').classList.add('ok');}catch(e){$('msg').textContent='Sem resposta. Confira o Wi-Fi.';$('dot').classList.remove('ok');}finally{pending--;}});return chain;}
$('clocksync').onclick=()=>request({sync:Math.floor(Date.now()/1000)});$('screenwake').onclick=()=>request({wake:1});for(const key of ['page','screen','contrast'])document.querySelectorAll('[data-'+key+']').forEach(b=>b.onclick=()=>request({[key]:b.dataset[key]}));$('power').onclick=()=>{if(state)request({on:state.ligada?0:1});else request();};$('brightness').oninput=e=>$('pct').textContent=e.target.value+'%';$('brightness').onchange=e=>request({brightness:e.target.value});$('interval').oninput=e=>$('secs').textContent=e.target.value+' s';$('interval').onchange=e=>request({interval:e.target.value});$('color').onchange=e=>request({color:e.target.value.slice(1),mode:'fixa',on:1});document.querySelectorAll('[data-color]').forEach(b=>b.onclick=()=>request({color:b.dataset.color,mode:'fixa',on:1}));document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>request({mode:b.dataset.mode,on:1}));$('night').onclick=()=>request({color:'ff4400',brightness:8,mode:'fixa',on:1});document.addEventListener('visibilitychange',()=>{if(!document.hidden)request();});document.querySelectorAll('input').forEach(el=>{el.addEventListener('focus',()=>editing=true);el.addEventListener('blur',()=>editing=false);});setInterval(()=>{if(!document.hidden&&!pending&&!editing)request();},5000);request();
</script></body></html>'''.encode('utf-8')

def _eh_eagain(erro):
    return bool(erro.args) and erro.args[0] in _EAGAIN

def montar_cabecalho(status, tipo, tamanho):
    return (
        'HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n'
        'Cache-Control: no-store\r\nConnection: close\r\n\r\n'
        % (status, tipo, tamanho)
    ).encode('ascii')

def processar_requisicao(dados, estado):
    linha = bytes(dados).split(b'\r\n', 1)[0]
    campos = linha.split()
    if len(campos) < 2 or campos[0] != b'GET':
        return '400 Bad Request', 'text/plain', b'Bad request'
    if len(campos) >= 3 and not campos[2].startswith(b'HTTP/'):
        return '400 Bad Request', 'text/plain', b'Bad request'
    try:
        rota = campos[1].decode('ascii')
    except UnicodeError:
        return '400 Bad Request', 'text/plain', b'Bad request'
    caminho, _, query = rota.partition('?')
    if caminho == '/':
        return '200 OK', 'text/html; charset=utf-8', HTML
    if caminho in ('/state', '/set'):
        if caminho == '/set':
            estado.aplicar(query)
        return '200 OK', 'application/json', json.dumps(estado.dados).encode('utf-8')
    return '404 Not Found', 'text/plain', b'Not found'

def responder(cliente, status, tipo, corpo):
    cab = montar_cabecalho(status, tipo, len(corpo))
    cliente.write(cab)
    cliente.write(corpo)

def atender(cliente, estado):
    dados = bytearray()
    while b'\r\n\r\n' not in dados and len(dados) <= MAX_REQUISICAO:
        parte = cliente.recv(TAM_LEITURA)
        if not parte:
            return
        dados.extend(parte)
    if len(dados) > MAX_REQUISICAO and b'\r\n\r\n' not in dados:
        responder(cliente, '431 Request Header Fields Too Large', 'text/plain', b'Headers too large')
        return
    status, tipo, corpo = processar_requisicao(dados, estado)
    responder(cliente, status, tipo, corpo)

class Conexao:
    def __init__(self, sock, agora):
        self.sock = sock
        self.estado = ESTADO_LENDO
        self.inicio = agora
        self.ultima_atividade = agora
        self.buf = bytearray()
        self.partes = ()
        self.parte_idx = 0
        self.offset = 0

    def expirou(self, agora):
        return (
            time.ticks_diff(agora, self.ultima_atividade) >= TIMEOUT_INATIVIDADE_MS
            or time.ticks_diff(agora, self.inicio) >= TIMEOUT_TOTAL_MS
        )

    def preparar_resposta(self, status, tipo, corpo):
        cab = montar_cabecalho(status, tipo, len(corpo))
        self.buf = None
        self.partes = (memoryview(cab), memoryview(corpo))
        self.parte_idx = 0
        self.offset = 0
        self.estado = ESTADO_ENVIANDO

class Web:
    def __init__(self):
        self.servidor = None
        self.poll = None
        self.conexoes = {}

    def iniciar(self):
        self.fechar()
        s = socket.socket()
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(('0.0.0.0', 80))
            s.listen(MAX_CONEXOES)
            s.setblocking(False)
            self.poll = select.poll()
            self.poll.register(s, select.POLLIN)
            self.servidor = s
        except OSError:
            try: s.close()
            except OSError: pass
            self.poll = None
            raise

    def _fechar_conexao(self, conn):
        chave = id(conn.sock)
        if chave in self.conexoes:
            del self.conexoes[chave]
        if self.poll is not None:
            try: self.poll.unregister(conn.sock)
            except (OSError, KeyError): pass
        try: conn.sock.close()
        except OSError: pass
        conn.estado = ESTADO_FECHADA
        conn.buf = None
        conn.partes = ()

    def _aceitar(self, agora):
        try:
            cliente, _ = self.servidor.accept()
        except OSError:
            return False
        try:
            cliente.setblocking(False)
            self.poll.register(cliente, select.POLLIN)
        except OSError:
            try: cliente.close()
            except OSError: pass
            return False
        self.conexoes[id(cliente)] = Conexao(cliente, agora)
        return True

    def _passo_leitura(self, conn, estado, agora):
        try:
            parte = conn.sock.recv(TAM_LEITURA)
        except OSError as e:
            if _eh_eagain(e):
                return False
            self._fechar_conexao(conn)
            return True
        if not parte:
            self._fechar_conexao(conn)
            return True
        conn.ultima_atividade = agora
        conn.buf.extend(parte)
        fim = conn.buf.find(b'\r\n\r\n')
        if fim != -1:
            if fim > MAX_REQUISICAO:
                conn.preparar_resposta('431 Request Header Fields Too Large', 'text/plain', b'Headers too large')
            else:
                conn.estado = ESTADO_PROCESSANDO
                try:
                    status, tipo, corpo = processar_requisicao(conn.buf[:fim], estado)
                except (ValueError, KeyError, TypeError):
                    status, tipo, corpo = '400 Bad Request', 'text/plain', b'Bad request'
                conn.preparar_resposta(status, tipo, corpo)
            try:
                self.poll.modify(conn.sock, select.POLLOUT)
            except OSError:
                self._fechar_conexao(conn)
            return True
        if len(conn.buf) > MAX_REQUISICAO:
            conn.preparar_resposta('431 Request Header Fields Too Large', 'text/plain', b'Headers too large')
            try:
                self.poll.modify(conn.sock, select.POLLOUT)
            except OSError:
                self._fechar_conexao(conn)
            return True
        return True

    def _passo_envio(self, conn, agora):
        if conn.parte_idx >= len(conn.partes):
            self._fechar_conexao(conn)
            return True
        mv = conn.partes[conn.parte_idx]
        fatia = mv[conn.offset:conn.offset + TAM_ENVIO]
        try:
            enviados = conn.sock.send(fatia)
        except OSError as e:
            if _eh_eagain(e):
                return False
            self._fechar_conexao(conn)
            return True
        if not enviados:
            return False
        conn.ultima_atividade = agora
        conn.offset += enviados
        if conn.offset >= len(mv):
            conn.parte_idx += 1
            conn.offset = 0
            if conn.parte_idx >= len(conn.partes):
                self._fechar_conexao(conn)
        return True

    def _avancar(self, conn, ev, estado, agora):
        if conn.estado == ESTADO_LENDO:
            if ev & select.POLLIN:
                return self._passo_leitura(conn, estado, agora)
            if ev & (select.POLLERR | select.POLLHUP):
                self._fechar_conexao(conn)
                return True
            return False
        if conn.estado == ESTADO_ENVIANDO:
            if ev & (select.POLLERR | select.POLLHUP):
                self._fechar_conexao(conn)
                return True
            if ev & select.POLLOUT:
                return self._passo_envio(conn, agora)
        return False

    def atender(self, estado, agora=None):
        if self.servidor is None or self.poll is None:
            return 0
        ref = time.ticks_ms() if agora is None else agora
        inicio_cpu = time.ticks_ms()
        for chave in list(self.conexoes):
            conn = self.conexoes.get(chave)
            if conn is not None and conn.expirou(ref):
                self._fechar_conexao(conn)
        passos = 0
        while passos < MAX_PASSOS_ITERACAO:
            if passos > 0 and time.ticks_diff(time.ticks_ms(), inicio_cpu) >= ORCAMENTO_ITERACAO_MS:
                break
            try:
                eventos = self.poll.poll(0)
            except OSError:
                break
            if not eventos:
                break
            progrediu = False
            for obj, ev in eventos:
                if passos >= MAX_PASSOS_ITERACAO:
                    break
                if passos > 0 and time.ticks_diff(time.ticks_ms(), inicio_cpu) >= ORCAMENTO_ITERACAO_MS:
                    break
                if obj is self.servidor:
                    if ev & (select.POLLERR | select.POLLHUP):
                        self.fechar()
                        return passos
                    if len(self.conexoes) < MAX_CONEXOES and (ev & select.POLLIN):
                        if self._aceitar(ref):
                            passos += 1
                            progrediu = True
                    continue
                conn = self.conexoes.get(id(obj))
                if conn is None:
                    continue
                if self._avancar(conn, ev, estado, ref):
                    passos += 1
                    progrediu = True
            if not progrediu:
                break
        return passos

    def fechar(self):
        for chave in list(self.conexoes):
            conn = self.conexoes.get(chave)
            if conn is not None:
                self._fechar_conexao(conn)
        self.conexoes.clear()
        if self.servidor is not None:
            if self.poll is not None:
                try: self.poll.unregister(self.servidor)
                except (OSError, KeyError): pass
            try: self.servidor.close()
            except OSError: pass
            self.servidor = None
        self.poll = None
