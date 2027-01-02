"""Start the API and the dashboard inside the container. If one stops, stop the other as well."""

import signal
import subprocess
import sys
import time

COMMANDS = [
    [sys.executable, "-m", "uvicorn", "app.api:app", "--port", "8010"],
    [sys.executable, "-m", "streamlit", "run", "streamlit_app.py"],
]


def run_together(commands, pause=1):
    """Wait until one program ends, stop the rest, and return the exit code of the first."""
    programs = [subprocess.Popen(command) for command in commands]
    try:
        while True:
            for program in programs:
                if program.poll() is not None:
                    return program.returncode
            time.sleep(pause)
    finally:
        for program in programs:
            program.terminate()
        for program in programs:
            program.wait(timeout=20)


def stop(signal_number, frame):
    raise SystemExit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)  # Docker and AWS send this signal to stop a container
    # A server must not end by itself, so even a normal end counts as an error.
    raise SystemExit(run_together(COMMANDS) or 1)
