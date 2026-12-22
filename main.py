"""Victoria Golf Croquet - tarjeta de torneo con guardado automatico."""
import json
from datetime import datetime
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

VERDE = (0.035, 0.24, 0.13, 1)
VERDE_MEDIO = (0.07, 0.37, 0.20, 1)
CREMA = (0.96, 0.92, 0.81, 1)
DORADO = (0.94, 0.72, 0.20, 1)
AROS = ['ARO I', 'ARO II', 'ARO III', 'ARO IV', 'ARO V', 'ARO VI']


def fondo_redondeado(widget, color, radio=14):
    with widget.canvas.before:
        Color(*color)
        figura = RoundedRectangle(pos=widget.pos, size=widget.size,
                                  radius=[dp(radio)])
    def actualizar(*_):
        figura.pos, figura.size = widget.pos, widget.size
    widget.bind(pos=actualizar, size=actualizar)


class Bocha(Button):
    def __init__(self, numero, accion, **kwargs):
        super().__init__(text=str(numero), font_size=dp(17), bold=True,
                         background_normal='', background_down='',
                         background_color=(0, 0, 0, 0), color=VERDE, **kwargs)
        self.numero = numero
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
        self.color_bocha.rgba = DORADO if activo else CREMA


class FilaAro(BoxLayout):
    def __init__(self, nombre, al_cambiar, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(3),
                         padding=[dp(8), dp(6), dp(8), dp(6)],
                         size_hint_y=None, height=dp(126), **kwargs)
        fondo_redondeado(self, VERDE_MEDIO)
        self.valor = None
        self.al_cambiar = al_cambiar
        self.botones = {}
        self.add_widget(Label(text=nombre, color=DORADO, bold=True,
                              font_size=dp(16), size_hint_y=None,
                              height=dp(24)))
        rejilla = GridLayout(cols=5, rows=2, spacing=dp(2))
        for numero in range(1, 11):
            boton = Bocha(numero, self.marcar)
            self.botones[numero] = boton
            rejilla.add_widget(boton)
        self.add_widget(rejilla)

    def marcar(self, numero):
        self.establecer(None if self.valor == numero else numero)
        self.al_cambiar()

    def establecer(self, valor):
        self.valor = valor if type(valor) is int and 1 <= valor <= 10 else None
        for numero, boton in self.botones.items():
            boton.seleccionar(numero == self.valor)


class TarjetaTurno(ScrollView):
    def __init__(self, al_cambiar, **kwargs):
        super().__init__(do_scroll_x=False, bar_width=dp(5), **kwargs)
        contenido = GridLayout(cols=1, spacing=dp(9),
                               padding=[dp(4), dp(12), dp(4), dp(10)],
                               size_hint_y=None)
        contenido.bind(minimum_height=contenido.setter('height'))
        self.filas = [FilaAro(nombre, al_cambiar) for nombre in AROS]
        for fila in self.filas:
            contenido.add_widget(fila)
        self.add_widget(contenido)
        self.scroll_y = 1

    def valores(self):
        return [fila.valor for fila in self.filas]

    def cargar(self, valores):
        if not isinstance(valores, list) or len(valores) != 6:
            valores = [None] * 6
        for fila, valor in zip(self.filas, valores):
            fila.establecer(valor)

    def resultados(self):
        valores = [v for v in self.valores() if v is not None]
        return sum(valores), len(valores)


