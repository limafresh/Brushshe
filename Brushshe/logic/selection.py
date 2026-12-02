# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import time
from collections.abc import Callable

from PIL import Image, ImageDraw, ImageOps
from ui import BrCanvas
from utils import common
from utils.translator import _

from . import state
from .rect_selector import RectSelector


class Selection:
    def __init__(self, canvas: BrCanvas, set_tool: Callable):
        self.canvas = canvas
        self.set_tool = set_tool

        self.timer_mask_time_for_update = 200  # ms
        self.timer_mask_last_update = 0
        self.timer_mask_update = self.canvas.after(self.timer_mask_time_for_update, self._mask_update)

        self.selector = RectSelector(self.canvas, "tools")

    def select_by_shape(self, shape: str = "rectangle"):
        self.set_tool("select", _("Select"), None, None, None, "cross")

        self.selector.reset_positions()
        self._mode = "replace"

        self.canvas.bind("<Button-1>", lambda e: self._select_by_shape_selecting(e, "replace"))
        self.canvas.bind("<Shift-Button-1>", lambda e: self._select_by_shape_selecting(e, "add"))
        self.canvas.bind("<Control-Button-1>", lambda e: self._select_by_shape_selecting(e, "subtract"))
        self.canvas.bind("<B1-Motion>", lambda e: self._select_by_shape_selecting(e, None))
        self.canvas.bind("<ButtonRelease-1>", self._select_by_shape_select_end)

    def _select_by_shape_selecting(self, event, mode: str | None):
        if mode is not None:
            self._mode = mode
        self._select_init_mask()

        self.selector.update(event)

    def _select_by_shape_select_end(self, event):
        result = self.selector.finish()
        if result is None:
            return
        x1, y1, x2, y2 = result

        x_max = self.canvas.image.width - 1
        y_max = self.canvas.image.height - 1

        draw = ImageDraw.Draw(self.canvas.selected_mask_img)

        if self._mode == "replace":
            draw.rectangle([0, 0, x_max, y_max], fill="black")

        if self._mode == "subtract":
            draw.rectangle([x1, y1, x2, y2], fill="black")
        else:  # add or replace
            draw.rectangle([x1, y1, x2, y2], fill="white")

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def select_by_polygon(self):
        self.set_tool("select", _("Select"), None, None, None, "cross")

        self.xy_list = None
        self._mode = "replace"
        self.delta = 5

        self.canvas.bind("<Button-1>", lambda e: self._select_by_polygon_selecting(e, "replace"))
        self.canvas.bind("<Shift-Button-1>", lambda e: self._select_by_polygon_selecting(e, "add"))
        self.canvas.bind("<Control-Button-1>", lambda e: self._select_by_polygon_selecting(e, "subtract"))
        self.canvas.bind("<B1-Motion>", lambda e: self._select_by_polygon_selecting(e, None, "moving"))
        self.canvas.bind("<Motion>", lambda e: self._select_by_polygon_selecting(e, None, "moving"))
        self.canvas.bind("<ButtonRelease-1>", lambda e: self._select_by_polygon_selecting(e, None, "unclick"))
        self.canvas.bind("<BackSpace>", self._select_by_polygon_key_backspace)
        self.canvas.bind("<Return>", self._select_by_polygon_key_enter)

    def _select_by_polygon_selecting(self, event, mode: str | None, type: str = "click"):
        self.canvas.focus_set()  # For the key binding.

        if mode is not None:
            self._mode = mode
        if type == "click":
            self._select_init_mask()

        x, y = self.canvas.to_pict_xy(event.x, event.y)
        x = int(x)
        y = int(y)

        x_max = self.canvas.image.width - 1
        y_max = self.canvas.image.height - 1

        x = max(x, 0)
        x = min(x, x_max)
        y = max(y, 0)
        y = min(y, y_max)

        if type == "unclick":
            if self.xy_list is None:
                self.xy_list = []

            xy_len = len(self.xy_list)
            if (
                xy_len >= 4
                and self.xy_list[0] - self.delta < x < self.xy_list[0] + self.delta
                and self.xy_list[1] - self.delta < y < self.xy_list[1] + self.delta
            ):
                self.xy_list.append(self.xy_list[0])
                self.xy_list.append(self.xy_list[1])
                self._select_by_polygon_select_end(event)
                return

            self.xy_list.append(x)
            self.xy_list.append(y)

        self._select_by_polygon_draw_tool(x, y)

    def _select_by_polygon_select_end(self, event):
        if self.xy_list is None:
            return

        self.canvas.delete("tools")

        x_max = self.canvas.image.width - 1
        y_max = self.canvas.image.height - 1

        draw = ImageDraw.Draw(self.canvas.selected_mask_img)

        if self._mode == "replace":
            draw.rectangle([0, 0, x_max, y_max], fill="black")

        if self._mode == "subtract":
            draw.polygon(self.xy_list, fill="black")
        else:  # add or replace
            draw.polygon(self.xy_list, fill="white")

        self.xy_list = None

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def _select_by_polygon_key_backspace(self, event):
        if self.xy_list is None:
            return

        xy_len = len(self.xy_list)
        if xy_len >= 4:
            del self.xy_list[-1]
            del self.xy_list[-1]

            xy_len = len(self.xy_list)
            self._select_by_polygon_draw_tool(self.xy_list[xy_len - 2], self.xy_list[xy_len - 1])

    def _select_by_polygon_key_enter(self, event):
        if self.xy_list is None:
            return

        if len(self.xy_list) >= 4:
            self._select_by_polygon_select_end(event)

    def _select_by_polygon_draw_tool(self, x: float, y: float):
        self.canvas.delete("tools")

        if self.xy_list is None or 0 == len(self.xy_list):
            x_begin = x
            y_begin = y
        else:
            xy_len = len(self.xy_list)
            x_begin = self.xy_list[0]
            y_begin = self.xy_list[1]
            self.canvas.create_line(
                int(self.xy_list[xy_len - 2] * self.canvas.zoom),
                int(self.xy_list[xy_len - 1] * self.canvas.zoom),
                int(x * self.canvas.zoom),
                int(y * self.canvas.zoom),
                fill="black",
                width=1,
                tag="tools",
            )
            self.canvas.create_line(
                int(self.xy_list[xy_len - 2] * self.canvas.zoom),
                int(self.xy_list[xy_len - 1] * self.canvas.zoom),
                int(x * self.canvas.zoom),
                int(y * self.canvas.zoom),
                fill="white",
                width=1,
                tag="tools",
                dash=(5, 5),
            )
            if xy_len >= 4:
                tmp_xy_list = [int(x * self.canvas.zoom) for x in self.xy_list]
                self.canvas.create_line(tmp_xy_list, fill="black", width=1, tag="tools")
                self.canvas.create_line(tmp_xy_list, fill="white", width=1, tag="tools", dash=(5, 5))

        self.canvas.create_rectangle(
            int(x_begin * self.canvas.zoom + self.delta),
            int(y_begin * self.canvas.zoom + self.delta),
            int(x_begin * self.canvas.zoom - self.delta),
            int(y_begin * self.canvas.zoom - self.delta),
            outline="black",
            fill="white",
            width=1,
            tag="tools",
        )

    def select_by_color(self, fill_limit: bool = False):
        self.set_tool("select_by_color", _("Select by color"), None, None, None, "dotbox")

        self._mode = "replace"
        self.thresh = 1

        self.canvas.bind("<Button-1>", lambda e: self._select_by_color_selecting(e, "replace", fill_limit))
        self.canvas.bind("<Shift-Button-1>", lambda e: self._select_by_color_selecting(e, "add", fill_limit))
        self.canvas.bind("<Control-Button-1>", lambda e: self._select_by_color_selecting(e, "subtract", fill_limit))

    def _select_by_color_selecting(self, event, mode: str, fill_limit: bool):
        self.canvas.focus_set()

        if mode is not None:
            self._mode = mode

        self._select_init_mask()

        x, y = self.canvas.to_pict_xy(event.x, event.y)
        x = int(x)
        y = int(y)

        x_max = self.canvas.image.width - 1
        y_max = self.canvas.image.height - 1

        x = max(x, 0)
        x = min(x, x_max)
        y = max(y, 0)
        y = min(y, y_max)

        draw = ImageDraw.Draw(self.canvas.selected_mask_img)

        if self._mode == "replace":
            draw.rectangle([0, 0, x_max, y_max], fill=0)

        if self._mode == "subtract":
            fill_color = 0
        else:  # add or replace
            fill_color = 255

        if not fill_limit:
            pixels_mask = self.canvas.selected_mask_img.load()
            pixels_image = self.canvas.image.load()

            assert pixels_image is not None

            try:
                background = pixels_image[x, y]
            except (ValueError, IndexError):
                return

            for ii in range(x_max + 1):
                for jj in range(y_max + 1):
                    try:
                        p = pixels_image[ii, jj]
                        if common.color_diff(p, background) <= self.thresh:
                            pixels_mask[ii, jj] = fill_color
                    except (ValueError, IndexError):
                        pass
        else:
            self._floodfill_mask(self.canvas.image, self.canvas.selected_mask_img, (x, y), fill_color)

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def _invert_mask(self):
        self._select_init_mask()

        tmp_mask_img = ImageOps.invert(self.canvas.selected_mask_img)
        self.canvas.selected_mask_img = tmp_mask_img
        del tmp_mask_img

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def fuzzy_select(self):
        self.select_by_color(fill_limit=True)

    def select_all(self):
        self._select_init_mask()

        x_max = self.canvas.image.width - 1
        y_max = self.canvas.image.height - 1
        draw = ImageDraw.Draw(self.canvas.selected_mask_img)
        draw.rectangle([0, 0, x_max, y_max], fill=255)

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def _select_init_mask(self):
        if self.canvas.composer is None:
            return

        if self.canvas.selected_mask_img is None:
            self.canvas.selected_mask_img = Image.new("L", (self.canvas.image.width, self.canvas.image.height), "white")
        if (
            self.canvas.selected_mask_img.width != self.canvas.image.width
            or self.canvas.selected_mask_img.height != self.canvas.image.height
        ):
            self.canvas.selected_mask_img = Image.new("L", (self.canvas.image.width, self.canvas.image.height), "white")

    def deselect_all(self):
        self.canvas.selected_mask_img = None
        self.canvas.composer.mask_img = None

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    # Timer for musk
    def _mask_update(self):
        mm_time = int(time.time() * 1000)

        if (
            self.canvas.composer.mask_type != 0
            and self.canvas.selected_mask_img is not None
            and self.timer_mask_last_update + 500 < mm_time
        ):
            # self.timer_mask_last_update = mm_time

            self.canvas.composer.inc_ants_position()
            self.canvas.update_canvas()
            # print("DEBUG: ants update: {}".format(mm_time))

        # Repeat timer
        self.timer_mask_update = self.canvas.after(self.timer_mask_time_for_update, self._mask_update)

    def set_mask_type(self, type: int = 0):
        self.canvas.composer.mask_type = type
        # self.timer_mask_last_update = int(time.time() * 1000)

        self.canvas.composer.set_force_update_mask()
        self.canvas.update_canvas()

    def delete_selected(self):
        if self.canvas.selected_mask_img is None:
            return

        bg_color = state.bg_color
        if self.canvas.image.mode == "RGBA":
            bg_color = (0, 0, 0, 0)
        tmp_img = Image.new(self.canvas.image.mode, (self.canvas.image.width, self.canvas.image.height), bg_color)
        self.canvas.image.paste(tmp_img, (0, 0), self.canvas.selected_mask_img)
        del tmp_img
        self.record_action()
        self.canvas.update_canvas()

    def _floodfill_mask(
        self,
        image: Image.Image,
        mask: Image.Image,
        xy: tuple[int, int],
        value: float | tuple[int, ...],
        border: float | tuple[int, ...] | None = None,
        thresh: float = 0,
    ) -> None:
        pixel = image.copy().load()
        pixel_m = mask.load()
        assert pixel is not None
        assert pixel_m is not None
        x, y = xy
        try:
            background = pixel[x, y]
            # if colors.color_diff(value, background) <= thresh:
            #     return  # seed point already has fill color
            pixel[x, y] = value
            pixel_m[x, y] = value
        except (ValueError, IndexError):
            return  # seed point outside image
        edge = {(x, y)}

        # Default floodfill algorithm.
        full_edge = {(x, y)}
        while edge:
            new_edge = set()
            for x, y in edge:
                for s, t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    # If already processed, or if a coordinate is negative, skip
                    if (s, t) in full_edge or s < 0 or t < 0:
                        continue
                    try:
                        p = pixel[s, t]
                    except (ValueError, IndexError):
                        pass
                    else:
                        if border is None:
                            fill = common.color_diff(p, background) <= thresh
                        else:
                            fill = p not in (value, border)
                        if fill:
                            pixel[s, t] = value
                            pixel_m[s, t] = value
                            new_edge.add((s, t))
                        full_edge.add((s, t))
            edge = new_edge
