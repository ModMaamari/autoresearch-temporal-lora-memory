from datetime import timedelta

import pytest

from memory_system.intervals import parse_interval


@pytest.mark.parametrize(("value", "expected"), [("1h", timedelta(hours=1)), ("6h", timedelta(hours=6)), ("1d", timedelta(days=1)), ("2w", timedelta(weeks=2))])
def test_parse_interval(value, expected):
    assert parse_interval(value) == expected


@pytest.mark.parametrize("value", ["0h", "1m", "month", " 1d", "1.5h"])
def test_parse_interval_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        parse_interval(value)
