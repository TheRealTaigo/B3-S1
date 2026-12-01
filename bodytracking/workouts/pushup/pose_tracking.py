
from pathlib import Path
import math

import cv2
import mediapipe as mp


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

    def process_frame(self, frame, timestamp_ms):
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame
        )

        results = self.pose_landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        best_arm = None
        angle = None

        if results.pose_landmarks:
            landmarks = results.pose_landmarks[0]

            self.save_landmarks(landmarks)
            self.lost_frames = 0

            best_arm = self.get_best_arm(landmarks)

            if best_arm is not None:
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

            return True, best_arm, angle

        self.lost_frames += 1

        if (
            self.last_landmarks is not None
            and self.lost_frames <= self.max_lost_frames
        ):
            self.draw_skeleton(frame, self.last_landmarks)

        return False, None, None

    def close(self):
        self.pose_landmarker.close()
