# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable
from random import randint
from tkinter import Event

from constants import Constants
from core.bhbrush import bh_draw_recoloring_line
from core.bhhistory import BhHistory, BhPoint
from core.gradient_fill import gradient_fill
from PIL import ImageColor, ImageDraw, ImageFont
from ui import BrCanvas
from utils.common import resource, rgb_tuple_to_rgba_tuple
from utils.config_loader import config
from utils.translator import _

from . import state


class PaintTools:
    def __init__(self, canvas: BrCanvas, set_tool: Callable, draw_line: Callable, record_action: Callable):
        self._canvas = canvas
        self._set_tool = set_tool
        self._draw_line = draw_line
        self._record_action = record_action

        self._prev_x: int | float | None = None
        self._prev_y: int | float | None = None
        self._point_history: BhHistory | None = None
        self._spraying: bool = False
        self._spray_job: str | None = None
        self._imagefont: ImageFont.FreeTypeFont | None = None
        self._text_x: float | None = None
        self._text_y: float | None = None

        self.is_brush_smoothing: bool = config.getboolean("Brushshe", "smoothing")
        self.brush_smoothing_factor: int = config.getint("Brushshe", "brush_smoothing_factor")  # Between: 3..64
        self.brush_smoothing_quality: int = config.getint("Brushshe", "brush_smoothing_quality")  # Between: 1..64

        self.is_gradient_fill: bool = False
        self.gradient_fill_direction: str = "Vertically"

        self.font_path: str = resource("assets/fonts/Open_Sans/OpenSans-VariableFont_wdth,wght.ttf")
        self.text_content: str = ""

    def brush(self, type: str = "brush"):
        self._reset_stroke_state()

        if type == "brush":
            self._set_tool("brush", _("Brush"), Constants.BRUSH_SIZE, 1, 50, "pencil")
        elif type == "eraser":
            self._set_tool("eraser", _("Eraser"), Constants.ERASER_SIZE, 1, 50, "target")
        else:
            print("Warning: Incorrect brush type. Set default as.")
            self._set_tool("brush", _("Brush"), Constants.BRUSH_SIZE, 1, 50, "pencil")

        self._canvas.bind("<Button-1>", self._paint)
        self._canvas.bind("<B1-Motion>", self._paint)
        self._canvas.bind("<B1-Motion>", self._draw_brush_halo, add="+")
        self._canvas.bind("<ButtonRelease-1>", self._stop_paint)
        self._canvas.bind("<Motion>", self._draw_brush_halo)
        self._canvas.bind("<Leave>", lambda e: self._canvas.delete(self._canvas.TAG))

    def _paint(self, event: Event, recoloring: bool = False):
        if self.is_brush_smoothing is False:
            x, y = self._canvas.to_pict_xy(event.x, event.y)
        else:
            if self._point_history is None:
                self._point_history = BhHistory(limit_length=self.brush_smoothing_factor)

            xf, yf = self._canvas.to_pict_xy(event.x, event.y, f=True)
            self._point_history.add_point(BhPoint(x=xf, y=yf, pressure=1.0))
            s_point = self._point_history.get_smoothing_point(
                self.brush_smoothing_factor,
                self.brush_smoothing_quality,
            )

            if s_point is not None:
                x = int(s_point.x)
                y = int(s_point.y)
            else:
                x, y = self._canvas.to_pict_xy(event.x, event.y)

        if self._prev_x is None or self._prev_y is None:
            self._prev_x, self._prev_y = x, y

        if recoloring:
            draw_func = self._draw_recoloring_brush
        else:
            draw_func = self._draw_line

        draw_func(x, y, self._prev_x, self._prev_y)

        self._prev_x, self._prev_y = x, y
        self._canvas.update_canvas()

    def _stop_paint(self, event: Event, recoloring: bool = False):
        if self._prev_x is None:
            return

        self._reset_stroke_state()
        self._record_action()

    def _draw_brush_halo(self, event: Event, recoloring: bool = False):
        self._canvas.delete(self._canvas.TAG)

        x, y = self._canvas.to_pict_xy(event.x, event.y)

        d1 = (state.tool_size - 1) // 2
        d2 = state.tool_size // 2

        if state.brush_shape == "square" or recoloring:
            canvas_create_shape = self._canvas.create_rectangle
        elif state.brush_shape == "circle":
            canvas_create_shape = self._canvas.create_oval

        canvas_create_shape(
            int((x - d1) * self._canvas.zoom - 1),
            int((y - d1) * self._canvas.zoom - 1),
            int((x + d2 + 1) * self._canvas.zoom),
            int((y + d2 + 1) * self._canvas.zoom),
            outline="white",
            width=1,
            tag=self._canvas.TAG,
        )
        canvas_create_shape(
            int((x - d1) * self._canvas.zoom),
            int((y - d1) * self._canvas.zoom),
            int((x + d2 + 1) * self._canvas.zoom - 1),
            int((y + d2 + 1) * self._canvas.zoom - 1),
            outline="black",
            width=1,
            tag=self._canvas.TAG,
        )

    def _reset_stroke_state(self):
        self._prev_x = None
        self._prev_y = None
        self._point_history = None

    def eraser(self):
        self.brush(type="eraser")

    def fill(self):
        self._set_tool("fill", _("Fill"), None, None, None, "cross")
        self._canvas.bind("<Button-1>", self._fill)

    def _fill(self, event: Event):
        x, y = self._canvas.to_pict_xy(event.x, event.y)
        tmp_image = self._canvas.image if self._canvas.selected_mask_img is None else self._canvas.image.copy()

        if self._canvas.image.mode == "RGBA":
            fill_color = rgb_tuple_to_rgba_tuple(ImageColor.getrgb(state.brush_color), 255)
        else:
            fill_color = ImageColor.getrgb(state.brush_color)

        if self.is_gradient_fill:
            filled = gradient_fill(
                x, y, self._canvas.image, state.brush_color, state.second_brush_color, self.gradient_fill_direction
            )
            if filled is not None:
                if self._canvas.selected_mask_img is None:
                    self._canvas.image.paste(filled)
                else:
                    self._canvas.image.paste(filled, (0, 0), self._canvas.selected_mask_img)
        else:
            ImageDraw.floodfill(tmp_image, (x, y), fill_color)
            if self._canvas.selected_mask_img is not None:
                self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)

        self._canvas.update_canvas()
        self._record_action()

    def recoloring_brush(self):
        self._set_tool("r-brush", _("R. Brush"), Constants.BRUSH_SIZE, 1, 50, "pencil")

        self._reset_stroke_state()

        self._canvas.bind("<Button-1>", lambda e: self._paint(e, True))
        self._canvas.bind("<B1-Motion>", lambda e: self._paint(e, True))
        self._canvas.bind("<B1-Motion>", lambda e: self._draw_brush_halo(e, True), add="+")
        self._canvas.bind("<ButtonRelease-1>", lambda e: self._stop_paint(e, True))
        self._canvas.bind("<Motion>", lambda e: self._draw_brush_halo(e, True))
        self._canvas.bind("<Leave>", lambda e: self._canvas.delete(self._canvas.TAG))

    def _draw_recoloring_brush(self, x1: float, y1: float, x2: float, y2: float):
        color_to = ImageColor.getrgb(state.brush_color)
        color_from = ImageColor.getrgb(state.second_brush_color)

        if self._canvas.image.mode == "RGBA":
            color_from = rgb_tuple_to_rgba_tuple(color_from, 255)
            color_to = rgb_tuple_to_rgba_tuple(color_to, 255)

        if self._canvas.selected_mask_img is None:
            bh_draw_recoloring_line(self._canvas.image, x1, y1, x2, y2, color_from, color_to, state.tool_size)
        else:
            tmp_image = self._canvas.image.copy()
            bh_draw_recoloring_line(tmp_image, x1, y1, x2, y2, color_from, color_to, state.tool_size)
            self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)
            del tmp_image

    def spray(self):
        self._set_tool("spray", _("Spray"), Constants.SPRAY_SIZE, 5, 30, "spraycan")

        self._spraying = False
        self._spray_job = None
        self._canvas.bind("<Button-1>", self._start_spray)
        self._canvas.bind("<B1-Motion>", self._move_spray)
        self._canvas.bind("<ButtonRelease-1>", self._stop_spray)

    def _start_spray(self, event: Event):
        self._prev_x, self._prev_y = self._canvas.to_pict_xy(event.x, event.y)
        self._spraying = True
        self._do_spray()

    def _do_spray(self):
        if not self._spraying or self._prev_x is None or self._prev_y is None:
            return

        if self._canvas.selected_mask_img is None:
            tmp_image = self._canvas.image
            tmp_draw = ImageDraw.Draw(tmp_image)
        else:
            tmp_image = self._canvas.image.copy()
            tmp_draw = ImageDraw.Draw(tmp_image)

        for i in range(state.tool_size * 2):
            offset_x = randint(-state.tool_size, state.tool_size)
            offset_y = randint(-state.tool_size, state.tool_size)
            if offset_x**2 + offset_y**2 <= state.tool_size**2:
                tmp_draw.point((self._prev_x + offset_x, self._prev_y + offset_y), fill=state.brush_color)

        if self._canvas.selected_mask_img is None:
            pass
        else:
            self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)

        del tmp_image

        self._canvas.update_canvas()
        self._spray_job = self._canvas.after(50, self._do_spray)

    def _move_spray(self, event: Event):
        self._prev_x, self._prev_y = self._canvas.to_pict_xy(event.x, event.y)

    def _stop_spray(self, event: Event):
        self._spraying = False
        if self._spray_job:
            self._canvas.after_cancel(self._spray_job)
            self._spray_job = None
        self._prev_x, self._prev_y = (None, None)
        self._record_action()

    def text(self):
        self._set_tool("text", _("Text"), Constants.FONT_SIZE, 11, 96, "cross")
        self._canvas.bind("<Button-1>", self._add_text)
        self._canvas.bind("<Motion>", self._draw_text_halo)
        self._canvas.bind("<Leave>", lambda e: self._canvas.delete(self._canvas.TAG))

    def _add_text(self, event: Event):
        state.draw.text((self._text_x, self._text_y), self.text_content, fill=state.brush_color, font=self._imagefont)
        self._canvas.update_canvas()
        self._record_action()

    def _draw_text_halo(self, event: Event):
        self._canvas.delete(self._canvas.TAG)

        x, y = self._canvas.to_pict_xy(event.x, event.y)
        self._imagefont = ImageFont.truetype(self.font_path, state.tool_size)

        bbox = state.draw.textbbox((0, 0), self.text_content, font=self._imagefont)

        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        self._text_x = x - text_width // 2 - bbox[0]
        self._text_y = y - text_height // 2 - bbox[1]

        self._canvas.create_rectangle(
            (x - text_width // 2) * self._canvas.zoom,
            (y - text_height // 2) * self._canvas.zoom,
            (x + text_width // 2) * self._canvas.zoom,
            (y + text_height // 2) * self._canvas.zoom,
            outline="white",
            width=1,
            tag=self._canvas.TAG,
        )

        self._canvas.create_rectangle(
            (x - text_width // 2) * self._canvas.zoom,
            (y - text_height // 2) * self._canvas.zoom,
            (x + text_width // 2) * self._canvas.zoom,
            (y + text_height // 2) * self._canvas.zoom,
            outline="black",
            width=1,
            tag=self._canvas.TAG,
            dash=(5, 5),
        )
