from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.popup import Popup

from kivy.graphics.texture import Texture
from kivy.clock import Clock
from kivy.animation import Animation

from pathlib import Path

import cv2

from workouts.pushup.pose_tracking import PoseTracker


USE_TEST_VIDEO = False


class PushupPage(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        self.start_layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=15
        )

        self.start_layout.add_widget(Label(size_hint=(1, 0.3)))

        self.title = Label(
            text="PUSH-UPS",
            font_size=28,
            bold=True,
            color=(1, 1, 1, 1),
            size_hint=(1, 0.15)
        )
        self.start_layout.add_widget(self.title)

        self.start_layout.add_widget(Label(size_hint=(1, 0.3)))

        self.start_button = Button(
            text="START WORKOUT",
            font_size=18,
            size_hint=(0.65, 0.12),
            pos_hint={"center_x": 0.5},
            background_normal="",
            background_color=(0.85, 0.88, 0.84, 1),
            color=(0.12, 0.12, 0.15, 1)
        )

        self.start_button.bind(on_press=self.start_workout)
        self.start_layout.add_widget(self.start_button)

        self.start_layout.add_widget(Label(size_hint=(1, 0.2)))

        self.camera_layout = BoxLayout()

        self.camera_image = Image(
            allow_stretch=True,
            keep_ratio=True
        )

        self.camera_layout.add_widget(self.camera_image)

        self.current_feedback = None
        self.feedback_popup = None
        self.feedback_candidate = None
        self.feedback_candidate_frames = 0

        self.camera = None
        self.pose_tracker = None
        self.camera_event = None

        self.add_widget(self.start_layout)

    def start_workout(self, instance):
        self.start_button.disabled = True

        animation = (
            Animation(
                background_color=(0.55, 0.65, 0.55, 1),
                duration=0.12
            ) +
            Animation(
                background_color=(0.85, 0.88, 0.84, 1),
                duration=0.12
            )
        )

        animation.bind(on_complete=self.show_camera)
        animation.start(self.start_button)
    def show_camera(self, animation, button):
        self.remove_widget(self.start_layout)
        self.add_widget(self.camera_layout)

        self.open_camera()
    def open_camera(self):
        if USE_TEST_VIDEO:
            video_path = (
                Path(__file__).resolve().parents[2]
                / "videos"
                / "correcte_pushups.mp4"
            )
            self.camera = cv2.VideoCapture(str(video_path))
        else:
            self.camera = cv2.VideoCapture(0)

        if not self.camera.isOpened():
            print("Camera of video kon niet worden geopend")
            return

        self.pose_tracker = PoseTracker()
        self.video_timestamp_ms = 0

        print("Camera en MediaPipe zijn geopend!")

        self.camera_event = Clock.schedule_interval(
            self.update_camera,
            1.0 / 30.0
        )

    def update_feedback(self, message):
        if message is None:
            self.feedback_candidate = None
            self.feedback_candidate_frames = 0
            self.current_feedback = None

            if self.feedback_popup is not None:
                self.feedback_popup.dismiss()
                self.feedback_popup = None

            return

        if message == self.feedback_candidate:
            self.feedback_candidate_frames += 1
        else:
            self.feedback_candidate = message
            self.feedback_candidate_frames = 1

        if self.feedback_candidate_frames < 30:
            return

        if message == self.current_feedback:
            return

        self.current_feedback = message

        if self.feedback_popup is not None:
            self.feedback_popup.dismiss()

        self.feedback_popup = Popup(
            title="Workout feedback",
            content=Label(text=message),
            size_hint=(0.7, 0.25),
            auto_dismiss=False,
            overlay_color=(0, 0, 0, 0)
        )

        self.feedback_popup.open()

    def crop_frame(self, frame):
        frame_height, frame_width = frame.shape[:2]

        screen_width = int(self.camera_image.width)
        screen_height = int(self.camera_image.height)

        if screen_width <= 0 or screen_height <= 0:
            return frame

        target_ratio = screen_width / screen_height
        frame_ratio = frame_width / frame_height

        if frame_ratio > target_ratio:
            new_width = int(frame_height * target_ratio)
            start_x = (frame_width - new_width) // 2
            frame = frame[:, start_x:start_x + new_width]

        else:
            new_height = int(frame_width / target_ratio)
            start_y = (frame_height - new_height) // 2
            frame = frame[start_y:start_y + new_height, :]

        return frame

    def update_camera(self, dt):
        success, frame = self.camera.read()

        if not success and USE_TEST_VIDEO:
            self.camera.set(cv2.CAP_PROP_POS_FRAMES, 0)
            success, frame = self.camera.read()

        if not success:
            return

        frame = cv2.flip(frame, 1)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        self.video_timestamp_ms += max(1, int(dt * 1000))

        has_pose, best_arm, angle = self.pose_tracker.process_frame(
            frame,
            self.video_timestamp_ms
        )

        if has_pose:
            if best_arm is None:
                self.update_feedback("Breng je armen goed in beeld!")
            else:
                self.update_feedback(None)
        else:
            self.update_feedback("Breng je lichaam in beeld!")

        frame = self.crop_frame(frame)

        height, width, channels = frame.shape

        texture = Texture.create(
            size=(width, height),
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
