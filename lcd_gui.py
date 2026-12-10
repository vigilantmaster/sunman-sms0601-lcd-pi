"""Popup GUI for the LCD: type a message, optionally scroll it forever."""
import threading
import tkinter as tk
from tkinter import ttk

from lcd_driver import LCD, FONT

class App:
    def __init__(self, root):
        self.root = root
        self.lcd = LCD()
        self.worker = None
        self.stop_event = threading.Event()

        root.title('LCD Display')
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=12)
        frame.grid(sticky='nsew')

        ttk.Label(frame, text='Text to display:').grid(
            row=0, column=0, columnspan=2, sticky='w')
        self.text_var = tk.StringVar(value='HELLO HOW ARE YOU?')
        entry = ttk.Entry(frame, textvariable=self.text_var, width=36)
        entry.grid(row=1, column=0, columnspan=2, sticky='we', pady=(2, 8))
        entry.focus()
        entry.bind('<Return>', lambda _: self.start())

        self.loop_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text='Scroll continuously',
                        variable=self.loop_var).grid(
            row=2, column=0, columnspan=2, sticky='w', pady=(0, 8))

        ttk.Button(frame, text='Display', command=self.start).grid(
            row=3, column=0, sticky='we', padx=(0, 4))
        ttk.Button(frame, text='Stop && clear', command=self.stop_and_clear).grid(
            row=3, column=1, sticky='we', padx=(4, 0))

        self.status_var = tk.StringVar()
        ttk.Label(frame, textvariable=self.status_var, foreground='gray').grid(
            row=4, column=0, columnspan=2, sticky='w', pady=(8, 0))

        root.protocol('WM_DELETE_WINDOW', self.on_close)

    def _stop_worker(self):
        self.stop_event.set()
        if self.worker is not None:
            self.worker.join()
            self.worker = None

    def start(self):
        self._stop_worker()
        text = self.text_var.get()
        unsupported = sorted({c for c in text.upper() if c not in FONT})
        self.status_var.set(
            'No 7-segment shape for: ' + ' '.join(unsupported)
            if unsupported else '')
        loop = self.loop_var.get()
        if len(text) <= 6 and not loop:
            self.lcd.show(text)  # short text fits: show it statically
            return
        self.stop_event = threading.Event()
        self.worker = threading.Thread(
            target=self.lcd.scroll,
            kwargs={'message': text, 'loop': loop,
                    'stop_event': self.stop_event},
            daemon=True)
        self.worker.start()

    def stop_and_clear(self):
        self._stop_worker()
        self.lcd.blank()
        self.status_var.set('')

    def on_close(self):
        self._stop_worker()
        self.lcd.blank()
        self.lcd.close()
        self.root.destroy()

if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
