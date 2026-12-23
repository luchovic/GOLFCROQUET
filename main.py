"""Victoria Golf Croquet: dos tarjetas, guardado y estadisticas TXT."""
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
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.core.clipboard import Clipboard

VERDE = (0.035, 0.24, 0.13, 1)
VERDE_MEDIO = (0.07, 0.37, 0.20, 1)
CREMA = (0.96, 0.92, 0.81, 1)
DORADO = (0.94, 0.72, 0.20, 1)
AROS = ['ARO I', 'ARO II', 'ARO III', 'ARO IV', 'ARO V', 'ARO VI']


def fondo(widget, color, radio=14):
    with widget.canvas.before:
        Color(*color)
        forma = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radio)])
    def actualizar(*_):
        forma.pos, forma.size = widget.pos, widget.size
    widget.bind(pos=actualizar, size=actualizar)


class Bocha(Button):
    def __init__(self, numero, accion, **kwargs):
        super().__init__(text=str(numero), font_size=dp(17), bold=True,
                         background_normal='', background_down='',
                         background_color=(0, 0, 0, 0), color=VERDE, **kwargs)
        with self.canvas.before:
            self.color_bocha = Color(*CREMA)
            self.circulo = Ellipse(pos=self.pos, size=(dp(42), dp(42)))
        self.bind(pos=self.reubicar, size=self.reubicar)
        self.bind(on_release=lambda *_: accion(numero))
        self.reubicar()

    def reubicar(self, *_):
        lado = max(dp(10), min(self.width - dp(8), self.height - dp(5), dp(44)))
        self.circulo.size = (lado, lado)
        self.circulo.pos = (self.center_x - lado / 2, self.center_y - lado / 2)

    def seleccionar(self, activo):
        self.color_bocha.rgba = DORADO if activo else CREMA


