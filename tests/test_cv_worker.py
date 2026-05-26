"""Unit tests for cv_engine/cv_worker.py helper functions.

Only the module-level helpers are tested here because run_cv_worker requires
a physical webcam and MediaPipe models. Each helper is pure or lightly mocked.
"""

from __future__ import annotations

import dataclasses
import importlib
import os
import sys
import time
import types
from collections import deque
from typing import Optional
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

# Ensure the project root is importable.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from cv_engine.cv_worker import build_debug_frame, compute_fps, extract_hand_landmarks


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------


def _make_landmark(x: float, y: float, z: float) -> MagicMock:
    lm = MagicMock()
    lm.x = x
    lm.y = y
    lm.z = z
    return lm


def _make_hand_landmark_list(n: int = 21) -> list:
    """Return a plain list of landmark mocks (Tasks API style)."""
    return [_make_landmark(float(i) * 0.01, float(i) * 0.02, 0.0) for i in range(n)]


def _make_category(category_name: str) -> MagicMock:
    """Return a mock that mimics Tasks API Classification with .category_name."""
    cat = MagicMock()
    cat.category_name = category_name
    return cat


def _make_hands_results(labels: list[str]) -> MagicMock:
    """Build a Tasks API HandLandmarkerResult mock for the given handedness labels."""
    results = MagicMock()
    # hand_landmarks: list of lists (one list of 21 landmarks per hand)
    results.hand_landmarks = [_make_hand_landmark_list() for _ in labels]
    # handedness: list of lists of Classification; [i][0].category_name is the label
    results.handedness = [[_make_category(label)] for label in labels]
    return results


# ---------------------------------------------------------------------------
# compute_fps
# ---------------------------------------------------------------------------


class TestComputeFps:
    def test_empty_deque_returns_zero(self) -> None:
        assert compute_fps(deque()) == 0.0

    def test_single_timestamp_returns_zero(self) -> None:
        assert compute_fps(deque([1.0])) == 0.0

    def test_uniform_10fps(self) -> None:
        # 11 timestamps spaced 0.1s apart → 10 intervals → 10.0 fps
        ts = deque([i * 0.1 for i in range(11)])
        fps = compute_fps(ts)
        assert abs(fps - 10.0) < 1e-9

    def test_two_timestamps_correct(self) -> None:
        ts = deque([0.0, 0.5])
        fps = compute_fps(ts)
        assert abs(fps - 2.0) < 1e-9

    def test_30_timestamps_30fps(self) -> None:
        interval = 1.0 / 30.0
        ts = deque([i * interval for i in range(30)], maxlen=30)
        fps = compute_fps(ts)
        assert abs(fps - 30.0) < 1e-6

    def test_rolling_window_maxlen_respected(self) -> None:
        # maxlen=5, push 10 items spaced 0.1s apart; window holds last 5
        ts: deque = deque(maxlen=5)
        for i in range(10):
            ts.append(i * 0.1)
        # last 5 timestamps: 0.5, 0.6, 0.7, 0.8, 0.9 → 4 intervals / 0.4s = 10 fps
        fps = compute_fps(ts)
        assert abs(fps - 10.0) < 1e-9


# ---------------------------------------------------------------------------
# extract_hand_landmarks
# ---------------------------------------------------------------------------


