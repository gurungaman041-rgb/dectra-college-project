"""
VARSA Shield AI — Intelligent Launcher & Auto-Discovery Service
Senior Developer Architecture:
- Auto-detects available port (5000 -> 5001 -> 8000 -> 8080)
- Auto-launches default browser when HTTP 200 is verified
- UTF-8 safe console banners
"""
import sys
import os
import socket
import time
import threading
import urllib.request

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def is_port_available(port: int, host: str = "0.0.0.0") -> bool:
    """Check if a TCP port is free for binding."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def find_best_port(preferred: int = 5000) -> int:
    """Find first available port starting from preferred."""
    candidates = [preferred, 5001, 8000, 8080, 8888]
    for port in candidates:
        if is_port_available(port):
            return port
    # Fallback ephemeral
    return 5000


def open_browser_when_ready(target_url: str):
    """Polls the local health check and opens the browser only when the server is ready."""
    health_url = f"{target_url}/api/v1/health"
    for _ in range(30):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(health_url, timeout=1) as resp:
                if resp.status == 200:
                    import webbrowser
                    webbrowser.open(target_url)
                    return
        except Exception:
            pass


if __name__ == "__main__":
    print("=" * 65)
    print("  VARSA SHIELD AI - Intelligent Copyright Protection Platform")
    print("=" * 65)
    print("  [*] Initializing Flask application & database...")
    sys.stdout.flush()

    from app import create_app

    env = os.environ.get('FLASK_ENV', 'development')
    app = create_app(env)

    target_port = find_best_port(5000)
    server_url = f"http://127.0.0.1:{target_port}"

    print(f"  [*] Server binding to: {server_url} (and http://localhost:{target_port})")
    print(f"  [*] System Administrator: admin@varsashield.ai / Admin@123456")
    print(f"  [*] Demo User:            demo@varsashield.ai  / Demo@123456")
    print("=" * 65)
    print(f"  [>] Launching web browser to {server_url}...")
    print("=" * 65)
    sys.stdout.flush()

    # Start browser opener watcher thread
    threading.Thread(target=open_browser_when_ready, args=(server_url,), daemon=True).start()

    try:
        app.run(host="0.0.0.0", port=target_port, debug=False)
    except Exception as e:
        print(f"\n[ERROR] Server stopped unexpectedly: {e}")
        input("\nPress Enter to exit...")
