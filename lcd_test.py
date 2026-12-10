import lgpio
from time import sleep

#BCM numbering (not physcial header numbering)
DI_PIN = 17
CLK_PIN = 27
DELAY = 0.001 # conservative starting delay; not a verified minimum

chip = lgpio.gpiochip_open(0)
lgpio.gpio_claim_output(chip, DI_PIN, 0)
lgpio.gpio_claim_output(chip, CLK_PIN, 1)  # CLK idles high

# Official Sunman NUMCODETAB: active low, bit order D7..D0 = E D C X B A F G
# (X = bit 4, used for the H decimal dots / colons, see show() below)
PATTERNS = {'0': 0x11, '1': 0xD7, '2': 0x32, '3': 0x92, '4': 0xD4,
            '5': 0x98, '6': 0x18, '7': 0xD3, '8': 0x10, '9': 0x90,
            ' ': 0xFF, '-': 0xFE}

def send_bit(bit):
    lgpio.gpio_write(chip, DI_PIN, bit)
    sleep(DELAY)
    lgpio.gpio_write(chip, CLK_PIN, 0) #manufacturer uses a negative clock pulse
    sleep(DELAY)
    lgpio.gpio_write(chip, CLK_PIN, 1)
    sleep(DELAY)

def send_byte(value):
    for shift in range(8): #least significant bit first
        send_bit((value >> shift) & 1)

def show(text, colon1=False, colon2=False, decimals=()):
    # One frame = 7 bytes (56 bits): colon byte first, then digits 1..6.
    # All symbol flags are active low on the wire: 0 = symbol ON.
    if len(text) != 6 or any(c not in PATTERNS for c in text):
        raise ValueError('Supply exactly six of: digit, space, -')
    if any(p not in range(1, 6) for p in decimals):
        raise ValueError('Decimal positions must be 1 through 5')
    buf = 0x00  # byte 1: bit0 = COL1, bit1 = COL2
    if not colon1:
        buf |= 0x01
    if not colon2:
        buf |= 0x02
    send_byte(buf)
    # bytes 2..7: digits 1..6; bit 4 = decimal dot H1..H5 (digit 6: unused, 0)
    for position, character in enumerate(text, start=1):
        pattern = PATTERNS[character] & 0xEF
        if position <= 5 and position not in decimals:
            pattern |= 0x10  # decimal dot off
        send_byte(pattern)

try:
    show('123456')
    sleep(3)
    show('888888', colon1=True, colon2=True, decimals=(1,3,5))
    sleep(3)
    show('000000')
finally:
    # Release the pins as inputs with pulls: CLK pulled up (its idle level)
    # so stray noise cannot clock garbage into the display after exit,
    # DI pulled down. RP1 pad pulls persist after the handle is closed.
    lgpio.gpio_free(chip, CLK_PIN)
    lgpio.gpio_free(chip, DI_PIN)
    lgpio.gpio_claim_input(chip, CLK_PIN, lgpio.SET_PULL_UP)
    lgpio.gpio_claim_input(chip, DI_PIN, lgpio.SET_PULL_DOWN)
    lgpio.gpiochip_close(chip)