class TestExtractHandLandmarks:
    def test_none_results_returns_empty(self) -> None:
        left, right = extract_hand_landmarks(None)
        assert left == []
        assert right == []

    def test_no_hands_detected(self) -> None:
        results = MagicMock()
        results.hand_landmarks = None
        results.handedness = None
        left, right = extract_hand_landmarks(results)
        assert left == []
        assert right == []

    def test_single_left_hand(self) -> None:
        results = _make_hands_results(["Left"])
        left, right = extract_hand_landmarks(results)
        assert len(left) == 21
        assert right == []
        # Spot-check tuple structure
        assert len(left[0]) == 3

    def test_single_right_hand(self) -> None:
        results = _make_hands_results(["Right"])
        left, right = extract_hand_landmarks(results)
        assert left == []
        assert len(right) == 21

    def test_both_hands(self) -> None:
        results = _make_hands_results(["Left", "Right"])
        left, right = extract_hand_landmarks(results)
        assert len(left) == 21
        assert len(right) == 21

    def test_right_then_left_order(self) -> None:
        # MediaPipe may return them in any order; handedness label drives assignment.
        results = _make_hands_results(["Right", "Left"])
        left, right = extract_hand_landmarks(results)
        assert len(left) == 21
        assert len(right) == 21

    def test_landmark_values_preserved(self) -> None:
        results = _make_hands_results(["Left"])
        # hand_landmarks[0] is the list of landmark mocks for the first hand
        results.hand_landmarks[0][0].x = 0.123
        results.hand_landmarks[0][0].y = 0.456
        results.hand_landmarks[0][0].z = 0.789
        left, _ = extract_hand_landmarks(results)
        assert abs(left[0][0] - 0.123) < 1e-9
        assert abs(left[0][1] - 0.456) < 1e-9
        assert abs(left[0][2] - 0.789) < 1e-9


# ---------------------------------------------------------------------------
# build_debug_frame
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class _MockFeatures:
    """Minimal stand-in for cv_engine.feature_extractor.Features."""

    left_elbow_angle: float = 90.0
    right_elbow_angle: float = 90.0
    left_shoulder_angle: float = 0.0
    right_shoulder_angle: float = 0.0
    left_knee_angle: float = 170.0
    right_knee_angle: float = 170.0
    torso_angle: float = 0.0
    head_angle: float = 0.0
    left_wrist_to_face: float = 0.5
    right_wrist_to_face: float = 0.5
    left_wrist_to_shoulder: float = 0.3
    right_wrist_to_shoulder: float = 0.3
    left_wrist_to_elbow: float = 0.2
    right_wrist_to_elbow: float = 0.2
    torso_center_x: float = 0.5
    torso_center_y: float = 0.5
    torso_velocity_x: float = 0.0
    torso_velocity_y: float = 0.0
    left_wrist_vel_x: float = 1.5
    left_wrist_vel_y: float = -0.3
    right_wrist_vel_x: float = -1.2
    right_wrist_vel_y: float = 0.1
    left_wrist_acceleration: float = 0.0
    right_wrist_acceleration: float = 0.0
    left_arm_extension: float = 0.8
    right_arm_extension: float = 0.6
    torso_rotation: float = 5.0
    left_wrist_direction: str = "IDLE"
    right_wrist_direction: str = "IDLE"
    left_wrist_angular_vel: float = 0.0
    right_wrist_angular_vel: float = 0.0


@dataclasses.dataclass
class _MockActionEvent:
    action: str = "jab"
    confidence: float = 0.91
    timestamp: float = 0.0


