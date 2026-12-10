# Original Author: Akash Bora (Akascape)
# Contributors: Victor Vimbert-Guerlais (helloHackYnow)
# Modified by Brushshe developers for Brushshe app

# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math
import random
from colorsys import rgb_to_hsv
from tkinter import Canvas, Event

import customtkinter as ctk
from PIL import Image, ImageTk
from utils.common import resource
from utils.translator import _


class AskColor(ctk.CTkToplevel):
    _DEFAULT_RGB = (255, 255, 255)

    def __init__(self, title: str = "Choose Color", initial_color: str | None = None):
        super().__init__()

        self.title(title)
        self.resizable(width=False, height=False)
        self.transient(self.master)
        self.lift()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.after(10)
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        self._icon = ImageTk.PhotoImage(file=resource("assets/icons/icon.png"))
        self.wm_iconbitmap()
        self.after(300, lambda: self.iconphoto(False, self._icon))

        self._hex_color: str = "#ffffff"
        self._rgb_color: list = list(self._DEFAULT_RGB)
        self._image_dimension: int = self._apply_window_scaling(250)
        self._target_dimension: int = self._apply_window_scaling(20)

        self._prepare_ui()
        self._build_ui()

        self._set_initial_color(initial_color)
        self.after(150, lambda: self._entry.focus())
        self.grab_set()

    def _prepare_ui(self):
        self._wheel_img = Image.open(resource("assets/icons/color_wheel.png")).resize(
            (self._image_dimension, self._image_dimension), Image.Resampling.LANCZOS
        )
        self._target_img = Image.open(resource("assets/icons/target.png")).resize(
            (self._target_dimension, self._target_dimension), Image.Resampling.LANCZOS
        )

        self._brightness_slider_var = ctk.IntVar()
        self._brightness_slider_var.set(255)

        self._wheel_img_tmp = self._get_real_circuit(self._wheel_img, self._brightness_slider_var.get())

        self._wheel_img_tk = ImageTk.PhotoImage(self._wheel_img_tmp)
        self._target_img_tk = ImageTk.PhotoImage(self._target_img)

    def _build_ui(self):
        frame = ctk.CTkFrame(master=self)
        frame.grid(padx=10, pady=10, sticky="nswe")

        self._canvas = Canvas(
            frame,
            height=self._image_dimension,
            width=self._image_dimension,
            highlightthickness=0,
            bg=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"]),
        )
        self._canvas.pack(padx=10, pady=10)
        self._canvas.bind("<Button-1>", self._on_mouse_drag)
        self._canvas.bind("<B1-Motion>", self._on_mouse_drag)

        self._wheel_img_tk_canvas_id = self._canvas.create_image(
            self._image_dimension / 2, self._image_dimension / 2, image=self._wheel_img_tk
        )

        self._slider = ctk.CTkSlider(
            master=frame,
            height=20,
            border_width=1,
            button_length=15,
            progress_color=self._hex_color,
            from_=0,
            to=255,
            variable=self._brightness_slider_var,
            number_of_steps=256,
            command=lambda x: self._update_colors(),
        )
        self._slider.pack(fill="both", padx=10, pady=10)

        self._entry = ctk.CTkEntry(master=frame, text_color="black", fg_color=self._hex_color)
        self._entry.pack(fill="both", padx=10, pady=10)
        self._entry.insert(0, self._hex_color)
        self._entry.bind("<Return>", self._entry_return)

        ctk.CTkButton(master=frame, text=_("Random color"), command=self._random_color_choice).pack(
            fill="both", padx=10, pady=10
        )

        ctk.CTkButton(master=frame, text="OK", command=self._ok_event).pack(fill="both", padx=10, pady=10)

    def _entry_return(self, event: Event):
        if self._hex_color != self._entry.get():
            self._set_initial_color(self._entry.get())

    def get(self) -> str:
        self._color = self._entry._fg_color
        self.master.wait_window(self)

        return self._color

    def _random_color_choice(self):
        self._entry.delete(0, ctk.END)
        self._entry.insert(0, f"#{random.randint(0, 0xFFFFFF):06x}")
        self._ok_event()

    def _ok_event(self, event: Event | None = None):
        try:
            self._entry.configure(fg_color=self._entry.get())
            self._color = self._entry.get()
            self.winfo_rgb(self._color)
        except Exception:
            self._entry.configure(fg_color="red")
            return
        self.grab_release()
        self.destroy()
        del self._wheel_img
        del self._target_img
        del self._wheel_img_tmp
        del self._wheel_img_tk
        del self._target_img_tk

    def _on_closing(self):
        self._color = None
        self.grab_release()
        self.destroy()
        del self._wheel_img
        del self._target_img
        del self._wheel_img_tmp
        del self._wheel_img_tk
        del self._target_img_tk

    def _get_real_circuit(self, img: Image.Image, brightness: int) -> Image.Image:
        brightness = min(brightness, 255)
        brightness = max(brightness, 0)
        source = img.split()
        r = source[0].point(lambda i: i * brightness / 255)
        g = source[1].point(lambda i: i * brightness / 255)
        b = source[2].point(lambda i: i * brightness / 255)

        return Image.merge(img.mode, (r, g, b, source[3]))  # rgba

    def _update_wheel(self, x: float, y: float):
        self._canvas.delete("all")
        self._wheel_img_tmp = self._get_real_circuit(self._wheel_img, self._brightness_slider_var.get())
        self._wheel_img_tk = ImageTk.PhotoImage(self._wheel_img_tmp)
        self._wheel_img_tk_canvas_id = self._canvas.create_image(
            self._image_dimension / 2,
            self._image_dimension / 2,
            image=self._wheel_img_tk,
        )
        d_from_center = math.sqrt(((self._image_dimension / 2) - x) ** 2 + ((self._image_dimension / 2) - y) ** 2)
        if d_from_center < self._image_dimension / 2:
            self._target_img_tk_x, self._target_img_tk_y = x, y
        else:
            self._target_img_tk_x, self._target_img_tk_y = self._projection_on_circle(
                x, y, self._image_dimension / 2, self._image_dimension / 2, self._image_dimension / 2 - 1
            )
        self._wheel_img_tk_target_id = self._canvas.create_image(
            self._target_img_tk_x, self._target_img_tk_y, image=self._target_img_tk
        )

    def _on_mouse_drag(self, event: Event):
        x = event.x
        y = event.y

        self._update_wheel(x, y)
        self._get_target_color()
        self._update_colors()

    def _get_target_color(self):
        try:
            x = int(self._target_img_tk_x)
            y = int(self._target_img_tk_y)
            if x < 0 or y < 0 or x >= self._wheel_img.width or y >= self._wheel_img.height:
                raise IndexError
            self._rgb_color = self._wheel_img.getpixel((x, y))

            r = self._rgb_color[0]
            g = self._rgb_color[1]
            b = self._rgb_color[2]
            self._rgb_color = [r, g, b]

        except (AttributeError, IndexError, ValueError):
            self._rgb_color = list(self._DEFAULT_RGB)

    def _update_colors(self):
        brightness = self._brightness_slider_var.get()

        self._wheel_img_tmp = self._get_real_circuit(self._wheel_img, self._brightness_slider_var.get())
        self._wheel_img_tk = ImageTk.PhotoImage(self._wheel_img_tmp)
        self._canvas.itemconfig(self._wheel_img_tk_canvas_id, image=self._wheel_img_tk)

        self._get_target_color()

        r = int(self._rgb_color[0] * (brightness / 255))
        g = int(self._rgb_color[1] * (brightness / 255))
        b = int(self._rgb_color[2] * (brightness / 255))

        self._rgb_color = [r, g, b]

        self._update_slider()

    def _update_slider(self):
        self._hex_color = "#{:02x}{:02x}{:02x}".format(*self._rgb_color)

        self._slider.configure(progress_color=self._hex_color)
        self._entry.configure(fg_color=self._hex_color)

        self._entry.delete(0, ctk.END)
        self._entry.insert(0, str(self._hex_color))

        if self._brightness_slider_var.get() < 120:
            self._entry.configure(text_color="white")
        else:
            self._entry.configure(text_color="black")

        if str(self._entry._fg_color) == "black":
            self._entry.configure(text_color="white")

    def _projection_on_circle(
        self, point_x: float, point_y: float, circle_x: float, circle_y: float, radius: float
    ) -> tuple[float, float]:
        angle = math.atan2(point_y - circle_y, point_x - circle_x)
        projection_x = circle_x + radius * math.cos(angle)
        projection_y = circle_y + radius * math.sin(angle)

        return projection_x, projection_y

    def _set_initial_color(self, initial_color: str | None):
        if initial_color:
            try:
                rgb = self.winfo_rgb(initial_color)
                r = math.floor(rgb[0] / 256)
                g = math.floor(rgb[1] / 256)
                b = math.floor(rgb[2] / 256)
            except ValueError:
                return
            except Exception:
                self._entry.configure(fg_color="red")
                return

            self._hex_color = f"#{r:02x}{g:02x}{b:02x}"

            h, s, v = rgb_to_hsv(r, g, b)

            radius = self._image_dimension / 2
            cr = s * radius
            # angle = (1 - h) * (2 * math.pi)
            angle = h * (2 * math.pi) - math.pi  # For current image wheel
            mid_x = self._image_dimension / 2
            mid_y = self._image_dimension / 2
            x_offset = math.cos(angle) * cr
            y_offset = math.sin(angle) * cr
            x = mid_x + x_offset
            y = mid_y + y_offset

            self._rgb_color = [r, g, b]
            self._brightness_slider_var.set(v)
            self._update_slider()
            self._update_wheel(x, y)
