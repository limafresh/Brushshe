# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from PIL import Image, ImageDraw


def get_max_xy(width: int, height: int) -> tuple[int, int]:
    return width - 1, height - 1


def apply_rectangle_to_mask(
    x1: float, y1: float, x2: float, y2: float, width: int, height: int, mask_img: Image.Image, mode: str
):
    x_max, y_max = get_max_xy(width, height)

    draw = ImageDraw.Draw(mask_img)

    if mode == "replace":
        draw.rectangle([0, 0, x_max, y_max], fill="black")

    if mode == "subtract":
        draw.rectangle([x1, y1, x2, y2], fill="black")
    else:  # add or replace
        draw.rectangle([x1, y1, x2, y2], fill="white")


def clamp_point(x: float, y: float, width: int, height: int, return_max: bool = False) -> tuple[int, int]:
    x = int(x)
    y = int(y)

    x_max, y_max = get_max_xy(width, height)

    x = max(x, 0)
    x = min(x, x_max)
    y = max(y, 0)
    y = min(y, y_max)

    if return_max:
        return x, y, x_max, y_max

    return x, y


def try_close_polygon(x: int, y: int, xy_list: list[float], delta: int) -> bool:
    xy_len = len(xy_list)
    if xy_len >= 4 and xy_list[0] - delta < x < xy_list[0] + delta and xy_list[1] - delta < y < xy_list[1] + delta:
        xy_list.append(xy_list[0])
        xy_list.append(xy_list[1])
        return True

    return False


def apply_polygon_to_mask(width: int, height: int, mask_img: Image.Image, mode: str, xy_list: list[float]):
    x_max, y_max = get_max_xy(width, height)

    draw = ImageDraw.Draw(mask_img)

    if mode == "replace":
        draw.rectangle([0, 0, x_max, y_max], fill="black")

    if mode == "subtract":
        draw.polygon(xy_list, fill="black")
    else:  # add or replace
        draw.polygon(xy_list, fill="white")


def _color_diff(color1: float | tuple[int, ...], color2: float | tuple[int, ...]) -> float:
    first = color1 if isinstance(color1, tuple) else (color1,)
    second = color2 if isinstance(color2, tuple) else (color2,)
    return sum(abs(first[i] - second[i]) for i in range(len(second)))


def _floodfill_mask(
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
                        fill = _color_diff(p, background) <= thresh
                    else:
                        fill = p not in (value, border)
                    if fill:
                        pixel[s, t] = value
                        pixel_m[s, t] = value
                        new_edge.add((s, t))
                    full_edge.add((s, t))
        edge = new_edge


def apply_color_selection_to_mask(
    raw_x: int, raw_y: int, image: Image.Image, mask_img: Image.Image, mode: str, thresh: int, fill_limit: bool
):
    x, y, x_max, y_max = clamp_point(raw_x, raw_y, image.width, image.height, True)

    draw = ImageDraw.Draw(mask_img)

    if mode == "replace":
        draw.rectangle([0, 0, x_max, y_max], fill=0)

    if mode == "subtract":
        fill_color = 0
    else:  # add or replace
        fill_color = 255

    if not fill_limit:
        pixels_mask = mask_img.load()
        pixels_image = image.load()

        assert pixels_image is not None

        try:
            background = pixels_image[x, y]
        except (ValueError, IndexError):
            return

        for ii in range(x_max + 1):
            for jj in range(y_max + 1):
                try:
                    p = pixels_image[ii, jj]
                    if _color_diff(p, background) <= thresh:
                        pixels_mask[ii, jj] = fill_color
                except (ValueError, IndexError):
                    pass
    else:
        _floodfill_mask(image, mask_img, (x, y), fill_color)


def fill_mask(image: Image.Image, mask_img: Image.Image):
    x_max, y_max = get_max_xy(image.width, image.height)
    draw = ImageDraw.Draw(mask_img)
    draw.rectangle([0, 0, x_max, y_max], fill=255)
