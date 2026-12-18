"""Cliente HTTP compartido por la interfaz de escritorio y las pruebas."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def consumir(base_url, operacion, datos):
    base_url = base_url.strip().rstrip('/')
    url = urlsplit(base_url)
    if url.scheme not in ('http', 'https') or not url.netloc or url.query or url.fragment:
        raise ValueError('Indique una URL HTTP válida, por ejemplo http://127.0.0.1:8080')
    if operacion not in ('Pagar', 'Comprar'):
        raise ValueError('Operación desconocida')
    peticion = Request(base_url + '/' + operacion,
                       data=json.dumps(datos).encode('utf-8'),
                       headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(peticion, timeout=5) as respuesta:
            resultado = json.load(respuesta)
    except HTTPError as exc:
        try:
            detalle = json.load(exc).get('error', exc.reason)
        except (ValueError, AttributeError):
            detalle = str(exc.reason)
        finally:
            exc.close()
        raise RuntimeError(f'HTTP {exc.code}: {detalle}') from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError('No se pudo conectar con el servidor: ' + str(exc)) from exc
    if type(resultado) is not bool:
        raise RuntimeError('El servicio no devolvió un booleano JSON')
    return resultado


def mensaje(operacion, resultado):
    if operacion == 'Pagar':
        return 'TRANSACCIÓN EXITOSA' if resultado else 'FALLÓ LA TRANSACCIÓN'
    return 'COMPRA EXITOSA' if resultado else 'FALLÓ LA COMPRA'
