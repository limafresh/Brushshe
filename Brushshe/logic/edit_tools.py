# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math
from collections.abc import Callable
from tkinter import Event

from PIL import Image, ImageChops, ImageDraw, ImageTk
from ui import BrCanvas
from utils.translator import _

from . import state
from ._rect_selector import RectSelector


class EditTools:
    def __init__(self, canvas: BrCanvas, set_tool: Callable, record_action: Callable, crop_picture: Callable):
        self._canvas = canvas
        self._set_tool = set_tool
        self._record_action = record_action
        self._crop_picture = crop_picture

        self._selector: RectSelector = RectSelector(self._canvas)
        self._buffer_local: Image.Image | None = None
        self._image_tmp: Image.Image | None = None
        self._image_tmp_view: Image.Image | None = None
        self._image_tk: ImageTk.PhotoImage | None = None
        self._x1: int | None = None
        self._y1: int | None = None

        self.is_insert_smoothing: bool = False

    # --- Copy/cut ---

    def copy(self, deleted: bool = False):
        if self._canvas.selected_mask_img is None:
            self._copy_simple(deleted)
        else:
            self._copy_selected(deleted)

    def _copy_simple(self, deleted: bool = False):
        if deleted is False:
            self._set_tool("copy", _("Copy"), None, None, None, "cross")
        else:
            self._set_tool("cut", _("Cut"), None, None, None, "cross")

        self._selector.reset_positions()

        self._canvas.bind("<Button-1>", self._selector.update)
        self._canvas.bind("<B1-Motion>", self._selector.update)
        self._canvas.bind("<ButtonRelease-1>", lambda event: self._copy_select_end(deleted))

    def _copy_select_end(self, deleted: bool):
        result = self._selector.finish()
        if result is None:
            return
        x1, y1, x2, y2 = result

        # INFO: Float. From begin first pixel to end last pixel (begin last+1 pixel).
        #       One first pixel look like (0, 0, 1, 1).
        self._buffer_local = self._canvas.image.crop((x1, y1, x2 + 1, y2 + 1))

        if deleted:
            if self._canvas.image.mode != "RGBA":
                ImageDraw.Draw(self._canvas.image).rectangle(
                    (x1, y1, x2, y2),
                    fill=state.bg_color,
                    outline=state.bg_color,
                )
            else:
                ImageDraw.Draw(self._canvas.image).rectangle(
                    (x1, y1, x2, y2),
                    fill="#00000000",
                    outline="#00000000",
                )
            self._record_action()

        self._canvas.update_canvas()

    def _copy_selected(self, deleted: bool = False):
        if self._canvas.selected_mask_img is None:
            return

        tmp_bg_color = (0, 0, 0, 0)
        tmp_img = Image.new("RGBA", (self._canvas.image.width, self._canvas.image.height), tmp_bg_color)
        tmp_img.paste(self._canvas.image, (0, 0), self._canvas.selected_mask_img)

        bg = Image.new(tmp_img.mode, tmp_img.size, tmp_bg_color)
        diff = ImageChops.difference(tmp_img, bg)
        bbox = diff.getbbox()

        if bbox:
            self._buffer_local = tmp_img.crop(bbox)
        else:
            self._buffer_local = tmp_img

        del tmp_img

        if deleted:
            self._delete_selected()

        self._canvas.update_canvas()

    def cut(self):
        self.copy(deleted=True)

    # --- Insert ---

    def insert(self):
        if self._buffer_local is not None:
            self._set_tool("insert", _("Insert"), 100, 1, 500, "cross", True)
            self.insert_simple(self._buffer_local)

    def insert_simple(self, insert_image: Image.Image):
        self._image_tmp = insert_image
        self._image_tmp_view = None
        self._image_tk = None
        self._x1, self._y1 = None, None

        self._canvas.bind("<ButtonRelease-1>", self._insert_end)
        self._canvas.bind("<Motion>", lambda e: self._insert_move(e, insert_image))
        self._canvas.bind("<Leave>", lambda e: self._canvas.delete(self._canvas.TAG))

    def _insert_move(self, event: Event, insert_image: Image.Image):
        if state.current_tool == "sticker":
            it_width = state.tool_size
            it_height = int(insert_image.height * state.tool_size / insert_image.width)
            resampling = Image.BICUBIC
        else:
            it_width = int(insert_image.width / 100 * state.tool_size)
            it_height = int(insert_image.height / 100 * state.tool_size)
            if it_width <= 1 or it_height <= 1:
                it_width, it_height = (1, 1)
            if self.is_insert_smoothing:
                resampling = Image.BICUBIC
            else:
                resampling = Image.NEAREST

        self._image_tmp = insert_image.resize((it_width, it_height), resampling)
        x, y = self._canvas.to_pict_xy(event.x, event.y)

        self._x1 = int(x - (it_width - 1) / 2)
        self._y1 = int(y - (it_height - 1) / 2)
        x2 = int(self._x1 + it_width - 1)
        y2 = int(self._y1 + it_height - 1)

        self._image_tmp_view = self._image_tmp.resize(
            (int(it_width * self._canvas.zoom), int(it_height * self._canvas.zoom)), Image.BOX
        )
        self._image_tk = ImageTk.PhotoImage(self._image_tmp_view)

        self._insert_draw_tool(self._x1, self._y1, x2, y2)

    def _insert_end(self, event: Event):
        if self._x1 is None or self._y1 is None:
            return

        if self._image_tmp.mode == "RGBA":
            self._canvas.image.paste(self._image_tmp, (self._x1, self._y1), self._image_tmp)
        else:
            self._canvas.image.paste(self._image_tmp, (self._x1, self._y1))

        self._canvas.update_canvas()
        self._record_action()

    def _insert_draw_tool(self, x1: float, y1: float, x2: float, y2: float):
        self._canvas.delete(self._canvas.TAG)

        self._canvas.create_image(
            int(x1 * self._canvas.zoom),
            int(y1 * self._canvas.zoom),
            image=self._image_tk,
            tag=self._canvas.TAG,
            anchor="nw",
        )

        self._selector.draw_dashed_rect(x1, y1, x2, y2)

    # --- Crop ---

    def crop(self):
        self._set_tool("crop", _("Crop"), None, None, None, "cross")

        self._selector.reset_positions()

        self._canvas.bind("<Button-1>", self._selector.update)
        self._canvas.bind("<B1-Motion>", self._selector.update)
        self._canvas.bind("<ButtonRelease-1>", self._crop_end)

    def _crop_end(self, event: Event):
        result = self._selector.finish()
        if result is None:
            return
        x1, y1, x2, y2 = result

        self._crop_picture(math.floor(x1), math.floor(y1), math.ceil(x2) + 1, math.ceil(y2) + 1)

        self._canvas.selected_mask_img = None

        self._canvas.update_canvas()

    # --- Other ---

    def delete_selected(self):
        if self._canvas.selected_mask_img is None:
            return

        self._delete_selected()
        self._canvas.update_canvas()

    def _delete_selected(self):
        bg_color = state.bg_color
        if self._canvas.image.mode == "RGBA":
            bg_color = (0, 0, 0, 0)
        tmp_img = Image.new(self._canvas.image.mode, (self._canvas.image.width, self._canvas.image.height), bg_color)
        self._canvas.image.paste(tmp_img, (0, 0), self._canvas.selected_mask_img)
        del tmp_img
        self._record_action()
