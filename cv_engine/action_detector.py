import time
from collections import deque
from dataclasses import dataclass
from typing import Optional


@dataclass
class ActionEvent:
    action: str       # 'jab','cross','hook','uppercut','dodge_left','dodge_right','squat','block_start','block_end','special'
    confidence: float # 0.0-1.0
    timestamp: float


class ActionDetector:
    """
    State machine that maps Features -> ActionEvent.

    States: IDLE, JAB, CROSS, HOOK, UPPERCUT, BLOCK,
            DODGE_LEFT, DODGE_RIGHT, SQUAT, COOLDOWN
    """

    STATES = ('IDLE', 'JAB', 'CROSS', 'HOOK', 'UPPERCUT',
              'BLOCK', 'DODGE_LEFT', 'DODGE_RIGHT', 'SQUAT', 'COOLDOWN')

    def __init__(self, config):
        self.cfg = config
        self.state = 'IDLE'
        self.active_action: Optional[str] = None
        self.confidence: float = 0.0
        self._blocking = False

        # Rolling window per condition (deque of bool, maxlen=WINDOW_SIZE)
        self._windows = {
            'jab':         deque(maxlen=config.WINDOW_SIZE),
            'cross':       deque(maxlen=config.WINDOW_SIZE),
            'hook':        deque(maxlen=config.WINDOW_SIZE),
            'uppercut':    deque(maxlen=config.WINDOW_SIZE),
            'dodge_left':  deque(maxlen=config.WINDOW_SIZE),
            'dodge_right': deque(maxlen=config.WINDOW_SIZE),
            'squat':       deque(maxlen=config.WINDOW_SIZE),
        }

        # Cooldown tracking: action -> last_fired_time (monotonic seconds)
        self._last_fired: dict = {}

        # Squat: track consecutive frames where condition holds
        self._squat_frames = 0

        # Elbow angle history for uppercut (flexion->extension detection)
        self._left_elbow_history: deque = deque(maxlen=10)
        self._right_elbow_history: deque = deque(maxlen=10)

    def _on_cooldown(self, action: str) -> bool:
        """Returns True if the action is still within its cooldown window."""
        cooldown_map = {
            'jab':         self.cfg.COOLDOWN_JAB,
            'cross':       self.cfg.COOLDOWN_CROSS,
            'hook':        self.cfg.COOLDOWN_HOOK,
            'uppercut':    self.cfg.COOLDOWN_UPPERCUT,
            'dodge_left':  self.cfg.COOLDOWN_DODGE,
            'dodge_right': self.cfg.COOLDOWN_DODGE,
            'squat':       self.cfg.COOLDOWN_SQUAT,
        }
        cd_ms = cooldown_map.get(action, 400)
        last = self._last_fired.get(action, 0.0)
        return (time.monotonic() - last) * 1000 < cd_ms

    def _window_gate(self, action: str, condition: bool) -> bool:
        """Returns True when window is full and has enough hits."""
        w = self._windows[action]
        w.append(condition)
        return len(w) == w.maxlen and sum(w) >= self.cfg.WINDOW_MIN_HITS

    def _fire(self, action: str, confidence: float, timestamp: float) -> ActionEvent:
        """Record a fired action, update state, and return the event."""
        self._last_fired[action] = time.monotonic()
        self.active_action = action
        self.confidence = confidence
        self.state = 'COOLDOWN'
        return ActionEvent(action=action, confidence=confidence, timestamp=timestamp)

    def update(self, features, timestamp: float) -> Optional[ActionEvent]:
        """
        Call once per frame with extracted features.

        Returns ActionEvent if an action fired, else None.
        Also handles BLOCK as a stateful hold (returns block_start/block_end events).

        Args:
            features: Features dataclass instance from FeatureExtractor.
            timestamp: Frame timestamp in seconds.

        Returns:
            ActionEvent or None.
        """
        f = features
        cfg = self.cfg

        # Always track elbow history for uppercut sequence detection
        self._left_elbow_history.append(f.left_elbow_angle)
        self._right_elbow_history.append(f.right_elbow_angle)

        # BLOCK (continuous, no cooldown) -------------------------------------
        block_condition = (
            f.left_wrist_to_face < cfg.BLOCK_DIST and
            f.right_wrist_to_face < cfg.BLOCK_DIST
        )
        block_release = (
            f.left_wrist_to_face > cfg.BLOCK_DIST * cfg.BLOCK_DIST_HYSTERESIS and
            f.right_wrist_to_face > cfg.BLOCK_DIST * cfg.BLOCK_DIST_HYSTERESIS
        )

        if block_condition and not self._blocking:
            self._blocking = True
            self.state = 'BLOCK'
            self.active_action = 'block_start'
            self.confidence = 0.9
            return ActionEvent('block_start', 0.9, timestamp)

        if self._blocking and block_release:
            self._blocking = False
            if self.state == 'BLOCK':
                self.state = 'IDLE'
            self.active_action = 'block_end'
            return ActionEvent('block_end', 0.9, timestamp)

        if self._blocking:
            return None  # holding block, no other actions

        # Reset to IDLE from COOLDOWN after a brief moment
        if self.state == 'COOLDOWN':
            self.state = 'IDLE'

        # JAB (left wrist forward fast) ---------------------------------------
        jab_cond = (
            f.left_wrist_vel_x > cfg.JAB_VEL_THRESH and
            f.left_arm_extension > 0.6 and
            f.left_wrist_direction in ('FORWARD', 'HORIZONTAL')
        )
        if self._window_gate('jab', jab_cond) and not self._on_cooldown('jab'):
            conf = min(1.0, f.left_wrist_vel_x / (cfg.JAB_VEL_THRESH * 2))
            return self._fire('jab', conf, timestamp)

        # CROSS (right wrist forward fast + torso rotation) -------------------
        cross_cond = (
            f.right_wrist_vel_x > cfg.CROSS_VEL_THRESH and
            f.right_arm_extension > 0.6 and
            f.torso_rotation > cfg.ROT_THRESH and
            f.right_wrist_direction in ('FORWARD', 'HORIZONTAL')
        )
        if self._window_gate('cross', cross_cond) and not self._on_cooldown('cross'):
            conf = min(1.0, f.right_wrist_vel_x / (cfg.CROSS_VEL_THRESH * 2))
            return self._fire('cross', conf, timestamp)

        # HOOK (curved horizontal trajectory) ---------------------------------
        hook_cond = (
            (f.left_wrist_angular_vel > cfg.HOOK_ANG_THRESH or
             f.right_wrist_angular_vel > cfg.HOOK_ANG_THRESH) and
            (f.left_wrist_direction == 'HORIZONTAL' or
             f.right_wrist_direction == 'HORIZONTAL')
        )
        if self._window_gate('hook', hook_cond) and not self._on_cooldown('hook'):
            ang = max(f.left_wrist_angular_vel, f.right_wrist_angular_vel)
            conf = min(1.0, ang / (cfg.HOOK_ANG_THRESH * 2))
            return self._fire('hook', conf, timestamp)

        # UPPERCUT (wrist moves upward fast, elbow flexion->extension) --------
        # Image coords: y increases downward, so upward = negative vy
        uppercut_cond = (
            f.left_wrist_vel_y < -cfg.UPPERCUT_VEL_THRESH or
            f.right_wrist_vel_y < -cfg.UPPERCUT_VEL_THRESH
        )

        left_h = list(self._left_elbow_history)
        right_h = list(self._right_elbow_history)

        def _seq_ok(h: list) -> bool:
            if len(h) < 4:
                return False
            mid = len(h) // 2
            return min(h[:mid]) < 130 and max(h[mid:]) > 145

        uppercut_seq = _seq_ok(left_h) or _seq_ok(right_h)

        if uppercut_cond and uppercut_seq and not self._on_cooldown('uppercut'):
            if self._window_gate('uppercut', True):
                vel_up = max(abs(f.left_wrist_vel_y), abs(f.right_wrist_vel_y))
                conf = min(1.0, vel_up / (cfg.UPPERCUT_VEL_THRESH * 2))
                return self._fire('uppercut', conf, timestamp)
        else:
            self._window_gate('uppercut', False)

        # DODGE LEFT ----------------------------------------------------------
        dodge_l_cond = f.torso_velocity_x < -cfg.DODGE_VEL_THRESH
        if self._window_gate('dodge_left', dodge_l_cond) and not self._on_cooldown('dodge_left'):
            conf = min(1.0, abs(f.torso_velocity_x) / (cfg.DODGE_VEL_THRESH * 2))
            return self._fire('dodge_left', conf, timestamp)

        # DODGE RIGHT ---------------------------------------------------------
        dodge_r_cond = f.torso_velocity_x > cfg.DODGE_VEL_THRESH
        if self._window_gate('dodge_right', dodge_r_cond) and not self._on_cooldown('dodge_right'):
            conf = min(1.0, f.torso_velocity_x / (cfg.DODGE_VEL_THRESH * 2))
            return self._fire('dodge_right', conf, timestamp)

        # SQUAT ---------------------------------------------------------------
        # Image coords: y increases downward; hip dropping = positive torso_velocity_y
        squat_cond = (
            f.torso_velocity_y > 0.3 and
            f.left_knee_angle < 160 and
            f.right_knee_angle < 160
        )
        if squat_cond:
            self._squat_frames += 1
        else:
            self._squat_frames = 0

        if self._squat_frames >= 3 and not self._on_cooldown('squat'):
            self._window_gate('squat', True)
            self._squat_frames = 0
            return self._fire('squat', 0.85, timestamp)
        else:
            self._window_gate('squat', squat_cond)

        # No action fired
        if self.state not in ('BLOCK', 'COOLDOWN'):
            self.state = 'IDLE'
            self.active_action = None

        return None

    def reset(self) -> None:
        """Reset all state to initial values."""
        self.state = 'IDLE'
        self.active_action = None
        self.confidence = 0.0
        self._blocking = False
        self._squat_frames = 0
        self._last_fired.clear()
        for w in self._windows.values():
            w.clear()
        self._left_elbow_history.clear()
        self._right_elbow_history.clear()
