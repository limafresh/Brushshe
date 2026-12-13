# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from PIL import Image, ImageChops, ImageDraw, ImageFilter


class BhComposer:
    _BACKGROUND_COLOR_1 = "#F0F0F0"
    _BACKGROUND_COLOR_2 = "#D0D0D0"
    _BACKGROUND_SIZE = 256
    _BACKGROUND_TILE_SIZE = 16
    _ANTS_TILE_SIZE = 16

    def __init__(self, width: int, height: int):
        self._width = width  # Real image width.
        self._height = height  # Real image height.

        self._background_tile_image: Image.Image = self._generate_tile_image()
        self._ants_tile_image: Image.Image = self._generate_ants_image()

        self._l_image: Image.Image | None = None
        self._background_image: Image.Image | None = None

        self._ants_image: Image.Image | None = None
        self._ants_position: int = 0
        self._ants_position_update: bool = False

        self._tails_area: tuple[int, int, int, int] | None = None
        self._cache_mask_img: Image.Image | None = None
        self._cache_tails_area: tuple[int, int, int, int] | None = None
        self._force_update_mask: bool = False

        self.mask_type: int = 0  # Type: 0 - fill, 1 - ants
        self.mask_img: Image.Image | None = None  # Must be gray image (L mode)

    def _inc_ants_position(self):
        self._ants_position += 4
        if self._ants_position >= 15:
            self._ants_position = 0
        self._ants_position_update = True

    def _generate_tile_image(self) -> Image.Image:
        image_bg = Image.new("RGB", (self._BACKGROUND_SIZE, self._BACKGROUND_SIZE), self._BACKGROUND_COLOR_1)
        draw = ImageDraw.Draw(image_bg)

        dr = self._BACKGROUND_SIZE // self._BACKGROUND_TILE_SIZE
        for d, i_ in enumerate(range(dr)):
            for j_ in range(d % 2, dr, 2):
                draw.rectangle(
                    (
                        i_ * self._BACKGROUND_TILE_SIZE,
                        j_ * self._BACKGROUND_TILE_SIZE,
                        i_ * self._BACKGROUND_TILE_SIZE + self._BACKGROUND_TILE_SIZE - 1,
                        j_ * self._BACKGROUND_TILE_SIZE + self._BACKGROUND_TILE_SIZE - 1,
                    ),
                    fill=self._BACKGROUND_COLOR_2,
                    outline=None,
                )

        return image_bg

    def _generate_ants_image(self) -> Image.Image:
        white = 255

        image_bg = Image.new("L", (self._BACKGROUND_SIZE, self._BACKGROUND_SIZE), 0)
        image_ants = Image.new("L", (self._ANTS_TILE_SIZE, self._ANTS_TILE_SIZE), 0)
        draw_ants = ImageDraw.Draw(image_ants)

        draw_ants.line((-2, 18, 18, -2), fill=white, width=6)
        draw_ants.line((-6, 6, 6, -6), fill=white, width=6)
        draw_ants.line((10, 22, 22, 10), fill=white, width=6)

        dr = self._BACKGROUND_SIZE // self._ANTS_TILE_SIZE
        for i_ in range(dr):
            for j_ in range(dr):
                image_bg.paste(image_ants, (i_ * self._ANTS_TILE_SIZE, j_ * self._ANTS_TILE_SIZE))

        return image_bg

    def set_l_image(self, image: Image.Image):
        self._l_image = image
        self._width = image.width
        self._height = image.height

    def set_mask_image(self, image: Image.Image, tails_area: tuple[int, int, int, int] | None):
        self.mask_img = image  # After cut and resize.
        self._tails_area = tails_area

    def set_force_update_mask(self):
        self._force_update_mask = True

    def _get_current_ants_image(self, w: float, h: float) -> Image.Image:
        if (
            self._ants_position_update is True
            or self._ants_image is None
            or w != self._ants_image.width
            or h != self._ants_image.height
        ):
            self._ants_image = Image.new("RGB", (w, h), 0)
            self._ants_position_update = False

            for i_ in range(0, w, self._BACKGROUND_SIZE):
                for j_ in range(0, h - 1, self._BACKGROUND_SIZE):
                    self._ants_image.paste(self._ants_tile_image, (i_ - self._ants_position, j_))

        return self._ants_image

    def get_compose_image(self, x1: float, y1: float, x2: float, y2: float) -> Image.Image | None:
        if self._l_image is None:
            return

        if x1 is None:
            x1 = 0
        if y1 is None:
            y1 = 0
        if x2 is None:
            x2 = self._width - 1
        if y2 is None:
            y2 = self._height - 1

        w = x2 - x1 + 1
        h = y2 - y1 + 1

        # Background image MUST be RGB (without alpha) for optimization on tk (and ctk).
        if self._background_image is None or w != self._background_image.width or h != self._background_image.height:
            self._background_image = Image.new("RGB", (w, h), self._BACKGROUND_COLOR_1)
            for i_ in range(0, w - 1, self._BACKGROUND_SIZE):
                for j_ in range(0, h - 1, self._BACKGROUND_SIZE):
                    self._background_image.paste(self._background_tile_image, (i_, j_))

        image = self._background_image.copy()

        if self._l_image.mode == "RGBA":
            image.paste(self._l_image, (0, 0), self._l_image)
        else:
            image.paste(self._l_image, (0, 0))

        if self.mask_img is not None:
            if (
                self._tails_area != self._cache_tails_area
                or self._cache_mask_img is None
                or self._cache_mask_img.width != w
                or self._cache_mask_img.height != h
                or self._force_update_mask is True
            ):
                # print("Debug: Force update mask", self._tails_area)

                tmp_mask_img = self.mask_img.copy()

                self._cache_tails_area = self._tails_area
                self._force_update_mask = False

                if tmp_mask_img.mode != "L":
                    tmp_mask_img.convert("L")

                if self.mask_type == 0:
                    tmp_mask_img2 = ImageChops.invert(tmp_mask_img)
                    tmp_mask_img3 = ImageChops.multiply(tmp_mask_img2, Image.new("L", (w, h), 128))
                    tmp_image = Image.new("RGBA", (w, h), (255, 0, 0, 127))
                    tmp_image.putalpha(tmp_mask_img3)

                    self._cache_mask_img = tmp_image
                else:
                    tmp_image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    tmp_mask_img2 = ImageChops.invert(tmp_mask_img).filter(ImageFilter.CONTOUR)
                    tmp_mask_img3 = ImageChops.invert(tmp_mask_img2)

                    tmp_image.paste(tmp_mask_img2, (0, 0), tmp_mask_img3)

                    self._cache_mask_img = tmp_image
            if self.mask_type == 0:
                image.paste(self._cache_mask_img, (0, 0), self._cache_mask_img)
            else:
                tmp_image = self._cache_mask_img.convert("RGB")
                tmp_image_2 = ImageChops.add(tmp_image, self._get_current_ants_image(w, h))
                image.paste(tmp_image_2, (0, 0), self._cache_mask_img)

        return image
