# MediaPipe CV Engine Design
**Date:** 2026-05-26
**Project:** Fitness Boss Battle — MediaPipe Input Layer
**Role:** Senior Computer Vision Engineer + Game Engineer

---

## Overview

Build a reliable real-time computer vision input system for Fitness Boss Battle. The system runs as a standalone Python application that:

1. Captures webcam video
2. Runs MediaPipe Pose + Hands inference
3. Normalizes landmarks and extracts motion features
4. Classifies body actions via a state machine
5. Injects corresponding keyboard events into the browser game via `pyautogui`
6. Renders a Pygame debug overlay showing skeleton, FPS, active action, and confidence

The existing HTML/JSX game is **unchanged**. All original keyboard shortcuts remain functional.

---

## Stack

- Python 3.10+ (conda env: `boxingml`)
- MediaPipe 0.10+ (Pose model: `FULL` complexity)
- OpenCV (webcam capture + frame display)
- NumPy (landmark math)
- Pygame (debug overlay window)
- pyautogui (keyboard injection)
- pygetwindow / pywin32 (browser window focus on Windows)

---

## Architecture

### Two-process pipeline

```
Webcam → cv_worker.py (Process)
  → MediaPipe Pose + Hands
  → LandmarkProcessor  (normalize, 3-frame buffer, velocity, acceleration)
  → FeatureExtractor   (angles, distances, hand kinematics)
  → Smoother           (One Euro Filter per landmark)
  → ActionDetector     (state machine → ActionEvent)
  → multiprocessing.Queue[ActionEvent]   ← thin, typed events only
  → multiprocessing.Queue[DebugFrame]    ← landmark positions + state + FPS

Main process:
  → injector.py   reads ActionEvent queue → pyautogui.press()
  → renderer.py   reads DebugFrame queue  → Pygame overlay
```

**Constraint:** `cv_worker` only writes. Main process only reads. No shared memory, no locks beyond queue internals.

### File layout

```
boxing_input/
  cv_engine/
    __init__.py
    landmark_processor.py   # normalization, 3-frame buffer, velocity, acceleration
    feature_extractor.py    # joint angles, distances, hand kinematics, direction
    smoother.py             # One Euro Filter + EMA
    action_detector.py      # ActionStateMachine
    combat_timer.py         # boss attack phase tracker (startup/active/recovery)
    cv_worker.py            # MediaPipe loop, emits to both queues
  overlay/
    __init__.py
    renderer.py             # Pygame window: HUD, FPS, confidence
    skeleton_drawer.py      # draws pose+hands over webcam frame
  injector.py               # reads ActionEvent queue, calls pyautogui
  main.py                   # spawns cv_worker Process, starts overlay+injector
  config.py                 # all thresholds (hot-reloaded via file watch)
  environment.yml           # boxingml env spec with pygame added
  README.md                 # setup and run instructions
```

---

## Landmark Processing

### Normalization

All coordinates are normalized to be body-relative and scale-invariant before any feature extraction or smoothing:

```python
body_center  = midpoint(left_shoulder, right_shoulder)
body_scale   = distance(left_shoulder, right_shoulder)
norm_x = (raw_x - body_center_x) / body_scale
norm_y = (raw_y - body_center_y) / body_scale
```

### Frame buffer

Stores last 3 normalized frames per landmark. Computes:

```
velocity     = (current_position - previous_position) / dt
acceleration = (current_velocity - previous_velocity) / dt
```

`dt` measured from actual timestamp, not assumed constant.

### MediaPipe models used

- `mp.solutions.pose` — 33 landmarks, complexity=1 (FULL)
- `mp.solutions.hands` — 21 landmarks per hand, max_num_hands=2

---

## Feature Extraction

All features computed in normalized landmark space.

### Joint angles

| Feature | Landmarks used |
|---|---|
| left_elbow_angle | left_shoulder, left_elbow, left_wrist |
| right_elbow_angle | right_shoulder, right_elbow, right_wrist |
| left_shoulder_angle | left_hip, left_shoulder, left_elbow |
| right_shoulder_angle | right_hip, right_shoulder, right_elbow |
| left_knee_angle | left_hip, left_knee, left_ankle |
| right_knee_angle | right_hip, right_knee, right_ankle |
| torso_angle | midpoint(shoulders), midpoint(hips) — vertical deviation |
| head_angle | nose relative to shoulder midpoint |

