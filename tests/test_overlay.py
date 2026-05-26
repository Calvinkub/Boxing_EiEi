"""Tests for overlay.skeleton_drawer.SkeletonDrawer and overlay.renderer.DebugFrame.

Pygame rendering is NOT tested (requires a display). Only SkeletonDrawer
(pure numpy/cv2) and DebugFrame (dataclass construction) are covered.

Run with:
    python -m pytest tests/test_overlay.py -v
"""

import numpy as np
import pytest

from overlay.skeleton_drawer import SkeletonDrawer
from overlay.renderer import DebugFrame


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _black_frame(h: int = 480, w: int = 640) -> np.ndarray:
    return np.zeros((h, w, 3), dtype=np.uint8)


def _uniform_pose(n: int = 33, x: float = 0.5, y: float = 0.5, vis: float = 1.0) -> list:
    return [(x, y, 0.0, vis)] * n


# ---------------------------------------------------------------------------
# SkeletonDrawer tests
# ---------------------------------------------------------------------------

class TestSkeletonDrawer:
    """Unit tests for SkeletonDrawer.draw()."""

    def setup_method(self):
        self.drawer = SkeletonDrawer()

    def test_returns_same_shape(self):
        """draw() must return an array with the same shape as the input frame."""
        frame = _black_frame()
        pose = _uniform_pose()
        result = self.drawer.draw(frame, pose, [], [])
        assert result.shape == (480, 640, 3)

    def test_something_was_drawn(self):
        """With visible landmarks at (0.5, 0.5), at least one pixel must be non-zero."""
        frame = _black_frame()
        pose = _uniform_pose(vis=1.0)
        result = self.drawer.draw(frame, pose, [], [])
        assert not np.all(result == 0), "Expected drawing but frame is still all zeros"

    def test_zero_visibility_no_crash(self):
        """Landmarks with visibility 0.0 must not crash draw()."""
        frame = _black_frame()
        pose = _uniform_pose(vis=0.0)
        result = self.drawer.draw(frame, pose, [], [])
        assert result.shape == (480, 640, 3)

    def test_empty_pose_no_crash(self):
        """Empty pose_landmarks list must not crash draw()."""
        frame = _black_frame()
        result = self.drawer.draw(frame, [], [], [])
        assert result.shape == (480, 640, 3)

    def test_left_hand_draws_something(self):
        """Left hand landmarks should produce non-zero pixels."""
        frame = _black_frame()
        left_hand = [(0.5, 0.5, 0.0)] * 21
        result = self.drawer.draw(frame, [], left_hand, [])
        assert not np.all(result == 0)

    def test_right_hand_draws_something(self):
        """Right hand landmarks should produce non-zero pixels."""
        frame = _black_frame()
        right_hand = [(0.5, 0.5, 0.0)] * 21
        result = self.drawer.draw(frame, [], [], right_hand)
        assert not np.all(result == 0)

    def test_wrist_velocity_arrow_no_crash(self):
        """Wrist velocity arrows must not crash draw()."""
        frame = _black_frame()
        pose = _uniform_pose(vis=1.0)
        wrist_velocities = {"left": (1.0, 0.5), "right": (-0.5, 1.0)}
        result = self.drawer.draw(frame, pose, [], [], wrist_velocities=wrist_velocities)
        assert result.shape == (480, 640, 3)

    def test_wrist_velocity_zero_no_crash(self):
        """Zero-magnitude wrist velocity should not crash (no arrow drawn)."""
        frame = _black_frame()
        pose = _uniform_pose(vis=1.0)
        wrist_velocities = {"left": (0.0, 0.0), "right": (0.0, 0.0)}
        result = self.drawer.draw(frame, pose, [], [], wrist_velocities=wrist_velocities)
        assert result.shape == (480, 640, 3)

    def test_partial_pose_no_crash(self):
        """Fewer than 33 landmarks must not crash (connections may be skipped)."""
        frame = _black_frame()
        pose = _uniform_pose(n=10, vis=1.0)
        result = self.drawer.draw(frame, pose, [], [])
        assert result.shape == (480, 640, 3)

    def test_does_not_modify_original_when_copy_passed(self):
        """The caller controls mutability; draw() works on whatever is passed."""
        frame = _black_frame()
        original = frame.copy()
        pose = _uniform_pose(vis=1.0)
        # draw() modifies in-place; we just confirm it runs and returns correctly
        result = self.drawer.draw(frame, pose, [], [])
        assert result is frame  # same object returned


# ---------------------------------------------------------------------------
# DebugFrame tests
# ---------------------------------------------------------------------------

class TestDebugFrame:
    """Unit tests for the DebugFrame dataclass."""

    def _make_frame(self) -> np.ndarray:
        return np.zeros((480, 640, 3), dtype=np.uint8)

    def test_construction_all_required_fields(self):
        """DebugFrame can be constructed with all required fields."""
        df = DebugFrame(
            frame=self._make_frame(),
            pose_landmarks=[(0.5, 0.5, 0.0, 1.0)] * 33,
            left_hand=[],
            right_hand=[],
            active_state="IDLE",
            active_action=None,
            confidence=0.85,
            fps=30.0,
            features={"some_feature": 0.1},
        )
        assert df.active_state == "IDLE"
        assert df.active_action is None
        assert df.confidence == pytest.approx(0.85)
        assert df.fps == pytest.approx(30.0)

    def test_wrist_velocities_defaults_to_none(self):
        """wrist_velocities must default to None when not provided."""
        df = DebugFrame(
            frame=self._make_frame(),
            pose_landmarks=[],
            left_hand=[],
            right_hand=[],
            active_state="IDLE",
            active_action=None,
            confidence=0.0,
            fps=0.0,
            features={},
        )
        assert df.wrist_velocities is None

    def test_wrist_velocities_can_be_set(self):
        """wrist_velocities can be provided as a dict."""
        vels = {"left": (0.5, 0.2), "right": (-0.3, 0.1)}
        df = DebugFrame(
            frame=self._make_frame(),
            pose_landmarks=[],
            left_hand=[],
            right_hand=[],
            active_state="PUNCHING",
            active_action="jab",
            confidence=0.9,
            fps=29.5,
            features={},
            wrist_velocities=vels,
        )
        assert df.wrist_velocities == vels

    def test_active_action_can_be_string(self):
        """active_action can hold a valid action string."""
        df = DebugFrame(
            frame=self._make_frame(),
            pose_landmarks=[],
            left_hand=[],
            right_hand=[],
            active_state="PUNCHING",
            active_action="cross",
            confidence=0.75,
            fps=28.0,
            features={"right_punch_ext": 0.95},
        )
        assert df.active_action == "cross"

    def test_features_dict_is_stored(self):
        """features dict is stored as-is on the dataclass."""
        feats = {"torso_velocity": 0.12, "squat_depth": 0.33}
        df = DebugFrame(
            frame=self._make_frame(),
            pose_landmarks=[],
            left_hand=[],
            right_hand=[],
            active_state="IDLE",
            active_action=None,
            confidence=0.5,
            fps=30.0,
            features=feats,
        )
        assert df.features is feats
