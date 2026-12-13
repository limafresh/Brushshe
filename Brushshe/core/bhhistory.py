# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import math


class BhPoint:
    def __init__(self, x: float, y: float, pressure: float = 1):
        self.x = x
        self.y = y
        self.pressure = pressure


class BhHistory:
    _MAX_LENGTH = 256

    def __init__(self, limit_length: int = 256):
        self._history: list[BhPoint] = []
        self._limit_length = min(limit_length, self._MAX_LENGTH)

    def add_point(self, point: BhPoint):
        if len(self._history) < self._limit_length:
            self._history.append(point)
        else:
            del self._history[0]
            self._history.append(point)

    def _get_history_length(self) -> int:
        return len(self._history)

    def get_smoothing_point(self, smoothing_quality: int, smoothing_factor: int) -> BhPoint:
        ll = self._get_history_length()
        if ll == 0:
            return None
        if ll == 1:
            return self._history[0]

        coords_x = 0.0
        coords_y = 0.0
        velocity = 0.01
        velocity_sum = 0.0
        scale_sum = 0.0
        gaussian_weight = 0.0
        gaussian_weight_sqr = smoothing_factor * smoothing_factor

        max_index = ll - 1
        min_index = max(0, ll - smoothing_quality)

        if gaussian_weight_sqr != 0.0:
            gaussian_weight = 1 / (math.sqrt(2 * math.pi) * smoothing_factor)

        last_point = self._history[max_index]

        for index in range(max_index, min_index, -1):
            rate = 0.0
            next_coord = self._history[index]

            if gaussian_weight_sqr != 0.0:
                velocity_sum += velocity * 100
                rate = gaussian_weight * math.exp(-velocity_sum * velocity_sum / (2 * gaussian_weight_sqr))

            scale_sum += rate
            coords_x += rate * next_coord.x
            coords_y += rate * next_coord.y

        if scale_sum == 0.0:
            return last_point
        else:
            coords_x /= scale_sum
            coords_y /= scale_sum
            return BhPoint(coords_x, coords_y, last_point.pressure)
