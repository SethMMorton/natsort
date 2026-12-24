"""
Replication of fastnumbers functionality.

Used when the fastnumbers module is not installed.
"""

from __future__ import annotations

import unicodedata
from typing import Callable, Union

from natsort.unicode_numbers import decimals

StrOrFloat = Union[str, float]
StrOrInt = Union[str, int]


def _unlisted_decimal(x: str) -> bool:
    # Python's regex may recognize more decimals than our Unicode table.
    # Keep runs starting with those digits as text, as in earlier releases.
    first = x[:1]
    return not first.isascii() and first.isdecimal() and first not in decimals


def fast_float(
    x: str,
    key: Callable[[str], str] = lambda x: x,
    nan: float = float("inf"),
) -> StrOrFloat:
    """
    Convert a string to a float quickly, return input as-is if not possible.

    We don't need to accept all input that the real fast_float accepts because
    natsort is controlling what is passed to this function.

    Parameters
    ----------
    x : str
        String to attempt to convert to a float.
    key : callable
        Single-argument function to apply to *x* if conversion fails.
    nan : float
        Value to return instead of NaN if NaN would be returned.

    Returns
    -------
    *str* or *float*

    """
    # The regex also captures single Unicode numerals such as fractions.
    if len(x) == 1:
        numeric = unicodedata.numeric(x, None)
        return key(x) if numeric is None else numeric
    if _unlisted_decimal(x):
        return key(x)
    try:
        value = float(x)
    except ValueError:
        return key(x)
    return nan if value != value else value


def fast_int(
    x: str,
    key: Callable[[str], str] = lambda x: x,
) -> StrOrInt:
    """
    Convert a string to an int quickly, return input as-is if not possible.

    We don't need to accept all input that the real fast_int accepts because
    natsort is controlling what is passed to this function.

    Parameters
    ----------
    x : str
        String to attempt to convert to an int.
    key : callable
        Single-argument function to apply to *x* if conversion fails.

    Returns
    -------
    *str* or *int*

    """
    if len(x) == 1:
        digit = unicodedata.digit(x, None)
        return key(x) if digit is None else digit
    if _unlisted_decimal(x):
        return key(x)
    try:
        return int(x)
    except ValueError:
        return key(x)
