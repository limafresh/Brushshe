# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math
import time
from collections.abc import Callable
from tkinter import Canvas

from core.bhcomposer import BhComposer
from PIL import Image, ImageTk
from utils.config_loader import config


class BrCanvas(Canvas):
    TAG = "tools"

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        # Max tail can not be more 4 MB = 1024 (width) x 1024 (height) x 4 (rgba).
        # _tail_size: Max = 1024. Default = 128. Min = 16.
        self._tail_size = 128
        # If None - no crop, if set - need check out of crop.
        self._tails_area = None

        self.grid_step = config.getint("Brushshe", "grid_step")
        self.is_grid_visible = False

        self.zoom = 1
        self.selected_mask_img = None  # Can be gray_image or None
        self.image = None
        self.canvas_image = None

        self.composer = BhComposer(0, 0)  # Empty init.
        self.composer.mask_type = 0  # Type: 0 - fill, 1 - ants

        self.after_force_resize: Callable | None = None

        self.keep_events = []

        for event, command in [
            ("<Button-2>", self._begin_moving),
            ("<B2-Motion>", self._continue_moving),
            # Scroll on mouse
            # Windows
            ("<MouseWheel>", self._scroll_on_y),
            ("<Shift-MouseWheel>", self._scroll_on_x),
            # Linux
            ("<Button-4>", self._scroll_on_y),
            ("<Button-5>", self._scroll_on_y),
            ("<Shift-Button-4>", self._scroll_on_x),
            ("<Shift-Button-5>", self._scroll_on_x),
        ]:
            self.bind(event, command)
            self.keep_events.append(event)

    def v_scrollbar_command(self, a, b, c=None):
        self.yview(a, b, c)
        if self._tails_area is not None and self._get__tails_area() != self._tails_area:
            self.update_canvas()

    def h_scrollbar_command(self, a, b, c=None):
        self.xview(a, b, c)
        if self._tails_area is not None and self._get__tails_area() != self._tails_area:
            self.update_canvas()

    def _scroll_on_y(self, event):
        if event.num == 5 or event.delta < 0:
            count = 1
        if event.num == 4 or event.delta > 0:
            count = -1
        self.yview_scroll(count, "units")
        if self._tails_area is not None and self._get__tails_area() != self._tails_area:
            self.update_canvas()

    def _scroll_on_x(self, event):
        if event.num == 5 or event.delta < 0:
            count = 1
        if event.num == 4 or event.delta > 0:
            count = -1
        self.xview_scroll(count, "units")
        if self._tails_area is not None and self._get__tails_area() != self._tails_area:
            self.update_canvas()

    def _begin_moving(self, event):
        self.scan_mark(event.x, event.y)

    def _continue_moving(self, event):
        self.scan_dragto(event.x, event.y, gain=1)
        if self._tails_area is not None and self._get__tails_area() != self._tails_area:
            self.update_canvas()

    def zoom_in(self, event=None):
        self.delete(self.TAG)

        if 1 < self.zoom < 2:  # Need if zoom not integer but more 1 and less 2
            self.zoom = 1
        if 1 <= self.zoom < 12:
            self.zoom += 1
        elif self.zoom < 1:
            self.zoom *= 2

        self._force_resize_with_correct()
        self.update_canvas()

    def zoom_out(self, event=None):
        self.delete(self.TAG)

        if 1 < self.zoom:
            self.zoom -= 1
        elif 0.05 < self.zoom <= 1:  # Zooming limited down by 0.05.
            self.zoom /= 2

        self._force_resize_with_correct()
        self.update_canvas()

    def reset_zoom(self, event=None):
        self.delete(self.TAG)

        self.zoom = 1

        self._force_resize_with_correct()
        self.update_canvas()

    def to_pict_xy(self, x, y, f=False):
        if f:
            return self.canvasx(x) / self.zoom, self.canvasy(y) / self.zoom
        return self.canvasx(x) // self.zoom, self.canvasy(y) // self.zoom

    def update_canvas(self):
        # Debug
        # t1 = time.perf_counter(), time.process_time()

        self._tailing_update()
        self._draw_grid()

        # Debug
        # t2 = time.perf_counter(), time.process_time()
        # print(f" Real time: {t2[0] - t1[0]:.6f} sec. CPU time: {t2[1] - t1[1]:.6f} sec")

        self.timer_mask_last_update = int(time.time() * 1000)  # Set current time in ms

    def _tailing_update(self):
        if self.zoom < 1:
            # https://pillow.readthedocs.io/en/stable/handbook/concepts.html#concept-filters
            canvas_image = self.image.resize(
                (math.ceil(self.image.width * self.zoom), math.ceil(self.image.height * self.zoom)), Image.BOX
            )
            if self.selected_mask_img is None:
                mask_image = None
            else:
                mask_image = self.selected_mask_img.resize(
                    (
                        math.ceil(self.selected_mask_img.width * self.zoom),
                        math.ceil(self.selected_mask_img.height * self.zoom),
                    ),
                    Image.NEAREST,
                )

            tails_area = None

            self.composer.set_l_image(canvas_image)
            self.composer.set_mask_image(mask_image, tails_area)

            compose_image = self.composer.get_compose_image(0, 0, canvas_image.width - 1, canvas_image.height - 1)

            self.img_tk = ImageTk.PhotoImage(compose_image)
            self.itemconfig(self.canvas_image, image=self.img_tk)
            self.moveto(self.canvas_image, 0, 0)
            self._tails_area = tails_area

            return

        else:  # data.zoom > 1 or data.zoom = 1:
            # It work incorrect at this implementation for zoom < 1.

            cw_full = math.ceil(self.image.width * self.zoom)
            ch_full = math.ceil(self.image.height * self.zoom)

            (x1, y1, x2, y2) = self._get__tails_area()

            # Check, maybe the image all on canvas.
            if x1 == 0 and y1 == 0 and x2 == cw_full - 1 and y2 == ch_full - 1:
                x1_correct = 0
                y1_correct = 0
                dx = 0
                dy = 0
                tmp_canvas_image = self.image
                tmp_mask_image = self.selected_mask_img
            else:
                tiles_xy_on_image = (
                    math.floor(x1 / self.zoom),
                    math.floor(y1 / self.zoom),
                    math.floor(x2 / self.zoom) + 1,
                    math.floor(y2 / self.zoom) + 1,
                )

                # Subpixel correct.
                x1_correct = tiles_xy_on_image[0] * self.zoom
                y1_correct = tiles_xy_on_image[1] * self.zoom

                dx = math.floor(x1 - x1_correct)
                dy = math.floor(y1 - y1_correct)

                # # Debug
                # print((x1, y1, x2, y2), tiles_xy_on_image, (x1_correct, y1_correct), (dx, dy))

                tmp_canvas_image = self.image.crop(tiles_xy_on_image)
                if self.selected_mask_img is None:
                    tmp_mask_image = None
                else:
                    tmp_mask_image = self.selected_mask_img.crop(tiles_xy_on_image)

            r_w = math.floor(tmp_canvas_image.width * self.zoom)
            r_h = math.floor(tmp_canvas_image.height * self.zoom)
            r_w = max(r_w, 1)
            r_h = max(r_h, 1)

            canvas_image = tmp_canvas_image.resize((r_w, r_h), Image.NEAREST)
            if tmp_mask_image is None:
                mask_image = None
            else:
                mask_image = tmp_mask_image.resize((r_w, r_h), Image.NEAREST)

            tails_area = (x1, y1, x2, y2)

            self.composer.set_l_image(canvas_image)
            self.composer.set_mask_image(mask_image, tails_area)

            compose_image = self.composer.get_compose_image(x1, y1, x2 + dx, y2 + dy)

            self.img_tk = ImageTk.PhotoImage(compose_image)
            self.itemconfig(self.canvas_image, image=self.img_tk)
            self.moveto(self.canvas_image, x1_correct, y1_correct)
            self._tails_area = tails_area

            return

    def _draw_grid(self):
        self.delete("grid")
        if not getattr(self, "is_grid_visible", False) or self.image is None:
            return

        step = max(4, int(self.grid_step * self.zoom))
        cw_full = math.ceil(self.image.width * self.zoom)
        ch_full = math.ceil(self.image.height * self.zoom)
        dash_pattern = (2, 2)

        for x in range(0, cw_full, step):
            self.create_line(x, 0, x, ch_full, fill="white", width=1, dash=dash_pattern, tags="grid")
            self.create_line(x + 1, 0, x + 1, ch_full, fill="black", width=1, dash=dash_pattern, tags="grid")
        for y in range(0, ch_full, step):
            self.create_line(0, y, cw_full, y, fill="white", width=1, dash=dash_pattern, tags="grid")
            self.create_line(0, y + 1, cw_full, y + 1, fill="black", width=1, dash=dash_pattern, tags="grid")

    def toggle_grid(self):
        self.is_grid_visible = not getattr(self, "is_grid_visible", False)
        self.update_canvas()

    def _get__tails_area(self):
        cw_full = int(self.image.width * self.zoom)
        ch_full = int(self.image.height * self.zoom)

        # Set param canvas with real image size. Not use bbox in this place.
        self.config(scrollregion=(0, 0, cw_full, ch_full), width=cw_full, height=ch_full)

        _iw, _ih = self.image.size
        cx_frame_1, cx_frame_2 = self.xview()
        cy_frame_1, cy_frame_2 = self.yview()

        # Find the area without subpixel correct.
        x1 = math.floor(cx_frame_1 * cw_full / self._tail_size) * self._tail_size
        y1 = math.floor(cy_frame_1 * ch_full / self._tail_size) * self._tail_size
        x2 = math.ceil(cx_frame_2 * cw_full / self._tail_size) * self._tail_size - 1
        y2 = math.ceil(cy_frame_2 * ch_full / self._tail_size) * self._tail_size - 1
        x2 = min(x2, cw_full - 1)
        y2 = min(y2, ch_full - 1)

        return (x1, y1, x2, y2)

    def force_resize(self):
        cw_full = int(self.image.width * self.zoom)
        ch_full = int(self.image.height * self.zoom)

        # Scrollregion begin from the left part of first pixel and tail on the end part of last pixel.
        self.config(
            scrollregion=(0, 0, cw_full, ch_full),
            width=cw_full,
            height=ch_full,
        )

        if self.after_force_resize:
            self.after_force_resize()

    def _force_resize_with_correct(self):
        wd_x_1 = self.winfo_x()
        wd_y_1 = self.winfo_y()

        cx_frame_1, cx_frame_2 = self.xview()
        cy_frame_1, cy_frame_2 = self.yview()
        dx_1 = (cx_frame_2 + cx_frame_1) / 2
        dy_1 = (cy_frame_2 + cy_frame_1) / 2

        self.force_resize()

        cx_frame_1, cx_frame_2 = self.xview()
        cy_frame_1, cy_frame_2 = self.yview()
        dx_2 = (cx_frame_2 + cx_frame_1) / 2
        dy_2 = (cy_frame_2 + cy_frame_1) / 2
        cw_full = int(self.image.width * self.zoom)
        ch_full = int(self.image.height * self.zoom)

        self.scan_mark(int(dx_1 * cw_full - wd_x_1), int(dy_1 * ch_full - wd_y_1))
        self.scan_dragto(int(dx_2 * cw_full), int(dy_2 * ch_full), gain=1)
