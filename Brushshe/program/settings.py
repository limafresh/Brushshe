# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import platform
import webbrowser
from collections import deque
from tkinter import filedialog

import customtkinter as ctk
from constants import Constants
from PIL import ImageTk
from ui import IntSpinbox, Scroll
from utils.config_loader import config, save_config
from utils.resource import resource
from utils.translator import _


class Settings(ctk.CTkToplevel):
    def __init__(self, master, logic, tools_frame: ctk.CTkFrame):
        super().__init__(master)

        self.geometry("400x650")
        self.title(_("Settings"))

        self.iconpath = ImageTk.PhotoImage(file=resource("assets/icons/icon.png"))
        self.wm_iconbitmap()
        self.after(300, lambda: self.iconphoto(False, self.iconpath))

        self.transient(master)

        self.logic = logic
        self.tools_frame = tools_frame

        self._scrollable_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scrollable_frame.pack(padx=10, pady=10, fill="both", expand=True)
        Scroll(self._scrollable_frame)

        # --- Theme ---
        theme_frame = self._create_section("Theme")

        theme_segmented_button = ctk.CTkSegmentedButton(
            theme_frame,
            values=[_("System"), _("Light"), _("Dark")],
            command=self._change_theme,
        )
        theme_segmented_button.set(_(config.get("Brushshe", "theme").capitalize()))
        theme_segmented_button.pack(padx=10, pady=10)

        # --- Maximum undo/redo levels ---
        undo_levels_frame = self._create_section("Maximum undo/redo levels")

        self._undo_levels_spinbox = IntSpinbox(undo_levels_frame)
        self._undo_levels_spinbox.pack(padx=10, pady=10)
        self._undo_levels_spinbox.set(self.logic.undo_stack.maxlen)

        ctk.CTkButton(undo_levels_frame, text=_("Apply"), command=self._change_undo_levels).pack(padx=10, pady=10)

        # --- Grid step ---
        grid_step_frame = self._create_section("Grid step")

        self._grid_step_spinbox = IntSpinbox(grid_step_frame)
        self._grid_step_spinbox.pack(padx=10, pady=10)
        self._grid_step_spinbox.set(self.logic.ui.canvas.grid_step)

        ctk.CTkButton(grid_step_frame, text=_("Apply"), command=self._change_grid_step).pack(padx=10, pady=10)

        # --- Smoothing for brush/eraser ---
        smooth_frame = self._create_section()

        self.smooth_var = ctk.BooleanVar(value=self.logic.paint_tools.is_brush_smoothing)
        ctk.CTkSwitch(
            smooth_frame,
            text=_("Smoothing for brush/eraser"),
            variable=self.smooth_var,
            command=self._smooth_switch_event,
        ).pack(padx=10, pady=10)

        ctk.CTkLabel(smooth_frame, text=_("Brush smoothing quality")).pack(padx=10, pady=10)

        bsq_slider = ctk.CTkSlider(smooth_frame, from_=1, to=64, command=self._bsq_event)
        bsq_slider.set(self.logic.paint_tools.brush_smoothing_quality)
        bsq_slider.pack(padx=10, pady=10)

        ctk.CTkLabel(smooth_frame, text=_("Brush smoothing factor (weight)")).pack(padx=10, pady=1)

        bsf_slider = ctk.CTkSlider(smooth_frame, from_=3, to=64, command=self._bsf_event)
        bsf_slider.set(self.logic.paint_tools.brush_smoothing_factor)
        bsf_slider.pack(padx=10, pady=10)

        # --- Mask ---
        mask_frame = self._create_section("Mask")

        self.mask_var = ctk.IntVar(value=config.getint("Brushshe", "mask"))
        mask_types = [("Display as fill", 0), ("Display as ants", 1)]
        for name, value in mask_types:
            ctk.CTkRadioButton(
                mask_frame,
                text=_(name),
                variable=self.mask_var,
                value=value,
                command=self._mask_radiobutton_event,
            ).pack(padx=10, pady=10)

        # --- Palette ---
        palette_frame = self._create_section("Palette")

        self.palette_var = ctk.StringVar(value=config.get("Brushshe", "palette"))
        for palette_name in Constants.STANDARD_PALETTES:
            ctk.CTkRadioButton(
                palette_frame,
                text=_(palette_name.capitalize()),
                variable=self.palette_var,
                value=palette_name,
                command=self._palette_radiobutton_event,
            ).pack(padx=10, pady=10)

        # --- Autosave ---
        autosave_frame = self._create_section()

        ctk.CTkSwitch(
            autosave_frame,
            text=_("Autosave"),
            variable=self.logic.autosave_var,
            command=lambda: save_config("autosave", str(self.logic.autosave_var.get())),
        ).pack(padx=10, pady=10)

        # --- Color theme ---
        color_theme_frame = self._create_section("Color theme")

        color_theme_optionmenu = ctk.CTkOptionMenu(
            color_theme_frame, values=self.logic.color_themes, command=self._color_theme_optionmenu_callback
        )
        color_theme_optionmenu.set(config.get("Brushshe", "color_theme"))
        color_theme_optionmenu.pack(padx=10, pady=10)

        ctk.CTkButton(color_theme_frame, text=_("Set custom theme from file"), command=self._set_theme_from_file).pack(
            padx=10, pady=10
        )

        ctk.CTkLabel(color_theme_frame, text=_("A restart is required")).pack(padx=10, pady=10)

        # --- Language ---
        language_frame = self._create_section("Language")

        language_optionmenu = ctk.CTkOptionMenu(
            language_frame, values=list(Constants.LANGUAGES.keys()), command=self._language_optionmenu_callback
        )
        language_optionmenu.pack(padx=10, pady=10)
        language_key = next(
            (k for k, v in Constants.LANGUAGES.items() if v == config.get("Brushshe", "language")), None
        )
        language_optionmenu.set(language_key)

        ctk.CTkButton(
            language_frame, text=_("Set custom language from file"), command=self._set_language_from_file
        ).pack(padx=10, pady=10)

        ctk.CTkLabel(language_frame, text=_("A restart is required")).pack(padx=10, pady=10)

        # --- Title menu ---
        title_menu_frame = ctk.CTkFrame(self._scrollable_frame)

        ctk.CTkCheckBox(
            title_menu_frame,
            text=_("Use title menu"),
            variable=self.logic.use_title_menu,
            command=lambda: save_config("use_title_menu", str(self.logic.use_title_menu.get())),
        ).pack(padx=10, pady=10)

        ctk.CTkLabel(title_menu_frame, text=_("A restart is required")).pack(padx=10, pady=10)

        if platform.system() == "Windows":
            title_menu_frame.pack(padx=10, pady=10, fill="x")

        # --- Hide left toolbar ---
        hide_left_toolbar_frame = self._create_section()

        self.hide_left_toolbar_var = ctk.BooleanVar(value=self.logic.panels.is_left_toolbar_hidden)
        ctk.CTkCheckBox(
            hide_left_toolbar_frame,
            text=_("Hide left toolbar"),
            variable=self.hide_left_toolbar_var,
            command=self._left_toolbar_checkbox_event,
        ).pack(padx=10, pady=10)

        self._hide_left_toolbar_restart_label = ctk.CTkLabel(hide_left_toolbar_frame, text=_("A restart is required"))

        # --- Last frame ---
        last_frame = self._create_section()

        ctk.CTkButton(last_frame, text=_("Reset left toolbar config"), command=self._reset_left_toolbar_config).pack(
            padx=10, pady=10
        )

        ctk.CTkButton(
            last_frame,
            text=f"{_('Check new versions (yours is')} {Constants.VERSION})",
            command=lambda: webbrowser.open(r"https://github.com/limafresh/Brushshe/releases"),
        ).pack(padx=10, pady=10)

        ctk.CTkCheckBox(
            last_frame,
            text=_("Reset settings after exiting"),
            variable=self.logic.is_reset_settings_after_exiting,
        ).pack(padx=10, pady=10)

    def _create_section(self, name: str | None = None) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._scrollable_frame)
        frame.pack(padx=10, pady=10, fill="x")

        if name is not None:
            ctk.CTkLabel(frame, text=_(name)).pack(padx=10, pady=10)

        return frame

    def _change_theme(self, value: str):
        mode = {_("Light"): "light", _("Dark"): "dark"}.get(value, "system")
        ctk.set_appearance_mode(mode)
        save_config("theme", mode)

    def _change_undo_levels(self):
        value = self._undo_levels_spinbox.get()
        self.logic.undo_stack = deque(self.logic.undo_stack, maxlen=value)
        self.logic.redo_stack = deque(self.logic.redo_stack, maxlen=value)
        save_config("undo_levels", str(value))

    def _change_grid_step(self):
        self.logic.ui.canvas.grid_step = self._grid_step_spinbox.get()
        self.logic.ui.canvas.update_canvas()
        save_config("grid_step", str(self.logic.ui.canvas.grid_step))

    def _smooth_switch_event(self):
        self.logic.paint_tools.is_brush_smoothing = self.smooth_var.get()
        save_config("smoothing", str(self.logic.paint_tools.is_brush_smoothing))

    def _bsq_event(self, value):
        self.logic.paint_tools.brush_smoothing_quality = int(value)
        save_config("brush_smoothing_quality", str(self.logic.paint_tools.brush_smoothing_quality))

    def _bsf_event(self, value):
        self.logic.paint_tools.brush_smoothing_factor = int(value)
        save_config("brush_smoothing_factor", str(self.logic.paint_tools.brush_smoothing_factor))

    def _mask_radiobutton_event(self):
        self.logic.selection.set_mask_type(self.mask_var.get())
        save_config("mask", str(self.mask_var.get()))

    def _palette_radiobutton_event(self):
        self.logic.panels.import_palette(resource(f"assets/palettes/{self.palette_var.get()}_palette.hex"))
        save_config("palette", self.palette_var.get())

    def _color_theme_optionmenu_callback(self, choice):
        save_config("color_theme", choice)

    def _set_theme_from_file(self):
        file_path = filedialog.askopenfilename(title=_("Set custom theme from file"), filetypes=([("JSON", "*.json")]))
        if file_path:
            save_config("color_theme", file_path)

    def _language_optionmenu_callback(self, choice):
        save_config("language", Constants.LANGUAGES.get(choice))

    def _set_language_from_file(self):
        file_path = filedialog.askopenfilename(
            title=_("Set custom language from file"), filetypes=([("JSON", "*.json")])
        )
        if file_path:
            save_config("language", file_path)

    def _left_toolbar_checkbox_event(self):
        save_config("hide_left_toolbar", str(self.hide_left_toolbar_var.get()))
        self.logic.panels.is_left_toolbar_hidden = self.hide_left_toolbar_var.get()
        if self.logic.panels.is_left_toolbar_hidden:
            self.tools_frame.pack_forget()
            self._hide_left_toolbar_restart_label.pack_forget()
        else:
            self._hide_left_toolbar_restart_label.pack(padx=10, pady=10)

    def _reset_left_toolbar_config(self):
        save_config("left_toolbar_config", "default")
        self.logic.panels.set_left_toolbar(need_choose_file=False)
