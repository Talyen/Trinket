#!/usr/bin/env python3
"""Reopen a built app on a temporary simulator until a blank-screen question is answered.

With --against, the older build runs first to measure how often the screen stays
blank. The new build then runs only as often as that rate requires.
"""
import argparse
import json
import math
import os
import pathlib
import plistlib
import struct
import subprocess
import sys
import tempfile
import time

from internal.ci_capabilities import MINIMUM_TEST_MAJOR, available_profiles

CONFIDENCE = 0.95
BLANKS_TO_MEASURE = 3
STATUS_BAR_FRACTION = 0.1
LOADING_GRACE_SECONDS = 10


def simctl(*arguments, check=True):
    return subprocess.run(["xcrun", "simctl", *map(str, arguments)], check=check, capture_output=True, text=True).stdout


def newest_ios(device_type):
    runtimes = json.loads(simctl("list", "runtimes", "available", "-j"))["runtimes"]
    choices = available_profiles(runtimes, [{"identifier": device_type}], {},
                                 family="Duo" if device_type.endswith("Duo") else "")
    if not choices:
        raise SystemExit(f"No installed iOS {MINIMUM_TEST_MAJOR}+ simulator supports {device_type}.")
    return choices[0]["version"]


def is_blank(bitmap):
    """True when everything below the status bar is one flat color."""
    offset = struct.unpack_from("<I", bitmap, 10)[0]
    width, height = struct.unpack_from("<ii", bitmap, 18)
    depth = struct.unpack_from("<H", bitmap, 28)[0]
    if depth not in (24, 32):
        raise ValueError(f"unsupported screenshot depth: {depth}")
    size, rows = depth // 8, abs(height)
    stride = (width * size + 3) // 4 * 4
    lowest = [255] * 3
    highest = [0] * 3
    for row in range(int(rows * STATUS_BAR_FRACTION), rows, max(1, rows // 200)):
        stored = row if height < 0 else rows - 1 - row
        # The outer columns hold rounded corners and the home indicator is short.
        for column in range(width // 10, width - width // 10, max(1, width // 200)):
            start = offset + stored * stride + column * size
            for channel in range(3):
                value = bitmap[start + channel]
                lowest[channel] = min(lowest[channel], value)
                highest[channel] = max(highest[channel], value)
    return all(high - low <= 6 for low, high in zip(lowest, highest))


def launches_needed(blanks, launches):
    """Clean launches that make a build with this blank rate 5% likely or less."""
    rate = blanks / launches
    return 1 if rate >= 1 else math.ceil(math.log(1 - CONFIDENCE) / math.log(1 - rate))


def highest_plausible_rate(clean):
    return 1 - (1 - CONFIDENCE) ** (1 / clean)


def build_identity(app):
    info = plistlib.loads((app / "Info.plist").read_bytes())
    code = app / f"{info['CFBundleExecutable']}.debug.dylib"
    if not code.exists():
        code = app / info["CFBundleExecutable"]
    identity = subprocess.run(["dwarfdump", "--uuid", str(code)], check=True, capture_output=True, text=True).stdout.split()
    built = time.strftime("%b %d %H:%M:%S", time.localtime(code.stat().st_mtime))
    return info["CFBundleIdentifier"], identity[1], built


class Checker:
    def __init__(self, device, bundle, settle, arguments):
        self.device, self.bundle, self.settle, self.arguments = device, bundle, settle, arguments

    def screen_is_blank(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "screen.bmp"
            simctl("io", self.device, "screenshot", "--type=bmp", path)
            return is_blank(path.read_bytes())

    def stays_blank(self):
        simctl("terminate", self.device, self.bundle, check=False)
        simctl("launch", self.device, self.bundle, *self.arguments)
        time.sleep(self.settle)
        deadline = time.monotonic() + LOADING_GRACE_SECONDS
        while self.screen_is_blank():
            if time.monotonic() > deadline:
                return True
            time.sleep(1)
        return False

    def run(self, label, app, limit, blanks_wanted):
        simctl("install", self.device, app)
        blanks = launches = 0
        while launches < limit and blanks < blanks_wanted:
            launches += 1
            blanks += self.stays_blank()
            print(f"  {label}: {blanks} blank of {launches}", flush=True)
        return blanks, launches

    def break_save(self):
        """Safe because the simulator belongs to this run alone."""
        container = pathlib.Path(simctl("get_app_container", self.device, self.bundle, "data").strip())
        support = container / "Library/Application Support"
        support.mkdir(parents=True, exist_ok=True)
        for file in support.glob("default.store*"):
            file.unlink()
        (support / "default.store").write_text("unreadable database")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("app", type=pathlib.Path, help="built simulator .app to check")
    parser.add_argument("--against", type=pathlib.Path, help="older .app that shows the problem")
    parser.add_argument("--device-type", default="iPhone-17", help="simulator model (default iPhone-17)")
    parser.add_argument("--ios", help="installed iOS version (default newest that supports the model)")
    parser.add_argument("--limit", type=int, default=40, help="most launches of either build (default 40)")
    parser.add_argument("--settle", type=float, default=3, help="seconds before the first look (default 3)")
    parser.add_argument("--broken-save", action="store_true", help="open onto the unreadable-save message")
    parser.add_argument("arguments", nargs="*", help="launch arguments after --")
    options = parser.parse_args()

    bundle, identity, built = build_identity(options.app)
    print(f"Checking build from {built} ({identity})", flush=True)
    if options.against:
        _, older_identity, older_built = build_identity(options.against)
        print(f"Against build from {older_built} ({older_identity})", flush=True)
        if older_identity == identity:
            raise SystemExit("Both paths hold the same build. Nothing was tested.")
    prefix = "com.apple.CoreSimulator"
    ios = options.ios or newest_ios(f"{prefix}.SimDeviceType.{options.device_type}")
    device = simctl(
        "create", f"Trinket Launch Check {os.getpid()}",
        f"{prefix}.SimDeviceType.{options.device_type}", f"{prefix}.SimRuntime.iOS-{ios.replace('.', '-')}",
    ).strip()
    try:
        simctl("boot", device)
        simctl("bootstatus", device)
        checker = Checker(device, bundle, options.settle, ["-disable-cloud-sync", "-disable-audio", *options.arguments])
        simctl("install", device, options.against or options.app)
        if options.broken_save:
            checker.break_save()
        limit = options.limit
        if options.against:
            blanks, launches = checker.run("Older build", options.against, options.limit, BLANKS_TO_MEASURE)
            if not blanks:
                raise SystemExit(f"UNDECIDED: the older build was never blank in {launches} launches.")
            limit = min(limit, launches_needed(blanks, launches))
        blanks, launches = checker.run("New build", options.app, limit, 1)
    finally:
        simctl("shutdown", device, check=False)
        simctl("delete", device, check=False)

    if blanks:
        print(f"FAIL: the screen stayed blank on launch {launches}.")
        return 1
    print(f"PASS: 0 blank of {launches}. A rate above {highest_plausible_rate(launches):.0%} is unlikely.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
