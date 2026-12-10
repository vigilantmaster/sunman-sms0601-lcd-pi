# Sunman SMS0601 LCD module — translated datasheet & protocol reference

English translation of the official SMS0601 user manual
(长沙太阳人电子有限公司 / Changsha Sunman Electronics Co., Ltd., rev. 2010-3),
extended with the wire protocol details from Sunman's official C51/ASM51
sample code and verified against real hardware. Everything needed to write
your own driver is on this page.

> Original (Chinese): <http://www.sunman.cn/document/product/chinese/usermanual/SMS0601.pdf>
> Product page: <http://www.sunman.cn/lcm/product/SMS0601.html>

## Overview

The SMS0601 is a standard digit/segment LCD module (LCM) built around a
seven-segment LCD panel. It displays **6 digits, 2 time separators (colons)
and 5 decimal points**. It features a wide operating voltage range and
micro-power consumption, and connects to a microcontroller through a
**two-wire serial interface**. Typical applications: handheld instruments
and smart display meters.

## Specifications

| Parameter            | Value                                   |
|----------------------|-----------------------------------------|
| Display capacity     | 6 digits + 2 time separators + 5 decimal points |
| Operating voltage    | 2.7 – 5.5 V                             |
| Operating current    | 30 µA @ 3.0 V, 300 µA @ 5.0 V           |
| Character height     | 12.7 mm                                 |
| Viewing direction    | 6 o'clock                               |
| Display mode         | Reflective, positive                    |
| Interface            | Two-wire serial                         |
| Operating temperature| −10 … +50 °C                            |
| Storage temperature  | −20 … +60 °C                            |
| Relative humidity    | < 85 %                                  |

## Pinout

| Pin | Name | Function                  |
|----:|------|---------------------------|
| 1   | DI   | Serial data input         |
| 2   | CLK  | Serial shift clock input  |
| 3   | VDD  | Power supply (+)          |
| 4   | VSS  | Ground                    |

Pin pitch 2.54 mm. Overall size 87.2 × 37.8 × 8.6 mm (±0.5), viewing area
≈ 73.2 × 31.8 mm, mounting holes ⌀ 3.0 mm. Layout (left to right):
`8.8:8.8:8.8` — colon COL1 between digits 2–3, COL2 between digits 4–5,
decimal points 1H…5H after digits 1…5.

## Display memory map (LCDBUF)

The module is a **56-bit shift register with no latch**: the register state
drives the LCD directly (the module generates its own LCD AC drive
internally). A full refresh is 7 bytes:

| LCDBUF byte | D7 | D6 | D5 | D4 | D3 | D2 | D1   | D0   |
|------------:|----|----|----|----|----|----|------|------|
| 0           | X  | X  | X  | X  | X  | X  | COL2 | COL1 |
| 1           | 1E | 1D | 1C | 1H | 1B | 1A | 1F   | 1G   |
| 2           | 2E | 2D | 2C | 2H | 2B | 2A | 2F   | 2G   |
| 3           | 3E | 3D | 3C | 3H | 3B | 3A | 3F   | 3G   |
| 4           | 4E | 4D | 4C | 4H | 4B | 4A | 4F   | 4G   |
| 5           | 5E | 5D | 5C | 5H | 5B | 5A | 5F   | 5G   |
| 6           | 6E | 6D | 6C | X  | 6B | 6A | 6F   | 6G   |

- `nA…nG` = the seven segments of digit *n* (A top, then clockwise B, C, D,
  E, F, with G in the middle).
- `nH` = the decimal point after digit *n* (digit 6 has none; that bit is
  unused, send 0).
- `COL1` / `COL2` = the two colons.
- **Everything is active low: 0 = segment/symbol ON, 1 = OFF.**
- `X` = don't care (Sunman's sample code sends 0).

## Wire protocol

Verified against Sunman's official sample code
(`sms0601_exsample_c51.c`, available from `download.sunman.cn`):

1. Send the 7 LCDBUF bytes in order (byte 0 first).
2. Each byte is sent **LSB (D0) first**.
3. For each bit: set DI, then give CLK a **negative pulse**
   (high → low → high; CLK idles high).
4. There is no latch or chip select — after the 56th clock the register
   simply holds the new frame. Partial writes shift the register, so always
   send complete 7-byte frames.

Timing: the sample code uses only a couple of MCU no-ops (~µs) between
edges; 100 µs per step is already very conservative. A full frame at
100 µs/step takes ~17 ms.

```text
DI   ───X═══════X═══════X══════  data stable around each pulse
            ┌─┐     ┌─┐     ┌─
CLK  ───────┘ └─────┘ └─────┘    idles high, one negative pulse per bit
```

**Important for latch-less operation:** when your program exits, do not
leave CLK floating — stray noise will clock garbage into the register and
the display slowly turns into "all 8s". Park/pull CLK **high** (its idle
level) when releasing the GPIO.

## Official digit code table (NUMCODETAB)

Byte layout `D7…D0 = E D C X B A F G`, active low. From Sunman's sample
code:

| Char | Code | Char | Code |
|------|------|------|------|
| 0    | 0x11 | 8    | 0x10 |
| 1    | 0xD7 | 9    | 0x90 |
| 2    | 0x32 | (blank) | 0xFF |
| 3    | 0x92 | -    | 0xFE |
| 4    | 0xD4 | C    | 0x39 |
| 5    | 0x98 | P    | 0x70 |
| 6    | 0x18 | E    | 0x38 |
| 7    | 0xD3 | F    | 0x78 |

Segment bit masks (active low — AND the inverse into 0xFF):
`A=0x04, B=0x08, C=0x20, D=0x40, E=0x80, F=0x02, G=0x01, H/X=0x10`.

To build the wire byte for digit *n*: start from the code above, clear bit 4
(`& 0xEF`), then set bit 4 (`| 0x10`) if the decimal point `nH` should be
OFF. For byte 0, start from 0x00 and set bit 0 / bit 1 to turn COL1 / COL2
**off** (leave 0 for on).

## Minimal driver pseudocode

```python
def send_frame(digits6, col1=False, col2=False, dots=()):
    byte0 = (0 if col1 else 1) | (0 if col2 else 2)
    out_byte(byte0)
    for pos, d in enumerate(digits6, start=1):        # pos 1..6
        b = NUMCODETAB[d] & 0xEF                      # clear H bit
        if pos <= 5 and pos not in dots:
            b |= 0x10                                 # decimal point off
        out_byte(b)

def out_byte(b):                 # LSB first
    for i in range(8):
        DI.set((b >> i) & 1)
        CLK.low(); CLK.high()    # negative pulse, idle high
```

## Related modules

The **SMS0719** is a bigger sibling (7 digits + 19 annunciator symbols,
e.g. TAPE/EXAM/volume bars) with a **three-wire** interface (CS + CLK + DI)
and a 9-byte memory map with a different segment order
(`D7…D0 = A B C D F G E x`). Its protocol is *not* compatible with the
SMS0601 code on this page — if your module has 4 pins and 6 digits, it is
an SMS0601 regardless of what the shop listing said.
