from kivy.app import App
from kivy.clock import Clock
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

    def reset(self):
        self.goedgekeurd = 0
        self.feedback = 0
        self.punten = 0
        self.laatste_fout = ""
        self.fouten = {}
        self.klaar = False


class EindScherm(BoxLayout):
    def __init__(self, sessie, on_restart, **kwargs):
        super().__init__(orientation="vertical", padding=40, spacing=15, **kwargs)

        totaal = sessie.goedgekeurd + sessie.feedback
        nauwkeurigheid = int(sessie.goedgekeurd / totaal * 100) if totaal else 0

        self.add_widget(Label(
            text="Training voltooid!",
            font_size="36sp",
            size_hint=(1, 0.2)
        ))

        self.add_widget(Label(
            text=f"+{sessie.punten} XP",
            font_size="48sp",
            size_hint=(1, 0.2)
        ))

        self.add_widget(Label(
            text=f"Correct: {sessie.goedgekeurd} van {totaal} herhalingen ({nauwkeurigheid}%)",
            font_size="20sp",
            size_hint=(1, 0.1)
        ))

        if sessie.fouten:
            regels = [
                f"{aantal}x  {ERROR_LABELS.get(code, code)}"
                for code, aantal in sorted(
                    sessie.fouten.items(), key=lambda item: item[1], reverse=True
                )
            ]
            tekst = "Dit ging fout:\n" + "\n".join(regels)
        else:
            tekst = "Geen fouten, goed gedaan!"

        self.add_widget(Label(
            text=tekst,
            font_size="20sp",
            size_hint=(1, 0.3)
        ))

        knop = Button(text="Opnieuw trainen", size_hint=(1, 0.15))
        knop.bind(on_press=on_restart)
        self.add_widget(knop)


class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        self.sessie = Sessie()

        self.top_section = Section(bg_color=(0.15, 0.15, 0.2, 1), size_hint=(1, 0.9))
        self.bottom_section = Section(bg_color=(0.216, 0.208, 0.243, 1), size_hint=(1, 0.1), orientation="horizontal")

        self.bottom_container = FloatLayout(size_hint=(1, 1))

        self.progress_bar_grey = Section(bg_color=(0.827, 0.855, 0.851, 1), size_hint=(None, None), orientation="horizontal")
        self.progress_bar_green = Section(bg_color=(0.1, 0.6, 0.1, 1), size_hint=(None, 1), width=0)

        self.progress_bar_counter = Label(text="81%", size_hint=(None, None))
        self.exorcise_counter = Label(text="16/20", size_hint=(None, None))
        self.point_counter = Label(text="240pt", size_hint=(None, None))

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
            goedgekeurd=self.update_counter,
            doel=self.update_counter,
            punten=self.update_points
        )

        self.sessie.bind(
            goedgekeurd=self.update_bar,
            doel=self.update_bar
        )

        self.sessie.bind(klaar=self.on_klaar)

        self.progress_bar_grey.bind(width=self.update_bar)
        self.bottom_section.bind(size=self.update_bottom_layout)

        self.update_counter()
        self.update_points()
        self.update_bar()

        self.update_bottom_layout()

    def update_bottom_layout(self, *args):
        screen_width = self.bottom_section.width

        self.bottom_container.width = screen_width

        self.progress_bar_grey.width = screen_width * 0.4
        self.progress_bar_grey.height = self.bottom_section.height * 0.2
        self.progress_bar_grey.pos_hint = {"center_x": 0.25, "center_y": 0.5}

        self.progress_bar_counter.size = (screen_width * 0.15, self.bottom_section.height * 0.5)
        self.exorcise_counter.size = (screen_width * 0.15, self.bottom_section.height * 0.5)
        self.point_counter.size = (screen_width * 0.15, self.bottom_section.height * 0.5)

        self.progress_bar_counter.pos_hint = {"center_x": 0.48, "center_y": 0.5}
        self.exorcise_counter.pos_hint = {"center_x": 0.7, "center_y": 0.5}
        self.point_counter.pos_hint = {"center_x": 0.9, "center_y": 0.5}

        self.progress_bar_counter.font_size = self.bottom_section.height * 0.35
        self.exorcise_counter.font_size = self.bottom_section.height * 0.35
        self.point_counter.font_size = self.bottom_section.height * 0.35

        self.update_bar()

    def update_bar(self, *args):
        s = self.sessie

        voortgang = min(1, s.goedgekeurd / s.doel) if s.doel else 0

        self.progress_bar_green.width = self.progress_bar_grey.width * voortgang
        self.progress_bar_counter.text = f"{int(voortgang * 100)}%"

    def update_counter(self, *args):
        s = self.sessie
        self.exorcise_counter.text = f"{s.goedgekeurd}/{s.doel}"

    def update_points(self, *args):
        self.point_counter.text = f"{self.sessie.punten} pt"

    def on_klaar(self, instance, waarde):
        if waarde:
            Clock.schedule_once(self.show_summary, 0.5)

    def show_summary(self, dt):
        self.pushup_page.stop_camera()
        self.top_section.clear_widgets()
        self.top_section.add_widget(EindScherm(self.sessie, self.restart))

    def restart(self, *args):
        self.sessie.reset()
        self.top_section.clear_widgets()

        self.pushup_page = PushupPage()
        self.pushup_page.sessie = self.sessie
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