class FilaAro(BoxLayout):
    def __init__(self, nombre, al_cambiar, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(3),
                         padding=[dp(8), dp(6), dp(8), dp(6)],
                         size_hint_y=None, height=dp(126), **kwargs)
        fondo(self, VERDE_MEDIO)
        self.valor = None
        self.al_cambiar = al_cambiar
        self.botones = {}
        self.add_widget(Label(text=nombre, color=DORADO, bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(24)))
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
        super().__init__(orientation='vertical', padding=dp(9), spacing=dp(5), **kwargs)
        fondo(self, VERDE, radio=0)
        self.cargando = True
        self.ultimo_registro = None
        directorio = Path(App.get_running_app().user_data_dir)
        self.archivo = directorio / 'torneo_actual.json'
        self.historial = directorio / 'estadisticas_torneos.txt'
        self.guardar_pendiente = Clock.create_trigger(self.guardar, 0.35)

        cabecera = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(6))
        ruta_icono = Path(__file__).resolve().parent / 'icon.png'
        if ruta_icono.is_file():
            cabecera.add_widget(Image(source=str(ruta_icono), size_hint_x=None,
                                     width=dp(52), fit_mode='contain'))
        textos = BoxLayout(orientation='vertical')
        textos.add_widget(Label(text='VICTORIA GOLF CROQUET', bold=True,
                                color=CREMA, font_size=dp(20)))
        textos.add_widget(Label(text='Grupo 7 Colinas | Torneo', color=DORADO,
                                font_size=dp(13)))
        cabecera.add_widget(textos)
        self.add_widget(cabecera)

        datos = GridLayout(cols=2, size_hint_y=None, height=dp(126),
                           spacing=[dp(6), dp(4)], cols_minimum={0: dp(105)})
        self.fecha_input = self.campo(datos, 'Fecha:', datetime.now().strftime('%d/%m/%Y'))
        self.torneo_input = self.campo(datos, 'Torneo:', '')
        self.equipo_input = self.campo(datos, 'Equipo:', '1')
        self.add_widget(datos)
        for campo in (self.fecha_input, self.torneo_input, self.equipo_input):
            campo.bind(text=lambda *_: self.programar_guardado())

        pestanas = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(7))
        self.botones_turno = {}
        for clave, titulo in [('manana', 'MAÑANA'), ('tarde', 'TARDE')]:
            boton = Button(text=titulo, font_size=dp(16), bold=True,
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

        resumen = BoxLayout(orientation='vertical', padding=dp(5),
                            size_hint_y=None, height=dp(88))
        fondo(resumen, VERDE_MEDIO)
        self.manana_label = Label(color=CREMA, font_size=dp(14))
        self.tarde_label = Label(color=CREMA, font_size=dp(14))
        self.total_label = Label(color=DORADO, bold=True, font_size=dp(19))
        for lbl in (self.manana_label, self.tarde_label, self.total_label):
            resumen.add_widget(lbl)
        self.add_widget(resumen)

        acciones = BoxLayout(size_hint_y=None, height=dp(47), spacing=dp(5))
        guardar = Button(text='REGISTRAR RESULTADO', bold=True,
                         font_size=dp(13), color=VERDE, background_normal='',
                         background_color=DORADO)
        guardar.bind(on_release=self.registrar_resultado)
        ver = Button(text='VER TXT', bold=True, font_size=dp(13),
                     color=VERDE, background_normal='', background_color=CREMA)
        ver.bind(on_release=self.ver_historial)
        acciones.add_widget(guardar)
        acciones.add_widget(ver)
        self.add_widget(acciones)

        nuevo = Button(text='NUEVO TORNEO / LIMPIAR TARJETAS', bold=True,
                       font_size=dp(13), size_hint_y=None, height=dp(44),
                       color=VERDE, background_normal='', background_color=DORADO)
        nuevo.bind(on_release=self.confirmar_nuevo)
        self.add_widget(nuevo)

        self.cargar_guardado()
        self.cargando = False
        self.actualizar_totales()

    def campo(self, contenedor, titulo, valor):
        contenedor.add_widget(Label(text=titulo, bold=True, color=CREMA,
                                    size_hint_x=None, width=dp(105)))
        campo = TextInput(text=valor, multiline=False, font_size=dp(17),
                          background_color=CREMA, foreground_color=VERDE,
                          padding=[dp(8), dp(7)])
        contenedor.add_widget(campo)
        return campo

    def cambiar_turno(self, clave):
        self.pantallas.current = clave
        for nombre, boton in self.botones_turno.items():
            boton.background_color = DORADO if nombre == clave else CREMA
        self.programar_guardado()

    def actualizar_totales(self):
        m, cm = self.tarjetas['manana'].resultados()
        t, ct = self.tarjetas['tarde'].resultados()
        self.manana_label.text = f'Mañana: {m} ({cm}/6 aros)'
        self.tarde_label.text = f'Tarde: {t} ({ct}/6 aros)'
        etiqueta = 'TOTAL DEL TORNEO' if cm + ct == 12 else 'ACUMULADO PARCIAL'
        self.total_label.text = f'{etiqueta}: {m + t}'
        self.programar_guardado()

    def programar_guardado(self):
        if not self.cargando:
            self.guardar_pendiente()

    def guardar(self, *_):
        if self.cargando:
            return
        datos = {'version': 2, 'fecha': self.fecha_input.text,
                 'torneo': self.torneo_input.text, 'equipo': self.equipo_input.text,
                 'turno': self.pantallas.current,
                 'ultimo_registro': self.ultimo_registro,
                 'manana': self.tarjetas['manana'].valores(),
                 'tarde': self.tarjetas['tarde'].valores()}
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            temporal = self.archivo.with_suffix('.tmp')
            temporal.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
            temporal.replace(self.archivo)
        except OSError as exc:
            print('No se pudo guardar:', exc)

    def cargar_guardado(self):
        try:
            datos = json.loads(self.archivo.read_text(encoding='utf-8'))
            if not isinstance(datos, dict):
                return
            self.fecha_input.text = str(datos.get('fecha', self.fecha_input.text))
            self.torneo_input.text = str(datos.get('torneo', ''))
            self.equipo_input.text = str(datos.get('equipo', self.equipo_input.text))
            self.ultimo_registro = datos.get('ultimo_registro')
            for clave in ('manana', 'tarde'):
                self.tarjetas[clave].cargar(datos.get(clave))
            turno = datos.get('turno', 'manana')
            self.cambiar_turno(turno if turno in self.tarjetas else 'manana')
        except (OSError, ValueError, TypeError) as exc:
            print('Sin guardado anterior:', exc)
            self.cambiar_turno('manana')

    def aviso(self, titulo, mensaje):
        caja = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        texto = Label(text=mensaje, color=VERDE, halign='center')
        texto.bind(size=lambda inst, *_: setattr(inst, 'text_size', (inst.width, None)))
        caja.add_widget(texto)
        cerrar = Button(text='Aceptar', size_hint_y=None, height=dp(45))
        caja.add_widget(cerrar)
        ventana = Popup(title=titulo, content=caja, size_hint=(0.9, None),
                        height=dp(220))
        cerrar.bind(on_release=ventana.dismiss)
        ventana.open()

    def registrar_resultado(self, *_):
        m, cm = self.tarjetas['manana'].resultados()
        t, ct = self.tarjetas['tarde'].resultados()
        if cm + ct != 12:
            self.aviso('Faltan aros', 'Completá los 6 aros de mañana y los 6 de tarde.')
            return
        fecha = self.fecha_input.text.strip().replace('\n', ' ')
        torneo = self.torneo_input.text.strip().replace('\n', ' ')
        equipo = self.equipo_input.text.strip().replace('\n', ' ')
        if not fecha or not torneo:
            self.aviso('Faltan datos', 'Ingresá fecha y nombre del torneo.')
            return
        try:
            datetime.strptime(fecha, '%d/%m/%Y')
        except ValueError:
            self.aviso('Fecha inválida', 'Usá el formato DD/MM/AAAA.')
            return
        registro = f'{fecha} | {torneo} | {m + t} puntos | Equipo: {equipo or "-"}\n'
        if registro == self.ultimo_registro:
            self.aviso('Ya registrado', 'Este resultado ya fue agregado al TXT.')
            return
        try:
            self.historial.parent.mkdir(parents=True, exist_ok=True)
            # Sólo se agrega cuando se pulsa REGISTRAR RESULTADO.
            with self.historial.open('a', encoding='utf-8') as f:
                f.write(registro)
            self.ultimo_registro = registro
            self.guardar_pendiente.cancel()
            self.guardar()
            self.aviso('Resultado registrado', 'Se agregó una línea a estadisticas_torneos.txt.')
        except OSError as exc:
            self.aviso('Error al guardar', str(exc))

    def ver_historial(self, *_):
        try:
            texto = self.historial.read_text(encoding='utf-8')
        except OSError:
            texto = ''
        texto = texto or 'Todavía no hay torneos registrados.'
        caja = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(8))
        contenido = TextInput(text=texto, readonly=True, font_size=dp(14))
        caja.add_widget(contenido)
        botones = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        copiar = Button(text='COPIAR TXT')
        cerrar = Button(text='CERRAR')
        copiar.bind(on_release=lambda *_: Clipboard.copy(texto))
        botones.add_widget(copiar)
        botones.add_widget(cerrar)
        caja.add_widget(botones)
        ventana = Popup(title='Estadísticas de torneos', content=caja,
                        size_hint=(0.95, 0.72))
        cerrar.bind(on_release=ventana.dismiss)
        ventana.open()

    def confirmar_nuevo(self, *_):
        caja = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(12))
        caja.add_widget(Label(text='¿Limpiar las dos tarjetas?\nEl historial TXT se conserva.',
                              color=VERDE, halign='center'))
        botones = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        cancelar = Button(text='Cancelar')
        aceptar = Button(text='Sí, nuevo torneo')
        botones.add_widget(cancelar)
        botones.add_widget(aceptar)
        caja.add_widget(botones)
        ventana = Popup(title='Nuevo torneo', content=caja, size_hint=(0.9, None),
                        height=dp(225), auto_dismiss=False)
        cancelar.bind(on_release=ventana.dismiss)
        aceptar.bind(on_release=lambda *_: (ventana.dismiss(), self.reset_tarjeta()))
        ventana.open()

    def reset_tarjeta(self):
        self.cargando = True
        for tarjeta in self.tarjetas.values():
            tarjeta.cargar([None] * 6)
            tarjeta.scroll_y = 1
        self.fecha_input.text = datetime.now().strftime('%d/%m/%Y')
        self.torneo_input.text = ''
        self.equipo_input.text = ''
        self.ultimo_registro = None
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
