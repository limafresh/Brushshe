# Any copyright is dedicated to the Public Domain.
# https://creativecommons.org/publicdomain/zero/1.0/

"""
CustomTkinter Messagebox
Author: Akash Bora
Modified by Brushshe developers
"""

import os
import sys
import webbrowser
from tkinter import Event
from typing import Any

import customtkinter as ctk
from constants import Constants
from PIL import Image, ImageTk
from utils.translator import _


class Messagebox(ctk.CTkToplevel):
    _BORDER_WIDTH = 1
    _BUTTON_HEIGHT = 28

    def __init__(
        self,
        width: int = 400,
        height: int = 200,
        title: str = "Messagebox",
        message: str = "This is a Messagebox!",
        options: list[str] | None = None,
        icon: str = "success",
        icon_size: tuple[int, int] = (100, 100),
    ):
        super().__init__()

        self._icons: dict[str, ctk.CTkImage | None] = {
            "success": None,
            "error": None,
            "question": None,
            "brucklin": None,
        }
        self._icon_bitmap: dict[str, ImageTk.PhotoImage] = {}
        self._oldx: int | float = 0
        self._oldy: int | float = 0
        self._height: int = height

        spawn_x = int((self.winfo_screenwidth() - width) / 2)
        spawn_y = int((self.winfo_screenheight() - height) / 2)
        corner_radius = 15
        button_width = width / 4
        button_color = self._theme_color("CTkButton", "fg_color")
        bg_color = self._theme_color("CTkFrame", "fg_color")
        fg_color = self._theme_color("CTkFrame", "top_fg_color")
        title_color = self._theme_color("CTkLabel", "text_color")
        button_text_color = self._theme_color("CTkButton", "text_color")
        button_hover_color = self._theme_color("CTkButton", "hover_color")
        option_1, option_2, option_3 = None, None, None

        self.geometry(f"{width}x{height}+{spawn_x}+{spawn_y}")
        self.title(title)
        self.resizable(width=False, height=False)
        self.overrideredirect(1)
        self.attributes("-topmost", True)

        if sys.platform.startswith("win"):
            transparent_color = self._apply_appearance_mode(self.cget("fg_color"))
            self.attributes("-transparentcolor", transparent_color)
        elif sys.platform.startswith("darwin"):
            transparent_color = "systemTransparent"
            self.attributes("-transparent", True)
        else:
            transparent_color = "#000001"
            corner_radius = 0

        self.lift()
        self.configure(background=transparent_color)
        self.protocol("WM_DELETE_WINDOW", self._button_event)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._x = self.winfo_x()
        self._y = self.winfo_y()

        if options is None:
            options = ["OK"]
        try:
            option_1 = options[-1]
            option_2 = options[-2]
            option_3 = options[-3]
        except IndexError:
            pass

        if sys.platform.startswith("win"):
            if bg_color == transparent_color or fg_color == transparent_color:
                self.configure(fg_color="#000001")
                transparent_color = "#000001"
                self.attributes("-transparentcolor", transparent_color)

        frame_top = ctk.CTkFrame(
            self,
            corner_radius=corner_radius,
            width=width,
            border_width=self._BORDER_WIDTH,
            bg_color=transparent_color,
            fg_color=bg_color,
            border_color=self._theme_color("CTkFrame", "border_color"),
        )
        frame_top.grid(sticky="nswe")
        frame_top.grid_columnconfigure((1, 2, 3), weight=1)
        frame_top.grid_rowconfigure((0, 1, 2), weight=1)
        frame_top.bind("<B1-Motion>", self._move_window)
        frame_top.bind("<ButtonPress-1>", self._oldxyset)

        ctk.CTkButton(
            frame_top,
            corner_radius=10,
            width=0,
            height=0,
            hover=False,
            border_width=0,
            text_color=title_color,
            text="✕",
            fg_color="transparent",
            command=self._button_event,
        ).grid(row=0, column=5, sticky="ne", padx=5 + self._BORDER_WIDTH, pady=5 + self._BORDER_WIDTH)

        title_label = ctk.CTkLabel(frame_top, width=1, text=title, text_color=title_color)
        title_label.grid(row=0, column=0, columnspan=6, sticky="nw", padx=(15, 30), pady=5)
        title_label.bind("<B1-Motion>", self._move_window)
        title_label.bind("<ButtonPress-1>", self._oldxyset)

        info = ctk.CTkButton(
            frame_top,
            width=1,
            height=height / 2,
            corner_radius=0,
            text=message,
            fg_color=fg_color,
            hover=False,
            text_color=self._theme_color("CTkLabel", "text_color"),
            image=self._load_icon(icon, icon_size),
        )
        info._text_label.configure(wraplength=width / 2, justify="left")
        info.grid(row=1, column=0, columnspan=6, sticky="nwes", padx=self._BORDER_WIDTH)

        if info._text_label.winfo_reqheight() > height / 2:
            height_offset = int((info._text_label.winfo_reqheight()) - (height / 2) + height)
            self.geometry(f"{width}x{height_offset}")

        self._button_1 = ctk.CTkButton(
            frame_top,
            text=option_1,
            fg_color=button_color,
            width=button_width,
            text_color=button_text_color,
            hover_color=button_hover_color,
            height=self._BUTTON_HEIGHT,
            command=lambda: self._button_event(option_1),
        )

        if option_2:
            self._button_2 = ctk.CTkButton(
                frame_top,
                text=option_2,
                fg_color=button_color,
                width=button_width,
                text_color=button_text_color,
                hover_color=button_hover_color,
                height=self._BUTTON_HEIGHT,
                command=lambda: self._button_event(option_2),
            )
        if option_3:
            self._button_3 = ctk.CTkButton(
                frame_top,
                text=option_3,
                fg_color=button_color,
                width=button_width,
                text_color=button_text_color,
                hover_color=button_hover_color,
                height=self._BUTTON_HEIGHT,
                command=lambda: self._button_event(option_3),
            )

        frame_top.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)
        columns = [4, 2, 0]
        span = 2
        self._button_1.grid(row=2, column=columns[0], columnspan=span, sticky="news", padx=(0, 10), pady=10)
        if option_2:
            self._button_2.grid(row=2, column=columns[1], columnspan=span, sticky="news", padx=10, pady=10)
        if option_3:
            self._button_3.grid(row=2, column=columns[2], columnspan=span, sticky="news", padx=(10, 0), pady=10)

        if self.winfo_exists():
            self.grab_set()

        self.bell()

    def _theme_color(self, widget_name: str, key: str) -> Any:
        return self._apply_appearance_mode(ctk.ThemeManager.theme[widget_name][key])

    def _load_icon(self, icon: str, icon_size: tuple[int, int]) -> ctk.CTkImage:
        if icon not in self._icons or self._icons[icon] is None:
            if icon in ["success", "error", "question", "brucklin"]:
                image_path = os.path.join(
                    os.path.dirname(os.path.realpath(__file__)), os.pardir, "assets", "icons", icon + ".png"
                )
            else:
                image_path = icon
            if icon_size:
                size_height = min(icon_size[1], self._height - 100)
                size = (icon_size[0], size_height)
            else:
                size = (self._height / 4, self._height / 4)
            self._icons[icon] = ctk.CTkImage(Image.open(image_path), size=size)
            self._icon_bitmap[icon] = ImageTk.PhotoImage(file=image_path)
        if not sys.platform.startswith("darwin"):
            self.after(200, lambda: self.iconphoto(False, self._icon_bitmap[icon]))
        return self._icons[icon]

    def get(self) -> str | None:
        if self.winfo_exists():
            self.master.wait_window(self)
        return self._chosen_button_text

    def _oldxyset(self, event: Event):
        self._oldx = event.x
        self._oldy = event.y

    def _move_window(self, event: Event):
        self._y = event.y_root - self._oldy
        self._x = event.x_root - self._oldx
        self.geometry(f"+{self._x}+{self._y}")

    def _button_event(self, text: str | None = None):
        try:
            self._button_1.configure(state="disabled")
            self._button_2.configure(state="disabled")
            self._button_3.configure(state="disabled")
        except AttributeError:
            pass

        self.grab_release()
        self.destroy()
        self._chosen_button_text = text


# --- Reusable message templates and "About" ---


def save_file_error(error: str) -> Messagebox:
    save_file_error_msg = Messagebox(
        title=_("Oh, unfortunately, it happened"),
        message=f"{_('Error - cannot save file:')} {error}",
        icon="error",
    )
    return save_file_error_msg


def open_file_error(error: str) -> Messagebox:
    open_file_error_msg = Messagebox(
        title=_("Oh, unfortunately, it happened"),
        message=f"{_('Error - cannot open file:')} {error}",
        icon="error",
    )
    return open_file_error_msg


def about_brushshe():
    about_text = _(
        "Brushshe is a painting program where you can create whatever you like.\n\n"
        "An eagle named Brucklin is its mascot.\n\n"
    )
    about_msg = Messagebox(
        title=_("About program"),
        message=about_text + Constants.VERSION,
        icon="brucklin",
        icon_size=(150, 191),
        options=["GitHub", "OK"],
        height=400,
    )
    if about_msg.get() == "GitHub":
        webbrowser.open(r"https://github.com/limafresh/Brushshe")