class TestBuildDebugFrame:
    """Tests for build_debug_frame."""

    @pytest.fixture(autouse=True)
    def _patch_debug_frame(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Patch overlay.renderer.DebugFrame with a simple dataclass so we
        do not need the full pygame/cv2 renderer installed."""
        from overlay import renderer as renderer_mod

        @dataclasses.dataclass
        class _FakeDebugFrame:
            frame: object
            pose_landmarks: list
            left_hand: list
            right_hand: list
            active_state: str
            active_action: Optional[str]
            confidence: float
            fps: float
            features: dict
            wrist_velocities: Optional[dict] = None

        monkeypatch.setattr(renderer_mod, "DebugFrame", _FakeDebugFrame)

    def _blank_frame(self) -> np.ndarray:
        return np.zeros((480, 640, 3), dtype=np.uint8)

    def test_no_action_event_gives_none_and_zero_confidence(self) -> None:
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="IDLE",
            action_event=None,
            fps=30.0,
            features=None,
        )
        assert df.active_action is None
        assert df.confidence == 0.0

    def test_action_event_populates_action_and_confidence(self) -> None:
        event = _MockActionEvent(action="cross", confidence=0.85)
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="PUNCHING",
            action_event=event,
            fps=29.5,
            features=None,
        )
        assert df.active_action == "cross"
        assert abs(df.confidence - 0.85) < 1e-9

    def test_state_forwarded_correctly(self) -> None:
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="BLOCKING",
            action_event=None,
            fps=25.0,
            features=None,
        )
        assert df.active_state == "BLOCKING"

    def test_fps_forwarded(self) -> None:
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="IDLE",
            action_event=None,
            fps=14.3,
            features=None,
        )
        assert abs(df.fps - 14.3) < 1e-9

    def test_features_none_gives_empty_dict_and_no_wrist_velocities(self) -> None:
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="IDLE",
            action_event=None,
            fps=30.0,
            features=None,
        )
        assert df.features == {}
        assert df.wrist_velocities is None

    def test_features_produces_dict_and_wrist_velocities(self) -> None:
        feats = _MockFeatures()
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="IDLE",
            action_event=None,
            fps=30.0,
            features=feats,
        )
        assert isinstance(df.features, dict)
        assert "left_elbow_angle" in df.features
        assert df.wrist_velocities is not None
        assert abs(df.wrist_velocities["left"][0] - 1.5) < 1e-9
        assert abs(df.wrist_velocities["right"][0] - (-1.2)) < 1e-9

    def test_pose_and_hand_landmarks_forwarded(self) -> None:
        pose_lms = [(0.1, 0.2, 0.0, 0.99)] * 33
        left_hand = [(0.0, 0.0, 0.0)] * 21
        right_hand = [(0.5, 0.5, 0.0)] * 21
        df = build_debug_frame(
            frame=self._blank_frame(),
            pose_lms=pose_lms,
            left_hand=left_hand,
            right_hand=right_hand,
            state="IDLE",
            action_event=None,
            fps=30.0,
            features=None,
        )
        assert df.pose_landmarks == pose_lms
        assert df.left_hand == left_hand
        assert df.right_hand == right_hand

    def test_frame_is_bgr_array(self) -> None:
        frame = self._blank_frame()
        frame[0, 0] = [100, 150, 200]
        df = build_debug_frame(
            frame=frame,
            pose_lms=[],
            left_hand=[],
            right_hand=[],
            state="IDLE",
            action_event=None,
            fps=30.0,
            features=None,
        )
        assert np.array_equal(df.frame, frame)


# ---------------------------------------------------------------------------
# Config hot-reload logic
# ---------------------------------------------------------------------------


class TestConfigHotReload:
    """Tests for the config hot-reload decision logic.

    Rather than running the full subprocess, we verify the mtime-comparison
    branch in isolation by reproducing the minimal logic used in cv_worker.
    """

    def test_reload_triggered_on_mtime_change(self, tmp_path) -> None:
        config_file = tmp_path / "config.py"
        config_file.write_text("VALUE = 1\n")

        original_mtime = config_file.stat().st_mtime

        # Simulate a config write that changes mtime.
        time.sleep(0.02)
        config_file.write_text("VALUE = 2\n")
        new_mtime = config_file.stat().st_mtime

        reload_called = False

        def fake_reload(module):
            nonlocal reload_called
            reload_called = True

        last_mtime = original_mtime
        current_mtime = os.path.getmtime(str(config_file))

        with patch("importlib.reload", side_effect=fake_reload):
            if current_mtime != last_mtime:
                importlib.reload(None)  # triggers the patched version
                last_mtime = current_mtime

        assert reload_called, "reload() should be called when mtime changes"
        assert last_mtime == new_mtime

    def test_no_reload_when_mtime_unchanged(self, tmp_path) -> None:
        config_file = tmp_path / "config.py"
        config_file.write_text("VALUE = 1\n")

        mtime = config_file.stat().st_mtime
        reload_called = False

        def fake_reload(module):
            nonlocal reload_called
            reload_called = True

        last_mtime = mtime
        current_mtime = os.path.getmtime(str(config_file))

        with patch("importlib.reload", side_effect=fake_reload):
            if current_mtime != last_mtime:
                importlib.reload(None)

        assert not reload_called, "reload() must NOT be called when mtime is unchanged"
