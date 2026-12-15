"""Per-worker ownership of the optional Windows llama.cpp bridge."""

import base64
import json
import subprocess
import threading

_state = threading.local()


def begin():
    _state.active = True


def release():
    proc = getattr(_state, "proc", None)
    _state.proc = None
    if proc is not None:
        try:
            proc.stdin.close()
            proc.wait(timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            # Never kill unrelated GPU processes. EOF tells our launcher to exit.
            pass
        finally:
            proc.stdout.close()


def finish():
    release()
    _state.active = False


def request(command, request_path, response_path, log):
    if not getattr(_state, "active", False):
        return False
    proc = getattr(_state, "proc", None)
    if proc is None or proc.poll() is not None:
        with log.open("ab") as errors:
            proc = subprocess.Popen(
                command + ["-Persistent"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=errors,
            )
        _state.proc = proc
    paths = json.dumps([request_path, response_path]).encode()
    try:
        proc.stdin.write(base64.b64encode(paths) + b"\n")
        proc.stdin.flush()
        if proc.stdout.readline().strip() == b"OK":
            return True
    except OSError:
        pass
    release()
    raise RuntimeError("No respondió el servidor local. Consulta qwen-bridge.log.")