class TarjetaControl(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=dp(10),
                         spacing=dp(7), **kwargs)
        fondo_redondeado(self, VERDE, radio=0)
        self.cargando = True
        self.archivo = Path(App.get_running_app().user_data_dir) / 'torneo_actual.json'
        self.guardar_pendiente = Clock.create_trigger(self.guardar, 0.35)

        encabezado = BoxLayout(orientation='vertical', size_hint_y=None,
                               height=dp(63))
        encabezado.add_widget(Label(text='VICTORIA GOLF CROQUET',
                                   font_size=dp(22), bold=True, color=CREMA))
        encabezado.add_widget(Label(text='Grupo 7 Colinas  |  Torneo',
                                   font_size=dp(14), color=DORADO))
        self.add_widget(encabezado)

        datos = GridLayout(cols=2, size_hint_y=None, height=dp(92),
                           spacing=[dp(8), dp(6)], cols_minimum={0: dp(105)})
        datos.add_widget(Label(text='Fecha torneo:', bold=True, color=CREMA,
                               size_hint_x=None, width=dp(105)))
        self.fecha_input = TextInput(text=datetime.now().strftime('%d/%m/%Y'),
                                     multiline=False, font_size=dp(18),
                                     background_color=CREMA, foreground_color=VERDE,
                                     padding=[dp(8), dp(8)])
        datos.add_widget(self.fecha_input)
        datos.add_widget(Label(text='Equipo:', bold=True, color=CREMA,
                               size_hint_x=None, width=dp(105)))
        self.equipo_input = TextInput(text='1', multiline=False,
                                      font_size=dp(18), background_color=CREMA,
                                      foreground_color=VERDE, padding=[dp(8), dp(8)])
        datos.add_widget(self.equipo_input)
        self.add_widget(datos)
        self.fecha_input.bind(text=lambda *_: self.programar_guardado())
        self.equipo_input.bind(text=lambda *_: self.programar_guardado())

        pestanas = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        self.botones_turno = {}
        for clave, titulo in [('manana', 'MAÑANA'), ('tarde', 'TARDE')]:
            boton = Button(text=titulo, font_size=dp(17), bold=True,
                           background_normal='', background_down='', color=VERDE)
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
        for etiqueta in (self.manana_label, self.tarde_label, self.total_label):
            resumen.add_widget(etiqueta)
        self.add_widget(resumen)

        boton_nuevo = Button(text='NUEVO TORNEO / LIMPIAR TARJETAS',
                             size_hint_y=None, height=dp(48), font_size=dp(14),
                             bold=True, color=VERDE, background_normal='',
                             background_down='', background_color=DORADO)
        boton_nuevo.bind(on_release=self.confirmar_nuevo)
        self.add_widget(boton_nuevo)

        self.cargar_guardado()
        self.cargando = False
        self.actualizar_totales()

    def cambiar_turno(self, clave):
        self.pantallas.current = clave
        for nombre, boton in self.botones_turno.items():
            boton.background_color = DORADO if nombre == clave else CREMA
        if not self.cargando:
            self.programar_guardado()

    def actualizar_totales(self):
        suma_m, cantidad_m = self.tarjetas['manana'].resultados()
        suma_t, cantidad_t = self.tarjetas['tarde'].resultados()
        self.manana_label.text = f'Mañana: {suma_m}  ({cantidad_m}/6 aros)'
        self.tarde_label.text = f'Tarde: {suma_t}  ({cantidad_t}/6 aros)'
        titulo = 'TOTAL DEL TORNEO' if cantidad_m + cantidad_t == 12 else 'ACUMULADO PARCIAL'
        self.total_label.text = f'{titulo}: {suma_m + suma_t}'
        self.programar_guardado()

    def programar_guardado(self):
        if not self.cargando:
            self.guardar_pendiente()

    def guardar(self, *_):
        if self.cargando:
            return
        datos = {
            'version': 1,
            'fecha': self.fecha_input.text,
            'equipo': self.equipo_input.text,
            'turno': self.pantallas.current,
            'manana': self.tarjetas['manana'].valores(),
            'tarde': self.tarjetas['tarde'].valores(),
        }
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            temporal = self.archivo.with_suffix('.tmp')
            temporal.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
            temporal.replace(self.archivo)
        except OSError as exc:
            print('No se pudo guardar el torneo:', exc)

    def cargar_guardado(self):
        try:
            datos = json.loads(self.archivo.read_text(encoding='utf-8'))
            if not isinstance(datos, dict):
                return
            self.fecha_input.text = str(datos.get('fecha', self.fecha_input.text))
            self.equipo_input.text = str(datos.get('equipo', self.equipo_input.text))
            for clave in ('manana', 'tarde'):
                self.tarjetas[clave].cargar(datos.get(clave))
            turno = datos.get('turno', 'manana')
            self.cambiar_turno(turno if turno in self.tarjetas else 'manana')
        except (OSError, ValueError, TypeError) as exc:
            print('Sin torneo previo para recuperar:', exc)
            self.cambiar_turno('manana')

    def confirmar_nuevo(self, *_):
        caja = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(12))
        caja.add_widget(Label(text='¿Limpiar las dos tarjetas?\nSe borrará el torneo guardado.',
                              color=VERDE, halign='center'))
        botones = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        cancelar = Button(text='Cancelar')
        confirmar = Button(text='Sí, nuevo torneo')
        botones.add_widget(cancelar)
        botones.add_widget(confirmar)
        caja.add_widget(botones)
        ventana = Popup(title='Nuevo torneo', content=caja,
                        size_hint=(0.9, None), height=dp(225),
                        auto_dismiss=False)
        cancelar.bind(on_release=ventana.dismiss)
        def aceptar(*_):
            ventana.dismiss()
            self.reset_tarjeta()
        confirmar.bind(on_release=aceptar)
        ventana.open()

    def reset_tarjeta(self):
        self.cargando = True
        for tarjeta in self.tarjetas.values():
            tarjeta.cargar([None] * 6)
            tarjeta.scroll_y = 1
        self.fecha_input.text = datetime.now().strftime('%d/%m/%Y')
        self.equipo_input.text = ''
        self.cambiar_turno('manana')
        self.cargando = False
        self.actualizar_totales()
        self.guardar_pendiente.cancel()
        self.guardar()


class CroquetApp(App):
    def build(self):
        self.title = 'Victoria Golf Croquet'
        return TarjetaControl()

    def on_pause(self):
        if self.root:
            self.root.guardar_pendiente.cancel()
            self.root.guardar()
        return True

    def on_stop(self):
        if self.root:
            self.root.guardar_pendiente.cancel()
            self.root.guardar()


if __name__ == '__main__':
    CroquetApp().run()
