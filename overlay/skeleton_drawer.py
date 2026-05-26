"""Draws MediaPipe pose and hand landmarks onto an OpenCV BGR frame."""

import math

import cv2
import numpy as np

# Standard MediaPipe Pose connections (33-landmark model).
# These are fixed indices and match mp.solutions.pose.POSE_CONNECTIONS exactly.
# Defined here so skeleton_drawer has no mediapipe runtime dependency.
POSE_CONNECTIONS: frozenset[tuple[int, int]] = frozenset({
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21),
    (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22),
    (18, 20),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 29), (29, 31), (27, 31),
    (24, 26), (26, 28), (28, 30), (30, 32), (28, 32),
})

# Drawing constants
_POSE_LINE_COLOR = (0, 200, 0)
_POSE_LINE_THICKNESS = 2
_POSE_DOT_COLOR = (0, 200, 0)
_POSE_DOT_RADIUS = 3

_LEFT_HAND_COLOR = (255, 100, 0)
_RIGHT_HAND_COLOR = (0, 100, 255)
_HAND_DOT_RADIUS = 4

_VELOCITY_ARROW_COLOR = (0, 220, 255)
_VELOCITY_SCALE = 50  # pixels per unit velocity

# MediaPipe wrist landmark indices (pose model)
_LEFT_WRIST_IDX = 15
_RIGHT_WRIST_IDX = 16

_VISIBILITY_THRESHOLD = 0.3


class SkeletonDrawer:
    """Draws pose skeleton and hand landmarks onto a BGR numpy frame."""

    def draw(
        self,
        frame: np.ndarray,
        pose_landmarks: list,
        left_hand: list,
        right_hand: list,
        wrist_velocities: dict | None = None,
    ) -> np.ndarray:
        """Draw pose skeleton, hand landmarks, and wrist velocity arrows onto frame.

        Args:
            frame: BGR numpy array. Modified in-place and returned.
            pose_landmarks: List of (x, y, z, visibility) tuples in normalized [0,1] coords.
                Length should be 33 for a full MediaPipe pose result.
            left_hand: List of (x, y, z) tuples in normalized [0,1] coords.
            right_hand: List of (x, y, z) tuples in normalized [0,1] coords.
            wrist_velocities: Optional dict with keys 'left' and 'right',
                each a (vx, vy) tuple in normalized velocity units.

        Returns:
            The annotated frame (same object as input, modified in-place).
        """
        h, w = frame.shape[:2]

        def to_px(nx: float, ny: float) -> tuple[int, int]:
            return int(nx * w), int(ny * h)

        # --- Pose connections (lines) ---
        if pose_landmarks:
            for start_idx, end_idx in POSE_CONNECTIONS:
                if start_idx >= len(pose_landmarks) or end_idx >= len(pose_landmarks):
                    continue
                s = pose_landmarks[start_idx]
                e = pose_landmarks[end_idx]
                s_vis = s[3] if len(s) > 3 else 1.0
                e_vis = e[3] if len(e) > 3 else 1.0
                if s_vis < _VISIBILITY_THRESHOLD or e_vis < _VISIBILITY_THRESHOLD:
                    continue
                cv2.line(frame, to_px(s[0], s[1]), to_px(e[0], e[1]),
                         _POSE_LINE_COLOR, _POSE_LINE_THICKNESS)

            # --- Pose landmark dots ---
            for lm in pose_landmarks:
                vis = lm[3] if len(lm) > 3 else 1.0
                if vis < _VISIBILITY_THRESHOLD:
                    continue
                cv2.circle(frame, to_px(lm[0], lm[1]),
                           _POSE_DOT_RADIUS, _POSE_DOT_COLOR, -1)

        # --- Hand landmark dots ---
        for landmarks, color in (
            (left_hand, _LEFT_HAND_COLOR),
            (right_hand, _RIGHT_HAND_COLOR),
        ):
            for lm in landmarks:
                cv2.circle(frame, to_px(lm[0], lm[1]),
                           _HAND_DOT_RADIUS, color, -1)

        # --- Wrist velocity arrows ---
        if wrist_velocities and pose_landmarks:
            pairs = [
                ("left", _LEFT_WRIST_IDX),
                ("right", _RIGHT_WRIST_IDX),
            ]
            for side, wrist_idx in pairs:
                vel = wrist_velocities.get(side)
                if vel is None:
                    continue
                if wrist_idx >= len(pose_landmarks):
                    continue
                wrist_lm = pose_landmarks[wrist_idx]
                wrist_vis = wrist_lm[3] if len(wrist_lm) > 3 else 1.0
                if wrist_vis < _VISIBILITY_THRESHOLD:
                    continue
                vx, vy = vel
                mag = math.hypot(vx, vy)
                if mag < 1e-3:
                    continue
                origin = to_px(wrist_lm[0], wrist_lm[1])
                tip = (
                    int(origin[0] + vx * _VELOCITY_SCALE),
                    int(origin[1] + vy * _VELOCITY_SCALE),
                )
                cv2.arrowedLine(
                    frame, origin, tip,
                    _VELOCITY_ARROW_COLOR, 2, tipLength=0.3,
                )

        return frame
