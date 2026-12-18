"""Run twice so that the second launch reads an existing settings key."""

import os
import subprocess as sp
import sys
import time


def xdo(*args):
    return sp.check_output(["xdotool", *args], text=True, timeout=4).strip()


def visible(name):
    result = sp.run(
        ["xdotool", "search", "--onlyvisible", "--name", "^" + name + "$"],
        capture_output=True,
        text=True,
        timeout=4,
    )
    return result.stdout.strip()


def wait_for(name, present=True):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if app.poll() is not None:
            raise RuntimeError(f"Exited before window check, status {app.returncode}")
        window = visible(name)
        if bool(window) == present:
            print(name, "visible" if present else "closed", flush=True)
            return window
        time.sleep(0.25)
    raise RuntimeError(f"Window check timed out for {name}")


def capture(name):
    time.sleep(0.6)
    sp.run(["import", "-window", "root", name + ".png"], check=True, timeout=10)


for attempt in (1, 2):
    print("Launch", attempt, flush=True)
    app = sp.Popen([os.environ["WINE64"], sys.argv[1]])
    try:
        main = wait_for("MFCMAPI x64")
        about = wait_for("MFCMAPI Unicode x64")
        capture("about")
        xdo("windowfocus", about, "key", "Return")
        wait_for("MFCMAPI Unicode x64", False)
        xdo("windowfocus", main)
        capture("main")
        # Session menu on the default Wine desktop at 96 dpi.
        xdo("mousemove", "--window", main, "110", "10", "click", "1")
        capture("menu")
        xdo("key", "Escape")
        time.sleep(0.3)
        xdo("key", "alt+F4")
        code = app.wait(timeout=15)
        print("Exit", code, flush=True)
        if code:
            raise RuntimeError("Unexpected exit status")
    finally:
        if app.poll() is None:
            app.terminate()
            app.wait(timeout=10)
