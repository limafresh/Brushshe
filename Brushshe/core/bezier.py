# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Variant calculate Bezier curve without NumPy."""

from collections.abc import Callable, Iterable


def make_bezier(xys: list[tuple[float, float]]) -> Callable[[Iterable[float]], list[tuple[float, float]]]:
    # xys should be a sequence of 2-tuples (Bezier control points)
    n = len(xys)
    combinations = _pascal_row(n - 1)

    def bezier(ts: Iterable[float]) -> list[tuple[float, float]]:
        result: list[tuple[float, float]] = []
        for t in ts:
            tpowers = (t**i for i in range(n))
            upowers = reversed([(1 - t) ** i for i in range(n)])
            coefs = [c * a * b for c, a, b in zip(combinations, tpowers, upowers)]
            result.append(tuple(sum([coef * p for coef, p in zip(coefs, ps)]) for ps in zip(*xys)))
        return result

    return bezier


def _pascal_row(n: int, memo: dict[int, list[float]] | None = None) -> list[float]:
    # This returns the nth row of Pascal's Triangle
    if memo is None:
        memo = {}
    if n in memo:
        return memo[n]
    result = [1]
    x, numerator = 1, n
    for denominator in range(1, n // 2 + 1):
        x *= numerator
        x /= denominator
        result.append(x)
        numerator -= 1
    if n & 1 == 0:
        result.extend(reversed(result[:-1]))
    else:
        result.extend(reversed(result))
    memo[n] = result
    return result
