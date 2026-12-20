"""Victoria Golf Croquet - tarjeta de torneo (manana y tarde).
Cada turno tiene 6 aros, cada aro selecciona una vuelta de 1 a 10.
Menor suma de vueltas = mejor puntaje.
"""

from datetime import datetime

from kivy.app import App
from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager, NoTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

VERDE = (0.035, 0.24, 0.13, 1)
VERDE_MEDIO = (0.07, 0.37, 0.20, 1)
CREMA = (0.96, 0.92, 0.81, 1)
DORADO = (0.94, 0.72, 0.20, 1)
BLANCO = (1, 1, 1, 1)
AROS = ["ARO I", "ARO II", "ARO III", "ARO IV", "ARO V", "ARO VI"]
VUELTAS = range(1, 11)


def fondo_redondeado(widget, color, radio=14):
    with widget.canvas.before:
        Color(*color)
        forma = RoundedRectangle(pos=widget.pos, size=widget.size,
                                 radius=[dp(radio)])
    def actualizar(*_):
        forma.pos = widget.pos
        forma.size = widget.size
    widget.bind(pos=actualizar, size=actualizar)


class Bocha(Button):
    """Boton circular; la seleccion se controla por cada aro."""
    def __init__(self, numero, accion, **kwargs):
        super().__init__(text=str(numero), font_size=dp(17), bold=True,
                         background_normal='', background_down='',
                         background_color=(0, 0, 0, 0),
                         color=VERDE, **kwargs)
        self.numero = numero
        self.seleccionada = False
        with self.canvas.before:
            self.color_bocha = Color(*CREMA)
            self.circulo = Ellipse(pos=self.pos, size=(dp(42), dp(42)))
        self.bind(pos=self.reubicar, size=self.reubicar)
        self.bind(on_release=lambda *_: accion(self.numero))
        self.reubicar()

    def reubicar(self, *_):
        lado = max(dp(10), min(self.width - dp(8), self.height - dp(5), dp(44)))
        self.circulo.size = (lado, lado)
        self.circulo.pos = (self.center_x - lado / 2,
                            self.center_y - lado / 2)

    def seleccionar(self, activo):
        self.seleccionada = activo
        self.color_bocha.rgba = DORADO if activo else CREMA


class FilaAro(BoxLayout):
    def __init__(self, nombre_aro, al_cambiar, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(3),
                         padding=[dp(8), dp(6), dp(8), dp(6)],
                         size_hint_y=None, height=dp(126), **kwargs)
        fondo_redondeado(self, VERDE_MEDIO)
        self.valor = None
        self.al_cambiar = al_cambiar
        self.bocha_por_numero = {}
        self.add_widget(Label(text=nombre_aro, color=DORADO, bold=True,
                              font_size=dp(16), size_hint_y=None,
                              height=dp(24)))
        rejilla = GridLayout(cols=5, rows=2, spacing=dp(2))
        for numero in VUELTAS:
            bocha = Bocha(numero, self.marcar)
            self.bocha_por_numero[numero] = bocha
            rejilla.add_widget(bocha)
        self.add_widget(rejilla)

    def marcar(self, numero):
        # Tocar dos veces la misma bocha la desmarca.
        self.valor = None if self.valor == numero else numero
        for n, bocha in self.bocha_por_numero.items():
            bocha.seleccionar(n == self.valor)
        self.al_cambiar()

    def reset(self):
        self.valor = None
        for bocha in self.bocha_por_numero.values():
            bocha.seleccionar(False)


class TarjetaTurno(ScrollView):
    def __init__(self, al_cambiar, **kwargs):
        super().__init__(do_scroll_x=False, bar_width=dp(5), **kwargs)
        contenido = GridLayout(cols=1, spacing=dp(9),
                               padding=[dp(4), dp(9), dp(4), dp(10)],
                               size_hint_y=None)
        contenido.bind(minimum_height=contenido.setter('height'))
        self.filas = [FilaAro(nombre, al_cambiar) for nombre in AROS]
        for fila in self.filas:
            contenido.add_widget(fila)
        self.add_widget(contenido)

    def resultados(self):
        valores = [fila.valor for fila in self.filas]
        seleccionados = [v for v in valores if v is not None]
        return sum(seleccionados), len(seleccionados)

    def reset(self):
        for fila in self.filas:
            fila.reset()


