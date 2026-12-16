# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.


from tkinter import Event

from ui import BrCanvas


class RectSelector:
    def __init__(self, canvas: BrCanvas):
        self._canvas = canvas

        self.reset_positions()

    def reset_positions(self):
        self._x_begin: float | None = None
        self._y_begin: float | None = None
        self._x_end: float | None = None
        self._y_end: float | None = None

    def update(self, event: Event):
        x, y = self._canvas.to_pict_xy(event.x, event.y)

        if self._x_begin is None or self._y_begin is None:
            self._x_begin = x
            self._y_begin = y

        self._x_end = x
        self._y_end = y

        x_max = self._canvas.image.width - 1
        y_max = self._canvas.image.height - 1

        self._x_begin = max(self._x_begin, 0)
        self._x_begin = min(self._x_begin, x_max)
        self._y_begin = max(self._y_begin, 0)
        self._y_begin = min(self._y_begin, y_max)
        self._x_end = max(self._x_end, 0)
        self._x_end = min(self._x_end, x_max)
        self._y_end = max(self._y_end, 0)
        self._y_end = min(self._y_end, y_max)

        x1 = min(self._x_begin, self._x_end)
        x2 = max(self._x_begin, self._x_end)
        y1 = min(self._y_begin, self._y_end)
        y2 = max(self._y_begin, self._y_end)

        self._canvas.delete(self._canvas.TAG)
        self.draw_dashed_rect(x1, y1, x2, y2)

    def draw_dashed_rect(self, x1: float, y1: float, x2: float, y2: float):
        self._canvas.create_rectangle(
            int(x1 * self._canvas.zoom),
            int(y1 * self._canvas.zoom),
            int((x2 + 1) * self._canvas.zoom - 1),
            int((y2 + 1) * self._canvas.zoom - 1),
            outline="white",
            width=1,
            tag=self._canvas.TAG,
        )
        self._canvas.create_rectangle(
            int(x1 * self._canvas.zoom),
            int(y1 * self._canvas.zoom),
            int((x2 + 1) * self._canvas.zoom - 1),
            int((y2 + 1) * self._canvas.zoom - 1),
            outline="black",
            width=1,
            tag=self._canvas.TAG,
            dash=(5, 5),
        )

    def finish(self) -> tuple[float, float, float, float] | None:
        if self._x_begin is None or self._y_begin is None:
            return

        x1 = min(self._x_begin, self._x_end)
        x2 = max(self._x_begin, self._x_end)
        y1 = min(self._y_begin, self._y_end)
        y2 = max(self._y_begin, self._y_end)

        self._canvas.delete(self._canvas.TAG)

        self.reset_positions()

        return x1, y1, x2, y2
