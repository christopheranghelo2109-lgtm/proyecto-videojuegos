"""Interfaz local de respaldo para entornos sin Gradio."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import urlsplit

PAGINA = """<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Tienda IA de Videojuegos</title>
<style>
body{font:16px system-ui;background:#101827;color:#e5e7eb;max-width:850px;margin:40px auto;padding:16px}
button,input,textarea{font:inherit;border:1px solid #506078;border-radius:8px;padding:10px;margin:5px 0}
button{cursor:pointer;background:#244c85;color:white}input,textarea{box-sizing:border-box;width:100%;background:#1d293b;color:white}
pre{white-space:pre-wrap;background:#1d293b;padding:18px;border-radius:10px}section[hidden]{display:none}
</style>
<h1>Tienda IA de Videojuegos</h1>
<nav><button data-tab="asesor">Asesor</button> <button data-tab="laboratorio">Laboratorio</button>
<button data-tab="panel">Panel de gerencia</button></nav>
<section id="asesor"><h2>Asesor</h2><textarea id="pedido" placeholder="Busco un RPG para PC"></textarea>
<input id="usuario" placeholder="Usuario ID opcional"><button onclick="enviar('asesor',{pedido:valor('pedido'),usuario:valor('usuario')})">Buscar recomendaciones</button></section>
<section id="laboratorio" hidden><h2>Laboratorio</h2><textarea id="texto" placeholder="Escribe una reseña"></textarea>
<button onclick="enviar('laboratorio',{texto:valor('texto')})">Comparar modelos</button></section>
<section id="panel" hidden><h2>Panel de gerencia</h2><button onclick="enviar('panel',{})">Actualizar indicadores</button></section>
<pre id="resultado" aria-live="polite">Selecciona una opción.</pre>
<script>
const valor=id=>document.getElementById(id).value;
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==b.dataset.tab);
 document.getElementById('resultado').textContent='';
});
async function enviar(ruta,datos){
 const salida=document.getElementById('resultado');salida.textContent='Procesando…';
 try{const r=await fetch('/'+ruta,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(datos)});
 const d=await r.json();salida.textContent=typeof d==='string'?d:JSON.stringify(d,null,2);}
 catch(e){salida.textContent='No se pudo completar la solicitud.'}
}
</script></html>"""


def iniciar(asesor, laboratorio, panel, puerto=7860):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(PAGINA.encode("utf-8"))

        def do_POST(self):
            try:
                longitud = int(self.headers.get("Content-Length", 0))
                if not 0 <= longitud <= 100000:
                    raise ValueError("Solicitud demasiado grande")
                datos = json.loads(self.rfile.read(longitud))
                ruta = urlsplit(self.path).path
                if ruta == "/asesor":
                    resultado = asesor(datos.get("pedido", ""), datos.get("usuario", ""))
                elif ruta == "/laboratorio":
                    resultado = laboratorio(datos.get("texto", ""))
                elif ruta == "/panel":
                    resultado = panel()
                else:
                    raise ValueError("Ruta desconocida")
                estado = 200
            except Exception as error:
                resultado = {"error": str(error)}
                estado = 400
            self.send_response(estado)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(resultado, ensure_ascii=False).encode("utf-8"))

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    print(f"App local en http://127.0.0.1:{puerto}")
    servidor.serve_forever()
