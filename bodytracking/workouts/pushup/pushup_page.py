
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle


class StyledButton(Button):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (0.12, 0.12, 0.15, 1)
        self.font_size = 18

        with self.canvas.before:
            Color(0.85, 0.88, 0.84, 1)
            self.button_background = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[18]
            )

        self.bind(pos=self.update_background,
                  size=self.update_background)

    def update_background(self, *args):
        self.button_background.pos = self.pos
        self.button_background.size = self.size


class PushupPage(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=25,
            spacing=15,
            **kwargs
        )

        # Empty space above the title
        self.add_widget(Label(size_hint=(1, 0.3)))

        # Workout title
        self.title = Label(
            text="PUSH-UPS",
            font_size=28,
            bold=True,
            color=(1, 1, 1, 1),
            size_hint=(1, 0.15)
        )
        self.add_widget(self.title)

        # Camera placeholder
        self.camera_placeholder = Label(
            text="Camera view will appear here",
            font_size=15,
            color=(0.7, 0.7, 0.7, 1),
            size_hint=(1, 0.3)
        )
        self.add_widget(self.camera_placeholder)

        # Compact start button
        self.add_widget(Label(size_hint=(1, 0.05)))

        self.start_button = StyledButton(
            text="START WORKOUT",
            size_hint=(0.65, None),
            height=52,
            pos_hint={"center_x": 0.5}
        )

        self.add_widget(self.start_button)

        # Empty space below the button
        self.add_widget(Label(size_hint=(1, 0.2)))