Computed via `arccos(dot(v1, v2) / (|v1| * |v2|))`.

### Distances

| Feature | Description |
|---|---|
| left_wrist_to_face | dist(left_wrist, nose) in normalized units |
| right_wrist_to_face | dist(right_wrist, nose) |
| left_wrist_to_shoulder | dist(left_wrist, left_shoulder) |
| right_wrist_to_shoulder | dist(right_wrist, right_shoulder) |
| left_wrist_to_elbow | dist(left_wrist, left_elbow) |
| right_wrist_to_elbow | dist(right_wrist, right_elbow) |

### Body movement

| Feature | Description |
|---|---|
| torso_center_x/y | midpoint(left_hip, right_hip) normalized |
| torso_velocity_x/y | frame-over-frame velocity of torso center |

### Hand kinematics

| Feature | Description |
|---|---|
| left/right_wrist_velocity_x/y | normalized wrist velocity per axis |
| left/right_wrist_acceleration | magnitude of wrist acceleration vector |

### Movement direction

Classified per wrist: `FORWARD`, `HORIZONTAL`, `VERTICAL`, `DIAGONAL` based on dominant velocity axis and trajectory curvature over rolling 5-frame window.

---

## Smoothing

**One Euro Filter** applied per landmark coordinate (x and y separately) before feature extraction.

Default parameters (tunable in `config.py`):
```python
ONE_EURO_MIN_CUTOFF = 1.0
ONE_EURO_BETA       = 0.1
ONE_EURO_D_CUTOFF   = 1.0
```

**Rolling window gate:** Actions only fire if condition holds for ≥2 of the last 5 frames. Prevents single-frame noise spikes from triggering attacks.

---

## Action State Machine

### States

```
IDLE | JAB | CROSS | HOOK | UPPERCUT | BLOCK | DODGE_LEFT | DODGE_RIGHT | SQUAT | COOLDOWN
```

### Cooldowns

| Action | Cooldown |
|---|---|
| JAB / CROSS | 400ms |
| HOOK / UPPERCUT | 600ms |
| DODGE | 350ms |
| SQUAT | 800ms |
| BLOCK | continuous hold — no cooldown |

### Transition conditions (thresholds in `config.py`)

**JAB**
- `left_wrist_vel_x > JAB_VEL_THRESH`
- `left_arm_extension` increasing (elbow angle increasing)
- `direction == FORWARD`
- Rolling window: condition true ≥2/5 frames
- Cooldown expired
- Output: `press('j')`

**CROSS**
- `right_wrist_vel_x > CROSS_VEL_THRESH`
- `torso_rotation > ROT_THRESH` (shoulders rotating)
- `right_arm_extension` increasing
- Output: `press('f')`

**HOOK**
- Wrist trajectory curved: `angular_velocity > HOOK_ANG_THRESH`
- Horizontal dominant direction
- Output: `press('h')`

**UPPERCUT**
- `wrist_vel_y > UPPERCUT_VEL_THRESH` (upward direction — note: y-axis inverted in image coords)
- Elbow flexion→extension sequence: elbow angle first decreases then increases within 10 frames
- Output: `press('u')`

**BLOCK**
- `left_wrist_to_face < BLOCK_DIST AND right_wrist_to_face < BLOCK_DIST`
- Entry: `pyautogui.keyDown('b')`
- Exit (wrists move away): `pyautogui.keyUp('b')`

**DODGE_LEFT**
- `torso_vel_x < -DODGE_VEL_THRESH` (leftward shift)
- Output: `press('a')`

**DODGE_RIGHT**
- `torso_vel_x > +DODGE_VEL_THRESH` (rightward shift)
- Output: `press('d')`

**SQUAT**
- `hip_y` increases (body dropping — y increases downward in image coords)
- `knee_angle` decreases
- Sustained ≥3 consecutive frames
- Output: `press('s')`

---

## Combat Timing

Boss attack phases tracked by `combat_timer.py`:

```
startup_phase  → boss animation begins, no damage yet
active_phase   → projectile in flight, damage window open
recovery_phase → boss returning to idle
```

