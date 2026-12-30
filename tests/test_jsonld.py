import datetime
import pathlib

import pytest

from csvw import Column
from csvw.jsonld import *


@pytest.mark.parametrize(
    'input,output',
    [
        (1, 1),
        ("a", "a"),
        ([1, 2, 3], [1, 2, 3]),
        ({'@id': 'url'}, 'url'),
    ]
)
def test_to_json(input, output):
    assert to_json(input) == output


def test_to_json_flatten():
    assert to_json([1], flatten_list=True) == 1


def test_grouped():
    res = group_triples([
        Triple(about=None, property='x', value='y'),
        Triple(about='http://example.com/1', property='schema:name', value='The Name'),
    ])
    assert len(res) == 1


def test_format_value():
    assert format_value(pathlib.Path(__file__), None) == __file__


@pytest.mark.parametrize(
    'value,expected',
    [
        ('12:00:00.500000+00:00', '12:00:00.5Z'),
        ('12:00:00.123456+05:30', '12:00:00.123456+05:30'),
        ('12:00:00.500000-08:00', '12:00:00.5-08:00'),
        ('12:00:00.500000', '12:00:00.5'),
        ('12:00:00.100200', '12:00:00.1002'),
        ('12:00:00.500000+00:00:30', '12:00:00.5+00:00:30'),
        ('12:00:00.123456+05:30:10.500000', '12:00:00.123456+05:30:10.500000'),
        ('12:00:00+05:30:10.500000', '12:00:00+05:30:10.500000'),
        ('12:00:00+00:00', '12:00:00Z'),
        ('12:00:00+00:00:30', '12:00:00+00:00:30'),
        ('12:00:00-08:00', '12:00:00-08:00'),
        ('12:00:00', '12:00:00'),
    ]
)
def test_format_value_time_with_fraction_and_offset(value, expected):
    col = Column.fromvalue({'datatype': 'time'})
    assert format_value(datetime.time.fromisoformat(value), col) == expected

    col = Column.fromvalue({'datatype': 'dateTime'})
    value = datetime.datetime.fromisoformat(f'2020-01-10T{value}')
    assert format_value(value, col) == f'2020-01-10T{expected}'
