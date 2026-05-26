import math
import time
from typing import Optional


class OneEuroFilter:
    """Filters a single scalar value using the One Euro Filter algorithm."""

    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.0, d_cutoff: float = 1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._x_prev: Optional[float] = None
        self._dx_prev: float = 0.0
        self._t_prev: Optional[float] = None

    def _alpha(self, cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x: float, t: Optional[float] = None) -> float:
        if t is None:
            t = time.monotonic()

        if self._t_prev is None:
            self._x_prev = x
            self._dx_prev = 0.0
            self._t_prev = t
            return x

        dt = max(t - self._t_prev, 1e-6)

        # Derivative estimate
        dx = (x - self._x_prev) / dt
        alpha_d = self._alpha(self.d_cutoff, dt)
        dx_hat = alpha_d * dx + (1.0 - alpha_d) * self._dx_prev

        # Adaptive cutoff
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        alpha = self._alpha(cutoff, dt)
        x_hat = alpha * x + (1.0 - alpha) * self._x_prev

        self._x_prev = x_hat
        self._dx_prev = dx_hat
        self._t_prev = t

        return x_hat

    def reset(self):
        self._x_prev = None
        self._dx_prev = 0.0
        self._t_prev = None


class LandmarkSmoother:
    """
    Applies One Euro Filter to x and y of each landmark independently.

    Usage:
        smoother = LandmarkSmoother(num_landmarks=33, min_cutoff=1.0, beta=0.1)
        smoothed = smoother.smooth(landmarks, timestamp)
        # landmarks: list of (x, y, z, visibility) tuples
        # returns:   list of (x, y, z, visibility) tuples with x,y filtered
    """

    def __init__(self, num_landmarks: int, min_cutoff: float = 1.0,
                 beta: float = 0.1, d_cutoff: float = 1.0):
        self.num_landmarks = num_landmarks
        self._filters_x = [
            OneEuroFilter(min_cutoff, beta, d_cutoff) for _ in range(num_landmarks)
        ]
        self._filters_y = [
            OneEuroFilter(min_cutoff, beta, d_cutoff) for _ in range(num_landmarks)
        ]

    def smooth(self, landmarks: list, timestamp: float) -> list:
        """
        Filter landmark x,y coordinates. z and visibility pass through unchanged.
        landmarks: list of (x, y, z, vis) or objects with .x .y .z .visibility
        Returns: list of tuples (x_filtered, y_filtered, z, vis)
        """
        if not landmarks:
            return landmarks

        result = []
        for i, lm in enumerate(landmarks):
            if i >= self.num_landmarks:
                break
            if hasattr(lm, 'x'):
                x, y, z = lm.x, lm.y, lm.z
                vis = getattr(lm, 'visibility', 1.0)
            else:
                x, y, z, vis = lm[0], lm[1], lm[2], lm[3] if len(lm) > 3 else 1.0

            x_f = self._filters_x[i](x, timestamp)
            y_f = self._filters_y[i](y, timestamp)
            result.append((x_f, y_f, z, vis))

        return result

    def reset(self):
        for f in self._filters_x + self._filters_y:
            f.reset()
