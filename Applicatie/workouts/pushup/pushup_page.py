
from pathlib import Path

import cv2

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.graphics.texture import Texture
from kivy.clock import Clock
from kivy.animation import Animation

from .pose_tracking import PoseTracker


TOP_ANGLE = 145
BOTTOM_ANGLE = 100
ATTEMPT_ANGLE = 125
BODY_MIN_ANGLE = 158

ERROR_NOT_DEEP = "not_deep_enough"
ERROR_BODY_LINE = "body_not_straight"

FEEDBACK_TEXTS = {
    ERROR_NOT_DEEP: "Ga dieper naar beneden!",
    ERROR_BODY_LINE: "Houd je lichaam in één rechte lijn!",
}

ERROR_LABELS = {
    ERROR_NOT_DEEP: "Niet diep genoeg",
    ERROR_BODY_LINE: "Lichaam niet in een rechte lijn",
}

USE_TEST_VIDEO = True


class PushupPage(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=20,
            **kwargs
        )

        self.on_start = None
        self.sessie = None

        self.bezig = False
        self.laagste_hoek = 180
        self.rug_fout = False

        self.popup = None
        self.popup_frames = 0

        self.camera = None
        self.pose_tracker = None
        self.camera_event = None

        self.feedback_counter = 0
        self.last_feedback = None

        self.timestamp = 0

        self.video_path = (
            Path(__file__).resolve().parents[2]
            / "videos"
            / "correcte_pushups.mp4"
        )

        self.start_layout = BoxLayout(
            orientation="vertical",
            spacing=20,
            padding=[30, 30, 30, 100]
        )

        self.title_label = Label(
            text="Push-up training",
            font_size="32sp"
        )

        self.start_button = Button(
            text="Start training",
            size_hint=(1, 0.25)
        )

        self.start_button.bind(
            on_press=self.start_workout
        )

        self.start_layout.add_widget(self.title_label)
        self.start_layout.add_widget(self.start_button)

        self.add_widget(self.start_layout)

        self.camera_layout = BoxLayout(
            orientation="vertical"
        )

        self.camera_image = Image(
            allow_stretch=True,
            keep_ratio=True
        )

        self.camera_layout.add_widget(
            self.camera_image
        )

    def start_workout(self, instance):

        animation = Animation(
            opacity=0,
            duration=0.5
        )

        animation.bind(
            on_complete=self.show_camera
        )

        animation.start(self.start_layout)

    def show_camera(self, animation, widget):

        self.clear_widgets()

        if self.on_start is not None:
            self.on_start()

        self.camera_layout.opacity = 0
        self.add_widget(self.camera_layout)

        Animation(
            opacity=1,
            duration=0.5
        ).start(self.camera_layout)

        if USE_TEST_VIDEO:

            if not self.video_path.exists():
                print("Testvideo niet gevonden!")
                return

            self.camera = cv2.VideoCapture(
                str(self.video_path)
            )

            self.camera.set(
                cv2.CAP_PROP_POS_FRAMES,
                0
            )

        else:
            self.camera = cv2.VideoCapture(0)

        if not self.camera.isOpened():
            print("Camera kon niet worden geopend!")
            self.camera.release()
            self.camera = None
            return

        self.pose_tracker = PoseTracker()

        self.timestamp = 0

        self.bezig = False
        self.laagste_hoek = 180
        self.rug_fout = False

        self.camera_event = Clock.schedule_interval(
            self.update_camera,
            1 / 30
        )

    def update_camera(self, dt):

        if self.camera is None:
            return

        success, frame = self.camera.read()

        if not success:

            if USE_TEST_VIDEO:

                self.camera.set(
                    cv2.CAP_PROP_POS_FRAMES,
                    0
                )

                self.bezig = False
                self.laagste_hoek = 180
                self.rug_fout = False

            else:
                print("Kan geen camerabeeld lezen!")

            return

        if not USE_TEST_VIDEO:
            frame = cv2.flip(frame, 1)

        frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        self.timestamp += int(dt * 1000)

        result = self.pose_tracker.process_frame(
            frame,
            self.timestamp
        )

        feedback = None
        melding = None

        if not result.has_pose:

            feedback = "Breng je lichaam in beeld!"

        elif result.arm is None:

            feedback = "Breng je armen goed in beeld!"

        elif result.elbow_angle is not None:

            hoek = result.elbow_angle
            lichaam = result.body_angle

            if hoek < TOP_ANGLE:

                self.bezig = True

                if hoek < self.laagste_hoek:
                    self.laagste_hoek = hoek

                if (
                    lichaam is not None
                    and lichaam < BODY_MIN_ANGLE
                ):
                    self.rug_fout = True

            elif self.bezig:

                if self.laagste_hoek > ATTEMPT_ANGLE:
                    pass

                elif self.rug_fout:

                    if self.sessie is not None:
                        self.sessie.herhaling(
                            "incorrect",
                            ERROR_BODY_LINE
                        )

                    melding = FEEDBACK_TEXTS[ERROR_BODY_LINE]

                elif self.laagste_hoek > BOTTOM_ANGLE:

                    if self.sessie is not None:
                        self.sessie.herhaling(
                            "incorrect",
                            ERROR_NOT_DEEP
                        )

                    melding = FEEDBACK_TEXTS[ERROR_NOT_DEEP]

                else:

                    if self.sessie is not None:
                        self.sessie.herhaling("correct")

                self.bezig = False
                self.laagste_hoek = 180
                self.rug_fout = False

        if feedback is None:

            self.feedback_counter = 0
            self.last_feedback = None

        else:

            if feedback != self.last_feedback:
                self.last_feedback = feedback
                self.feedback_counter = 0

            self.feedback_counter += 1

            if self.feedback_counter >= 30:
                melding = feedback
                self.feedback_counter = 0

        if self.popup is not None:

            self.popup_frames += 1

            if self.popup_frames >= 75:
                self.popup.dismiss()
                self.popup = None

        elif melding is not None:

            self.popup = Popup(
                title="Let op!",
                content=Label(text=melding),
                size_hint=(0.7, 0.3),
                auto_dismiss=False
            )

            self.popup.open()
            self.popup_frames = 0

        frame_height, frame_width = frame.shape[:2]

        image_width = self.camera_image.width
        image_height = self.camera_image.height

        if image_width > 0 and image_height > 0:

            image_ratio = image_width / image_height
            frame_ratio = frame_width / frame_height

            if frame_ratio > image_ratio:

                new_width = int(
                    frame_height * image_ratio
                )

                start_x = (
                    frame_width - new_width
                ) // 2

                frame = frame[
                    :,
                    start_x:start_x + new_width
                ]

            else:

                new_height = int(
                    frame_width / image_ratio
                )

                start_y = (
                    frame_height - new_height
                ) // 2

                frame = frame[
                    start_y:start_y + new_height,
                    :
                ]

        texture = Texture.create(
            size=(frame.shape[1], frame.shape[0]),
            colorfmt="rgb"
        )

        texture.blit_buffer(
            frame.tobytes(),
            colorfmt="rgb",
            bufferfmt="ubyte"
        )

        texture.flip_vertical()

        self.camera_image.texture = texture

    def stop_camera(self):

        if self.camera_event is not None:

            self.camera_event.cancel()
            self.camera_event = None

        if self.camera is not None:

            self.camera.release()
            self.camera = None

        if self.pose_tracker is not None:

            self.pose_tracker.close()
            self.pose_tracker = None

        if self.popup is not None:

            self.popup.dismiss()
            self.popup = None

        self.bezig = False
        self.laagste_hoek = 180
        self.rug_fout = False

        self.feedback_counter = 0
        self.last_feedback = None

        self.timestamp = 0
        self.popup_frames = 0

        self.camera_image.texture = None

        print("Camera en tracking gestopt!")
