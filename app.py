import os, secrets, hmac, hashlib, time
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, urlopen
from http.cookies import SimpleCookie
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PAGE="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ECJ Market</title><style>body{font:16px system-ui;background:#f3f6fa;color:#182536;margin:0}header{background:#142d48;color:white;padding:24px}main{max-width:850px;margin:auto;padding:20px}section{background:white;padding:20px;border-radius:12px;margin-bottom:16px}input,button{font:inherit;padding:10px;margin:5px;border:1px solid #aaa;border-radius:6px;max-width:90%}button{background:#174c80;color:white}li{padding:8px;overflow-wrap:anywhere}</style><header><h1>ECJ Market</h1>Painel de gestão de produtos</header><main><section><h2>Mercado Livre</h2><p><a href='/oauth/start'>Conectar Mercado Livre</a>. Nenhum anúncio será publicado automaticamente.</p></section><section><h2>Cadastro de produtos</h2><form id="f"><input name="nome" placeholder="Nome do produto" required><input name="custo" type="number" min="0" step=".01" placeholder="Custo R$" required><input name="preco" type="number" min="0" step=".01" placeholder="Venda R$" required><input name="estoque" type="number" min="0" step="1" placeholder="Estoque" required><button>Adicionar</button></form><p>Dados salvos apenas neste navegador. Margem antes de taxas e frete.</p><ul id="lista"></ul></section></main><script>let p=JSON.parse(localStorage.getItem('ecj-produtos')||'[]');function render(){lista.replaceChildren();p.forEach((x,i)=>{let l=document.createElement('li');l.textContent=x.nome+' | Estoque: '+x.estoque+' | Venda: R$ '+Number(x.preco).toFixed(2)+' | Diferença bruta: R$ '+(x.preco-x.custo).toFixed(2);let b=document.createElement('button');b.textContent='Excluir';b.onclick=()=>{p.splice(i,1);save()};l.append(b);lista.append(l)})}function save(){localStorage.setItem('ecj-produtos',JSON.stringify(p));render()}f.onsubmit=e=>{e.preventDefault();p.push(Object.fromEntries(new FormData(f)));save();f.reset()};render()</script></html>"""
class Handler(BaseHTTPRequestHandler):
 def log_message(self, format, *args):
  if self.path.startswith('/oauth/callback'): return
  super().log_message(format, *args)
 def do_GET(self):
  from urllib.parse import urlsplit, parse_qs
  path=urlsplit(self.path).path
  if path in ('/oauth/start','/oauth/callback'):
   client=os.environ.get('ML_CLIENT_ID')
   secret=os.environ.get('ML_CLIENT_SECRET')
   redirect='https://ecj-market.onrender.com/oauth/callback'
   def reply(message,status=200):
    data=message.encode()
    self.send_response(status);self.send_header('Content-Type','text/plain; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(data)
   if not client or not secret:
    return reply('Integração aguardando configuração segura das credenciais.',503)
   if path=='/oauth/start':
    nonce=secrets.token_urlsafe(32)
    stamp=str(int(time.time()))
    raw=nonce+'.'+stamp
    state=raw+'.'+hmac.new(secret.encode(),raw.encode(),hashlib.sha256).hexdigest()
    self.send_response(302)
    self.send_header('Set-Cookie','ml_state='+state+'; Path=/oauth; Secure; HttpOnly; SameSite=Lax; Max-Age=600')
    self.send_header('Cache-Control','no-store')
    self.send_header('Location','https://auth.mercadolivre.com.br/authorization?'+urlencode({'response_type':'code','client_id':client,'redirect_uri':redirect,'state':state}))
    self.end_headers();return
   params=parse_qs(urlsplit(self.path).query)
   if not params: return reply('ECJ Market: endpoint de redirecionamento.')
   state=params.get('state',[''])[0]
   try:
    cookie=SimpleCookie(self.headers.get('Cookie',''))
    raw,signature=state.rsplit('.',1)
    valid=hmac.compare_digest(cookie['ml_state'].value,state) and hmac.compare_digest(signature,hmac.new(secret.encode(),raw.encode(),hashlib.sha256).hexdigest()) and 0<=time.time()-int(raw.rsplit('.',1)[1])<=600
   except (ValueError,KeyError): valid=False
   if not valid: return reply('Sessão inválida ou expirada. Reinicie a conexão.',400)
   if 'code' not in params: return reply('Autorização não concluída.',400)
   # Test exchange only: tokens are never exposed or persisted.
   try:
    payload=urlencode({'grant_type':'authorization_code','client_id':client,'client_secret':secret,'code':params['code'][0],'redirect_uri':redirect}).encode()
    with urlopen(Request('https://api.mercadolibre.com/oauth/token',data=payload,headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'}),timeout=20) as response:
     token=json.load(response)
    if not token.get('access_token'): return reply('Autorização não confirmada.',502)
    return reply('Teste de autorização concluído. A conexão permanente ainda requer armazenamento seguro de tokens.')
   except Exception: return reply('Não foi possível concluir a autorização. Confira a configuração e a aprovação do aplicativo.',502)
  if self.path not in ('/','/healthz'):
   self.send_error(404);return
  data=(PAGE if self.path=='/' else 'ok').encode()
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
