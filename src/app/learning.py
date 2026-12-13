"""Starts the retraining after the expert's "Done" and hands the app the model that passed the gate (D133)."""

from __future__ import annotations

import os
import subprocess
import sys
import threading

from segmentation import learn

_lock = threading.Lock()
_again = False
_thread: threading.Thread | None = None
_app: tuple = ()  # (model, device, gpu lock) of the newest app state (it may reload, D131)


def request(model, device: str, gpu) -> bool:
    """One run at a time; corrections saved meanwhile get one more run after it. False: retraining is switched off."""
    global _again, _thread, _app
    if os.environ.get("SECOND_LOOK_NO_RETRAIN"):
        return False
    with _lock:
        _again, _app = True, (model, device, gpu)
        if _thread is None:
            learn.status(state="running", text="Learning starts...")
            _thread = threading.Thread(target=_loop, name="second-look-learning", daemon=True)
            _thread.start()
    return True


def _loop() -> None:
    global _again, _thread
    while True:
        with _lock:
            if not _again:
                _thread = None
                return
            _again = False
        try:
            # its own process: it never holds the app, and its graphics memory is given back at the end
            subprocess.run([sys.executable, str(learn.ROOT / "src" / "segmentation" / "learn.py")], cwd=learn.ROOT)
            if learn.read_status().get("state") == "used":
                take(*_app)
        except Exception as e:  # noqa: BLE001  the app goes on with the model it has
            learn.status(state="failed", text=f"Learning failed, the old model is kept ({type(e).__name__}).")


def take(model, device: str, gpu) -> None:
    """The learned weights into the running model, while no photo is being read."""
    new = learn.load_checkpoint(learn.LEARNED, device)
    with gpu:
        model.load_state_dict(new.state_dict())
        model.eval()
