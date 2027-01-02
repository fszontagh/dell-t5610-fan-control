#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Temperature based fan curve for the Precision T5610 (needs the patched dell-smm-hwmon)."""

import glob
import os
import signal
import sys
import time

# (CPU temperature in C, fan power in %): 0% is the fan's low speed, 100% its maximum
CURVE = [(45, 20), (55, 30), (65, 50), (72, 100)]
# Low speeds from the fan tables in the EC firmware
LOW_RPM = {"fan1": 1000, "fan2": 1000, "fan3": 600, "fan4": 600, "fan5": 600}
INTERVAL = 3
# Only slow down once the CPU is this much cooler, to avoid constant speed changes
HYSTERESIS = 4
STEP_RPM = 50


def read(path):
    with open(path) as f:
        return f.read().strip()


def write(path, value):
    with open(path, "w") as f:
        f.write(str(value))


def hwmon(name):
    return [d for d in glob.glob("/sys/class/hwmon/hwmon*") if read(d + "/name") == name]


def percent(temp):
    if temp <= CURVE[0][0]:
        return CURVE[0][1]
    for (t0, p0), (t1, p1) in zip(CURVE, CURVE[1:]):
        if temp <= t1:
            return p0 + (p1 - p0) * (temp - t0) / (t1 - t0)
    return CURVE[-1][1]


def rpm(low, top, pct):
    return round((low + (top - low) * pct / 100) / STEP_RPM) * STEP_RPM


def cpu_temp(sensors):
    return max(int(read(s)) for s in sensors) / 1000


def main():
    dell = hwmon("dell_smm")
    sensors = [s for d in hwmon("coretemp") for s in glob.glob(d + "/temp*_input")]
    if not dell or not sensors:
        sys.exit("dell_smm or coretemp sensors not found")

    dell = dell[0]
    fans = {t: (LOW_RPM[os.path.basename(t)[:4]], int(read(t.replace("_target", "_max"))))
            for t in sorted(glob.glob(dell + "/fan*_target"))}
    if not fans or not all(os.stat(t).st_mode & 0o200 for t in fans):
        sys.exit("fan targets are not writable, is the patched driver loaded?")

    def stop(*_):
        sys.exit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    held = None
    try:
        while True:
            temp = cpu_temp(sensors)
            if held is None or temp > held:
                held = temp
            elif temp < held - HYSTERESIS:
                held = temp + HYSTERESIS
            for target, (low, top) in fans.items():
                try:
                    write(target, rpm(low, top, percent(held)))
                except OSError as e:
                    print(f"{os.path.basename(target)}: {e}", file=sys.stderr, flush=True)
            time.sleep(INTERVAL)
    finally:
        write(dell + "/pwm1_enable", 2)


if __name__ == "__main__":
    main()
