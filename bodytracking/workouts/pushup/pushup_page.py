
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
import mediapipe as mp
import math


USE_TEST_VIDEO = True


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

        self.last_landmarks = None
        self.lost_frames = 0
        self.max_lost_frames = 9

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


    def calculate_angle(self, a, b, c):
        angle = math.degrees(
            math.atan2(c[1] - b[1], c[0] - b[0]) -
            math.atan2(a[1] - b[1], a[0] - b[0])
        )

        angle = abs(angle)

        if angle > 180:
            angle = 360 - angle

        return angle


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


    def setup_pose_tracking(self):
        model_path = (
            Path(__file__).resolve().parents[2]
            / "models"
            / "pose_landmarker_lite.task"
        )

        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model_path)
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.4,
            min_pose_presence_confidence=0.4,
            min_tracking_confidence=0.4
        )

        self.pose_landmarker = (
            mp.tasks.vision.PoseLandmarker.create_from_options(options)
        )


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

        self.setup_pose_tracking()

        self.video_timestamp_ms = 0

        print("Camera en MediaPipe zijn geopend!")

        Clock.schedule_interval(self.update_camera, 1.0 / 30.0)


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


    def save_landmarks(self, landmarks):
        self.last_landmarks = [
            (landmark.x, landmark.y, landmark.visibility)
            for landmark in landmarks
        ]


    def get_best_arm(self, landmarks):
        left_arm = [11, 13, 15]
        right_arm = [12, 14, 16]

        visible_arms = []

        for arm in [left_arm, right_arm]:
            visibility = [
                landmarks[index].visibility
                for index in arm
            ]

            if all(value >= 0.5 for value in visibility):
                visible_arms.append((sum(visibility), arm))

        if not visible_arms:
            return None

        visible_arms.sort(reverse=True)

        return visible_arms[0][1]


    def draw_skeleton(self, frame, landmarks):
        height, width = frame.shape[:2]

        line_color = (0, 255, 0)
        point_color = (0, 255, 0)

        for connection in mp.tasks.vision.PoseLandmarksConnections.POSE_LANDMARKS:
            start = landmarks[connection.start]
            end = landmarks[connection.end]

            if start[2] < 0.35 or end[2] < 0.35:
                continue

            start_point = (
                int(start[0] * width),
                int(start[1] * height)
            )

            end_point = (
                int(end[0] * width),
                int(end[1] * height)
            )

            cv2.line(
                frame,
                start_point,
                end_point,
                line_color,
                2
            )

        for landmark in landmarks:
            if landmark[2] < 0.35:
                continue

            x = int(landmark[0] * width)
            y = int(landmark[1] * height)

            cv2.circle(
                frame,
                (x, y),
                5,
                point_color,
                -1
            )


    def update_camera(self, dt):
        success, frame = self.camera.read()

        if not success and USE_TEST_VIDEO:
            self.camera.set(cv2.CAP_PROP_POS_FRAMES, 0)
            success, frame = self.camera.read()

        if not success:
            return

        frame = cv2.flip(frame, 1)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame
        )

        self.video_timestamp_ms += 33

        results = self.pose_landmarker.detect_for_video(
            mp_image,
            self.video_timestamp_ms
        )

        if results.pose_landmarks:
            landmarks = results.pose_landmarks[0]

            self.save_landmarks(landmarks)
            self.lost_frames = 0

            best_arm = self.get_best_arm(landmarks)

            if best_arm is None:
                self.update_feedback("Breng je armen goed in beeld!")
            else:
                self.update_feedback(None)

                shoulder = (
                    landmarks[best_arm[0]].x * frame.shape[1],
                    landmarks[best_arm[0]].y * frame.shape[0]
                )

                elbow = (
                    landmarks[best_arm[1]].x * frame.shape[1],
                    landmarks[best_arm[1]].y * frame.shape[0]
                )

                wrist = (
                    landmarks[best_arm[2]].x * frame.shape[1],
                    landmarks[best_arm[2]].y * frame.shape[0]
                )

                angle = self.calculate_angle(
                    shoulder,
                    elbow,
                    wrist
                )

            self.draw_skeleton(frame, self.last_landmarks)

        else:
            self.lost_frames += 1
            self.update_feedback("Breng je lichaam in beeld!")

            if (
                self.last_landmarks is not None
                and self.lost_frames <= self.max_lost_frames
            ):
                self.draw_skeleton(frame, self.last_landmarks)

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
