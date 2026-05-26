# Fitness Boss Battle

A MediaPipe-powered fitness fighting game. Use your body to fight bosses — punch, dodge, squat, and block with real webcam input.

---

## Quick Start

### Prerequisites

- [Anaconda or Miniconda](https://docs.conda.io/en/latest/miniconda.html) installed
- Webcam
- Windows 10/11

### Run (one command)

```bat
cd boxing_input
run.bat
```

That's it. `run.bat` will:

1. Create or update the `boxingml` conda environment automatically
2. Install all Python dependencies
3. Start a local web server for the game
4. Open the game in your default browser
5. Launch the MediaPipe CV engine with live skeleton overlay

> **First run** takes 2-3 minutes to set up the environment and download MediaPipe models (~25MB). Every run after that starts in seconds.

---

## Controls

### Body Controls (webcam required)

| Movement | Action |
|---|---|
| Left fist forward | Jab |
| Right fist forward + torso rotate | Cross |
| Wide horizontal swing | Hook |
| Fist upward thrust | Uppercut |
| Both hands near face | Block (hold) |
| Lean body left | Dodge Left |
| Lean body right | Dodge Right |
| Bend knees / squat | Squat |

### Keyboard Fallback

All keyboard shortcuts work at all times — even while the CV engine is running.

| Key | Action |
|---|---|
| `J` | Jab |
| `F` | Cross |
| `U` | Uppercut |
| `H` | Hook |
| `A` or `Arrow Left` | Dodge Left |
| `D` or `Arrow Right` | Dodge Right |
| `S` or `Arrow Down` | Squat |
| `B` (hold) | Block |
| `Space` | Special Attack |

---

## Game Overview

Fight 4 bosses using real exercise moves:

| Boss | Theme | HP |
|---|---|---|
| Terry Stresswick | Office Worker | 120 |
| Sugarlord Rex | Diabetes Monster | 200 |
| Mort Claimdeny | Insurance Demon | 280 |
| The Metabolic Dragon | Final Boss | 380 |

**Exercise goals per fight:** 10 punches, 5 squats, 3 dodges — completing them fills your Special meter.

**Combo system:** Chain hits within 2.2 seconds for up to 2.5x damage multiplier.

---

## Running Without the CV Engine

If you only want to play with keyboard (no webcam):

```bat
cd boxing_input
python -m http.server 8080
```

Then open: `http://localhost:8080/Fitness%20Boss%20Battle.html`

Or just double-click `Fitness Boss Battle.html` directly in your file browser.

---

## Tuning CV Sensitivity

Edit `config.py` while the engine is running — changes apply within 5 seconds, no restart needed.

| Setting | Default | Effect |
|---|---|---|
| `JAB_VEL_THRESH` | `2.5` | Raise if accidental jabs trigger; lower if jabs don't register |
| `CROSS_VEL_THRESH` | `2.5` | Same for cross |
| `DODGE_VEL_THRESH` | `0.8` | Raise if walking triggers dodge |
| `BLOCK_DIST` | `0.6` | Raise if block is hard to activate |
| `UPPERCUT_VEL_THRESH` | `2.0` | Raise if accidental uppercuts trigger |

---

## Troubleshooting

**Camera not found:**
```bash
conda activate boxingml
python -c "import cv2; [print(i, cv2.VideoCapture(i).isOpened()) for i in range(5)]"
```
Set `CAMERA_INDEX` in `config.py` to the correct number.

**Actions show in overlay but not in game:**
- The browser window must not be minimized
- Click the browser window once to give it focus, then step back to play
- pyautogui injects keystrokes into the focused window

**Low FPS (below 30):**
- Close other apps using the camera
- In `config.py`, set `FRAME_WIDTH = 320` and `FRAME_HEIGHT = 240`
- In `cv_engine/cv_worker.py`, change pose `model_complexity=0` (LITE mode)

**`run.bat` fails with "conda not found":**
- Open Anaconda Prompt instead of regular Command Prompt, then run `run.bat`
- Or add conda to your PATH: run `conda init cmd.exe` once from Anaconda Prompt

**Game assets not loading (blank screen):**
- Use the local server method (`python -m http.server 8080`) instead of opening the HTML file directly
- Some browsers block local file access for security reasons

---

## Project Structure

```
boxing_input/
  Fitness Boss Battle.html   # game entry point
  app.jsx                    # React app root, screen routing
  fight-screen.jsx           # main fight loop
  game-data.js               # boss stats, move data, combo thresholds
  game-ui.jsx                # shared UI components
  other-screens.jsx          # title, boss select, victory, game over
  boss-sprites.jsx           # boss image rendering
  tutorial-overlay.jsx       # first-fight tutorial
  sound.js                   # Web Audio API sound engine
  tweaks-panel.jsx           # in-game settings panel

  cv_engine/                 # Python CV pipeline
    landmark_processor.py    # normalize landmarks, velocity, acceleration
    feature_extractor.py     # joint angles, distances, hand kinematics
    smoother.py              # One Euro Filter
    action_detector.py       # action state machine
    combat_timer.py          # boss attack phase tracker
    cv_worker.py             # MediaPipe loop, multiprocessing worker

  overlay/                   # Pygame debug window
    renderer.py              # HUD, FPS, confidence display
    skeleton_drawer.py       # draws skeleton over webcam feed

  injector.py                # maps actions to keystrokes via pyautogui
  main.py                    # spawns CV worker, runs overlay + injector
  run.py                     # starts HTTP server + browser + CV engine
  run.bat                    # Windows launcher (handles conda env setup)
  config.py                  # all tunable thresholds
  environment.yml            # conda environment definition

  boss-images/               # boss artwork
  uploads/                   # composite boss sprite sheet
```

---

## Tech Stack

**Game (browser):** React 18, Babel standalone, Web Audio API, CSS animations

**CV Engine (Python):** MediaPipe Pose + Hands, OpenCV, NumPy, Pygame, pyautogui
