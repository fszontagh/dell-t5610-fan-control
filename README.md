# Dell Precision T5610 fan control for Linux

A patched `dell-smm-hwmon` driver with real, fine-grained fan control for the Dell Precision T5610.

The stock Linux driver can only switch the fans of this machine between off/low, high and automatic.
In practice that means about 1000 RPM or about 4500 RPM, and nothing in between. The firmware does
have a command which accepts a target speed in RPM. This driver makes it available through the
standard hwmon interface, so it works with tools like
[CoolerControl](https://gitlab.com/coolercontrol/coolercontrol).

> **Use at your own risk.** While you control the fans, Dell's automatic fan control is off for
> *all* fans. Wrong settings can overheat the machine. This project is not affiliated with or
> endorsed by Dell.

## Supported hardware

| Machine | BIOS | Kernel | Status |
|---|---|---|---|
| Precision T5610 | A17 | 7.0 (Ubuntu) | Tested on one machine with two CPUs |

The new functions are only enabled automatically on tested models and BIOS versions. On other
machines the driver behaves like the stock one and does not make any additional firmware calls.

### Trying an untested machine

`force_rpm_control=1` ignores the list of tested machines. It does **not** skip the compatibility
checks, which make sure that:

- the firmware itself reports that it supports target speeds and the automatic mode
- all fans report plausible low and maximum speeds in RPM
- the fans are in automatic mode when the driver is loaded
- the CPU has a package temperature sensor (Intel only) and all CPU temperatures can be read

Passing them does not prove that the fans behave as expected. Stop other fan control software and try
one fan with a target that expires by itself, while watching the speeds and temperatures:

```sh
sudo rmmod dell_smm_hwmon
sudo modprobe dell-smm-hwmon force_rpm_control=1
sudo dmesg | grep dell_smm              # tells the reason if a check failed
H=$(dirname $(grep -lx dell_smm /sys/class/hwmon/hwmon*/name))
echo 2000 | sudo tee $H/fan1_target     # returns to automatic after 30 seconds
watch -n1 "cat $H/fan*_input"
```

If the speed does not get close to the target, or the fans do not return to automatic, do not use it.
Only make the option permanent after testing all fans. Please open an issue with the result, the
model, the BIOS version and the `dmesg` output, so that the machine can be added to the list.

## Interface

| File | Meaning |
|---|---|
| `pwmN` (0-255) | Speed from the fan's low speed (0) to its maximum (255). Stays until changed. |
| `fanN_target` (RPM) | Target speed. Has to be rewritten within 30 seconds, or all fans return to automatic. |
| `pwmN_enable` | `2` returns **all** fans to automatic, `1` sets this fan to maximum speed. |

Fan layout of the tested machine:

| Channel | Fan |
|---|---|
| `fan1` | Front CPU |
| `fan2` | Rear CPU |
| `fan3` | Three front case fans on one cable |
| `fan4` | Back case fan |

`fan3` only reports one speed for all three front fans, so a failure of one of them may not be
visible. Check from time to time that all of them are spinning. The fan of the power supply is not
visible to the driver. The HDD fan connector was unused and disabled in the BIOS, so it is untested.

## Safety functions

- Speeds are limited to the range between the low and the maximum speed of each fan.
- The CPU temperature is checked every 2 seconds whenever the fans are not in automatic mode, no
  matter how they got there. At 80C all fans are forced to maximum and slower speeds are refused.
  Below 75C they return to automatic.
- The hottest value of the CPUs' own sensors and Dell's sensors is used. Dell's sensors alone are
  not sufficient, they were 13-20C too low under load on the tested machine.
- If a CPU temperature cannot be read, all fans return to automatic.
- Fans return to automatic on suspend, shutdown and when the driver is unloaded. If they are not in
  automatic mode when the driver is loaded, it is restored.

Overheating was tested on real hardware with a lowered limit. The handling of sensor failures was
only tested in a simulation, and suspend was not tested. The GPU temperature is not monitored by the
driver. Nothing of this helps if the kernel itself crashes or hangs.

Module parameters: `force_rpm_control` (default 0), `rpm_max_temp` (50-85, default 80) and `rpm_timeout` (5-300, default 30).

## Installation

Requires DKMS and the kernel headers.

```sh
sudo dkms install .
sudo systemctl stop coolercontrold      # if you use it
sudo rmmod dell_smm_hwmon
sudo modprobe dell-smm-hwmon
sudo systemctl start coolercontrold
```

Check that the patched driver is loaded:

```sh
modinfo -n dell-smm-hwmon               # should contain updates/dkms
sudo dmesg | grep "fan target speeds"
```

To remove it:

```sh
sudo dkms remove dell-t5610-fan-control/1.0.0 --all
sudo rmmod dell_smm_hwmon && sudo modprobe dell-smm-hwmon
```

With Secure Boot, the DKMS signing key has to be enrolled first.

**Kernel updates:** DKMS rebuilds the driver for every 7.0 kernel. It is skipped for other kernel
series, and the stock driver is used. Fan curves then only switch between low and high speed.

## Fan curves

With CoolerControl, assign a profile to **all four** fans. A fan without one stays at its last
speed while another fan is controlled. Let the curves reach 100% before 80C.

`tools/t5610-fancurve.py` is a small alternative without dependencies. Do not run both.

## How it works

See [docs/protocol.md](docs/protocol.md).

## License

GPL-2.0-or-later, like the original driver by Massimo Dal Zotto, Jean Delvare, Guenter Roeck,
Pali Rohár and others. `dell-smm-hwmon.c` is a modified copy from the Linux kernel, the first commit
of this repository contains the unmodified file.

This repository does not contain any Dell firmware. Dell and Precision are trademarks of Dell Inc.
