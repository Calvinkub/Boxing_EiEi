"""
run.py — Fitness Boss Battle unified launcher.
Starts the HTTP server, opens the browser, then launches the CV engine.
"""

import http.server
import socketserver
import threading
import webbrowser
import time
import os
import sys
import signal
import atexit

PORT = 8080
GAME_FILE = "Fitness Boss Battle.html"

# Build URL — encode spaces, derive from actual script location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_URL = f"http://localhost:{PORT}/Fitness%20Boss%20Battle.html"

# Change to the directory this script lives in so the HTTP server
# serves game assets relative to boxing_input/
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
print(f"[HTTP] Serving from: {SCRIPT_DIR}")
print(f"[HTTP] Game file exists: {os.path.exists(GAME_FILE)}")

# ── HTTP server ──────────────────────────────────────────────────────────────

httpd = None

def start_http_server():
    global httpd
    handler = http.server.SimpleHTTPRequestHandler
    handler.log_message = lambda *args: None  # silence request logs
    httpd = socketserver.TCPServer(("", PORT), handler)
    httpd.allow_reuse_address = True
    print(f"[HTTP] Serving game at {GAME_URL}")
    httpd.serve_forever()

def stop_http_server():
    global httpd
    if httpd:
        httpd.shutdown()
        httpd = None

# ── CV engine ────────────────────────────────────────────────────────────────

cv_process = None

def start_cv_engine():
    """Import and run main.py's start() if cv_engine exists, else skip."""
    global cv_process
    main_path = os.path.join(os.path.dirname(__file__), "main.py")
    if not os.path.exists(main_path):
        print("[CV] cv_engine not yet implemented — running in keyboard-only mode.")
        print("[CV] Use J/F/U/H/A/D/S/B/Space to play.")
        return

    import multiprocessing
    import importlib.util
    spec = importlib.util.spec_from_file_location("main", main_path)
    main_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_mod)

    if hasattr(main_mod, "start"):
        main_mod.start()
    else:
        print("[CV] main.py found but has no start() function — skipping CV engine.")

def stop_cv_engine():
    global cv_process
    if cv_process and cv_process.is_alive():
        cv_process.terminate()
        cv_process.join(timeout=3)

# ── Shutdown ─────────────────────────────────────────────────────────────────

def shutdown(signum=None, frame=None):
    print("\n[INFO] Shutting down...")
    stop_cv_engine()
    stop_http_server()
    try:
        import pygame
        pygame.quit()
    except Exception:
        pass
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)
atexit.register(stop_http_server)

# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    # 1. Start HTTP server in background thread
    server_thread = threading.Thread(target=start_http_server, daemon=True)
    server_thread.start()
    time.sleep(0.5)  # give server a moment to bind

    # 2. Open browser
    print(f"[Browser] Opening {GAME_URL}")
    webbrowser.open(GAME_URL)

    # 3. Wait for browser to load and gain focus
    print("[INFO] Waiting for browser to load...")
    time.sleep(2)

    # 4. Start CV engine (blocks until Ctrl+C if main.py implements a loop)
    print("[CV] Starting MediaPipe CV engine...")
    start_cv_engine()

    # 5. If CV engine has no blocking loop, keep alive so HTTP server keeps running
    print("[INFO] Running. Press Ctrl+C to quit.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()

if __name__ == "__main__":
    main()
