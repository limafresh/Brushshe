# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Fork of Akascape's CTkToolTip"""

import time
from tkinter import Event
from typing import Any

from customtkinter import CTkFrame, CTkLabel, CTkToplevel


class Tooltip(CTkToplevel):
    DELAY = 0.2
    X_OFFSET = 20
    Y_OFFSET = 10

    def __init__(self, widget: Any, message: str):
        super().__init__()

        self.withdraw()
        self.overrideredirect(True)

        self.widget = widget

        self.disable: bool = False
        self.status: str = "outside"
        self.last_moved: int | float = 0

        frame = CTkFrame(self, border_width=1)
        frame.pack(padx=0, pady=0, fill="both", expand=True)

        self.message_label = CTkLabel(frame, text=message)
        self.message_label.pack(fill="both", padx=10, pady=2, expand=True)

        self.widget.bind("<Enter>", self._on_enter, add="+")
        self.widget.bind("<Leave>", self._on_leave, add="+")
        self.widget.bind("<Motion>", self._on_enter, add="+")
        self.widget.bind("<B1-Motion>", self._on_enter, add="+")
        self.widget.bind("<Destroy>", lambda _: self._hide(), add="+")

    def _on_enter(self, event: Event):
        if self.disable:
            return
        self.last_moved = time.time()

        if self.status == "outside":
            self.status = "inside"

        root_width = self.winfo_screenwidth()
        widget_x = event.x_root
        space_on_right = root_width - widget_x
        text_width = self.message_label.winfo_reqwidth()
        offset_x = self.X_OFFSET
        if space_on_right < text_width + 20:  # Adjust the threshold as needed
            offset_x = -text_width - 20  # Negative offset when space is limited on the right side
        self.geometry(f"+{event.x_root + offset_x}+{event.y_root + self.Y_OFFSET}")
        self.after(int(self.DELAY * 1000), self._show)

    def _on_leave(self, event: Event):
        if self.disable:
            return
        self.status = "outside"
        self.withdraw()

    def _show(self):
        if not self.widget.winfo_exists():
            self._hide()
            return

        if self.status == "inside" and time.time() - self.last_moved >= self.DELAY:
            self.status = "visible"
            self.deiconify()

    def _hide(self):
        if not self.winfo_exists():
            return
        self.withdraw()
        self.disable = True
