"""Pygame overlay renderer for the boxing CV engine debug window."""

import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np
import pygame

from overlay.skeleton_drawer import SkeletonDrawer


@dataclass
class DebugFrame:
    """Snapshot of CV state passed from the worker to the overlay renderer.

    This is the single source of truth imported by cv_worker.py.
    """

    frame: np.ndarray          # BGR webcam frame (already annotated with skeleton)
    pose_landmarks: list       # normalized [(x, y, z, vis), ...], len=33
    left_hand: list            # normalized [(x, y, z), ...]
    right_hand: list           # normalized [(x, y, z), ...]
    active_state: str          # current state machine state e.g. "IDLE"
    active_action: Optional[str]   # last fired action e.g. "jab", None if none
    confidence: float          # 0.0-1.0
    fps: float
    features: dict             # all extracted features for display
    wrist_velocities: Optional[dict] = None  # {'left': (vx, vy), 'right': (vx, vy)}


# Game colors per action (RGB for pygame)
_ACTION_COLORS: dict[str, tuple[int, int, int]] = {
    "jab":         (255, 200,   0),
    "cross":       (255, 140,   0),
    "hook":        (255,  80,   0),
    "uppercut":    (200,   0, 255),
    "block":       (  0, 150, 255),
    "dodge_left":  (  0, 255, 200),
    "dodge_right": (  0, 255, 200),
    "squat":       (100, 255,   0),
}
_DEFAULT_COLOR: tuple[int, int, int] = (200, 200, 200)

_ACTION_FLASH_MS = 300  # milliseconds to show the action label

_TOP_STRIP_H = 30
_BOTTOM_STRIP_H = 80
_HUD_TOTAL_H = _TOP_STRIP_H + _BOTTOM_STRIP_H

_BG_COLOR = (10, 10, 10)
_TEXT_COLOR = (230, 230, 230)
_BAR_BG_COLOR = (50, 50, 50)


def _action_color(action: Optional[str]) -> tuple[int, int, int]:
    if action is None:
        return _DEFAULT_COLOR
    return _ACTION_COLORS.get(action, _DEFAULT_COLOR)


