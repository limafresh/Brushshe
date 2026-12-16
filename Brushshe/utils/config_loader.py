# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import platform
from configparser import ConfigParser
from pathlib import Path


def write_config():
    with open(config_file_path, "w", encoding="utf-8") as config_file:
        config.write(config_file)


def _load_config():
    config.read(config_file_path)

    default_options = {
        "theme": "System",
        "undo_levels": "10",
        "grid_step": "32",
        "smoothing": "False",
        "brush_smoothing_factor": "10",
        "brush_smoothing_quality": "20",
        "mask": "0",
        "palette": "default",
        "autosave": "False",
        "color_theme": "brushshe_theme",
        "language": "None",
        "left_toolbar_config": "default",
        "use_title_menu": "False",
        "hide_left_toolbar": "False",
    }

    if not config.has_section("Brushshe"):
        config.add_section("Brushshe")

    for option, default_value in default_options.items():
        if not config.has_option("Brushshe", option):
            config.set("Brushshe", option, default_value)

    write_config()


def save_config(option: str, value: str):
    config.set("Brushshe", option, value)
    write_config()


if platform.system() == "Linux":
    _config_dir = Path.home() / ".config" / "brushshe"
    _config_dir.mkdir(parents=True, exist_ok=True)
    config_file_path = _config_dir / "brushshe_config.ini"
else:
    config_file_path = Path.home() / ".brushshe_config.ini"

config = ConfigParser()

_load_config()
