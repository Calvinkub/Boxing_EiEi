import math
from dataclasses import dataclass
from typing import Optional, List, Tuple
import numpy as np


# MediaPipe Pose landmark indices
LEFT_SHOULDER  = 11
RIGHT_SHOULDER = 12
LEFT_HIP       = 23
RIGHT_HIP      = 24
NOSE           = 0
LEFT_ELBOW     = 13
RIGHT_ELBOW    = 14
LEFT_WRIST     = 15
RIGHT_WRIST    = 16
LEFT_KNEE      = 25
RIGHT_KNEE     = 26
LEFT_ANKLE     = 27
RIGHT_ANKLE    = 28


@dataclass
class LandmarkFrame:
    landmarks: list       # [(norm_x, norm_y, z, vis), ...] len=33
    velocities: list      # [(vx, vy), ...] len=33
    accelerations: list   # [(ax, ay), ...] len=33
    timestamp: float
    body_center: tuple    # (cx, cy) raw image coords
    body_scale: float     # shoulder width raw


def _to_tuple(lm):
    """Convert MediaPipe landmark object or tuple to (x, y, z, vis)."""
    if hasattr(lm, 'x'):
        return (lm.x, lm.y, lm.z, getattr(lm, 'visibility', 1.0))
    return tuple(lm)


def _dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


class LandmarkProcessor:

    def __init__(self):
        self._frames = []  # list of dicts: {'raw': list of (x,y,z,vis), 'norm': LandmarkFrame}

    def process(self, raw_landmarks, timestamp: float) -> Optional[LandmarkFrame]:
        """Normalize raw MediaPipe landmarks and compute velocity/acceleration.

        Args:
            raw_landmarks: list of MediaPipe landmark objects with .x .y .z .visibility
                           OR list of (x,y,z,vis) tuples. len=33 for pose.
            timestamp: frame timestamp in seconds.

        Returns:
            LandmarkFrame or None if detection invalid.
        """
        if raw_landmarks is None or len(raw_landmarks) < 33:
            return None

        raw = [_to_tuple(lm) for lm in raw_landmarks]

        ls = raw[LEFT_SHOULDER]
        rs = raw[RIGHT_SHOULDER]
        cx = (ls[0] + rs[0]) / 2.0
        cy = (ls[1] + rs[1]) / 2.0
        scale = _dist(ls, rs)

        if scale < 0.01:
            return None

        # Normalize
        norm = []
        for x, y, z, vis in raw:
            norm.append(((x - cx) / scale, (y - cy) / scale, z, vis))

        # Velocities
        zero_vel = [(0.0, 0.0)] * 33
        zero_acc = [(0.0, 0.0)] * 33

        if len(self._frames) >= 1:
            prev = self._frames[-1]
            dt1 = max(timestamp - prev['timestamp'], 1e-6)
            vels = [
                ((norm[i][0] - prev['norm'][i][0]) / dt1,
                 (norm[i][1] - prev['norm'][i][1]) / dt1)
                for i in range(33)
            ]
        else:
            vels = zero_vel

        # Accelerations
        if len(self._frames) >= 2:
            prev_vels = self._frames[-1]['velocities']
            dt2 = max(timestamp - self._frames[-1]['timestamp'], 1e-6)
            accs = [
                ((vels[i][0] - prev_vels[i][0]) / dt2,
                 (vels[i][1] - prev_vels[i][1]) / dt2)
                for i in range(33)
            ]
        else:
            accs = zero_acc

        frame = LandmarkFrame(
            landmarks=norm,
            velocities=vels,
            accelerations=accs,
            timestamp=timestamp,
            body_center=(cx, cy),
            body_scale=scale,
        )

        self._frames.append({
            'norm': norm,
            'velocities': vels,
            'timestamp': timestamp,
        })
        if len(self._frames) > 3:
            self._frames.pop(0)

        return frame

    def reset(self):
        """Clear the frame buffer."""
        self._frames = []
