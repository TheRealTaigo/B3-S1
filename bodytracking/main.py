from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window

from kivy.event import EventDispatcher
from kivy.properties import (
    NumericProperty,
    StringProperty,
    DictProperty,
    BooleanProperty,
)

from workouts.pushup.pushup_page import PushupPage, ERROR_LABELS

Window.borderless = True
Window.fullscreen = False

PUNTEN = {"correct": 20, "incorrect": 0}


class Section(BoxLayout):
    def __init__(self, bg_color=(1, 1, 1, 1), **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*bg_color)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size


class Sessie(EventDispatcher):
    goedgekeurd = NumericProperty(0)
    feedback = NumericProperty(0)
    doel = NumericProperty(20)
    punten = NumericProperty(0)
    laatste_fout = StringProperty("")
    fouten = DictProperty({})
    klaar = BooleanProperty(False)

    # Wordt aangeroepen door pushup_page na elke herhaling.
    # uitkomst = "correct" of "incorrect", fout = foutcode (alleen bij "incorrect").
    def herhaling(self, uitkomst, fout=None):
        if self.goedgekeurd >= self.doel:
            return

        if uitkomst == "correct":
            self.goedgekeurd += 1
            self.punten += PUNTEN[uitkomst]

            if self.goedgekeurd >= self.doel:
                self.klaar = True

        elif uitkomst == "incorrect":
            self.feedback += 1

            if fout is not None:
                self.laatste_fout = fout
                self.fouten[fout] = self.fouten.get(fout, 0) + 1


class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        self.sessie = Sessie()

        self.top_section = Section(bg_color=(0.15, 0.15, 0.2, 1), size_hint=(1, 0.9))
        self.bottom_section = Section(bg_color=(0.216, 0.208, 0.243, 1), size_hint=(1, 0.1), orientation="horizontal")

        self.bottom_container = FloatLayout(size_hint=(1, 1))

        self.progress_bar_grey = Section(bg_color=(0.827, 0.855, 0.851, 1), size_hint=(None, None), orientation="horizontal")
        self.progress_bar_green = Section(bg_color=(0.1, 0.6, 0.1, 1), size_hint=(None, 1), width=0)

        self.progress_bar_counter = Label(text="0%", size_hint=(None, None))
        self.exorcise_counter = Label(text="0/20", size_hint=(None, None))
        self.point_counter = Label(text="0 pt", size_hint=(None, None))

        self.pushup_page = PushupPage()
        self.pushup_page.sessie = self.sessie

        self.top_section.add_widget(self.pushup_page)
        self.add_widget(self.top_section)
        self.add_widget(self.bottom_section)

        self.bottom_section.add_widget(self.bottom_container)

        self.bottom_container.add_widget(self.progress_bar_grey)
        self.progress_bar_grey.add_widget(self.progress_bar_green)
        self.bottom_container.add_widget(self.progress_bar_counter)
        self.bottom_container.add_widget(self.exorcise_counter)
        self.bottom_container.add_widget(self.point_counter)

        self.sessie.bind(
            goedgekeurd=self.update_scherm,
            doel=self.update_scherm,
            punten=self.update_scherm,
            klaar=self.show_summary
        )

        self.bottom_section.bind(size=self.update_scherm)

        self.update_scherm()

    # Werkt de hele onderbalk bij: indeling, voortgangsbalk, teller en punten.
    def update_scherm(self, *args):
        s = self.sessie
        breedte = self.bottom_section.width
        hoogte = self.bottom_section.height

        self.bottom_container.width = breedte

        self.progress_bar_grey.width = breedte * 0.4
        self.progress_bar_grey.height = hoogte * 0.2
        self.progress_bar_grey.pos_hint = {"center_x": 0.25, "center_y": 0.5}

        for label in (self.progress_bar_counter, self.exorcise_counter, self.point_counter):
            label.size = (breedte * 0.15, hoogte * 0.5)
            label.font_size = hoogte * 0.35

        self.progress_bar_counter.pos_hint = {"center_x": 0.48, "center_y": 0.5}
        self.exorcise_counter.pos_hint = {"center_x": 0.7, "center_y": 0.5}
        self.point_counter.pos_hint = {"center_x": 0.9, "center_y": 0.5}

        voortgang = min(1, s.goedgekeurd / s.doel) if s.doel else 0

        self.progress_bar_green.width = self.progress_bar_grey.width * voortgang
        self.progress_bar_counter.text = f"{int(voortgang * 100)}%"
        self.exorcise_counter.text = f"{s.goedgekeurd}/{s.doel}"
        self.point_counter.text = f"{s.punten} pt"

    # Wordt aangeroepen als sessie.klaar verandert. Alleen bij True tonen we het eindscherm.
    def show_summary(self, instance, waarde):
        if not waarde:
            return

        s = self.sessie

        self.pushup_page.stop_camera()
        self.top_section.clear_widgets()

        totaal = s.goedgekeurd + s.feedback
        nauwkeurigheid = int(s.goedgekeurd / totaal * 100) if totaal else 0

        if s.fouten:
            regels = [
                f"{aantal}x  {ERROR_LABELS.get(code, code)}"
                for code, aantal in sorted(
                    s.fouten.items(), key=lambda item: item[1], reverse=True
                )
            ]
            fouten_tekst = "Dit ging fout:\n" + "\n".join(regels)
        else:
            fouten_tekst = "Geen fouten, goed gedaan!"

        eind = BoxLayout(orientation="vertical", padding=40, spacing=15)

        eind.add_widget(Label(text="Training voltooid!", font_size="36sp", size_hint=(1, 0.2)))
        eind.add_widget(Label(text=f"+{s.punten} XP", font_size="48sp", size_hint=(1, 0.2)))
        eind.add_widget(Label(
            text=f"Correct: {s.goedgekeurd} van {totaal} herhalingen ({nauwkeurigheid}%)",
            font_size="20sp",
            size_hint=(1, 0.1)
        ))
        eind.add_widget(Label(text=fouten_tekst, font_size="20sp", size_hint=(1, 0.3)))

        knop = Button(text="Opnieuw trainen", size_hint=(1, 0.15))
        knop.bind(on_press=self.restart)
        eind.add_widget(knop)

        self.top_section.add_widget(eind)

    def restart(self, *args):
        s = self.sessie

        s.goedgekeurd = 0
        s.feedback = 0
        s.punten = 0
        s.laatste_fout = ""
        s.fouten = {}
        s.klaar = False

        self.top_section.clear_widgets()

        self.pushup_page = PushupPage()
        self.pushup_page.sessie = s
        self.top_section.add_widget(self.pushup_page)


class MyApp(App):
    def build(self):
        self.title = "Forma Pushup"
        Window.maximize()
        return MainLayout()

    def on_stop(self):
        self.root.pushup_page.stop_camera()


if __name__ == "__main__":
    MyApp().run()