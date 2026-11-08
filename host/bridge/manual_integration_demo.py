"""
manual_integration_demo.py
--------------------------
Manual binary-safe integration harness for the RTOSTwin bridge.

This script starts the bridge and the mock device as subprocesses, then
forwards raw bytes from the mock device into the bridge process. It is a
human-run demo tool, not an automated pytest test.

Run from the repository root:
    python host/bridge/manual_integration_demo.py
"""

from pathlib import Path
import subprocess
import sys

BRIDGE_DIR = Path(__file__).resolve().parent


def run_integration() -> None:
    print("Starting RTOSTwin integration demo...")

    bridge_proc = subprocess.Popen(
        [sys.executable, str(BRIDGE_DIR / "main.py"), "--port", "stdin"],
        stdin=subprocess.PIPE,
        stdout=sys.stdout,
        stderr=sys.stderr,
        bufsize=0,
    )

    mock_proc = subprocess.Popen(
        [sys.executable, str(BRIDGE_DIR / "mock_device.py"), "--mode", "leak"],
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        bufsize=0,
    )

    print("Bridge and mock device are running.")
    print("View Grafana at http://localhost:3000")
    print("View Prometheus metrics at http://localhost:8000/metrics")
    print("Press Ctrl+C to stop the demo.")

    try:
        while True:
            chunk = mock_proc.stdout.read(1024)
            if not chunk:
                break
            if bridge_proc.poll() is not None:
                print("Bridge process exited; stopping integration demo.")
                break
            bridge_proc.stdin.write(chunk)
            bridge_proc.stdin.flush()
    except KeyboardInterrupt:
        print("\nStopping integration demo...")
    except OSError as exc:
        print(f"Integration demo stopping after pipe error: {exc}")
    finally:
        mock_proc.terminate()
        bridge_proc.terminate()
        print("Integration demo stopped.")


if __name__ == "__main__":
    run_integration()
