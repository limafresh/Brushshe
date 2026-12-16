# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable
from tkinter import Event

from core import selection
from PIL import Image, ImageOps
from ui import BrCanvas
from utils.translator import _

from ._rect_selector import RectSelector


class Selection:
    _DELTA = 5
    _THRESH = 1

    def __init__(self, canvas: BrCanvas, set_tool: Callable):
        self._canvas = canvas
        self._set_tool = set_tool

        self._selector: RectSelector = RectSelector(self._canvas)
        self._mode: str | None = None
        self._xy_list: list[float] | None = None

    def select_by_shape(self, shape: str = "rectangle"):
        self._set_tool("select", _("Select"), None, None, None, "cross")

        self._selector.reset_positions()
        self._mode = "replace"

        self._canvas.bind("<Button-1>", lambda e: self._select_by_shape_selecting(e, "replace"))
        self._canvas.bind("<Shift-Button-1>", lambda e: self._select_by_shape_selecting(e, "add"))
        self._canvas.bind("<Control-Button-1>", lambda e: self._select_by_shape_selecting(e, "subtract"))
        self._canvas.bind("<B1-Motion>", lambda e: self._select_by_shape_selecting(e, None))
        self._canvas.bind("<ButtonRelease-1>", self._select_by_shape_select_end)

    def _select_by_shape_selecting(self, event: Event, mode: str | None):
        if mode is not None:
            self._mode = mode
        self._select_init_mask()

        self._selector.update(event)

    def _select_by_shape_select_end(self, event: Event):
        result = self._selector.finish()
        if result is None:
            return
        x1, y1, x2, y2 = result

        selection.apply_rectangle_to_mask(
            x1,
            y1,
            x2,
            y2,
            self._canvas.image.width,
            self._canvas.image.height,
            self._canvas.selected_mask_img,
            self._mode,
        )

        self._refresh_mask_canvas()

    def select_by_polygon(self):
        self._set_tool("select", _("Select"), None, None, None, "cross")

        self._xy_list = None
        self._mode = "replace"

        self._canvas.bind("<Button-1>", lambda e: self._select_by_polygon_selecting(e, "replace"))
        self._canvas.bind("<Shift-Button-1>", lambda e: self._select_by_polygon_selecting(e, "add"))
        self._canvas.bind("<Control-Button-1>", lambda e: self._select_by_polygon_selecting(e, "subtract"))
        self._canvas.bind("<B1-Motion>", lambda e: self._select_by_polygon_selecting(e, None, "moving"))
        self._canvas.bind("<Motion>", lambda e: self._select_by_polygon_selecting(e, None, "moving"))
        self._canvas.bind("<ButtonRelease-1>", lambda e: self._select_by_polygon_selecting(e, None, "unclick"))
        self._canvas.bind("<BackSpace>", self._select_by_polygon_key_backspace)
        self._canvas.bind("<Return>", self._select_by_polygon_key_enter)

    def _select_by_polygon_selecting(self, event: Event, mode: str | None, type: str = "click"):
        self._canvas.focus_set()  # For the key binding.

        if mode is not None:
            self._mode = mode
        if type == "click":
            self._select_init_mask()

        raw_x, raw_y = self._canvas.to_pict_xy(event.x, event.y)
        x, y = selection.clamp_point(raw_x, raw_y, self._canvas.image.width, self._canvas.image.height)

        if type == "unclick":
            if self._xy_list is None:
                self._xy_list = []

            if selection.try_close_polygon(x, y, self._xy_list, self._DELTA):
                self._select_by_polygon_select_end(event)
                return

            self._xy_list.append(x)
            self._xy_list.append(y)

        self._select_by_polygon_draw_tool(x, y)

    def _select_by_polygon_select_end(self, event: Event):
        if self._xy_list is None:
            return

        self._canvas.delete(self._canvas.TAG)

        selection.apply_polygon_to_mask(
            self._canvas.image.width,
            self._canvas.image.height,
            self._canvas.selected_mask_img,
            self._mode,
            self._xy_list,
        )

        self._xy_list = None

        self._refresh_mask_canvas()

    def _select_by_polygon_key_backspace(self, event: Event):
        if self._xy_list is None:
            return

        xy_len = len(self._xy_list)
        if xy_len >= 4:
            del self._xy_list[-1]
            del self._xy_list[-1]

            xy_len = len(self._xy_list)
            self._select_by_polygon_draw_tool(self._xy_list[xy_len - 2], self._xy_list[xy_len - 1])

    def _select_by_polygon_key_enter(self, event: Event):
        if self._xy_list is None:
            return

        if len(self._xy_list) >= 4:
            self._select_by_polygon_select_end(event)

    def _select_by_polygon_draw_tool(self, x: float, y: float):
        self._canvas.delete(self._canvas.TAG)

        if self._xy_list is None or 0 == len(self._xy_list):
            x_begin = x
            y_begin = y
        else:
            xy_len = len(self._xy_list)
            x_begin = self._xy_list[0]
            y_begin = self._xy_list[1]
            self._canvas.create_line(
                int(self._xy_list[xy_len - 2] * self._canvas.zoom),
                int(self._xy_list[xy_len - 1] * self._canvas.zoom),
                int(x * self._canvas.zoom),
                int(y * self._canvas.zoom),
                fill="black",
                width=1,
                tag=self._canvas.TAG,
            )
            self._canvas.create_line(
                int(self._xy_list[xy_len - 2] * self._canvas.zoom),
                int(self._xy_list[xy_len - 1] * self._canvas.zoom),
                int(x * self._canvas.zoom),
                int(y * self._canvas.zoom),
                fill="white",
                width=1,
                tag=self._canvas.TAG,
                dash=(5, 5),
            )
            if xy_len >= 4:
                tmp_xy_list = [int(x * self._canvas.zoom) for x in self._xy_list]
                self._canvas.create_line(tmp_xy_list, fill="black", width=1, tag=self._canvas.TAG)
                self._canvas.create_line(tmp_xy_list, fill="white", width=1, tag=self._canvas.TAG, dash=(5, 5))

        self._canvas.create_rectangle(
            int(x_begin * self._canvas.zoom + self._DELTA),
            int(y_begin * self._canvas.zoom + self._DELTA),
            int(x_begin * self._canvas.zoom - self._DELTA),
            int(y_begin * self._canvas.zoom - self._DELTA),
            outline="black",
            fill="white",
            width=1,
            tag=self._canvas.TAG,
        )

    def select_by_color(self, fill_limit: bool = False):
        self._set_tool("select_by_color", _("Select by color"), None, None, None, "dotbox")

        self._mode = "replace"

        self._canvas.bind("<Button-1>", lambda e: self._select_by_color_selecting(e, "replace", fill_limit))
        self._canvas.bind("<Shift-Button-1>", lambda e: self._select_by_color_selecting(e, "add", fill_limit))
        self._canvas.bind("<Control-Button-1>", lambda e: self._select_by_color_selecting(e, "subtract", fill_limit))

    def _select_by_color_selecting(self, event: Event, mode: str, fill_limit: bool):
        self._canvas.focus_set()

        if mode is not None:
            self._mode = mode

        self._select_init_mask()

        raw_x, raw_y = self._canvas.to_pict_xy(event.x, event.y)

        selection.apply_color_selection_to_mask(
            raw_x, raw_y, self._canvas.image, self._canvas.selected_mask_img, self._mode, self._THRESH, fill_limit
        )

        self._refresh_mask_canvas()

    def _invert_mask(self):
        self._select_init_mask()

        tmp_mask_img = ImageOps.invert(self._canvas.selected_mask_img)
        self._canvas.selected_mask_img = tmp_mask_img
        del tmp_mask_img

        self._refresh_mask_canvas()

    def fuzzy_select(self):
        self.select_by_color(fill_limit=True)

    def select_all(self):
        self._select_init_mask()
        selection.fill_mask(self._canvas.image, self._canvas.selected_mask_img)
        self._refresh_mask_canvas()

    def _select_init_mask(self):
        if self._canvas.composer is None:
            return

        if self._canvas.selected_mask_img is None:
            self._canvas.selected_mask_img = Image.new(
                "L", (self._canvas.image.width, self._canvas.image.height), "white"
            )
        if (
            self._canvas.selected_mask_img.width != self._canvas.image.width
            or self._canvas.selected_mask_img.height != self._canvas.image.height
        ):
            self._canvas.selected_mask_img = Image.new(
                "L", (self._canvas.image.width, self._canvas.image.height), "white"
            )

    def deselect_all(self):
        self._canvas.selected_mask_img = None
        self._canvas.composer.mask_img = None
        self._refresh_mask_canvas()

    def set_mask_type(self, type: int = 0):
        self._canvas.composer.mask_type = type
        self._refresh_mask_canvas()

    def _refresh_mask_canvas(self):
        self._canvas.composer.set_force_update_mask()
        self._canvas.update_canvas()
