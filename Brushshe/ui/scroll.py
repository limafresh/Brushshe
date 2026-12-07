# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A hack for normal CTkScrollableFrame scrolling on Linux"""

import sys
from tkinter import Event

from customtkinter import CTkScrollableFrame


class Scroll:
    def __init__(self, target_widget: CTkScrollableFrame):
        self.widget = target_widget
        if sys.platform == "linux":
            self.widget.bind("<Enter>", self._set_scroll_event)
            self.widget.bind("<Leave>", self._remove_scroll_event)

    def _set_scroll_event(self, event: Event):
        self.widget._parent_canvas.bind_all("<MouseWheel>", self._scroll_on_widget)
        self.widget._parent_canvas.bind_all("<Button-4>", self._scroll_on_widget)
        self.widget._parent_canvas.bind_all("<Button-5>", self._scroll_on_widget)

    def _remove_scroll_event(self, event: Event):
        self.widget._parent_canvas.unbind_all("<MouseWheel>")
        self.widget._parent_canvas.unbind_all("<Button-4>")
        self.widget._parent_canvas.unbind_all("<Button-5>")

    def _scroll_on_widget(self, event: Event):
        if event.num == 5 or event.delta < 0:
            count = 1
        if event.num == 4 or event.delta > 0:
            count = -1
        self.widget._parent_canvas.yview("scroll", count, "units")
