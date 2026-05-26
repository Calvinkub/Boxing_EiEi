import math
from dataclasses import dataclass
from typing import Optional


# Landmark indices
NOSE           = 0
LEFT_SHOULDER  = 11
RIGHT_SHOULDER = 12
LEFT_ELBOW     = 13
RIGHT_ELBOW    = 14
LEFT_WRIST     = 15
RIGHT_WRIST    = 16
LEFT_HIP       = 23
RIGHT_HIP      = 24
LEFT_KNEE      = 25
RIGHT_KNEE     = 26
LEFT_ANKLE     = 27
RIGHT_ANKLE    = 28


@dataclass
class Features:
    left_elbow_angle: float = 180.0
    right_elbow_angle: float = 180.0
    left_shoulder_angle: float = 0.0
    right_shoulder_angle: float = 0.0
    left_knee_angle: float = 180.0
    right_knee_angle: float = 180.0
    torso_angle: float = 0.0
    head_angle: float = 0.0
    left_wrist_to_face: float = 2.0
    right_wrist_to_face: float = 2.0
    left_wrist_to_shoulder: float = 1.0
    right_wrist_to_shoulder: float = 1.0
    left_wrist_to_elbow: float = 0.5
    right_wrist_to_elbow: float = 0.5
    torso_center_x: float = 0.0
    torso_center_y: float = 0.0
    torso_velocity_x: float = 0.0
    torso_velocity_y: float = 0.0
    left_wrist_vel_x: float = 0.0
    left_wrist_vel_y: float = 0.0
    right_wrist_vel_x: float = 0.0
    right_wrist_vel_y: float = 0.0
    left_wrist_acceleration: float = 0.0
    right_wrist_acceleration: float = 0.0
    left_arm_extension: float = 1.0
    right_arm_extension: float = 1.0
    torso_rotation: float = 0.0
    left_wrist_direction: str = 'IDLE'
    right_wrist_direction: str = 'IDLE'
    left_wrist_angular_vel: float = 0.0
    right_wrist_angular_vel: float = 0.0


def _angle_deg(a, b, c) -> float:
    """Angle at vertex b formed by points a-b-c, in degrees."""
    bax = a[0] - b[0]; bay = a[1] - b[1]
    bcx = c[0] - b[0]; bcy = c[1] - b[1]
    dot = bax * bcx + bay * bcy
    mag_ba = math.sqrt(bax**2 + bay**2)
    mag_bc = math.sqrt(bcx**2 + bcy**2)
    if mag_ba < 1e-6 or mag_bc < 1e-6:
        return 180.0
    cos_a = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cos_a))


def _dist(a, b) -> float:
    return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2)


def _direction(vx: float, vy: float) -> str:
    avx, avy = abs(vx), abs(vy)
    speed = math.sqrt(vx**2 + vy**2)
    if speed < 0.3:
        return 'IDLE'
    if vx > 0 and avx > 1.0 and avx > avy * 1.2:
        return 'FORWARD'
    if avx > avy * 1.5:
        return 'HORIZONTAL'
    if avy > avx * 1.5:
        return 'VERTICAL'
    return 'DIAGONAL'


