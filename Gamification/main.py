from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, Rectangle
from kivy.event import EventDispatcher
from kivy.properties import NumericProperty
from kivy.uix.button import Button
from kivy.metrics import dp

PUNTEN = {"correct": 20, "incorrect": 0, "bonus": 5}
STREAK_START = 5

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
    doel = NumericProperty(30)
    punten = NumericProperty(0)
    streak = NumericProperty(0)

    def herhaling(self, uitkomst):
        if self.goedgekeurd>= self.doel:
            return

        if uitkomst == "correct":
            self.goedgekeurd += 1
            self.streak += 1
            punten = PUNTEN["correct"]
            if self.streak >= STREAK_START:
                punten += PUNTEN["bonus"]
            self.punten += punten
        elif uitkomst == "incorrect":
            self.feedback += 1
            self.streak = 0

class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        self.sessie = Sessie()

        self.top_section = Section(
            bg_color=(0.15, 0.15, 0.2, 1),
            size_hint=(1, 1),
            orientation="vertical",
        )

        self.back_button = Button(
            text="Back",
            size_hint=(None, None),
            size=(dp(60), dp(20)),
            pos_hint={"x": 0.01, "top": 0.98},
        )

        self.bottom_section = Section(
            bg_color=(0, 0, 0, 0.3),
            size_hint=(1, 0.1),
            pos_hint={"x": 0, "y": 0},
        )

        self.progress_bar_grey = Section(
            bg_color=(0.827, 0.855, 0.851, 1),
            size_hint=(0.4, 0.2),
            pos_hint={"center_y": 0.5, "center_x": 0.25},
            orientation="horizontal",
        )

        self.progress_bar_green = Section(
            bg_color=(0.1, 0.6, 0.1, 1),
            size_hint=(None, 1),
            width=0,
        )

        self.progress_bar_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={"center_y": 0.5, "center_x": 0.50},
        )

        self.feedback_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={"center_y": 0.2, "center_x": 0.25},
        )

        self.exorcise_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={"center_y": 0.5, "center_x": 0.7},
        )

        self.point_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={"center_y": 0.5, "center_x": 0.9},
        )

        self.sessie.bind(
            goedgekeurd=self.update_counter,
            doel=self.update_counter,
            punten=self.update_points
        )
        self.sessie.bind(goedgekeurd=self.update_bar, doel=self.update_bar)
        self.sessie.bind(feedback=self.update_feedback)
        self.progress_bar_grey.bind(width=self.update_bar)
        self.update_feedback()
        self.update_counter()
        self.update_points()
        self.update_bar()
        # TEST buttons
        # ----------------------------------------------------------------------------------
        rij = BoxLayout(size_hint=(1, None), height=60, spacing=10, padding=10)
        for tekst, uitkomst in [("Correct", "correct"),
                                ("Incorrect", "incorrect"),
                                ("Niet beoordeeld", "niet_beoordeeld")]:
            knop = Button(text=tekst)
            knop.bind(on_release=lambda _, u=uitkomst: self.sessie.herhaling(u))
            rij.add_widget(knop)
        self.top_section.add_widget(rij)
        # --------------------------------------------------------------------------------

        self.stack = FloatLayout()
        self.add_widget(self.stack)
        self.stack.add_widget(self.top_section)
        self.stack.add_widget(self.bottom_section)
        self.stack.add_widget(self.back_button)


        self.bottom_container = FloatLayout()
        self.bottom_section.add_widget(self.bottom_container)
        self.bottom_container.add_widget(self.progress_bar_grey)
        self.progress_bar_grey.add_widget(self.progress_bar_green)
        self.bottom_container.add_widget(self.progress_bar_counter)
        self.bottom_container.add_widget(self.feedback_counter)
        self.bottom_container.add_widget(self.exorcise_counter)
        self.bottom_container.add_widget(self.point_counter)

    def update_bar(self, *args):
        s = self.sessie
        voortgang = min(1, s.goedgekeurd / s.doel) if s.doel else 0
        self.progress_bar_green.width = self.progress_bar_grey.width * voortgang
        self.progress_bar_counter.text = f"{int(voortgang * 100)}%"

    def update_feedback(self, *args):
        self.feedback_counter.text = f"{self.sessie.feedback} feedback"

    def update_counter(self, *args):
        s = self.sessie
        self.exorcise_counter.text = f"{s.goedgekeurd}/{s.doel}"

    def update_points(self, *args):
        self.point_counter.text = f"{self.sessie.punten} pt"

    def set_progress(self, value):
        self.progress = max(0, min(1, value))
        self.update_bar()
        self.progress_bar_counter.text = f"{int(self.progress * 100)}%"

class MyApp(App):
    def build(self):
        self.title = "Progress Bar App"
        self.icon = "icon.png"
        return MainLayout()

if __name__ == "__main__":
    MyApp().run()
