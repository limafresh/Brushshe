# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from collections.abc import Callable
from tkinter import Event

from constants import Constants
from core.bezier import make_bezier
from core.bhbrush import bh_draw_line
from PIL import ImageDraw
from ui import BrCanvas
from utils.translator import _

from . import state


class Shapes:
    _SHIFT_MASK = 0x0001

    def __init__(
        self,
        canvas: BrCanvas,
        set_tool: Callable,
        get_contrast_color: Callable,
        get_tool_main_color: Callable,
        record_action: Callable,
    ):
        self._canvas = canvas
        self._set_tool = set_tool
        self._get_contrast_color = get_contrast_color
        self._get_tool_main_color = get_tool_main_color
        self._record_action = record_action

        self._img_x: float | None = None
        self._img_y: float | None = None
        self._canv_x: float | None = None
        self._canv_y: float | None = None
        self._shape: str | None = None
        self._shape_id: int | None = None
        self._canvas_points: list[tuple[float, float]] = []
        self._image_points: list[tuple[float, float]] = []

    def create_shape(self, shape: str):
        self._img_x, self._img_y = None, None
        self._shape = shape

        if shape == "Fill rectangle" or shape == "Fill oval":
            self._set_tool("shape", _(shape), None, None, None, "cross")
        else:
            self._set_tool("shape", _(shape), Constants.SHAPE_SIZE, 1, 50, "cross")

        self._canvas.bind("<ButtonPress-1>", self._start_shape)
        self._canvas.bind("<B1-Motion>", self._draw_shape)
        self._canvas.bind("<ButtonRelease-1>", self._end_shape)

    def _start_shape(self, event: Event):
        self._canv_x, self._canv_y = self._canvas.canvasx(event.x), self._canvas.canvasy(event.y)
        self._img_x, self._img_y = self._canvas.to_pict_xy(event.x, event.y)

        shape_methods = {
            "Rectangle": self._canvas.create_rectangle,
            "Oval": self._canvas.create_oval,
            "Line": self._canvas.create_line,
            "Fill rectangle": self._canvas.create_rectangle,
            "Fill oval": self._canvas.create_oval,
        }

        create_method = shape_methods.get(self._shape)
        if create_method:
            param = "fill" if self._shape == "Line" else "outline"
            self._shape_id = create_method(
                self._canv_x, self._canv_y, self._canv_x, self._canv_y, **{param: self._get_contrast_color()}
            )

    def _draw_shape(self, event: Event):
        if self._canv_x is None:
            return

        x, y = self._canvas.canvasx(event.x), self._canvas.canvasy(event.y)

        if event.state & self._SHIFT_MASK:
            x, y = self.snap_to_square(self._canv_x, self._canv_y, x, y)

        self._canvas.coords(self._shape_id, self._canv_x, self._canv_y, x, y)

    def _end_shape(self, event: Event):
        if self._canv_x is None:
            return

        x_end, y_end = self._canvas.to_pict_xy(event.x, event.y)
        if event.state & self._SHIFT_MASK:
            x_end, y_end = self.snap_to_square(self._img_x, self._img_y, x_end, y_end)

        if self._img_x < x_end:
            x0, x1 = self._img_x, x_end
        else:
            x0, x1 = x_end, self._img_x
        if self._img_y < y_end:
            y0, y1 = self._img_y, y_end
        else:
            y0, y1 = y_end, self._img_y

        if self._canvas.selected_mask_img is None:
            tmp_draw = ImageDraw.Draw(self._canvas.image)
        else:
            tmp_image = self._canvas.image.copy()
            tmp_draw = ImageDraw.Draw(tmp_image)

        color = self._get_tool_main_color()

        if self._shape == "Rectangle":
            tmp_draw.rectangle([x0, y0, x1, y1], outline=state.brush_color, width=state.tool_size)
        elif self._shape == "Oval":
            tmp_draw.ellipse([x0, y0, x1, y1], outline=state.brush_color, width=state.tool_size)
        elif self._shape == "Line":
            bh_draw_line(
                tmp_draw,
                self._img_x,
                self._img_y,
                x_end,
                y_end,
                color,
                state.tool_size,
                state.brush_shape,
                state.current_tool,
            )
        elif self._shape == "Fill rectangle":
            tmp_draw.rectangle([x0, y0, x1, y1], fill=state.brush_color)
        elif self._shape == "Fill oval":
            tmp_draw.ellipse([x0, y0, x1, y1], fill=state.brush_color)
        else:
            print("Warning: Incorrect shape.")

        if self._canvas.selected_mask_img is None:
            pass
        else:
            self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)
            del tmp_image

        self._canvas.update_canvas()
        self._record_action()

        self._canv_x, self._canv_y = None, None
        self._canvas.delete(self._shape_id)

    def snap_to_square(self, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float]:
        dx = x1 - x0
        dy = y1 - y0

        side = max(abs(dx), abs(dy))

        x1 = x0 + (side if dx >= 0 else -side)
        y1 = y0 + (side if dy >= 0 else -side)

        return x1, y1

    def rectangle(self):
        self.create_shape("Rectangle")

    def oval(self):
        self.create_shape("Oval")

    def fill_rectangle(self):
        self.create_shape("Fill rectangle")

    def fill_oval(self):
        self.create_shape("Fill oval")

    def line(self):
        self.create_shape("Line")

    def bezier(self):
        self._canvas_points = []
        self._image_points = []
        self._shape_id = None

        self._canvas.update_canvas()

        self._set_tool("shape", _("Bezier"), Constants.SHAPE_SIZE, 1, 50, "cross")

        self._canvas.bind("<ButtonPress-1>", self._start_bezier)
        self._canvas.bind("<B1-Motion>", self._draw_bezier)
        self._canvas.bind("<ButtonRelease-1>", self._end_bezier)
        self._canvas.bind("<Motion>", self._draw_bezier)

    def _start_bezier(self, event: Event):
        if len(self._canvas_points) == 0:
            cx, cy = self._canvas.canvasx(event.x), self._canvas.canvasy(event.y)

            self._canvas_points.append((cx, cy))
            self._image_points.append(self._canvas.to_pict_xy(event.x, event.y))

            self._shape_id = self._canvas.create_line(
                cx, cy, cx, cy, fill=self._get_contrast_color(), tag=self._canvas.TAG
            )

    def _draw_bezier(self, event: Event):
        if self._shape_id is None or len(self._canvas_points) == 0:
            return

        cx, cy = self._canvas.canvasx(event.x), self._canvas.canvasy(event.y)
        len_p = len(self._canvas_points)
        canvas_points_tmp = self._canvas_points.copy()

        if len_p <= 1:
            canvas_points_tmp.append((cx, cy))
        else:
            canvas_points_tmp.append(canvas_points_tmp[len_p - 1])
            canvas_points_tmp[len_p - 1] = (cx, cy)

        ts = [t / 32.0 for t in range(33)]  # 32 lines for preview.
        b = make_bezier(canvas_points_tmp)
        points = b(ts)

        # Do 2d array flat for canvas.coords
        points_flat = [j for sub in points for j in sub]

        self._canvas.coords(self._shape_id, *points_flat)

    def _end_bezier(self, event: Event):
        if self._shape_id is None or len(self._canvas_points) == 0:
            return

        cx, cy = self._canvas.canvasx(event.x), self._canvas.canvasy(event.y)
        px, py = self._canvas.to_pict_xy(event.x, event.y)
        len_p = len(self._canvas_points)
        stop = False

        if len_p <= 1:
            self._canvas_points.append((cx, cy))
            self._image_points.append((px, py))
        else:
            tx, ty = self._canvas_points[len_p - 2]

            if cx == tx and cy == ty and len_p > 2:
                stop = True
            else:
                self._canvas_points.append(self._canvas_points[len_p - 1])
                self._canvas_points[len_p - 1] = (cx, cy)

                len_ip = len(self._image_points)
                self._image_points.append(self._image_points[len_ip - 1])
                self._image_points[len_ip - 1] = (px, py)

        # Finish
        if len(self._canvas_points) >= 4 or stop:
            # Calculate segments count.
            max_segments = 0
            points_len = len(self._image_points)
            for ii, ip in enumerate(self._image_points):
                if ii < points_len - 1:
                    max_segments += max(
                        abs(self._image_points[ii][0] - self._image_points[ii + 1][0]),
                        abs(self._image_points[ii][1] - self._image_points[ii + 1][1]),
                    )
            max_segments = max_segments // 3
            max_segments = max(max_segments, 32)

            # Draw on picture.
            ts = [t / max_segments for t in range(int(max_segments + 1))]
            b = make_bezier(self._image_points)
            points = b(ts)
            points_len = len(points)

            color = self._get_tool_main_color()

            if self._canvas.selected_mask_img is None:
                tmp_image = self._canvas.image
                tmp_draw = ImageDraw.Draw(tmp_image)
            else:
                tmp_image = self._canvas.image.copy()
                tmp_draw = ImageDraw.Draw(tmp_image)

            for it, tt in enumerate(points):
                if it < points_len - 1:
                    bh_draw_line(
                        tmp_draw,
                        int(tt[0]),
                        int(tt[1]),
                        int(points[it + 1][0]),
                        int(points[it + 1][1]),
                        color,
                        state.tool_size,
                        state.brush_shape,
                        state.current_tool,
                    )

            if self._canvas.selected_mask_img is None:
                pass
            else:
                self._canvas.image.paste(tmp_image, (0, 0), self._canvas.selected_mask_img)
                del tmp_image

            self._canvas.delete(self._shape_id)
            self._canvas.update_canvas()
            self._record_action()

            self._canvas_points = []
            self._image_points = []
            self._shape_id = None
