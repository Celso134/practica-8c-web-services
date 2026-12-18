"""Reproduce los cuatro casos por HTTP contra un servidor recién iniciado."""
import argparse
from consumidor import consumir, mensaje


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8080')
    args = parser.parse_args()
    casos = [
        ('Pagar', dict(numero_tarjeta=123456789, monto=1000, nombre='Juan Perez', codigo_CVV=456), True),
        ('Comprar', dict(id_producto=101, precio=250, numero_productos=4, total=1000), True),
        ('Pagar', dict(numero_tarjeta=123456789, monto=1000, nombre='Juan Perez', codigo_CVV=456), False),
        ('Comprar', dict(id_producto=101, precio=250, numero_productos=4, total=1000), False),
    ]
    for operacion, datos, esperado in casos:
        resultado = consumir(args.url, operacion, datos)
        print(f'{operacion}: {str(resultado).lower()} → {mensaje(operacion, resultado)}', flush=True)
        if resultado is not esperado:
            raise SystemExit('Resultado inesperado: reinicie el servidor para restaurar los datos de prueba.')
    print('VERIFICACIÓN CORRECTA: 4 de 4 casos.', flush=True)


if __name__ == '__main__':
    main()
