"""
main.py — CV engine entry point for the fitness boxing game.

Spawns the cv_worker subprocess, then runs the main loop that:
  - Drains action_queue and dispatches keystrokes via Injector
  - Drains debug_queue and feeds frames to OverlayRenderer
  - Calls renderer.tick() to update the Pygame overlay window
"""

import multiprocessing
import queue
import signal
import sys
import time

from cv_engine.cv_worker import run_cv_worker
from injector import Injector
from overlay.renderer import OverlayRenderer


def start() -> None:
    """Start the CV engine, injector, and overlay renderer.

    Creates the inter-process queues and stop event, spawns the cv_worker
    subprocess as a daemon, then enters the main polling loop. Shuts down
    cleanly on overlay window close or KeyboardInterrupt.
    """
    action_queue: multiprocessing.Queue = multiprocessing.Queue(maxsize=50)
    debug_queue: multiprocessing.Queue = multiprocessing.Queue(maxsize=5)
    stop_event = multiprocessing.Event()

    p = multiprocessing.Process(
        target=run_cv_worker,
        args=(action_queue, debug_queue, stop_event),
        daemon=True,
    )
    p.start()

    injector = Injector()
    renderer = OverlayRenderer(640, 480)

    print("[CV] Engine running. Close overlay window or press Ctrl+C to quit.")

    def _shutdown() -> None:
        stop_event.set()
        try:
            import pyautogui as _pag
            _pag.keyUp('b')
        except Exception:
            pass
        p.join(timeout=3)
        if p.is_alive():
            p.terminate()
        renderer.close()
        print("[CV] Shutdown complete.")

    try:
        while renderer.running:
            # Drain action queue — inject every available event
            try:
                while True:
                    event = action_queue.get_nowait()
                    injector.inject(event)
            except queue.Empty:
                pass

            # Drain debug queue — push frames to overlay
            try:
                while True:
                    dbg = debug_queue.get_nowait()
                    renderer.push(dbg)
            except queue.Empty:
                pass

            renderer.tick()
            time.sleep(0.001)  # ~1000 Hz polling; Pygame handles its own frame timing

    except KeyboardInterrupt:
        print("\n[CV] KeyboardInterrupt received.")
    finally:
        _shutdown()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    start()
