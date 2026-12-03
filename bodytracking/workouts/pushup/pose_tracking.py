from pathlib import Path
from dataclasses import dataclass
import math

import cv2
import mediapipe as mp


@dataclass
class PoseResult:
    has_pose: bool = False
    arm: list = None
    elbow_angle: float = None
    body_angle: float = None


class PoseTracker:

    def __init__(self):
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

        self.last_landmarks = None
        self.lost_frames = 0
        self.max_lost_frames = 9

    def calculate_angle(self, a, b, c):
        angle = math.degrees(
            math.atan2(c[1] - b[1], c[0] - b[0]) -
            math.atan2(a[1] - b[1], a[0] - b[0])
        )

        angle = abs(angle)

        if angle > 180:
            angle = 360 - angle

        return angle

    def to_point(self, landmark, frame):
        return (landmark.x * frame.shape[1], landmark.y * frame.shape[0])

    def get_angle_from(self, landmarks, indices, frame):
        if any(landmarks[i].visibility < 0.5 for i in indices):
            return None

        a, b, c = (self.to_point(landmarks[i], frame) for i in indices)
        return self.calculate_angle(a, b, c)

    def save_landmarks(self, landmarks):
        self.last_landmarks = [
            (landmark.x, landmark.y, landmark.visibility)
            for landmark in landmarks
        ]

    def get_best_arm(self, landmarks):
        left_arm = [11, 13, 15]
        right_arm = [12, 14, 16]

        best_arm = None
        best_visibility = 0

        for arm in [left_arm, right_arm]:

            visibility = sum(
                landmarks[index].visibility
                for index in arm
            )

            if all(
                landmarks[index].visibility >= 0.5
                for index in arm
            ):
                if visibility > best_visibility:
                    best_visibility = visibility
                    best_arm = arm

        return best_arm

    def draw_skeleton(self, frame, landmarks):
        height, width = frame.shape[:2]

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
                (0, 255, 0),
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
                (0, 255, 0),
                -1
            )

    def process_frame(self, frame, timestamp_ms):
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame
        )

        results = self.pose_landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        if results.pose_landmarks:

            landmarks = results.pose_landmarks[0]

            self.save_landmarks(landmarks)
            self.lost_frames = 0

            arm = self.get_best_arm(landmarks)
            elbow_angle = None
            body_angle = None

            if arm is not None:
                elbow_angle = self.get_angle_from(landmarks, arm, frame)

                body = [11, 23, 27] if arm[0] == 11 else [12, 24, 28]
                body_angle = self.get_angle_from(landmarks, body, frame)

            self.draw_skeleton(frame, self.last_landmarks)

            return PoseResult(True, arm, elbow_angle, body_angle)

        self.lost_frames += 1

        if (
            self.last_landmarks is not None
            and self.lost_frames <= self.max_lost_frames
        ):
            self.draw_skeleton(frame, self.last_landmarks)

        return PoseResult()

    def close(self):
        self.pose_landmarker.close()