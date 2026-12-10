"""Driver for the Sunman 6-digit serial LCD module (SMS0601 protocol).

Wire format: one frame = 7 bytes, LSB first, negative clock pulses.
Byte 1 carries the colon flags, bytes 2..7 the six digit glyphs with the
decimal dots H1..H5 in bit 4. Everything is active low on the wire.
"""
import lgpio
from time import sleep

DI_PIN = 17   # BCM numbering (not physical header numbering)
CLK_PIN = 27
DELAY = 0.0001

# Segment bit masks, wire bit order D7..D0 = E D C X B A F G, active low
SEG = {'a': 0x04, 'b': 0x08, 'c': 0x20, 'd': 0x40,
       'e': 0x80, 'f': 0x02, 'g': 0x01}

def glyph(segments):
    value = 0xFF  # all segments off
    for s in segments:
        value &= ~SEG[s]
    return value

# Best-effort 7-segment font. Letters with no sensible 7-segment
# shape (M, K, X, ...) are not listed and render as a blank.
FONT = {
    ' ': glyph(''),
    '0': glyph('abcdef'), '1': glyph('bc'),     '2': glyph('abdeg'),
    '3': glyph('abcdg'),  '4': glyph('bcfg'),   '5': glyph('acdfg'),
    '6': glyph('acdefg'), '7': glyph('abc'),    '8': glyph('abcdefg'),
    '9': glyph('abcdfg'),
    'A': glyph('abcefg'), 'B': glyph('cdefg'),  'C': glyph('adef'),
    'D': glyph('bcdeg'),  'E': glyph('adefg'),  'F': glyph('aefg'),
    'G': glyph('acdef'),  'H': glyph('bcefg'),  'I': glyph('bc'),
    'J': glyph('bcd'),    'L': glyph('def'),    'N': glyph('ceg'),
    'O': glyph('abcdef'), 'P': glyph('abefg'),  'Q': glyph('abcfg'),
    'R': glyph('eg'),     'S': glyph('acdfg'),  'T': glyph('defg'),
    'U': glyph('bcdef'),  'V': glyph('cde'),    'W': glyph('cde'),
    'Y': glyph('bcdfg'),  'Z': glyph('abdeg'),
    '-': glyph('g'), '_': glyph('d'), '=': glyph('dg'), '?': glyph('abeg'),
    "'": glyph('f'), '"': glyph('bf'),
}

def sanitize(text):
    """Uppercase and replace unsupported characters with spaces."""
    return ''.join(c if c in FONT else ' ' for c in text.upper())

class LCD:
    def __init__(self, chip=0, di=DI_PIN, clk=CLK_PIN, delay=DELAY):
        self._di = di
        self._clk = clk
        self.delay = delay
        self._chip = lgpio.gpiochip_open(chip)
        lgpio.gpio_claim_output(self._chip, di, 0)
        lgpio.gpio_claim_output(self._chip, clk, 1)  # CLK idles high

    def _send_bit(self, bit):
        lgpio.gpio_write(self._chip, self._di, bit)
        sleep(self.delay)
        lgpio.gpio_write(self._chip, self._clk, 0)  # negative clock pulse
        sleep(self.delay)
        lgpio.gpio_write(self._chip, self._clk, 1)
        sleep(self.delay)

    def _send_byte(self, value):
        for shift in range(8):  # least significant bit first
            self._send_bit((value >> shift) & 1)

    def show(self, text, colon1=False, colon2=False, decimals=()):
        """Display up to 6 characters (padded with spaces on the right)."""
        text = sanitize(text)[:6].ljust(6)
        if any(p not in range(1, 6) for p in decimals):
            raise ValueError('Decimal positions must be 1 through 5')
        buf = 0x00  # byte 1: bit0 = COL1, bit1 = COL2 (0 = on)
        if not colon1:
            buf |= 0x01
        if not colon2:
            buf |= 0x02
        self._send_byte(buf)
        for position, character in enumerate(text, start=1):
            pattern = FONT[character] & 0xEF
            if position <= 5 and position not in decimals:
                pattern |= 0x10  # decimal dot off
            self._send_byte(pattern)

    def blank(self):
        self.show('')

    def scroll(self, message, step=0.4, loop=False, stop_event=None):
        """Scroll a message across the display.

        With loop=True, repeats until stop_event (threading.Event) is set.
        """
        padded = ' ' * 6 + sanitize(message) + ' ' * 6
        while True:
            for i in range(len(padded) - 5):
                self.show(padded[i:i + 6])
                if stop_event is None:
                    sleep(step)
                elif stop_event.wait(step):
                    return
            if not loop:
                return

    def close(self):
        """Release the pins as inputs with pulls: CLK pulled up (its idle
        level) so stray noise cannot clock garbage into the display after
        exit, DI pulled down. RP1 pad pulls persist after the handle closes.
        """
        lgpio.gpio_free(self._chip, self._clk)
        lgpio.gpio_free(self._chip, self._di)
        lgpio.gpio_claim_input(self._chip, self._clk, lgpio.SET_PULL_UP)
        lgpio.gpio_claim_input(self._chip, self._di, lgpio.SET_PULL_DOWN)
        lgpio.gpiochip_close(self._chip)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Scroll text on the LCD')
    parser.add_argument('text', nargs='?', default='HELLO HOW ARE YOU?')
    parser.add_argument('--step', type=float, default=0.4,
                        help='seconds per scroll step')
    args = parser.parse_args()
    with LCD() as lcd:
        lcd.scroll(args.text, step=args.step)
