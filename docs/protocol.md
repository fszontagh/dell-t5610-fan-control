# Fan control protocol

Found by static analysis of the publicly available BIOS update A17, then confirmed on a real
Precision T5610. Only the facts needed for interoperability are described here. Please do not submit
firmware images or disassembly listings to this repository.

## Setting a target speed

It is the normal Dell SMM "set fan" call with an additional mode:

| Register | Value |
|---|---|
| `eax` | `0x01a3` (set fan) |
| `ebx` | fan number in bits 0-7, mode in bits 8-15 |
| `ecx` | target speed in RPM, only for mode `0x83` |

| Mode | Meaning |
|---|---|
| `0x00` - `0x02` | fixed speeds used by the stock driver |
| `0x03` | automatic |
| `0x83` | target speed in RPM |

`ax` is `0` on success and `0xffff` on failure.

## Checking for support

`eax` = `0xf0a3` with the mode in bits 0-7 and the function (`0x01` for set fan) in bits 8-15 of `ebx`
returns `1` in `ax` if the firmware supports this combination, otherwise `0`. It does not change
anything.

## Behavior

- The embedded controller regulates the fan to the target speed by itself.
- There is a single manual mode flag. Setting one fan stops the automatic control of all fans, and
  mode `0x03` for any fan starts it again for all of them.
- No limit for the target speed and no temperature override in manual mode was found, so the driver
  has to take care of both.
- The current target cannot be read back, only the measured speed.
- The T5610 has five fans. A fan which is not set by the driver stays at its last speed in manual mode.

## Measured

| | `fan1` | `fan2` | `fan3` | `fan4` |
|---|---|---|---|---|
| Target RPM | 1635 | 1858 | 2107 | 2107 |
| Measured RPM | 1625 | 1869 | 2113 | 2118 |
