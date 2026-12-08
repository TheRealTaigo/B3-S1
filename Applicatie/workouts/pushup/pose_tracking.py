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

        self.pose_landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(options)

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

    def process_frame(self, frame, timestamp_ms):
        height, width = frame.shape[:2]

        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame)
        results = self.pose_landmarker.detect_for_video(mp_image, timestamp_ms)

        result = PoseResult()

        if results.pose_landmarks:
            landmarks = results.pose_landmarks[0]

            self.last_landmarks = [
                (punt.x, punt.y, punt.visibility) for punt in landmarks
            ]
            self.lost_frames = 0
            result.has_pose = True

            beste_score = 0

            for arm in ([11, 13, 15], [12, 14, 16]):
                score = sum(landmarks[i].visibility for i in arm)
                goed_zichtbaar = all(landmarks[i].visibility >= 0.5 for i in arm)

                if goed_zichtbaar and score > beste_score:
                    beste_score = score
                    result.arm = arm

            if result.arm is not None:
                schouder, elleboog, pols = (landmarks[i] for i in result.arm)

                result.elbow_angle = self.calculate_angle(
                    (schouder.x * width, schouder.y * height),
                    (elleboog.x * width, elleboog.y * height),
                    (pols.x * width, pols.y * height)
                )

                if result.arm[0] == 11:
                    lijn = [11, 23, 27]
                else:
                    lijn = [12, 24, 28]

                if all(landmarks[i].visibility >= 0.5 for i in lijn):
                    a, b, c = (landmarks[i] for i in lijn)

                    result.body_angle = self.calculate_angle(
                        (a.x * width, a.y * height),
                        (b.x * width, b.y * height),
                        (c.x * width, c.y * height)
                    )

        else:
            self.lost_frames += 1

        if self.last_landmarks is not None and self.lost_frames <= self.max_lost_frames:

            rug_fout = result.body_angle is not None and result.body_angle < 158

            rug_lijnen = {(11, 23), (23, 25), (25, 27), (12, 24), (24, 26), (26, 28)}
            rug_punten = {11, 23, 25, 27, 12, 24, 26, 28}

            for verbinding in mp.tasks.vision.PoseLandmarksConnections.POSE_LANDMARKS:
                begin = self.last_landmarks[verbinding.start]
                eind = self.last_landmarks[verbinding.end]

                if begin[2] < 0.35 or eind[2] < 0.35:
                    continue

                kleur = (0, 255, 0)

                if rug_fout and (verbinding.start, verbinding.end) in rug_lijnen:
                    kleur = (255, 0, 0)

                cv2.line(
                    frame,
                    (int(begin[0] * width), int(begin[1] * height)),
                    (int(eind[0] * width), int(eind[1] * height)),
                    kleur,
                    2
                )

            for nummer, punt in enumerate(self.last_landmarks):
                if punt[2] < 0.35:
                    continue

                kleur = (0, 255, 0)

                if rug_fout and nummer in rug_punten:
                    kleur = (255, 0, 0)

                cv2.circle(
                    frame,
                    (int(punt[0] * width), int(punt[1] * height)),
                    5,
                    kleur,
                    -1
                )

        return result

    def close(self):
        self.pose_landmarker.close()