Dodge evaluated only during `active_phase`:
- Perfect dodge (early active): 0 damage, combo bonus, +special meter
- Late dodge (late active): 50% damage
- Miss: full damage

Phase timing derived from boss `attackInterval` in `game-data.js` (mirrored in `config.py`). The combat timer runs a clock synchronized to when the injector last saw a boss attack keystroke. No IPC from the browser required.

---

## Pygame Overlay

Runs in the main process as a separate window at ~30fps display rate. Does not intercept input.

### Layout

```
┌─────────────────────────────────────┐
│  TOP:   Boss HP | Combo | Special   │
├─────────────────────────────────────┤
│  CENTER: webcam feed                │
│          Pose skeleton (green)      │
│          Hand landmarks (blue/red)  │
│          Body center dot (white)    │
│          Wrist velocity vectors     │
├─────────────────────────────────────┤
│  BOTTOM: active action | confidence │
│          state machine state        │
│          FPS counter                │
└─────────────────────────────────────┘
```

### Skeleton drawer

- Pose connections: green lines, 33 landmarks
- Left hand: blue dots (21 landmarks)
- Right hand: red dots (21 landmarks)
- Wrist velocity: yellow arrows scaled to velocity magnitude
- Active action label: flashes in game color for 300ms
- Confidence bar: 0–100% per action

### DebugFrame data structure

```python
@dataclass
class DebugFrame:
    frame: np.ndarray          # BGR webcam frame
    pose_landmarks: list       # normalized [(x,y,z,vis), ...]
    left_hand: list
    right_hand: list
    active_state: str          # current state machine state
    active_action: str | None  # last fired action
    confidence: float          # 0.0–1.0
    fps: float
    features: dict             # all extracted features for display
```

---

## Injector

`injector.py` reads `ActionEvent` from queue and maps to keystrokes:

```python
ACTION_KEY_MAP = {
    'jab':         ('press', 'j'),
    'cross':       ('press', 'f'),
    'hook':        ('press', 'h'),
    'uppercut':    ('press', 'u'),
    'dodge_left':  ('press', 'a'),
    'dodge_right': ('press', 'd'),
    'squat':       ('press', 's'),
    'block_start': ('keyDown', 'b'),
    'block_end':   ('keyUp', 'b'),
    'special':     ('press', ' '),
}
```

**Window focus:** Uses `pygetwindow.getWindowsWithTitle()` to find the browser window and bring it to foreground before each inject. Falls back gracefully if window not found (logs warning, still injects).

**Rate limiter:** Drops duplicate same-action events arriving within cooldown window to prevent event queue buildup from fast CV loops.

---

## Config (hot-reloadable)

`config.py` contains all tunable thresholds. The CV worker checks file mtime every 5 seconds and reloads without restart.

```python
# Velocity thresholds (normalized units/second)
JAB_VEL_THRESH      = 2.5
CROSS_VEL_THRESH    = 2.5
HOOK_ANG_THRESH     = 1.8
UPPERCUT_VEL_THRESH = 2.0
DODGE_VEL_THRESH    = 0.8

# Distance thresholds (normalized units)
BLOCK_DIST          = 0.6
BLOCK_DIST_HYSTERESIS = 1.2   # multiplier — block releases when dist > BLOCK_DIST * this

# Rotation threshold (degrees)
ROT_THRESH          = 15.0

# Smoothing
ONE_EURO_MIN_CUTOFF = 1.0
ONE_EURO_BETA       = 0.1

# Rolling window
WINDOW_SIZE         = 5
WINDOW_MIN_HITS     = 2

# Cooldowns (ms)
COOLDOWN_JAB        = 400
COOLDOWN_CROSS      = 400
COOLDOWN_HOOK       = 600
COOLDOWN_UPPERCUT   = 600
COOLDOWN_DODGE      = 350
COOLDOWN_SQUAT      = 800

# Camera
CAMERA_INDEX        = 0
TARGET_FPS          = 30
FRAME_WIDTH         = 640
FRAME_HEIGHT        = 480

# Boss timing mirrors (ms) — keep in sync with game-data.js
BOSS_ATTACK_INTERVALS = {
    'office-worker':    3000,
    'diabetes-monster': 2200,
    'insurance-demon':  1800,
    'metabolic-dragon': 1500,
}
```

---

## Launcher Scripts