class TarjetaControl(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=dp(10),
                         spacing=dp(7), **kwargs)
        fondo_redondeado(self, VERDE, radio=0)

        encabezado = BoxLayout(orientation='vertical', size_hint_y=None,
                               height=dp(63), spacing=dp(0))
        encabezado.add_widget(Label(text='VICTORIA GOLF CROQUET',
                                   font_size=dp(22), bold=True, color=CREMA))
        encabezado.add_widget(Label(text='Grupo 7 Colinas  |  Torneo',
                                   font_size=dp(14), color=DORADO))
        self.add_widget(encabezado)

        datos = GridLayout(cols=2, size_hint_y=None, height=dp(92),
                           spacing=[dp(8), dp(6)],
                           cols_minimum={0: dp(105)})
        datos.add_widget(Label(text='Fecha torneo:', bold=True,
                               color=CREMA, size_hint_x=None, width=dp(105)))
        self.fecha_input = TextInput(text=datetime.now().strftime('%d/%m/%Y'),
                                     multiline=False, font_size=dp(18),
                                     background_color=CREMA,
                                     foreground_color=VERDE, padding=[dp(8), dp(8)])
        datos.add_widget(self.fecha_input)
        datos.add_widget(Label(text='Equipo:', bold=True, color=CREMA,
                               size_hint_x=None, width=dp(105)))
        self.equipo_input = TextInput(text='1', multiline=False,
                                      font_size=dp(18), background_color=CREMA,
                                      foreground_color=VERDE,
                                      padding=[dp(8), dp(8)])
        datos.add_widget(self.equipo_input)
        self.add_widget(datos)

        pestanas = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        self.botones_turno = {}
        for clave, titulo in [('manana', 'MAÑANA'), ('tarde', 'TARDE')]:
            boton = Button(text=titulo, font_size=dp(17), bold=True,
                           background_normal='', background_down='',
                           color=VERDE)
            boton.bind(on_release=lambda _, k=clave: self.cambiar_turno(k))
            self.botones_turno[clave] = boton
            pestanas.add_widget(boton)
        self.add_widget(pestanas)

        self.pantallas = ScreenManager(transition=NoTransition())
        self.tarjetas = {}
        for clave in ('manana', 'tarde'):
            pantalla = Screen(name=clave)
            tarjeta = TarjetaTurno(self.actualizar_totales)
            pantalla.add_widget(tarjeta)
            self.tarjetas[clave] = tarjeta
            self.pantallas.add_widget(pantalla)
        self.add_widget(self.pantallas)

        resumen = BoxLayout(orientation='vertical', padding=dp(9),
                            spacing=dp(1), size_hint_y=None, height=dp(113))
        fondo_redondeado(resumen, VERDE_MEDIO)
        self.manana_label = Label(color=CREMA, font_size=dp(15))
        self.tarde_label = Label(color=CREMA, font_size=dp(15))
        self.total_label = Label(color=DORADO, bold=True, font_size=dp(21))
        resumen.add_widget(self.manana_label)
        resumen.add_widget(self.tarde_label)
        resumen.add_widget(self.total_label)
        self.add_widget(resumen)

        boton_nuevo = Button(text='NUEVO TORNEO / LIMPIAR TARJETAS',
                             size_hint_y=None, height=dp(48),
                             font_size=dp(14), bold=True, color=VERDE,
                             background_normal='', background_down='',
                             background_color=DORADO)
        boton_nuevo.bind(on_release=self.reset_tarjeta)
        self.add_widget(boton_nuevo)
        self.cambiar_turno('manana')
        self.actualizar_totales()

    def cambiar_turno(self, clave):
        self.pantallas.current = clave
        for nombre, boton in self.botones_turno.items():
            boton.background_color = DORADO if nombre == clave else CREMA

    def actualizar_totales(self):
        suma_m, cantidad_m = self.tarjetas['manana'].resultados()
        suma_t, cantidad_t = self.tarjetas['tarde'].resultados()
        self.manana_label.text = f'Mañana: {suma_m}  ({cantidad_m}/6 aros)'
        self.tarde_label.text = f'Tarde: {suma_t}  ({cantidad_t}/6 aros)'
        completo = cantidad_m + cantidad_t == 12
        etiqueta = 'TOTAL DEL TORNEO' if completo else 'ACUMULADO PARCIAL'
        self.total_label.text = f'{etiqueta}: {suma_m + suma_t}'

    def reset_tarjeta(self, *_):
        # La fecha queda visible para corregirla o escribir otra.
        for tarjeta in self.tarjetas.values():
            tarjeta.reset()
        self.equipo_input.text = ''
        self.actualizar_totales()
        self.cambiar_turno('manana')


class CroquetApp(App):
    def build(self):
        self.title = 'Victoria Golf Croquet'
        return TarjetaControl()


if __name__ == '__main__':
    CroquetApp().run()
