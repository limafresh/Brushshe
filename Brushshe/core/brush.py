# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from PIL import Image, ImageDraw


def draw_line(
    image_draw: ImageDraw.Draw,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str | tuple,
    size: int,
    brush_shape: str,
):
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1
    err = dx - dy

    if brush_shape == "circle":
        image_draw_shape = image_draw.ellipse
    elif brush_shape == "square":
        image_draw_shape = image_draw.rectangle

    while True:
        # Better variant for pixel compatible.
        if size <= 1:
            image_draw.point([x1, y1], fill=color)
        else:
            image_draw_shape(
                [
                    x1 - (size - 1) // 2,
                    y1 - (size - 1) // 2,
                    x1 + size // 2,
                    y1 + size // 2,
                ],
                fill=color,
                outline=color,
            )

        if abs(x1 - x2) < 1 and abs(y1 - y2) < 1:
            break

        e2 = err * 2
        if e2 > -dy:
            err -= dy
            x1 += sx
        if e2 < dx:
            err += dx
            y1 += sy


def draw_recoloring_line(
    image: Image.Image,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color_from: tuple,
    color_to: tuple,
    size: int,
):
    d1 = (size - 1) // 2
    d2 = size // 2
    max_x = image.width
    max_y = image.height

    x = x1
    y = y1
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1
    err = dx - dy

    is_line = False

    while True:
        if size <= 1:
            if x >= 0 and x < max_x and y >= 0 and y < max_y and image.getpixel((x, y)) == color_from:
                image.putpixel((int(x), int(y)), color_to)
        else:
            if is_line is False:
                for ii in range(int(x - d1), int(x + d2 + 1)):
                    for jj in range(int(y - d1), int(y + d2 + 1)):
                        if ii >= 0 and ii < max_x and jj >= 0 and jj < max_y and image.getpixel((ii, jj)) == color_from:
                            image.putpixel((ii, jj), color_to)
            else:
                # Checking horizontal movement.
                if sx > 0:
                    ii = int(x + d2)
                else:
                    ii = int(x - d1)

                for jj in range(int(y - d1), int(y + d2 + 1)):
                    if ii >= 0 and ii < max_x and jj >= 0 and jj < max_y and image.getpixel((ii, jj)) == color_from:
                        image.putpixel((ii, jj), color_to)

                # Checking vertical movement.
                if sy > 0:
                    jj = int(y + d2)
                else:
                    jj = int(y - d1)

                for ii in range(int(x - d1), int(x + d2 + 1)):
                    if ii >= 0 and ii < max_x and jj >= 0 and jj < max_y and image.getpixel((ii, jj)) == color_from:
                        image.putpixel((ii, jj), color_to)

        if abs(x - x2) < 1 and abs(y - y2) < 1:
            break

        e2 = err * 2
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy

        is_line = True