class OverlayRenderer:
    """Pygame window rendering webcam feed and HUD at approximately 30 fps.

    Runs entirely on the calling thread. The caller must invoke tick() in
    its render loop. Thread-safe frame delivery is handled via push().

    Layout (width x (height + 110)):
        TOP strip (30 px)   : state label left, FPS right
        CENTER (height px)  : webcam frame with skeleton overlay
        BOTTOM strip (80 px): action label, confidence bar, feature summary
    """

    def __init__(self, width: int = 640, height: int = 480) -> None:
        """Initialize pygame and create the overlay window.

        Args:
            width: Webcam frame width in pixels.
            height: Webcam frame height in pixels.
        """
        if not pygame.get_init():
            pygame.init()

        self._width = width
        self._height = height
        self._win_h = height + _HUD_TOTAL_H

        self._screen = pygame.display.set_mode((width, self._win_h))
        pygame.display.set_caption("Boxing CV Debug")

        self._font_large = pygame.font.SysFont("monospace", 28, bold=True)
        self._font_med = pygame.font.SysFont("monospace", 16)
        self._font_small = pygame.font.SysFont("monospace", 12)

        self._queue: queue.Queue[DebugFrame] = queue.Queue(maxsize=2)
        self._latest_frame: Optional[DebugFrame] = None
        self._running = True

        self._last_action: Optional[str] = None
        self._last_action_time: float = 0.0

        self._skeleton_drawer = SkeletonDrawer()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def push(self, debug_frame: DebugFrame) -> None:
        """Thread-safe delivery of a new frame to the renderer.

        Drops the oldest frame if the queue is full so the renderer never
        blocks the CV worker.

        Args:
            debug_frame: The frame snapshot to enqueue.
        """
        try:
            self._queue.put_nowait(debug_frame)
        except queue.Full:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(debug_frame)
            except queue.Full:
                pass

    def tick(self) -> None:
        """Render one frame. Must be called from the main/display thread.

        Drains the queue keeping only the latest DebugFrame, annotates the
        webcam frame with the skeleton overlay, blits everything to the
        pygame window, and handles the QUIT event.
        """
        # Drain queue, keep latest
        new_frame: Optional[DebugFrame] = None
        while True:
            try:
                new_frame = self._queue.get_nowait()
            except queue.Empty:
                break

        if new_frame is not None:
            self._latest_frame = new_frame
            if new_frame.active_action is not None:
                self._last_action = new_frame.active_action
                self._last_action_time = time.monotonic()

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                return

        self._screen.fill(_BG_COLOR)

        df = self._latest_frame
        if df is not None:
            self._draw_top_strip(df)
            self._draw_webcam(df)
            self._draw_bottom_strip(df)

        pygame.display.flip()

    @property
    def running(self) -> bool:
        """True while the pygame window is open."""
        return self._running

    def close(self) -> None:
        """Shut down the pygame display."""
        pygame.quit()
        self._running = False

    # ------------------------------------------------------------------
    # Internal drawing helpers
    # ------------------------------------------------------------------

    def _draw_top_strip(self, df: DebugFrame) -> None:
        """Draw the 30 px top HUD strip with state and FPS."""
        strip_rect = pygame.Rect(0, 0, self._width, _TOP_STRIP_H)
        pygame.draw.rect(self._screen, (20, 20, 30), strip_rect)

        state_surf = self._font_med.render(
            f"STATE: {df.active_state}", True, _TEXT_COLOR
        )
        self._screen.blit(state_surf, (8, 6))

        fps_surf = self._font_med.render(f"FPS: {df.fps:.1f}", True, _TEXT_COLOR)
        fps_x = self._width - fps_surf.get_width() - 8
        self._screen.blit(fps_surf, (fps_x, 6))

    def _draw_webcam(self, df: DebugFrame) -> None:
        """Annotate and blit the webcam frame to the center area."""
        annotated = self._skeleton_drawer.draw(
            df.frame.copy(),
            df.pose_landmarks,
            df.left_hand,
            df.right_hand,
            df.wrist_velocities,
        )

        # BGR -> RGB, then numpy (H,W,3) -> pygame surface (W,H,3)
        rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
        # Resize if needed to match window width/height
        if rgb.shape[1] != self._width or rgb.shape[0] != self._height:
            rgb = cv2.resize(rgb, (self._width, self._height))
        surface = pygame.surfarray.make_surface(rgb.swapaxes(0, 1))
        self._screen.blit(surface, (0, _TOP_STRIP_H))

    def _draw_bottom_strip(self, df: DebugFrame) -> None:
        """Draw the 80 px bottom HUD strip."""
        y0 = _TOP_STRIP_H + self._height
        strip_rect = pygame.Rect(0, y0, self._width, _BOTTOM_STRIP_H)
        pygame.draw.rect(self._screen, (15, 15, 25), strip_rect)

        col = _action_color(self._last_action)

        # Action flash label (left column, large font)
        now = time.monotonic()
        show_action = (
            self._last_action is not None
            and (now - self._last_action_time) * 1000 < _ACTION_FLASH_MS
        )
        if show_action:
            action_surf = self._font_large.render(
                self._last_action.upper(), True, col
            )
            self._screen.blit(action_surf, (8, y0 + 4))

        # Confidence bar
        bar_x = 8
        bar_y = y0 + 38
        bar_w = 200
        bar_h = 12
        pygame.draw.rect(self._screen, _BAR_BG_COLOR, (bar_x, bar_y, bar_w, bar_h))
        filled_w = int(bar_w * max(0.0, min(1.0, df.confidence)))
        if filled_w > 0:
            pygame.draw.rect(self._screen, col, (bar_x, bar_y, filled_w, bar_h))
        conf_label = self._font_small.render(
            f"conf: {df.confidence:.0%}", True, _TEXT_COLOR
        )
        self._screen.blit(conf_label, (bar_x + bar_w + 6, bar_y - 1))

        # Feature summary: pick key features, render 2 per row
        feature_items = self._select_features(df)
        col_width = self._width // 2
        for i, text in enumerate(feature_items[:6]):
            fx = (i % 2) * col_width + 8
            fy = y0 + 54 + (i // 2) * 13
            surf = self._font_small.render(text, True, (180, 180, 180))
            self._screen.blit(surf, (fx, fy))

    def _select_features(self, df: DebugFrame) -> list[str]:
        """Build a compact list of feature strings for HUD display.

        Args:
            df: The current DebugFrame.

        Returns:
            A list of short strings suitable for small-font display.
        """
        items: list[str] = []

        if df.wrist_velocities:
            lv = df.wrist_velocities.get("left")
            rv = df.wrist_velocities.get("right")
            if lv is not None:
                items.append(f"L.vel ({lv[0]:.2f},{lv[1]:.2f})")
            if rv is not None:
                items.append(f"R.vel ({rv[0]:.2f},{rv[1]:.2f})")

        # Pull a few numeric features from the features dict
        priority_keys = [
            "torso_velocity_x",
            "torso_velocity_y",
            "left_arm_extension",
            "right_arm_extension",
            "torso_rotation",
            "torso_angle",
        ]
        for key in priority_keys:
            val = df.features.get(key)
            if val is not None:
                if isinstance(val, float):
                    items.append(f"{key[:12]}: {val:.3f}")
                else:
                    items.append(f"{key[:12]}: {val}")
            if len(items) >= 6:
                break

        return items
