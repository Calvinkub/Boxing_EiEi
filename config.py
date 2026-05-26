# config.py — all tunable thresholds for the CV engine
# Edit while engine is running; changes apply within 5 seconds.

# ── Velocity thresholds (normalized units/second) ────────────────────────────
JAB_VEL_THRESH      = 2.5
CROSS_VEL_THRESH    = 2.5
HOOK_ANG_THRESH     = 1.8
UPPERCUT_VEL_THRESH = 2.0
DODGE_VEL_THRESH    = 0.8

# ── Distance thresholds (normalized units) ───────────────────────────────────
BLOCK_DIST            = 0.6
BLOCK_DIST_HYSTERESIS = 1.2  # block releases when dist > BLOCK_DIST * this

# ── Rotation threshold (degrees) ─────────────────────────────────────────────
ROT_THRESH = 15.0

# ── One Euro Filter smoothing ────────────────────────────────────────────────
ONE_EURO_MIN_CUTOFF = 1.0
ONE_EURO_BETA       = 0.1
ONE_EURO_D_CUTOFF   = 1.0

# ── Rolling window gate ───────────────────────────────────────────────────────
WINDOW_SIZE     = 5
WINDOW_MIN_HITS = 2

# ── Cooldowns (milliseconds) ─────────────────────────────────────────────────
COOLDOWN_JAB      = 400
COOLDOWN_CROSS    = 400
COOLDOWN_HOOK     = 600
COOLDOWN_UPPERCUT = 600
COOLDOWN_DODGE    = 350
COOLDOWN_SQUAT    = 800

# ── Camera ───────────────────────────────────────────────────────────────────
CAMERA_INDEX  = 0
TARGET_FPS    = 30
FRAME_WIDTH   = 640
FRAME_HEIGHT  = 480

# ── Boss attack intervals (ms) — mirrors game-data.js ────────────────────────
BOSS_ATTACK_INTERVALS = {
    'office-worker':    3000,
    'diabetes-monster': 2200,
    'insurance-demon':  1800,
    'metabolic-dragon': 1500,
}
