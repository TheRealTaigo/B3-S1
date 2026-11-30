
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window

from workouts.pushup.pushup_page import PushupPage

Window.borderless = True
Window.fullscreen = False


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


class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        self.top_section = Section(bg_color=(0.15, 0.15, 0.2, 1), size_hint=(1, 0.9))
        self.bottom_section = Section(bg_color=(0.216, 0.208, 0.243, 1), size_hint=(1, 0.1), orientation="horizontal")

        self.bottom_container = FloatLayout(size_hint=(1, 1))

        self.progress_bar_grey = Section(bg_color=(0.827, 0.855, 0.851, 1), size_hint=(None, None), orientation="horizontal")
        self.progress_bar_green = Section(bg_color=(0.1, 0.6, 0.1, 1), size_hint=(None, 1), width=0)

        self.progress_bar_counter = Label(text="81%", size_hint=(None, None))
        self.exorcise_counter = Label(text="16/20", size_hint=(None, None))
        self.point_counter = Label(text="240pt", size_hint=(None, None))

        self.pushup_page = PushupPage()

        self.top_section.add_widget(self.pushup_page)
        self.add_widget(self.top_section)
        self.add_widget(self.bottom_section)

        self.bottom_section.add_widget(self.bottom_container)

        self.bottom_container.add_widget(self.progress_bar_grey)
        self.progress_bar_grey.add_widget(self.progress_bar_green)
        self.bottom_container.add_widget(self.progress_bar_counter)
        self.bottom_container.add_widget(self.exorcise_counter)
        self.bottom_container.add_widget(self.point_counter)

        self.set_progress(0.81)
        self.progress_bar_grey.bind(width=self.update_bar)
        self.bottom_section.bind(size=self.update_bottom_layout)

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

    def update_bar(self, *args):
        self.progress_bar_green.width = self.progress_bar_grey.width * self.progress

    def set_progress(self, value):
        self.progress = max(0, min(1, value))
        self.update_bar()
        self.progress_bar_counter.text = f"{int(self.progress * 100)}%"

class MyApp(App):
    def build(self):
        self.title = "Forma Pushup"
        Window.maximize()
        return MainLayout()


if __name__ == "__main__":
    MyApp().run()