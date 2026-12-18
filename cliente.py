"""Cliente de escritorio Tkinter. Ejecutar después de iniciar servidor.py."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from consumidor import consumir, mensaje


class Cliente(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Práctica 8C — Cliente de escritorio REST')
        self.geometry('820x680')
        self.minsize(700, 620)
        self.cola = queue.Queue()
        self.botones = []
        ttk.Label(self, text='Transacciones de compra · Simulación',
                  font=('', 17, 'bold')).pack(pady=12)
        configuracion = ttk.Frame(self, padding=10)
        configuracion.pack(fill='x')
        ttk.Label(configuracion, text='Servidor REST:').pack(side='left')
        self.url = tk.StringVar(value='http://127.0.0.1:8080')
        ttk.Entry(configuracion, textvariable=self.url, width=52).pack(side='left', padx=8)
        ttk.Label(self, text='Usa únicamente los datos ficticios de la guía.').pack()
        self.pago = self.formulario('Pagar', [
            ('numero_tarjeta', 'Número de tarjeta', '123456789'),
            ('monto', 'Monto', '1000'), ('nombre', 'Titular', 'Juan Perez'),
            ('codigo_CVV', 'Código CVV', '456')])
        self.compra = self.formulario('Comprar', [
            ('id_producto', 'ID del producto', '101'), ('precio', 'Precio unitario', '250'),
            ('numero_productos', 'Cantidad', '4'), ('total', 'Total', '1000')])
        ttk.Label(self, text='Historial de respuestas del servidor', font=('', 11, 'bold')).pack()
        self.historial = tk.Text(self, height=7, state='disabled', wrap='word')
        self.historial.pack(fill='both', expand=True, padx=14, pady=8)
        self.after(100, self.recibir)

    def formulario(self, operacion, campos):
        marco = ttk.LabelFrame(self, text=operacion, padding=10)
        marco.pack(fill='x', padx=14, pady=8)
        variables = {}
        for i, (clave, etiqueta, valor) in enumerate(campos):
            fila, columna = divmod(i, 2)
            ttk.Label(marco, text=etiqueta).grid(row=fila, column=columna * 2, sticky='w', padx=5, pady=5)
            variables[clave] = tk.StringVar(value=valor)
            ttk.Entry(marco, textvariable=variables[clave], width=24).grid(
                row=fila, column=columna * 2 + 1, sticky='ew', padx=5, pady=5)
        estado = tk.StringVar(value='Pendiente')
        boton = ttk.Button(marco, text=operacion,
                           command=lambda: self.enviar(operacion, variables, estado))
        boton.grid(row=2, column=0, pady=5)
        ttk.Label(marco, textvariable=estado, font=('', 10, 'bold')).grid(row=2, column=1, columnspan=3)
        self.botones.append(boton)
        return variables

    def enviar(self, operacion, variables, estado):
        datos = {clave: variable.get().strip() for clave, variable in variables.items()}
        base_url = self.url.get()
        for boton in self.botones:
            boton.configure(state='disabled')
        estado.set('Consultando…')

        def trabajo():
            try:
                resultado = consumir(base_url, operacion, datos)
                texto = mensaje(operacion, resultado)
                registro = f'{operacion}: HTTP 200; booleano={str(resultado).lower()} → {texto}'
            except Exception as exc:
                texto = 'ERROR DE COMUNICACIÓN O DATOS'
                registro = f'{operacion}: {texto}: {exc}'
            self.cola.put((estado, texto, registro))
        threading.Thread(target=trabajo, daemon=True).start()

    def recibir(self):
        try:
            while True:
                estado, texto, registro = self.cola.get_nowait()
                estado.set(texto)
                self.historial.configure(state='normal')
                self.historial.insert('end', registro + '\n')
                self.historial.see('end')
                self.historial.configure(state='disabled')
                for boton in self.botones:
                    boton.configure(state='normal')
        except queue.Empty:
            pass
        self.after(100, self.recibir)


if __name__ == '__main__':
    Cliente().mainloop()