### `run.bat` (Windows — double-click to start everything)

Sequence:
1. Check if `boxingml` conda env exists via `conda env list`
2. If missing: `conda env create -f environment.yml`
3. If exists: `conda env update -f environment.yml --prune` (sync any new packages silently)
4. `conda activate boxingml`
5. `python run.py`
6. `pause` (keeps terminal open on error)

### `run.py` (orchestrator — runs inside activated env)

Sequence:
1. Start `http.server` on port 8080 in a background `threading.Thread` (serves all game assets)
2. `webbrowser.open('http://localhost:8080/Fitness%20Boss%20Battle.html')` — opens default browser
3. `time.sleep(2)` — wait for browser to load and take focus
4. Import and start CV engine (`main.py` logic, same process)
5. Register `signal.SIGINT` / `atexit` handler for clean shutdown:
   - Stop HTTP server thread
   - Terminate CV worker `multiprocessing.Process`
   - `pygame.quit()`
   - Exit 0

---

## README — How to Run

### Prerequisites

- Anaconda or Miniconda installed
- Webcam

### One command to start everything

```bat
run.bat
```

Or from a terminal:
```bat
cd boxing_input
run.bat
```

`run.bat` will:
- Create or update the `boxingml` conda environment automatically
- Start a local web server for the game
- Open the game in your default browser
- Launch the MediaPipe CV engine with Pygame debug overlay

### First run

The first run installs the `boxingml` environment (~2–3 min) and downloads MediaPipe models (~25MB). Subsequent runs start in seconds.

Keep the browser window visible and **not minimized** — pyautogui needs it in the foreground to inject keystrokes.

### 4. Keyboard fallback

All original keyboard shortcuts work at all times while the Python engine runs:

| Key | Action |
|---|---|
| J | Jab |
| F | Cross |
| U | Uppercut |
| H | Hook |
| A / Arrow Left | Dodge Left |
| D / Arrow Right | Dodge Right |
| S / Arrow Down | Squat |
| B (hold) | Block |
| Space | Special |

### 5. Tuning thresholds

Edit `boxing_input/config.py` while the engine is running. Changes are picked up within 5 seconds — no restart needed.

Key thresholds to tune first:
- `JAB_VEL_THRESH` / `CROSS_VEL_THRESH` — raise if jabs trigger accidentally, lower if they don't trigger
- `BLOCK_DIST` — raise if block is hard to activate
- `DODGE_VEL_THRESH` — raise if walking triggers dodge

### 6. Troubleshooting

**Camera not found:**
```bash
# List available cameras
python -c "import cv2; [print(i, cv2.VideoCapture(i).isOpened()) for i in range(5)]"
# Then set CAMERA_INDEX in config.py
```

**pyautogui blocked (Linux/Mac):**
- Linux: may need `xdotool` or accessibility permissions
- Mac: grant Accessibility permission to Terminal in System Preferences

**MediaPipe model download:**
First run downloads pose/hand models (~25MB). Requires internet connection once.

**Low FPS:**
- Close other camera apps
- Reduce `FRAME_WIDTH` / `FRAME_HEIGHT` in config.py to 320x240
- Set `mp.solutions.pose` complexity to 0 (LITE) in `cv_worker.py`

**Actions not registering in browser:**
- Ensure browser window is not minimized
- Click the browser window once to give it focus, then step back to play
- Check the Pygame overlay — if actions show there but not in game, it's a focus issue

---

## Sub-agent Task Assignment

The implementation will be executed using parallel sub-agents from `awesome-claude-code-subagents`:

| Module | Agent |
|---|---|
| `landmark_processor.py` + `feature_extractor.py` + `smoother.py` | `machine-learning-engineer` |
| `action_detector.py` + `combat_timer.py` | `game-developer` |
| `cv_worker.py` | `python-pro` |
| `overlay/renderer.py` + `overlay/skeleton_drawer.py` | `python-pro` |
| `injector.py` + `main.py` | `python-pro` |
| `environment.yml` + `config.py` | `python-pro` |
| `README.md` | `technical-writer` |

Modules with no inter-dependencies (landmark_processor, smoother, skeleton_drawer) can be implemented in parallel. Action detector depends on feature extractor; cv_worker depends on all cv_engine modules; main.py depends on everything.
