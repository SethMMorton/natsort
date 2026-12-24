"""\
Here are a collection of examples of how this module can be used.
See the README or the natsort homepage for more details.
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import pytest

from natsort import natsort_key, natsort_keygen, natsorted, ns
from natsort.compat.fastnumbers import HAS_FASTNUMBERS
from natsort.compat.locale import get_strxfrm, null_string_locale, null_string_max
from natsort.unicode_numbers import decimals

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

    from natsort.ns_enum import NSType
    from natsort.utils import BytesTransform, FinalTransform


@pytest.fixture
def arbitrary_input() -> list[str | float]:
    return ["6A-5.034e+1", "/Folder (1)/Foo", 56.7]


@pytest.fixture
def bytes_input() -> bytes:
    return b"6A-5.034e+1"


def test_natsort_keygen_demonstration() -> None:
    original_list = ["a50", "a51.", "a50.31", "a50.4", "a5.034e1", "a50.300"]
    copy_of_list = original_list[:]
    original_list.sort(key=natsort_keygen(alg=ns.F))
    # natsorted uses the output of natsort_keygen under the hood.
    assert original_list == natsorted(copy_of_list, alg=ns.F)


def test_natsort_key_public() -> None:
    assert natsort_key("a-5.034e2") == ("a-", 5, ".", 34, "e", 2)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", ()),
        ("abc", ("abc",)),
        ("1", ("", 1)),
        ("a1", ("a", 1)),
        ("1a", ("", 1, "a")),
        ("1²", ("", 1, "", 2)),
        ("1²2", ("", 1, "", 2, "", 2)),
        ("nan", ("nan",)),
        ("1nan2", ("", 1, "nan", 2)),
    ],
)
def test_natsort_keygen_preserves_split_boundary_keys(
    value: str,
    expected: tuple[str | int, ...],
) -> None:
    assert natsort_keygen()(value) == expected


@pytest.mark.parametrize("nan_last", [False, True])
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("nan", ("", None)),
        ("nan1", ("", None, "", 1.0)),
        ("1nan2", ("", 1.0, "", None, "", 2.0)),
        ("1 +nAn 2", ("", 1.0, "", None, "", 2.0)),
        ("inf", ("", float("inf"))),
        ("1inf2", ("", 1.0, "", float("inf"), "", 2.0)),
        ("1-InFinity", ("", 1.0, "", float("-inf"))),
        ("banana", ("banana",)),
        ("1banana2", ("", 1.0, "banana", 2.0)),
    ],
)
def test_natsort_keygen_preserves_special_float_text_keys(
    value: str,
    expected: tuple[str | float | None, ...],
    nan_last: bool,
) -> None:
    alg = ns.FLOAT | ns.NANLAST if nan_last else ns.FLOAT
    nan_value = float("inf") if nan_last else float("-inf")
    expected_key = tuple(nan_value if item is None else item for item in expected)
    assert natsort_keygen(alg=alg)(value) == expected_key


@pytest.mark.parametrize(
    ("alg", "expected"),
    [
        (ns.FLOAT, ["nan", "1", "2", "inf", "banana"]),
        (ns.FLOAT | ns.NANLAST, ["1", "2", "nan", "inf", "banana"]),
    ],
)
def test_natsort_keygen_preserves_special_float_text_order(
    alg: NSType,
    expected: list[str],
) -> None:
    values = ["nan", "inf", "banana", "1", "2"]
    assert sorted(values, key=natsort_keygen(alg=alg)) == expected
    assert natsorted(values, alg=alg) == expected


def test_numeric_prefixes_match_non_string_keys() -> None:
    key = natsort_keygen(alg=ns.NUMAFTER | ns.FLOAT)
    assert key("2") == key(2) == (null_string_max, 2)
    assert key("1inf²") == (
        null_string_max,
        1,
        null_string_max,
        float("inf"),
        null_string_max,
        2,
    )


def test_fallback_preserves_keys_for_unlisted_decimals() -> None:
    digit = "\U00010d41"  # Garay digit one, added in Unicode 16.
    if HAS_FASTNUMBERS or not digit.isdecimal() or digit in decimals:
        pytest.skip("Requires a decimal newer than the fallback's Unicode table")

    value = digit + "2"
    assert natsort_key(digit) == ("", 1)
    assert natsort_key("2" + digit) == ("", 21)
    assert natsort_keygen(alg=ns.SIGNED)("+" + value) == ("", 12)
    assert natsort_key(value) == (value,)
    assert natsorted([value, "20"]) == ["20", value]
    float_key = natsort_keygen(alg=ns.FLOAT)
    assert float_key(value + "nan3") == (value, float("-inf"), "", 3.0)


def test_unconvertible_integer_keeps_its_text_neighbors() -> None:
    limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    if not limit:
        pytest.skip("No limit on integer conversions")
    digits = "9" * (limit + 1)
    assert natsort_key(digits) == (digits,)
    assert natsort_key("1²" + digits + "²") == ("", 1, "", 2, digits, 2)


def test_natsort_keygen_with_invalid_alg_input_raises_value_error() -> None:
    # Invalid arguments give the correct response
    with pytest.raises(ValueError, match="'alg' argument"):
        natsort_keygen(None, "1")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("alg", "expected"),
    [(ns.DEFAULT, ("a-", 5, ".", 34, "e", 1)), (ns.FLOAT | ns.SIGNED, ("a", -50.34))],
)
def test_natsort_keygen_returns_natsort_key_that_parses_input(
    alg: NSType,
    expected: tuple[str | int | float, ...],
) -> None:
    ns_key = natsort_keygen(alg=alg)
    assert ns_key("a-5.034e1") == expected


@pytest.mark.parametrize(
    ("alg", "expected"),
    [
        (
            ns.DEFAULT,
            (("", 6, "A-", 5, ".", 34, "e+", 1), ("/Folder (", 1, ")/Foo"), ("", 56.7)),
        ),
        (
            ns.IGNORECASE,
            (("", 6, "a-", 5, ".", 34, "e+", 1), ("/folder (", 1, ")/foo"), ("", 56.7)),
        ),
        (ns.REAL, (("", 6.0, "A", -50.34), ("/Folder (", 1.0, ")/Foo"), ("", 56.7))),
        (
            ns.LOWERCASEFIRST | ns.FLOAT | ns.NOEXP,
            (
                ("", 6.0, "a-", 5.034, "E+", 1.0),
                ("/fOLDER (", 1.0, ")/fOO"),
                ("", 56.7),
            ),
        ),
        (
            ns.PATH | ns.GROUPLETTERS,
            (
                (("", 6, "aA--", 5, "..", 34, "ee++", 1),),
                ((2 * os.sep,), ("fFoollddeerr  ((", 1, "))"), ("fFoooo",)),
                (("", 56.7),),
            ),
        ),
    ],
)
def test_natsort_keygen_handles_arbitrary_input(
    arbitrary_input: list[str | float],
    alg: NSType,
    expected: FinalTransform,
) -> None:
    ns_key = natsort_keygen(alg=alg)
    assert ns_key(arbitrary_input) == expected


@pytest.mark.parametrize(
    ("alg", "expected"),
    [
        (ns.DEFAULT, (b"6A-5.034e+1",)),
        (ns.IGNORECASE, (b"6a-5.034e+1",)),
        (ns.REAL, (b"6A-5.034e+1",)),
        (ns.LOWERCASEFIRST | ns.FLOAT | ns.NOEXP, (b"6A-5.034e+1",)),
        (ns.PATH | ns.GROUPLETTERS, ((b"6A-5.034e+1",),)),
    ],
)
def test_natsort_keygen_handles_bytes_input(
    bytes_input: bytes,
    alg: NSType,
    expected: BytesTransform,
) -> None:
    ns_key = natsort_keygen(alg=alg)
    assert ns_key(bytes_input) == expected


@pytest.mark.parametrize(
    ("alg", "expected", "is_dumb"),
    [
        (
            ns.LOCALE,
            (
                (null_string_locale, 6, "A-", 5, ".", 34, "e+", 1),
                ("/Folder (", 1, ")/Foo"),
                (null_string_locale, 56.7),
            ),
            False,
        ),
        (
            ns.LOCALE,
            (
                (null_string_locale, 6, "aa--", 5, "..", 34, "eE++", 1),
                ("//ffoOlLdDeErR  ((", 1, "))//ffoOoO"),
                (null_string_locale, 56.7),
            ),
            True,
        ),
        (
            ns.LOCALE | ns.CAPITALFIRST,
            (
                (("",), (null_string_locale, 6, "A-", 5, ".", 34, "e+", 1)),
                (("/",), ("/Folder (", 1, ")/Foo")),
                (("",), (null_string_locale, 56.7)),
            ),
            False,
        ),
    ],
)
@pytest.mark.usefixtures("with_locale_en_us")
def test_natsort_keygen_with_locale(
    mocker: MockerFixture,
    arbitrary_input: list[str | float],
    alg: NSType,
    expected: FinalTransform,
    is_dumb: bool,
) -> None:
    # First, apply the correct strxfrm function to the string values.
    strxfrm = get_strxfrm()
    expected_tmp = [list(sub) for sub in expected]
    try:
        for i in (2, 4, 6):
            expected_tmp[0][i] = strxfrm(expected_tmp[0][i])
        for i in (0, 2):
            expected_tmp[1][i] = strxfrm(expected_tmp[1][i])
        expected = tuple(tuple(sub) for sub in expected_tmp)
    except IndexError:  # ns.LOCALE | ns.CAPITALFIRST
        expected_tmp = [[list(subsub) for subsub in sub] for sub in expected_tmp]
        for i in (2, 4, 6):
            expected_tmp[0][1][i] = strxfrm(expected_tmp[0][1][i])
        for i in (0, 2):
            expected_tmp[1][1][i] = strxfrm(expected_tmp[1][1][i])
        expected = tuple(tuple(tuple(subsub) for subsub in sub) for sub in expected_tmp)

    mocker.patch("natsort.compat.locale.dumb_sort", return_value=is_dumb)
    ns_key = natsort_keygen(alg=alg)
    assert ns_key(arbitrary_input) == expected


@pytest.mark.parametrize(
    ("alg", "is_dumb"),
    [(ns.LOCALE, False), (ns.LOCALE, True), (ns.LOCALE | ns.CAPITALFIRST, False)],
)
@pytest.mark.usefixtures("with_locale_en_us")
def test_natsort_keygen_with_locale_bytes(
    mocker: MockerFixture,
    bytes_input: bytes,
    alg: NSType,
    is_dumb: bool,
) -> None:
    expected = (b"6A-5.034e+1",)
    mocker.patch("natsort.compat.locale.dumb_sort", return_value=is_dumb)
    ns_key = natsort_keygen(alg=alg)
    assert ns_key(bytes_input) == expected
