"""Servidor REST de la práctica 8C, sin dependencias externas."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from servicio import Servicio


class ServidorConcurrente(ThreadingMixIn, HTTPServer):
    """Procesa cada solicitud en un hilo también en Python 3.6.9."""
    daemon_threads = True


def crear_servidor(host='127.0.0.1', puerto=8080):
    servicio = Servicio()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):
            # Se registran operación y resultado; nunca tarjeta, nombre ni CVV.
            print(f'[{self.log_date_time_string()}] {formato % args}', flush=True)

        def responder(self, estado, resultado):
            contenido = json.dumps(resultado, ensure_ascii=False).encode('utf-8')
            self.send_response(estado)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(contenido)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(contenido)

        def do_GET(self):
            if self.path == '/salud':
                self.responder(200, {'estado': 'activo', 'servicio': 'Práctica 8C'})
            elif self.path in ('/Pagar', '/Comprar'):
                self.responder(405, {'error': 'Utilice POST con un objeto JSON'})
            else:
                self.responder(404, {'error': 'Ruta no encontrada'})

        def do_POST(self):
            campos = {
                '/Pagar': ('numero_tarjeta', 'monto', 'nombre', 'codigo_CVV'),
                '/Comprar': ('id_producto', 'precio', 'numero_productos', 'total'),
            }
            if self.path not in campos:
                self.responder(404, {'error': 'Ruta no encontrada'})
                return
            if self.headers.get_content_type() != 'application/json':
                self.responder(415, {'error': 'Se requiere Content-Type: application/json'})
                return
            try:
                longitud = int(self.headers.get('Content-Length', '0'))
                if not 0 < longitud <= 8192:
                    raise ValueError('Cuerpo vacío o mayor de 8192 bytes')
                datos = json.loads(self.rfile.read(longitud).decode('utf-8'))
                if not isinstance(datos, dict) or set(datos) != set(campos[self.path]):
                    raise ValueError('Campos requeridos: ' + ', '.join(campos[self.path]))
                resultado = getattr(servicio, self.path[1:])(**datos)
            except (ValueError, TypeError, UnicodeError) as exc:
                self.responder(400, {'error': str(exc)})
                return
            self.log_message('Operación %s -> %s', self.path[1:], str(resultado).lower())
            self.responder(200, resultado)

    return ServidorConcurrente((host, puerto), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--puerto', type=int, default=8080)
    args = parser.parse_args()
    servidor = crear_servidor(args.host, args.puerto)
    print(f'Práctica 8C: http://{args.host}:{servidor.server_port}', flush=True)
    print('Simulación: saldo inicial 1500.00; producto 101 a 250.00; 5 unidades.', flush=True)
    print('POST /Pagar | POST /Comprar | GET /salud. Ctrl+C para salir.', flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print('\nServidor detenido.', flush=True)
    finally:
        servidor.server_close()


if __name__ == '__main__':
    main()
