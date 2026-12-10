# Sunman SMS0601 LCD driver for Raspberry Pi

Python driver, scrolling-text engine and a small tkinter GUI for the
**Sunman (长沙太阳人电子) SMS0601** — a 6-digit seven-segment LCD module with
two colons and five decimal points, driven over a simple 2-wire serial
interface (DI + CLK). Developed and tested on a **Raspberry Pi 5** running
Ubuntu 26.04, but the protocol code works anywhere `lgpio` runs.

## Hardware

| Module pin | Function            | Raspberry Pi |
|-----------:|---------------------|--------------|
| 1          | DI (serial data)    | GPIO 17      |
| 2          | CLK (shift clock)   | GPIO 27      |
| 3          | VDD (2.7 – 5.5 V)   | 3V3 or 5V    |
| 4          | VSS (ground)        | GND          |

The module works from 2.7 to 5.5 V and draws ~30 µA at 3 V, so powering it
from the Pi's 3V3 pin keeps the logic levels matched. Pin numbers above are
BCM GPIO numbers; change `DI_PIN` / `CLK_PIN` in the sources to use others.

The display controller is a plain 56-bit shift register with no latch and
an internal LCD AC-drive circuit — see
[docs/SMS0601-datasheet-en.md](docs/SMS0601-datasheet-en.md) for the full
translated datasheet and wire protocol, everything needed to write your own
driver in any language.

## Files

- **`lcd_driver.py`** — reusable driver (`LCD` class: `show`, `scroll`,
  `blank`, colons and decimal dots) plus a CLI:
  `python3 lcd_driver.py "HELLO HOW ARE YOU?" --step 0.3`
- **`lcd_gui.py`** — tkinter popup: type a message, tick
  *Scroll continuously*, press *Display*.
- **`lcd_test.py`** — minimal self-contained demo of the raw protocol.

```python
from lcd_driver import LCD

with LCD() as lcd:
    lcd.show('123456', colon1=True, colon2=True)   # a clock-style readout
    lcd.show('31415', decimals=(1,))               # 3.1415
    lcd.scroll('HELLO HOW ARE YOU?')               # marquee
```

## Character set

Seven-segment digits can render `0-9`, space, and a best-effort alphabet:
`A b C d E F G H I J L n O P q r S t U u Y Z` plus `- _ = ? ' "`.
Letters with no sensible seven-segment shape — **M, K, X** and a few
others — are rendered as a blank. Lowercase input is uppercased
automatically. Add your own shapes to `FONT` in `lcd_driver.py`; a glyph is
built from segment letters, e.g. `glyph('bcefg')` for H.

## Raspberry Pi 5 gotchas (learned the hard way)

1. **gpiozero 2.0.1 cannot open the GPIO chip on Pi 5 with newer kernels**:
   it hardcodes `gpiochip4`, but kernels ≥ 6.6.47 renumber the 40-pin header
   to `gpiochip0`. This project uses `lgpio` directly, which avoids the bug.
   If you need gpiozero elsewhere, a udev rule fixes it:

   ```
   # /etc/udev/rules.d/99-pi5-gpiochip4.rules
   KERNEL=="gpiochip0", SUBSYSTEM=="gpio", SYMLINK+="gpiochip4"
   ```

2. **Never leave the CLK line floating.** The display is an unlatched shift
   register: when a script exits and the GPIO is released with no pull, mains
   noise on the floating clock line shifts random bits in, and within a
   couple of minutes the display drifts to "all segments on". The driver
   therefore releases the pins as *inputs with pulls* (CLK pulled **up** to
   its idle level, DI pulled down) — RP1 pad pulls persist after the GPIO
   handle is closed, so whatever you displayed last stays put indefinitely.

## License

MIT — see [LICENSE](LICENSE).

Sunman's original documents remain © Changsha Sunman Electronics Co., Ltd.:
[SMS0601 product page](http://www.sunman.cn/lcm/product/SMS0601.html),
[original datasheet (Chinese, PDF)](http://www.sunman.cn/document/product/chinese/usermanual/SMS0601.pdf).
