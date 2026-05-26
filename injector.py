"""
injector.py — Maps ActionEvents to keyboard inputs for the browser game.

Reads ActionEvent objects from the action queue, applies per-action cooldowns,
focuses the browser window (best-effort), and dispatches pyautogui keystrokes.
"""

import logging
import time
from typing import Optional

import pyautogui
import pygetwindow as gw
import config as _cfg

from cv_engine.action_detector import ActionEvent

logger = logging.getLogger(__name__)

ACTION_KEY_MAP: dict[str, tuple[str, str]] = {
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

_BROWSER_NAMES = ('chrome', 'firefox', 'edge', 'brave', 'opera')


class Injector:
    """Dispatches ActionEvents as keyboard inputs into the browser game window.

    Attributes:
        _last_action_times: Maps action name to last-fired timestamp in ms.
        _cooldowns: Per-action minimum interval in ms before re-firing.
    """

    def __init__(self) -> None:
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0
        self._last_action_times: dict[str, float] = {}
        self._cooldowns: dict[str, int] = {
            'jab':         _cfg.COOLDOWN_JAB,
            'cross':       _cfg.COOLDOWN_CROSS,
            'hook':        _cfg.COOLDOWN_HOOK,
            'uppercut':    _cfg.COOLDOWN_UPPERCUT,
            'dodge_left':  _cfg.COOLDOWN_DODGE,
            'dodge_right': _cfg.COOLDOWN_DODGE,
            'squat':       _cfg.COOLDOWN_SQUAT,
            'block_start': 0,
            'block_end':   0,
        }

    def inject(self, event: ActionEvent) -> bool:
        """Map an ActionEvent to a keystroke and send it.

        Drops the event if the same action was fired within its cooldown window.
        Attempts to focus the browser window before injecting (best-effort).

        Args:
            event: The ActionEvent produced by the CV engine.

        Returns:
            True if the keystroke was sent, False if dropped due to cooldown
            or unknown action.
        """
        action = event.action

        if action not in ACTION_KEY_MAP:
            logger.warning("Unknown action: %s — skipped", action)
            return False

        now = time.time() * 1000  # current time in ms

        if self._on_cooldown(action, now):
            logger.debug("Action '%s' dropped — still on cooldown", action)
            return False

        self._focus_browser()

        method, key = ACTION_KEY_MAP[action]
        getattr(pyautogui, method)(key)

        self._last_action_times[action] = now
        logger.debug("Injected action='%s' key='%s' via %s", action, key, method)
        return True

    def _on_cooldown(self, action: str, now: float) -> bool:
        """Return True if action is still within its cooldown period.

        Args:
            action: The action name to check.
            now: Current timestamp in milliseconds.

        Returns:
            True if the action should be dropped, False if it may fire.
        """
        cooldown_ms = self._cooldowns.get(action, 0)
        if cooldown_ms == 0:
            return False
        last = self._last_action_times.get(action)
        if last is None:
            return False
        return (now - last) < cooldown_ms

    def _focus_browser(self) -> bool:
        """Attempt to focus the first browser window found.

        Iterates all open windows, matches title against known browser names,
        and calls activate() on the first match. All exceptions are caught
        so that a focus failure never interrupts injection.

        Returns:
            True if a browser window was found and activated, False otherwise.
        """
        try:
            windows = gw.getAllWindows()
            for win in windows:
                title = (win.title or '').lower()
                if any(name in title for name in _BROWSER_NAMES):
                    win.activate()
                    return True
            logger.debug("No browser window found for focus")
            return False
        except Exception as exc:
            logger.debug("Could not focus browser window: %s", exc)
            return False
