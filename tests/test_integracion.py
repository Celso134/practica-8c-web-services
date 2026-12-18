import contextlib
import io
import json
from pathlib import Path
import sys
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from consumidor import consumir, mensaje
from servidor import crear_servidor

PAGO = dict(numero_tarjeta='123456789', monto=1000, nombre='Juan Perez', codigo_CVV=456)
COMPRA = dict(id_producto=101, precio=250, numero_productos=4, total=1000)


class Integracion(unittest.TestCase):
    def setUp(self):
        self.salida = contextlib.redirect_stdout(io.StringIO())
        self.salida.__enter__()
        self.servidor = crear_servidor(puerto=0)
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()
        self.url = f'http://127.0.0.1:{self.servidor.server_port}'

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.hilo.join()
        self.salida.__exit__(None, None, None)

    def test_pagar_valores_guia_y_saldo_insuficiente(self):
        self.assertIs(consumir(self.url, 'Pagar', PAGO), True)
        self.assertIs(consumir(self.url, 'Pagar', PAGO), False)
        self.assertEqual(mensaje('Pagar', True), 'TRANSACCIÓN EXITOSA')
        self.assertEqual(mensaje('Pagar', False), 'FALLÓ LA TRANSACCIÓN')

    def test_comprar_valores_guia_y_existencias_insuficientes(self):
        self.assertIs(consumir(self.url, 'Comprar', COMPRA), True)
        self.assertIs(consumir(self.url, 'Comprar', COMPRA), False)
        self.assertEqual(mensaje('Comprar', True), 'COMPRA EXITOSA')
        self.assertEqual(mensaje('Comprar', False), 'FALLÓ LA COMPRA')

    def test_datos_texto_del_formulario(self):
        for operacion, datos in [('Pagar', PAGO), ('Comprar', COMPRA)]:
            self.assertIs(consumir(self.url, operacion, {k: str(v) for k, v in datos.items()}), True)

    def test_credenciales_incorrectas_no_descontaran_saldo(self):
        for campo, valor in [('numero_tarjeta', '000'), ('nombre', 'Otra persona'), ('codigo_CVV', '123')]:
            self.assertIs(consumir(self.url, 'Pagar', dict(PAGO, **{campo: valor})), False)
        self.assertIs(consumir(self.url, 'Pagar', dict(PAGO, monto=1500)), True)

    def test_compra_inconsistente_no_descontara_existencias(self):
        for cambios in [dict(id_producto=999), dict(precio=200), dict(total=999)]:
            self.assertIs(consumir(self.url, 'Comprar', dict(COMPRA, **cambios)), False)
        self.assertIs(consumir(self.url, 'Comprar', dict(COMPRA, numero_productos=5, total=1250)), True)

    def test_importes_invalidos(self):
        for valor in [0, -1, 'NaN', 'Infinity', 'abc', True, None, 1.001]:
            with self.subTest(valor=valor), self.assertRaisesRegex(RuntimeError, 'HTTP 400'):
                consumir(self.url, 'Pagar', dict(PAGO, monto=valor))

    def test_cantidad_invalida(self):
        for valor in [0, -1, 1.5, True, '2.5']:
            with self.subTest(valor=valor), self.assertRaisesRegex(RuntimeError, 'HTTP 400'):
                consumir(self.url, 'Comprar', dict(COMPRA, numero_productos=valor))

    def test_decimales_exactos(self):
        self.assertIs(consumir(self.url, 'Pagar', dict(PAGO, monto='0.10')), True)
        self.assertIs(consumir(self.url, 'Pagar', dict(PAGO, monto='1499.90')), True)
        self.assertIs(consumir(self.url, 'Pagar', dict(PAGO, monto='0.01')), False)

    def test_solicitudes_concurrentes_no_sobregiran(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            resultados = list(executor.map(lambda _: consumir(self.url, 'Pagar', PAGO), range(4)))
        self.assertEqual(resultados.count(True), 1)

    def test_compras_concurrentes_no_sobrevenden(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            resultados = list(executor.map(lambda _: consumir(self.url, 'Comprar', COMPRA), range(4)))
        self.assertEqual(resultados.count(True), 1)

    def test_protocolo_http(self):
        casos = [('/Pagar', b'{', 'application/json', 400),
                 ('/Pagar', b'{}', 'application/json', 400),
                 ('/Pagar', b'[]', 'application/json', 400),
                 ('/Pagar', b'{}', 'text/plain', 415),
                 ('/inexistente', b'{}', 'application/json', 404)]
        for ruta, datos, tipo, esperado in casos:
            with self.subTest(ruta=ruta, datos=datos, tipo=tipo):
                req = Request(self.url + ruta, data=datos, headers={'Content-Type': tipo})
                with self.assertRaises(HTTPError) as error:
                    urlopen(req, timeout=5)
                self.assertEqual(error.exception.code, esperado)
                self.assertIn('error', json.load(error.exception))
                error.exception.close()

    def test_salud_y_metodo_incorrecto(self):
        with urlopen(self.url + '/salud', timeout=5) as respuesta:
            self.assertEqual(json.load(respuesta)['estado'], 'activo')
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/Pagar', timeout=5)
        self.assertEqual(error.exception.code, 405)
        error.exception.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
