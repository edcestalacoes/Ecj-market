import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PAGE="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ECJ Market</title><style>body{font:16px system-ui;background:#f3f6fa;color:#182536;margin:0}header{background:#142d48;color:white;padding:24px}main{max-width:850px;margin:auto;padding:20px}section{background:white;padding:20px;border-radius:12px;margin-bottom:16px}input,button{font:inherit;padding:10px;margin:5px;border:1px solid #aaa;border-radius:6px;max-width:90%}button{background:#174c80;color:white}li{padding:8px;overflow-wrap:anywhere}</style><header><h1>ECJ Market</h1>Painel de gestão de produtos</header><main><section><h2>Mercado Livre</h2><p>Integração ainda não configurada. Nenhum anúncio será publicado automaticamente.</p></section><section><h2>Cadastro de produtos</h2><form id="f"><input name="nome" placeholder="Nome do produto" required><input name="custo" type="number" min="0" step=".01" placeholder="Custo R$" required><input name="preco" type="number" min="0" step=".01" placeholder="Venda R$" required><input name="estoque" type="number" min="0" step="1" placeholder="Estoque" required><button>Adicionar</button></form><p>Dados salvos apenas neste navegador. Margem antes de taxas e frete.</p><ul id="lista"></ul></section></main><script>let p=JSON.parse(localStorage.getItem('ecj-produtos')||'[]');function render(){lista.replaceChildren();p.forEach((x,i)=>{let l=document.createElement('li');l.textContent=x.nome+' | Estoque: '+x.estoque+' | Venda: R$ '+Number(x.preco).toFixed(2)+' | Diferença bruta: R$ '+(x.preco-x.custo).toFixed(2);let b=document.createElement('button');b.textContent='Excluir';b.onclick=()=>{p.splice(i,1);save()};l.append(b);lista.append(l)})}function save(){localStorage.setItem('ecj-produtos',JSON.stringify(p));render()}f.onsubmit=e=>{e.preventDefault();p.push(Object.fromEntries(new FormData(f)));save();f.reset()};render()</script></html>"""
class Handler(BaseHTTPRequestHandler):
 def log_message(self, format, *args):
  if self.path.startswith('/oauth/callback'): return
  super().log_message(format, *args)
 def do_GET(self):
  from urllib.parse import urlsplit, parse_qs
  if urlsplit(self.path).path == '/oauth/callback':
   # Callback registration endpoint only; do not expose or persist authorization codes.
   params = parse_qs(urlsplit(self.path).query)
   msg = 'Redirecionamento recebido. Integracao ainda nao configurada.' if 'code' in params else 'ECJ Market: endpoint de redirecionamento.'
   data = msg.encode()
   self.send_response(200);self.send_header('Content-Type','text/plain; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(data);return
  if self.path not in ('/','/healthz'):
   self.send_error(404);return
  data=(PAGE if self.path=='/' else 'ok').encode()
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
