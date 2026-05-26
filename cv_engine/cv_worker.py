"""cv_worker.py — subprocess entry point for the boxing CV engine.

Runs MediaPipe Pose + Hands inference on webcam frames, processes landmarks,
detects boxing actions, and writes events to two multiprocessing queues.

Queues:
    action_queue: multiprocessing.Queue[ActionEvent]  — thin typed events
    debug_queue:  multiprocessing.Queue[DebugFrame]   — full debug snapshots
"""

from __future__ import annotations

import dataclasses
import importlib
import multiprocessing
import os
import sys
import time
import urllib.request
from collections import deque
from typing import Optional

import cv2


# ---------------------------------------------------------------------------
# Model download helpers
# ---------------------------------------------------------------------------

MODELS_DIR = os.path.join(os.path.dirname(__file__), '..', 'models')
POSE_MODEL_URL = (
    'https://storage.googleapis.com/mediapipe-models/pose_landmarker/'
    'pose_landmarker_full/float16/latest/pose_landmarker_full.task'
)
HAND_MODEL_URL = (
    'https://storage.googleapis.com/mediapipe-models/hand_landmarker/'
    'hand_landmarker/float16/latest/hand_landmarker.task'
)
POSE_MODEL_PATH = os.path.join(MODELS_DIR, 'pose_landmarker_full.task')
HAND_MODEL_PATH = os.path.join(MODELS_DIR, 'hand_landmarker.task')


