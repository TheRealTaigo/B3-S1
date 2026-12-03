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

ERROR_PRIORITY = [ERROR_NOT_DEEP, ERROR_BODY_LINE]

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
        super().__init__(orientation="vertical", **kwargs)

        self.sessie = None

        self.rep_active = False
        self.min_elbow_angle = 180
        self.rep_errors = set()

        self.popup = None
        self.popup_timer = None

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
            padding=30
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

        self.camera_layout.add_widget(self.camera_image)

    def start_workout(self, instance):

        animation = Animation(
            opacity=0,
            duration=0.5
        )

        animation.bind(on_complete=self.show_camera)
        animation.start(self.start_layout)

    def show_camera(self, animation, widget):

        self.clear_widgets()

        self.camera_layout.opacity = 0
        self.add_widget(self.camera_layout)

        Animation(
            opacity=1,
            duration=0.5
        ).start(self.camera_layout)

        self.open_camera()

    def open_camera(self):

        if USE_TEST_VIDEO:

            if not self.video_path.exists():
                print("Testvideo niet gevonden!")
                return

            self.camera = cv2.VideoCapture(str(self.video_path))

        else:
            self.camera = cv2.VideoCapture(0)

        if not self.camera.isOpened():
            print("Camera kon niet worden geopend!")
            return

        print("Camera geopend!")

        self.pose_tracker = PoseTracker()
        self.timestamp = 0

        self.camera_event = Clock.schedule_interval(
            self.update_camera,
            1 / 30
        )

    def reset_rep(self):
        self.rep_active = False
        self.min_elbow_angle = 180
        self.rep_errors = set()

    def check_pushup(self, elbow_angle, body_angle):

        if elbow_angle is None:
            return

        if not self.rep_active:
            if elbow_angle < TOP_ANGLE:
                self.rep_active = True
                self.min_elbow_angle = elbow_angle
                self.rep_errors = set()
            return

        self.min_elbow_angle = min(self.min_elbow_angle, elbow_angle)

        if body_angle is not None and body_angle < BODY_MIN_ANGLE:
            self.rep_errors.add(ERROR_BODY_LINE)

        if elbow_angle >= TOP_ANGLE:
            self.finish_rep()

    def finish_rep(self):

        errors = set(self.rep_errors)

        if self.min_elbow_angle > BOTTOM_ANGLE:
            if self.min_elbow_angle < ATTEMPT_ANGLE:
                errors.add(ERROR_NOT_DEEP)
            else:
                self.reset_rep()
                return

        if errors:
            main_error = next(e for e in ERROR_PRIORITY if e in errors)

            if self.sessie is not None:
                self.sessie.herhaling("incorrect", main_error)

            self.show_feedback_popup(FEEDBACK_TEXTS[main_error])

        else:
            if self.sessie is not None:
                self.sessie.herhaling("correct")

        self.reset_rep()

    def update_feedback(self, feedback):

        if feedback is None:
            self.feedback_counter = 0
            self.last_feedback = None
            return

        if feedback != self.last_feedback:
            self.last_feedback = feedback
            self.feedback_counter = 0

        self.feedback_counter += 1

        if self.feedback_counter >= 30:
            self.show_feedback_popup(feedback)
            self.feedback_counter = 0

    def show_feedback_popup(self, text):

        if self.popup is not None:
            return

        self.popup = Popup(
            title="Let op!",
            content=Label(text=text),
            size_hint=(0.7, 0.3),
            on_dismiss=self.popup_closed
        )

        self.popup.open()
        self.popup_timer = Clock.schedule_once(self.close_popup, 2.5)

    def close_popup(self, dt=0):
        if self.popup is not None:
            self.popup.dismiss()

    def popup_closed(self, instance):
        self.popup = None

        if self.popup_timer is not None:
            self.popup_timer.cancel()
            self.popup_timer = None

    def crop_frame(self, frame):

        frame_height, frame_width = frame.shape[:2]

        image_width = self.camera_image.width
        image_height = self.camera_image.height

        if image_width <= 0 or image_height <= 0:
            return frame

        image_ratio = image_width / image_height
        frame_ratio = frame_width / frame_height

        if frame_ratio > image_ratio:

            new_width = int(frame_height * image_ratio)
            start_x = (frame_width - new_width) // 2

            frame = frame[
                :,
                start_x:start_x + new_width
            ]

        else:

            new_height = int(frame_width / image_ratio)
            start_y = (frame_height - new_height) // 2

            frame = frame[
                start_y:start_y + new_height,
                :
            ]

        return frame

    def update_camera(self, dt):

        if self.camera is None:
            return

        success, frame = self.camera.read()

        if not success:

            if USE_TEST_VIDEO:
                self.camera.set(cv2.CAP_PROP_POS_FRAMES, 0)
                self.reset_rep()
                return

            print("Kan geen camerabeeld lezen!")
            return

        if not USE_TEST_VIDEO:
            frame = cv2.flip(frame, 1)

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        self.timestamp += int(dt * 1000)

        result = self.pose_tracker.process_frame(
            frame,
            self.timestamp
        )
        print(result.elbow_angle, result.body_angle)

        if result.has_pose:

            if result.arm is None:
                self.update_feedback("Breng je armen goed in beeld!")

            else:
                self.update_feedback(None)
                self.check_pushup(result.elbow_angle, result.body_angle)

        else:
            self.update_feedback("Breng je lichaam in beeld!")

        frame = self.crop_frame(frame)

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

        self.close_popup()

        print("Camera en tracking gestopt!")