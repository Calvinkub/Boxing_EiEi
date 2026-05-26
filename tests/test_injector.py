"""
tests/test_injector.py — Unit tests for Injector without real pyautogui or pygetwindow calls.
"""

import time
from unittest.mock import MagicMock, patch

import pytest

from cv_engine.action_detector import ActionEvent
from injector import Injector


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _event(action: str, confidence: float = 0.9, ts: float | None = None) -> ActionEvent:
    return ActionEvent(action=action, confidence=confidence, timestamp=ts or time.time())


# ---------------------------------------------------------------------------
# Basic dispatch tests
# ---------------------------------------------------------------------------

def test_inject_jab_calls_press():
    injector = Injector()
    event = _event('jab')
    with patch('pyautogui.press') as mock_press, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(event)
    assert result is True
    mock_press.assert_called_once_with('j')


def test_inject_cross_calls_press_f():
    injector = Injector()
    with patch('pyautogui.press') as mock_press, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(_event('cross'))
    assert result is True
    mock_press.assert_called_once_with('f')


def test_inject_block_start_calls_keydown():
    injector = Injector()
    event = _event('block_start', confidence=1.0)
    with patch('pyautogui.keyDown') as mock_kd, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(event)
    assert result is True
    mock_kd.assert_called_once_with('b')


def test_inject_block_end_calls_keyup():
    injector = Injector()
    with patch('pyautogui.keyUp') as mock_ku, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(_event('block_end'))
    assert result is True
    mock_ku.assert_called_once_with('b')


def test_inject_unknown_action_returns_false():
    injector = Injector()
    with patch('pyautogui.press') as mock_press:
        result = injector.inject(_event('flying_kick'))
    assert result is False
    mock_press.assert_not_called()


# ---------------------------------------------------------------------------
# Cooldown tests
# ---------------------------------------------------------------------------

def test_inject_same_action_within_cooldown_dropped():
    injector = Injector()
    now = time.time()
    with patch('pyautogui.press'), \
         patch.object(injector, '_focus_browser', return_value=False):
        injector.inject(_event('jab', ts=now))

    with patch('pyautogui.press') as mock_press2, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(_event('jab', ts=now + 0.001))
    assert result is False
    mock_press2.assert_not_called()


def test_inject_after_cooldown_not_dropped():
    injector = Injector()
    now = time.time()
    with patch('pyautogui.press'), \
         patch.object(injector, '_focus_browser', return_value=False):
        injector.inject(_event('jab', ts=now))

    # Manually backdate the last-fired timestamp to simulate cooldown expiry
    injector._last_action_times['jab'] = (time.time() - 0.5) * 1000  # 500 ms ago

    with patch('pyautogui.press') as mock_press2, \
         patch.object(injector, '_focus_browser', return_value=False):
        result = injector.inject(_event('jab', ts=now + 0.5))
    assert result is True
    mock_press2.assert_called_once_with('j')


def test_block_start_has_zero_cooldown_fires_twice():
    """block_start has cooldown=0 so two rapid events must both fire."""
    injector = Injector()
    with patch('pyautogui.keyDown') as mock_kd, \
         patch.object(injector, '_focus_browser', return_value=False):
        injector.inject(_event('block_start'))
        injector.inject(_event('block_start'))
    assert mock_kd.call_count == 2


def test_different_actions_do_not_share_cooldown():
    injector = Injector()
    with patch('pyautogui.press') as mock_press, \
         patch.object(injector, '_focus_browser', return_value=False):
        injector.inject(_event('jab'))    # fires jab
        result = injector.inject(_event('cross'))  # cross has its own cooldown bucket
    assert result is True
    assert mock_press.call_count == 2


# ---------------------------------------------------------------------------
# Browser focus tests
# ---------------------------------------------------------------------------

def test_focus_browser_returns_true_when_browser_found():
    injector = Injector()
    mock_win = MagicMock()
    mock_win.title = 'Google Chrome'
    with patch('pygetwindow.getAllWindows', return_value=[mock_win]):
        result = injector._focus_browser()
    assert result is True
    mock_win.activate.assert_called_once()


def test_focus_browser_returns_false_when_no_browser():
    injector = Injector()
    mock_win = MagicMock()
    mock_win.title = 'Notepad'
    with patch('pygetwindow.getAllWindows', return_value=[mock_win]):
        result = injector._focus_browser()
    assert result is False


def test_focus_browser_exception_does_not_crash():
    injector = Injector()
    with patch('pygetwindow.getAllWindows', side_effect=Exception("test error")):
        result = injector._focus_browser()
    assert result is False


def test_focus_browser_activate_exception_does_not_crash():
    injector = Injector()
    mock_win = MagicMock()
    mock_win.title = 'Mozilla Firefox'
    mock_win.activate.side_effect = Exception("window minimized")
    with patch('pygetwindow.getAllWindows', return_value=[mock_win]):
        result = injector._focus_browser()
    # activate raised, but _focus_browser must swallow it
    assert result is False


# ---------------------------------------------------------------------------
# on_cooldown unit tests
# ---------------------------------------------------------------------------

def test_on_cooldown_false_when_no_previous_fire():
    injector = Injector()
    now = time.time() * 1000
    assert injector._on_cooldown('jab', now) is False


def test_on_cooldown_true_immediately_after_fire():
    injector = Injector()
    now = time.time() * 1000
    injector._last_action_times['jab'] = now
    assert injector._on_cooldown('jab', now + 100) is True  # 100 ms < 400 ms cooldown


def test_on_cooldown_false_after_cooldown_expires():
    injector = Injector()
    now = time.time() * 1000
    injector._last_action_times['jab'] = now - 500  # fired 500 ms ago
    assert injector._on_cooldown('jab', now) is False  # 500 ms > 400 ms cooldown