class FeatureExtractor:
    """Extracts game-relevant features from a normalized LandmarkFrame."""

    def __init__(self):
        self._prev_lw_angle: Optional[float] = None
        self._prev_rw_angle: Optional[float] = None
        self._prev_timestamp: Optional[float] = None

    def extract(self, frame) -> Features:
        """
        frame: LandmarkFrame from landmark_processor
        Returns Features dataclass.
        """
        lm = frame.landmarks
        vel = frame.velocities
        acc = frame.accelerations
        t = frame.timestamp

        def p(idx):
            return lm[idx]  # (x, y, z, vis)

        # Joint angles
        left_elbow_angle  = _angle_deg(p(LEFT_SHOULDER), p(LEFT_ELBOW), p(LEFT_WRIST))
        right_elbow_angle = _angle_deg(p(RIGHT_SHOULDER), p(RIGHT_ELBOW), p(RIGHT_WRIST))
        left_shoulder_angle  = _angle_deg(p(LEFT_HIP), p(LEFT_SHOULDER), p(LEFT_ELBOW))
        right_shoulder_angle = _angle_deg(p(RIGHT_HIP), p(RIGHT_SHOULDER), p(RIGHT_ELBOW))
        left_knee_angle  = _angle_deg(p(LEFT_HIP), p(LEFT_KNEE), p(LEFT_ANKLE))
        right_knee_angle = _angle_deg(p(RIGHT_HIP), p(RIGHT_KNEE), p(RIGHT_ANKLE))

        # Torso angle (deviation from vertical)
        smx = (p(LEFT_SHOULDER)[0] + p(RIGHT_SHOULDER)[0]) / 2
        smy = (p(LEFT_SHOULDER)[1] + p(RIGHT_SHOULDER)[1]) / 2
        hmx = (p(LEFT_HIP)[0] + p(RIGHT_HIP)[0]) / 2
        hmy = (p(LEFT_HIP)[1] + p(RIGHT_HIP)[1]) / 2
        dx = smx - hmx; dy = smy - hmy
        torso_angle = math.degrees(math.atan2(dx, abs(dy) + 1e-6))

        # Head angle
        head_angle = _angle_deg(
            p(LEFT_SHOULDER), p(NOSE), p(RIGHT_SHOULDER)
        )

        # Distances
        left_wrist_to_face    = _dist(p(LEFT_WRIST), p(NOSE))
        right_wrist_to_face   = _dist(p(RIGHT_WRIST), p(NOSE))
        left_wrist_to_shoulder  = _dist(p(LEFT_WRIST), p(LEFT_SHOULDER))
        right_wrist_to_shoulder = _dist(p(RIGHT_WRIST), p(RIGHT_SHOULDER))
        left_wrist_to_elbow   = _dist(p(LEFT_WRIST), p(LEFT_ELBOW))
        right_wrist_to_elbow  = _dist(p(RIGHT_WRIST), p(RIGHT_ELBOW))

        # Torso center and velocity (hip midpoint)
        torso_center_x = hmx
        torso_center_y = hmy
        torso_velocity_x = (vel[LEFT_HIP][0] + vel[RIGHT_HIP][0]) / 2
        torso_velocity_y = (vel[LEFT_HIP][1] + vel[RIGHT_HIP][1]) / 2

        # Wrist kinematics
        lw_vx, lw_vy = vel[LEFT_WRIST]
        rw_vx, rw_vy = vel[RIGHT_WRIST]
        lw_ax, lw_ay = acc[LEFT_WRIST]
        rw_ax, rw_ay = acc[RIGHT_WRIST]

        # Arm extension (0=fully bent, 1=fully extended)
        left_arm_extension  = left_elbow_angle  / 180.0
        right_arm_extension = right_elbow_angle / 180.0

        # Torso rotation (shoulder vs hip horizontal offset)
        torso_rotation = abs(smx - hmx) * 90.0

        # Direction
        left_wrist_direction  = _direction(lw_vx, lw_vy)
        right_wrist_direction = _direction(rw_vx, rw_vy)

        # Angular velocity of wrist path
        lw_ang = math.atan2(lw_vy, lw_vx)
        rw_ang = math.atan2(rw_vy, rw_vx)

        if self._prev_timestamp is not None:
            dt = max(t - self._prev_timestamp, 1e-6)
            d_lw = lw_ang - self._prev_lw_angle
            d_rw = rw_ang - self._prev_rw_angle
            # Wrap to [-pi, pi]
            d_lw = (d_lw + math.pi) % (2 * math.pi) - math.pi
            d_rw = (d_rw + math.pi) % (2 * math.pi) - math.pi
            left_wrist_angular_vel  = abs(d_lw) / dt
            right_wrist_angular_vel = abs(d_rw) / dt
        else:
            left_wrist_angular_vel  = 0.0
            right_wrist_angular_vel = 0.0

        self._prev_lw_angle   = lw_ang
        self._prev_rw_angle   = rw_ang
        self._prev_timestamp  = t

        return Features(
            left_elbow_angle=left_elbow_angle,
            right_elbow_angle=right_elbow_angle,
            left_shoulder_angle=left_shoulder_angle,
            right_shoulder_angle=right_shoulder_angle,
            left_knee_angle=left_knee_angle,
            right_knee_angle=right_knee_angle,
            torso_angle=torso_angle,
            head_angle=head_angle,
            left_wrist_to_face=left_wrist_to_face,
            right_wrist_to_face=right_wrist_to_face,
            left_wrist_to_shoulder=left_wrist_to_shoulder,
            right_wrist_to_shoulder=right_wrist_to_shoulder,
            left_wrist_to_elbow=left_wrist_to_elbow,
            right_wrist_to_elbow=right_wrist_to_elbow,
            torso_center_x=torso_center_x,
            torso_center_y=torso_center_y,
            torso_velocity_x=torso_velocity_x,
            torso_velocity_y=torso_velocity_y,
            left_wrist_vel_x=lw_vx,
            left_wrist_vel_y=lw_vy,
            right_wrist_vel_x=rw_vx,
            right_wrist_vel_y=rw_vy,
            left_wrist_acceleration=math.sqrt(lw_ax**2 + lw_ay**2),
            right_wrist_acceleration=math.sqrt(rw_ax**2 + rw_ay**2),
            left_arm_extension=left_arm_extension,
            right_arm_extension=right_arm_extension,
            torso_rotation=torso_rotation,
            left_wrist_direction=left_wrist_direction,
            right_wrist_direction=right_wrist_direction,
            left_wrist_angular_vel=left_wrist_angular_vel,
            right_wrist_angular_vel=right_wrist_angular_vel,
        )

    def reset(self):
        self._prev_lw_angle = None
        self._prev_rw_angle = None
        self._prev_timestamp = None