def _ensure_models() -> None:
    """Download MediaPipe Tasks .task model files if not already cached locally."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    if not os.path.exists(POSE_MODEL_PATH):
        print('[CV] Downloading pose model (~28MB)...')
        urllib.request.urlretrieve(POSE_MODEL_URL, POSE_MODEL_PATH)
        print('[CV] Pose model downloaded.')
    if not os.path.exists(HAND_MODEL_PATH):
        print('[CV] Downloading hand model (~8MB)...')
        urllib.request.urlretrieve(HAND_MODEL_URL, HAND_MODEL_PATH)
        print('[CV] Hand model downloaded.')


# ---------------------------------------------------------------------------
# Helper functions (module-level so they can be unit-tested)
# ---------------------------------------------------------------------------

def extract_hand_landmarks(hand_result) -> tuple[list, list]:
    """Parse MediaPipe Tasks HandLandmarker results into left/right landmark lists.

    Args:
        hand_result: The result object returned by HandLandmarker.detect_for_video().
            Expected to have .hand_landmarks and .handedness attributes.

    Returns:
        A tuple (left_hand, right_hand) where each element is a list of
        (x, y, z) tuples with 21 entries, or an empty list if not detected.

    Note:
        MediaPipe uses a mirror convention -- the label "Left" corresponds to the
        camera-right hand (the user's left hand when facing the camera). This
        function preserves that convention as-is.
    """
    left_hand: list = []
    right_hand: list = []

    if hand_result is None:
        return left_hand, right_hand

    if not hand_result.hand_landmarks or not hand_result.handedness:
        return left_hand, right_hand

    for i, hand_lms in enumerate(hand_result.hand_landmarks):
        label: str = hand_result.handedness[i][0].category_name  # "Left" or "Right"
        lm_list = [(lm.x, lm.y, lm.z) for lm in hand_lms]
        if label == "Left":
            left_hand = lm_list
        else:
            right_hand = lm_list

    return left_hand, right_hand


def compute_fps(timestamps: deque) -> float:
    """Compute frames per second from a rolling deque of timestamps.

    Args:
        timestamps: A deque of monotonic/wall-clock timestamps (float seconds).

    Returns:
        Estimated FPS, or 0.0 if fewer than 2 timestamps are present.
    """
    if len(timestamps) < 2:
        return 0.0
    return (len(timestamps) - 1) / (timestamps[-1] - timestamps[0])


def build_debug_frame(
    frame,
    pose_lms: list,
    left_hand: list,
    right_hand: list,
    state: str,
    action_event,
    fps: float,
    features,
) -> "DebugFrame":
    """Construct a DebugFrame snapshot for the overlay renderer.

    Args:
        frame: BGR numpy array — the raw webcam frame (not RGB).
        pose_lms: Smoothed pose landmark list, [(x, y, z, vis), ...] len=33,
            or [] if no pose detected.
        left_hand: Left hand landmarks [(x, y, z), ...] or [].
        right_hand: Right hand landmarks [(x, y, z), ...] or [].
        state: Current action detector state string (e.g. "IDLE").
        action_event: ActionEvent fired this frame, or None.
        fps: Current frames per second estimate.
        features: Features dataclass instance, or None.

    Returns:
        A populated DebugFrame instance.
    """
    # Import here to avoid circular issues at module load time when cv_engine
    # subpackage imports haven't been set up yet in some test environments.
    from overlay.renderer import DebugFrame

    active_action: Optional[str] = action_event.action if action_event is not None else None
    confidence: float = action_event.confidence if action_event is not None else 0.0

    features_dict: dict = dataclasses.asdict(features) if features is not None else {}

    wrist_velocities: Optional[dict] = None
    if features is not None:
        wrist_velocities = {
            "left": (features.left_wrist_vel_x, features.left_wrist_vel_y),
            "right": (features.right_wrist_vel_x, features.right_wrist_vel_y),
        }

    return DebugFrame(
        frame=frame,
        pose_landmarks=pose_lms,
        left_hand=left_hand,
        right_hand=right_hand,
        active_state=state,
        active_action=active_action,
        confidence=confidence,
        fps=fps,
        features=features_dict,
        wrist_velocities=wrist_velocities,
    )


# ---------------------------------------------------------------------------
# Main subprocess entry point
# ---------------------------------------------------------------------------

def run_cv_worker(
    action_queue: multiprocessing.Queue,
    debug_queue: multiprocessing.Queue,
    stop_event: multiprocessing.Event,
) -> None:
    """Entry point for the cv_worker subprocess.

    Reads webcam frames, runs MediaPipe Pose and Hands inference, processes
    landmarks through the CV pipeline, detects boxing actions, and writes
    events to the provided queues.

    Args:
        action_queue: Queue to which ActionEvent objects are written (non-blocking;
            events are dropped if the queue is full).
        debug_queue: Queue to which DebugFrame objects are written (non-blocking;
            frames are dropped if the queue is full).
        stop_event: When set, the worker exits cleanly after releasing all resources.
    """
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision
    from mediapipe.tasks.python.vision import RunningMode

    from cv_engine.smoother import LandmarkSmoother
    from cv_engine.landmark_processor import LandmarkProcessor
    from cv_engine.feature_extractor import FeatureExtractor
    from cv_engine.action_detector import ActionDetector

    # ── Ensure model files are present ───────────────────────────────────────
    _ensure_models()

    # ── Config hot-reload setup ───────────────────────────────────────────────
    config_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "config.py")
    )
    # Ensure the project root is on sys.path so "import config" works.
    project_root = os.path.dirname(config_path)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    import config as cfg_module  # noqa: PLC0415

    last_mtime: float = os.path.getmtime(config_path)
    last_reload_check: float = time.time()
    RELOAD_INTERVAL = 5.0  # seconds

    # ── Camera ────────────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(cfg_module.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg_module.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg_module.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, cfg_module.TARGET_FPS)

    # ── MediaPipe Tasks API ───────────────────────────────────────────────────
    pose_options = mp_vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=POSE_MODEL_PATH),
        running_mode=RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
        output_segmentation_masks=False,
    )
    pose_landmarker = mp_vision.PoseLandmarker.create_from_options(pose_options)

    hand_options = mp_vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=HAND_MODEL_PATH),
        running_mode=RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    hand_landmarker = mp_vision.HandLandmarker.create_from_options(hand_options)

    # ── CV pipeline ───────────────────────────────────────────────────────────
    smoother = LandmarkSmoother(
        33,
        cfg_module.ONE_EURO_MIN_CUTOFF,
        cfg_module.ONE_EURO_BETA,
        cfg_module.ONE_EURO_D_CUTOFF,
    )
    landmark_processor = LandmarkProcessor()
    feature_extractor = FeatureExtractor()
    action_detector = ActionDetector(cfg_module)

    # ── FPS tracking ──────────────────────────────────────────────────────────
    timestamp_window: deque = deque(maxlen=30)

    # ── Main loop ─────────────────────────────────────────────────────────────
    while not stop_event.is_set():
        if not cap.isOpened():
            break

        ret, frame = cap.read()
        if not ret:
            time.sleep(0.01)
            continue

        timestamp = time.time()
        timestamp_window.append(timestamp)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # MediaPipe Tasks API inference
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int(timestamp * 1000)
        pose_result = pose_landmarker.detect_for_video(mp_image, timestamp_ms)
        hand_result = hand_landmarker.detect_for_video(mp_image, timestamp_ms)

        # ── Extract raw pose landmarks ────────────────────────────────────────
        raw_pose_landmarks: list = []
        if pose_result.pose_landmarks:
            raw_pose_landmarks = [
                (lm.x, lm.y, lm.z, 1.0)
                for lm in pose_result.pose_landmarks[0]
            ]

        # ── Extract hand landmarks ────────────────────────────────────────────
        left_hand, right_hand = extract_hand_landmarks(hand_result)

        # ── CV pipeline (only when pose detected) ─────────────────────────────
        smoothed_pose: list = []
        landmark_frame = None
        features = None
        action_event = None

        if raw_pose_landmarks:
            smoothed_pose = smoother.smooth(raw_pose_landmarks, timestamp)
            landmark_frame = landmark_processor.process(smoothed_pose, timestamp)

            if landmark_frame is not None:
                features = feature_extractor.extract(landmark_frame)
                action_event = action_detector.update(features, timestamp)

                if action_event is not None:
                    try:
                        action_queue.put_nowait(action_event)
                    except Exception:
                        # Queue full — drop the event rather than blocking.
                        pass

        # ── FPS ───────────────────────────────────────────────────────────────
        current_fps = compute_fps(timestamp_window)

        # ── Build and emit DebugFrame ─────────────────────────────────────────
        debug_frame = build_debug_frame(
            frame=frame,
            pose_lms=smoothed_pose,
            left_hand=left_hand,
            right_hand=right_hand,
            state=action_detector.state,
            action_event=action_event,
            fps=current_fps,
            features=features,
        )

        try:
            debug_queue.put_nowait(debug_frame)
        except Exception:
            # Queue full — drop the frame rather than blocking.
            pass

        # ── Config hot-reload ─────────────────────────────────────────────────
        now = time.time()
        if now - last_reload_check >= RELOAD_INTERVAL:
            last_reload_check = now
            try:
                current_mtime = os.path.getmtime(config_path)
                if current_mtime != last_mtime:
                    importlib.reload(cfg_module)
                    last_mtime = current_mtime
                    # Rebuild smoother with updated filter parameters.
                    smoother = LandmarkSmoother(
                        33,
                        cfg_module.ONE_EURO_MIN_CUTOFF,
                        cfg_module.ONE_EURO_BETA,
                        cfg_module.ONE_EURO_D_CUTOFF,
                    )
                    action_detector = ActionDetector(cfg_module)
            except OSError:
                pass  # Config file temporarily unavailable — skip this cycle.

    # ── Cleanup ───────────────────────────────────────────────────────────────
    cap.release()
    pose_landmarker.close()
    hand_landmarker.close()
