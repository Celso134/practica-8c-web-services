# Práctica 8C — Construcción y Consumo de Web Services

Servidor REST y cliente de escritorio con formularios verticales para emular pagos y compras. Probado con Python 3.6.9 y Tk 8.6.

## Ejecutar

Requisitos: Python 3.6.9 o posterior y Tkinter para el cliente. No hay paquetes de pip ni base de datos que instalar. Clona o descarga el proyecto y abre dos terminales en la carpeta que contiene `servidor.py`.

Comprueba la versión con `python3 --version`. Si tienes varios intérpretes, usa `python3.6` en Linux o `py -3.6` en Windows para elegir la serie 3.6 y confirma que indica 3.6.9. Los archivos .bat usan el Python 3 predeterminado. Comprueba Tkinter con el mismo intérprete.

Terminal 1:

```sh
python3 servidor.py
```

Terminal 2, en una sesión gráfica de escritorio:

```sh
python3 cliente.py
```

En Windows sustituye `python3` por `py -3` (o `python`, según tu instalación). En la instalación oficial de Python activa la opción Tcl/Tk. Puedes ejecutar también `iniciar-servidor.bat` e `iniciar-cliente.bat`. En macOS usa una instalación de Python con soporte Tk. En Ubuntu/Debian, si falta Tkinter, instala `python3-tk` con el gestor del sistema; en Fedora, `python3-tkinter`. Comprueba la ventana de Tk con `python3 -m tkinter`.

El cliente abre con los valores de la guía. Pulsa **Pagar** y **Comprar** una vez: deben aparecer ambos mensajes de éxito. Repite los botones: deben aparecer los dos mensajes de fallo. El historial conserva cada respuesta y la terminal del servidor registra cada operación con su booleano.

El saldo y las existencias viven en memoria. Para empezar otra demostración, detén el servidor con Ctrl+C y vuelve a iniciarlo. Abrir de nuevo solamente el cliente no reinicia los datos.

## Configuración y reglas

- URL predeterminada: `http://127.0.0.1:8080`. En el cliente es editable.
- Otro puerto: `python3 servidor.py --puerto 8090`; cambia la URL del cliente a `http://127.0.0.1:8090`.
- Dos equipos en una red local: ejecuta `python3 servidor.py --host 0.0.0.0 --puerto 8080` y usa en el cliente la IP real del equipo servidor. La demostración local no necesita este cambio.
- Tarjeta ficticia `123456789`, titular `Juan Perez`, CVV `456`, saldo inicial **1500.00**. No se exige longitud bancaria real para conservar exactamente el ejemplo de la guía.
- Producto `101`, precio unitario **250.00**, existencias iniciales **5**.
- Un pago aprobado descuenta el monto; uno rechazado conserva el saldo.
- Una compra aprobada descuenta las unidades; exige producto y precio conocidos, cantidad positiva, total exacto y existencias suficientes.
- Los importes son positivos con un máximo de dos decimales. Se calculan con `Decimal`; los enteros positivos y los importes pueden enviarse como números JSON o texto desde el formulario.
- Pago y compra son operaciones independientes como en las firmas del ejercicio. No existe una transacción conjunta ni se exige un pago previo para llamar a Comprar.

La guía no especifica saldo, inventario ni persistencia: estos datos iniciales son decisiones de la simulación para reproducir ambos resultados. No se conecta a un banco ni a una pasarela de pago. El servidor registra operación y resultado sin registrar nombre, tarjeta o CVV.

## Contrato REST

| Método y ruta | Cuerpo JSON | Respuesta normal |
|---|---|---|
| `POST /Pagar` | `{"numero_tarjeta":123456789,"monto":1000,"nombre":"Juan Perez","codigo_CVV":456}` | `true` o `false` |
| `POST /Comprar` | `{"id_producto":101,"precio":250,"numero_productos":4,"total":1000}` | `true` o `false` |
| `GET /salud` | Sin cuerpo | Objeto JSON con estado activo |

Los POST requieren `Content-Type: application/json`. Las respuestas de negocio usan HTTP 200 y un booleano JSON sin envolver. Un rechazo de negocio usa `false`; un cuerpo inválido usa HTTP 400 con `{"error":"..."}`. Una ruta desconocida usa 404, un GET sobre las operaciones usa 405 y un tipo de contenido incorrecto usa 415. El cliente diferencia estos errores de un resultado `false`.

Ejemplos opcionales con curl (comillas compatibles con terminales POSIX):

```sh
curl -i http://127.0.0.1:8080/salud
curl -i -X POST http://127.0.0.1:8080/Pagar -H 'Content-Type: application/json' -d '{"numero_tarjeta":123456789,"monto":1000,"nombre":"Juan Perez","codigo_CVV":456}'
curl -i -X POST http://127.0.0.1:8080/Comprar -H 'Content-Type: application/json' -d '{"id_producto":101,"precio":250,"numero_productos":4,"total":1000}'
```

Cada llamada aprobada modifica el estado: reinicia el servidor antes de hacer las capturas si ejecutaste estos comandos.

## Verificación reproducible

Pruebas de integración con un servidor temporal independiente por prueba; no requieren servidor manual ni Tkinter:

```sh
python3 -m unittest discover -s tests -v
```

Demostración de cuatro casos contra un servidor manual **recién iniciado**, sin otras solicitudes previas:

```sh
python3 verificar.py
```

| Paso | Operación con valores de la guía | Respuesta | Mensaje |
|---|---|---|---|
| 1 | Pagar(123456789, 1000, "Juan Perez", 456) | `true` | TRANSACCIÓN EXITOSA |
| 2 | Comprar(101, 250, 4, 1000) | `true` | COMPRA EXITOSA |
| 3 | Repetir el pago | `false` | FALLÓ LA TRANSACCIÓN |
| 4 | Repetir la compra | `false` | FALLÓ LA COMPRA |

Después del paso 1 quedan 500.00 de saldo; después del paso 2 queda una unidad. Los rechazos posteriores no modifican esos valores. Las pruebas también cubren total incorrecto, producto desconocido, credenciales incorrectas, importes inválidos, exactitud decimal, protocolo HTTP y concurrencia para evitar sobregiros y sobreventa.

## Archivos

- `servidor.py`: publicación REST y validación del protocolo.
- `servicio.py`: operaciones Pagar y Comprar con estado y bloqueo de concurrencia.
- `consumidor.py`: llamadas HTTP, validación de respuesta y mensajes.
- `cliente.py`: formularios Tkinter y consultas en un hilo para mantener la ventana disponible.
- `verificar.py`: reproducción por HTTP de los cuatro casos.
- `tests/test_integracion.py`: pruebas ejecutables con unittest.
- `ENTREGA.md`: descripción para entregar, instrucciones para las capturas.
- `evidencias/`: resultados de ejecución y espacio para tus capturas reales.

Si aparece “Address already in use”, detén la instancia anterior o cambia el puerto. Si el cliente no conecta, comprueba que el servidor siga abierto y que la URL y el puerto coincidan. Si aparece “no display”, ejecuta el cliente en tu escritorio gráfico; las pruebas HTTP sí pueden ejecutarse sin pantalla.
