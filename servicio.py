"""Reglas de la simulación. No procesa tarjetas ni dinero reales."""
from decimal import Decimal, InvalidOperation
from threading import Lock


def dinero(valor):
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        raise ValueError('Importe inválido')
    try:
        valor = Decimal(str(valor))
    except InvalidOperation as exc:
        raise ValueError('Importe inválido') from exc
    if not valor.is_finite() or valor <= 0 or valor.as_tuple().exponent < -2:
        raise ValueError('Se requiere un importe positivo con máximo dos decimales')
    return valor


def entero(valor):
    if isinstance(valor, bool):
        raise ValueError('Se requiere un entero positivo')
    if isinstance(valor, str) and valor and all('0' <= c <= '9' for c in valor):
        valor = int(valor)
    if not isinstance(valor, int) or valor <= 0:
        raise ValueError('Se requiere un entero positivo')
    return valor


class Servicio:
    def __init__(self):
        self.saldo = Decimal('1500.00')
        self.existencias = 5
        self.lock = Lock()

    def Pagar(self, numero_tarjeta, monto, nombre, codigo_CVV):
        monto = dinero(monto)
        # La tarjeta corta de la guía se acepta explícitamente como dato ficticio.
        if (str(numero_tarjeta) != '123456789'
                or not isinstance(nombre, str)
                or ' '.join(nombre.split()).casefold() != 'juan perez'
                or str(codigo_CVV) != '456'):
            return False
        with self.lock:
            if monto > self.saldo:
                return False
            self.saldo -= monto
            return True

    def Comprar(self, id_producto, precio, numero_productos, total):
        id_producto = entero(id_producto)
        numero_productos = entero(numero_productos)
        precio, total = dinero(precio), dinero(total)
        if id_producto != 101 or precio != Decimal('250.00'):
            return False
        if precio * numero_productos != total:
            return False
        with self.lock:
            if numero_productos > self.existencias:
                return False
            self.existencias -= numero_productos
            return True
