import decimal
import datetime
import warnings
from urllib.parse import urlparse

import pytest

from csvw import Datatype, Table
from csvw.datatypes import NumberPattern


@pytest.mark.parametrize(
    'datatype,val,obj,roundtrip',
    [
        ({'base': 'string', 'format': '[0-9]+[a-z]+'}, '1a', '1a', True),
        ('anyURI', '/a/b?d=5', None, True),
        ('integer', '5', 5, True),
        ({'base': 'integer', 'minInclusive': 0, 'maxInclusive': 0}, '0', 0, True),
        ('decimal', '0.00000001', decimal.Decimal((0, (1,), -8)), True),
        ('decimal', '1000000000000', decimal.Decimal('1e12'), True),
        ('integer', '-5', -5, True),
        ('date', '2012-12-01', None, True),
        ('datetime', '2012-12-01T12:12:12', None, True),
        ({'base': 'datetime', 'format': 'd.M.yyyy HH:mm'}, '22.3.2015 22:05', None, True),
        ({'base': 'datetime', 'format': 'd.M.yyyy HH:mm:ss.SSS'}, '22.3.2015 22:05:55.012', None, True),
        ({'base': 'datetime', 'format': 'd.M.yyyy HH:mm X'}, '22.3.2015 22:05 +03', None, True),
        ({'base': 'datetime', 'format': 'd.M.yyyy HH:mm XXX'}, '22.3.2015 22:05 +03:30', None, True),
        ({'base': 'date', 'format': "d.M.yyyy"}, '22.3.2015', None, True),
        ({'base': "date", 'format': 'M/d/yyyy'}, '10/18/2010', None, True),
        ({'base': 'duration'}, 'P1Y1D', None, True),
        ({'base': 'duration'}, 'PT2H30M', None, True),
        ({'base': 'time', 'format': 'HH:mm X'}, '23:05 +0430', None, True),
        ('time', '11:11:11', None, True),
        ('binary', 'aGVsbG8gd29ybGQ=', b'hello world', True),
        ('base64Binary', 'aGVs \tbG8g\r\nd29ybGQ=', b'hello world', False),
        ('hexBinary', 'ABCDEF12', None, True),
        ({'base': 'decimal', 'format': '#,##0.##'}, '1,234.57', None, True),
        ({'base': 'decimal', 'format': {'pattern': '#,##0.##', 'groupChar': ' '}}, '1 234.57', None, True),
        ('json', '{"a": 5}', {'a': 5}, True),
        ('float', '3.5', 3.5, True),
        ('number', '3.123456789', 3.123456789, True),
        ({'base': 'boolean', 'format': 'J|N'}, 'J', True, True),
        ({'base': 'nonNegativeInteger'}, '0', 0, True),
        ({'base': 'positiveInteger'}, '1', 1, True),
        ({'base': "json", "format": '{"type":"object","required":["a"]}'}, '{"a": 1}', {'a': 1}, True),
        ({'base': "json", "format": '{"type":"object"}'}, '{"x": 1}', dict(x=1), True),
        ({'base': "json", "format": 'x'}, '{"x": 1}', dict(x=1), True),
        (
                {'base': 'decimal', 'format': {'groupChar': '.', 'decimalChar': ','}},
                '1.234,567',
                decimal.Decimal('1234.567'),
                True),
        (
                {'base': 'decimal', 'format': {'groupChar': '.', 'decimalChar': ','}},
                '20%',
                decimal.Decimal('0.2'),
                False),
        # From https://www.w3.org/TR/2015/REC-tabular-data-model-20151217/#parsing-cells
        # For example, the string value "-25%" must be interpreted as -0.25 and the string value
        # "1E6" as 1000000.
        (
                {'base': 'decimal', 'format': {'groupChar': '.', 'decimalChar': ','}},
                '-25%',
                decimal.Decimal('-0.25'),
                False),
        (
                {'base': 'decimal', 'format': {'groupChar': '.', 'decimalChar': ','}},
                '20‰',
                decimal.Decimal('0.02'),
                False),
        ({'base': 'string', 'length': 5, '@id': 'x', 'dc:type': ''}, 'abcde', 'abcde', True),
]
)
def test_roundtrip(datatype, val, obj, roundtrip):
    t = Datatype.fromvalue(datatype)
    o = t.parse(val)
    if obj:
        if isinstance(obj, float):
            assert o == pytest.approx(obj)
        else:
            assert o == obj
    if roundtrip:
        assert t.formatted(o) == val


@pytest.mark.parametrize('value', [
    decimal.Decimal('1E+6'),
    decimal.Decimal('1.23E+5'),
    decimal.Decimal('-1.234E+6'),
    decimal.Decimal('1.2300E+6'),
    1.23e20,
    1e20,
    -1.234e20,
    '1e6',
    '-1.23e6',
    '+1.234e5',
    '1.23e-8',
    decimal.Decimal('1E-8'),
    decimal.Decimal('-1.23E-8'),
    decimal.Decimal('1.2300E-8'),
    decimal.Decimal('123.45'),
    decimal.Decimal('-0'),
    decimal.Decimal('1.2E+5'),
])
def test_decimal_format_preserves_value(value):
    datatype = Datatype.fromvalue('decimal')
    formatted = datatype.formatted(value)
    assert datatype.read(formatted) == decimal.Decimal(str(value))
    assert 'e' not in formatted.lower()


def test_decimal_exponential_csv_roundtrip(tmp_path):
    table = Table.fromvalue({
        'url': 'numbers.csv',
        'tableSchema': {'columns': [{'name': 'value', 'datatype': 'decimal'}]},
    })
    values = [decimal.Decimal('1.23E+5'), decimal.Decimal('-1.234E+6'), 1e20]
    path = tmp_path / 'numbers.csv'
    table.write([{'value': value} for value in values], fname=path)
    assert [row['value'] for row in table.iterdicts(fname=path)] == [
        decimal.Decimal(str(value)) for value in values]


@pytest.mark.parametrize(
    'fmt,value,expected',
    [
        ({'pattern': '#,##0.00', 'groupChar': '.', 'decimalChar': ','},
         decimal.Decimal('1234.56'), '1.234,56'),
        ({'pattern': '#,##0.00', 'groupChar': ' ', 'decimalChar': ','},
         decimal.Decimal('-1234.56'), '-1 234,56'),
        ({'groupChar': ' '}, decimal.Decimal('1234.5'), '1 234.5'),
        ({'groupChar': ' '}, decimal.Decimal('1E+4'), '10 000'),
        ({'decimalChar': ','}, decimal.Decimal('1.5E-7'), '0,00000015'),
        ({'groupChar': '.', 'decimalChar': ','}, decimal.Decimal('1.5E-7'), '0,00000015'),
        ({'groupChar': '.', 'decimalChar': ','}, decimal.Decimal('1.2345E+6'), '1.234.500'),
        ({'groupChar': '.', 'decimalChar': ','}, 1.5e-7, '0,00000015'),
    ]
)
def test_decimal_format_with_group_and_decimal_char(fmt, value, expected):
    datatype = Datatype.fromvalue({'base': 'decimal', 'format': fmt})
    formatted = datatype.formatted(value)
    assert formatted == expected
    assert datatype.read(formatted) == decimal.Decimal(str(value))


@pytest.mark.parametrize('base', ['double', 'float', 'number'])
@pytest.mark.parametrize(
    'fmt,value,expected',
    [
        ({'decimalChar': ','}, 1234.5, '1234,5'),
        ({'decimalChar': ','}, -1.5e-7, '-1,5e-07'),
        ({'groupChar': ' '}, 1234567.5, '1 234 567.5'),
        ({'groupChar': '.', 'decimalChar': ','}, -1234.5, '-1.234,5'),
        ('#,##0.00', 1234.5, '1,234.50'),
        ({'pattern': '#,##0.00', 'groupChar': '.', 'decimalChar': ','}, 1234.5, '1.234,50'),
        ({'pattern': '0.0##E0', 'decimalChar': ','}, 1234.0, '1,234E3'),
        ('0.0%', 0.175, '17.5%'),
        ({'pattern': '#,##0.0', 'groupChar': ' '}, 1e27, '1' + 9 * ' 000' + '.0'),
        ({'decimalChar': ','}, float('-inf'), '-inf'),
    ]
)
def test_float_format(base, fmt, value, expected):
    datatype = Datatype.fromvalue({'base': base, 'format': fmt})
    formatted = datatype.formatted(value)
    assert formatted == expected
    assert datatype.read(formatted) == value


def test_float_format_invalid():
    datatype = Datatype.fromvalue({'base': 'double', 'format': {'decimalChar': ','}})
    for value in ['1,2,3', 'x%', '']:
        with pytest.raises(ValueError):
            datatype.read(value)


@pytest.mark.parametrize(
    'spec',
    [
        {'base': 'string', 'length': 5, 'minLength': 6},
        {'base': 'string', 'length': 5, 'maxLength': 4},
        {'base': 'string', 'maxLength': 5, 'minLength': 6},
        {'base': 'integer', 'minInclusive': 0, 'minExclusive': 1},
        {'base': 'integer', 'maxInclusive': 1, 'maxExclusive': 0},
        {'base': 'integer', 'minInclusive': 0, 'maxExclusive': 0},
        {'base': 'integer', 'minInclusive': 0, 'maxInclusive': -1},
        {'base': 'integer', 'minExclusive': 0, 'maxExclusive': 0},
        {'base': 'integer', 'minExclusive': 0, 'maxInclusive': 0},
        {'base': 'integer', 'maxLength': 0},
        5,
        {'base': 'datetime', 'format': 'd.M.yyyy HH:mm:ss.SGS'},
        {'base': 'datetime', 'format': 'd.M.yyyy HH:mm:ss.S XxX'},
        {'base': 'dateTimeStamp', 'format': 'd.M.yyyy HH:mm:ss.SSS'},
    ]
)
def test_invalid_spec(spec):
    with pytest.raises(ValueError):
        Datatype.fromvalue(spec)


@pytest.mark.parametrize(
    'datatype,val',
    [
        ({'base': 'string', 'maxLength': 4}, 'abcdefg'),
        ({'base': 'string', 'minLength': 4}, 'abc'),
        ({'base': 'nonNegativeInteger'}, '-1'),
        ({'base': 'positiveInteger'}, '0'),
        ({'base': 'double', 'minimum': 10}, '3.1'),
        ({'base': 'string', 'format': '[0-9]+[a-z]+'}, 'abc'),
        ({'base': 'string', 'format': '[0-9]+[a-z]+'}, '1a.'),
        ("NMTOKEN", 'bold,brash'),
        ({'base': "json", "format": '{"type":"object","required":["a"]}'}, '{"x": 1}'),
        ({'base': 'boolean'}, 'J'),
        ('float', ' '),
        ('integer', '1_2'),
        ('decimal', '1_2.5'),
        ('float', '1_2'),
        ({'base': 'string', 'length': 5, '@id': 'x', 'dc:type': ''}, 'abc'),
        ({'base': 'binary'}, 'sp\u00e4m'),
        ({'base': 'binary'}, 'aGVsbG8gd29ybGQ'),
        ({'base': 'binary'}, 'YW!Jj'),
        ({'base': 'base64Binary'}, 'YQ==Yg=='),
        ({'base': 'hexBinary'}, 'sp\u00e4m'),
        ({'base': 'hexBinary'}, 'spam'),
    ]
)
def test_invalid_value(datatype, val):
    t = Datatype.fromvalue(datatype)
    with pytest.raises(ValueError):
        t.read(val)


@pytest.mark.parametrize('fmt, value', [
    (None, '2012-12-01T12:12:12'),
    ('d.M.yyyy HH:mm XXX', '1.12.2012 12:12'),
])
def test_timestamp_requires_timezone(fmt, value):
    timestamp = Datatype.fromvalue({'base': 'dateTimeStamp', 'format': fmt})
    with pytest.raises(ValueError):
        timestamp.read(value)


def test_timestamp_utc():
    value = '2012-12-01T12:12:12'
    assert Datatype.fromvalue('dateTimeStamp').read(value + 'Z').utcoffset() == datetime.timedelta(0)
    assert Datatype.fromvalue('dateTime').read(value).tzinfo is None


def test_json():
    """
    If the format annotation is JSON but **not** a valid JSON Schema, emit a warning.
    """
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        t = Datatype.fromvalue({'base': "json", "format": '{"type":"obj"}'})
        t.read('{"x": 1}')


def test_anyURI():
    """
    Writing anyURI will perform some normalization.
    """
    t = Datatype.fromvalue('anyURI')
    assert t.formatted('Http://example.org') == 'http://example.org'
    assert t.formatted(urlparse('Http://example.org')) == 'http://example.org'


def test_number():
    t = Datatype.fromvalue({'base': 'integer', 'minimum': 5, 'maximum': 10})
    v = t.parse('3')
    with pytest.raises(ValueError):
        t.validate(v)
    assert t.formatted(v) == '3'
    with pytest.raises(ValueError):
        t.validate(12)

    t = Datatype.fromvalue({'base': 'integer', 'format': {'groupChar': '_'}})
    assert t.read('1_234') == 1234

    t = Datatype.fromvalue(
        {'base': 'decimal', 'format': {'groupChar': '.', 'decimalChar': ','}})
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        assert t.parse('INF') == decimal.Decimal('Infinity')
        assert t.formatted(decimal.Decimal('NaN')) == 'NaN'
    assert t.formatted(decimal.Decimal('1234.567')) == '1.234,567'
    with pytest.raises(ValueError):
        t.parse(' ')

    t = Datatype.fromvalue({'base': 'decimal', 'format': '0.00;0.00-'})
    assert t.formatted(decimal.Decimal('-3.1415')) == '3.14-'

    t = Datatype.fromvalue(
        {'base': 'decimal', 'format': {'pattern': '0.00;0.00-', 'decimalChar': ','}})
    assert t.formatted(decimal.Decimal('-3.1415')) == '3,14-'


def test_datetime_format_without_default_locale(monkeypatch):
    # babel has no default locale if none of the LC_* or LANG variables is set.
    import babel.dates
    monkeypatch.setattr(babel.dates, 'LC_TIME', None)

    t = Datatype.fromvalue({'base': 'datetime', 'format': 'd.M.yyyy HH:mm'})
    assert t.formatted(t.parse('22.3.2015 22:05')) == '22.3.2015 22:05'

    t = Datatype.fromvalue({'base': 'time', 'format': 'HH:mm:ss'})
    assert t.formatted(t.parse('11:11:11')) == '11:11:11'


@pytest.mark.parametrize(
    'fmt,value,minutes',
    [
        ('yyyy-MM-ddXXX', '2024-03-01+05:30', 330),
        ('yyyy-MM-ddXXX', '2024-03-01Z', 0),
        ('d.M.yyyy xxx', '1.3.2024 -08:00', -480),
        ('yyyy-MM-ddxx', '2024-03-01+0530', 330),
        ('yyyy-MM-ddX', '2024-03-01-08', -480),
        ('yyyyMMddx', '20240301+0530', 330),
    ]
)
def test_date_with_timezone(fmt, value, minutes):
    datatype = Datatype.fromvalue({'base': 'date', 'format': fmt})
    date = datatype.read(value)
    assert date.replace(tzinfo=None) == datetime.datetime(2024, 3, 1)
    assert date.utcoffset() == datetime.timedelta(minutes=minutes)
    assert datatype.formatted(date) == value


@pytest.mark.parametrize(
    'value,microsecond,minutes',
    [
        ('11:11:11', 0, None),
        ('11:11:11.500000', 500000, None),
        ('11:11:11+05:30', 0, 330),
        ('11:11:11.000120-08:00', 120, -480),
    ]
)
def test_time_without_format(value, microsecond, minutes):
    datatype = Datatype.fromvalue('time')
    time = datatype.read(value)
    assert time.time() == datetime.time(11, 11, 11, microsecond)
    assert time.utcoffset() == (
        None if minutes is None else datetime.timedelta(minutes=minutes))
    assert datatype.formatted(time) == value
    assert datatype.formatted(time.timetz()) == value


def test_date():
    with pytest.warns(UserWarning):
        Datatype.fromvalue({'base': 'date', 'format': '2012+12+12'})

    t = Datatype.fromvalue({'base': 'datetime', 'format': 'd.M.yyyy HH:mm:ss.SSS'})
    assert t.formatted(datetime.datetime(2012, 12, 12, 12, 12, 12, microsecond=12345)) == \
           '12.12.2012 12:12:12.012'

    t = Datatype.fromvalue({'base': 'datetime', 'format': 'd.M.yyyy HH:mm X'})
    assert t.parse('22.3.2015 23:05 +0430') == t.parse('22.3.2015 22:05 +0330')

    t = Datatype.fromvalue({'base': 'time', 'format': 'HH:mm X'})
    assert t.parse('23:05 +0430') == t.parse('22:05 +0330')

    t = Datatype.fromvalue({'base': 'time'})
    assert t.parse('23:05:22') == t.parse('23:05:22')

    t = Datatype.fromvalue({'base': 'dateTimeStamp'})
    with pytest.raises(ValueError):
        t.parse('22.3.2015 22:05')
    assert t.formatted(t.parse('2012-12-01T12:12:12.123456+05:30')) == \
           '2012-12-01T12:12:12.123456+05:30'

    t = Datatype.fromvalue({'base': 'duration', 'format': 'P[1-5]Y'})
    with pytest.raises(ValueError):
        t.parse('P8Y')


def test_misc():
    t = Datatype.fromvalue({'base': 'any'})
    assert t.formatted(None) == 'None'

    t = Datatype.fromvalue({'base': 'boolean'})
    assert '{}'.format(t.basetype()) == 'boolean'
    assert t.parse(False) is False
    assert t.parse('false') is False
    assert t.formatted(True) == 'true'

    t = Datatype.fromvalue('decimal')
    assert t.formatted('1e6') == '1000000'


def test_NumberPattern():
    np = NumberPattern('0.0E#,##0 #')
    assert np.exponent_digits == 4
    assert not NumberPattern('#,##,##0').is_valid('234,567')


@pytest.mark.parametrize(
    'pattern,string,value',
    [
        ('000', '005', 5),
        ('000', '-005', -5),
        ('00.00', '05.50', decimal.Decimal('5.5')),
    ]
)
def test_number_pattern_with_leading_zeros(pattern, string, value):
    t = Datatype.fromvalue({'base': 'decimal', 'format': pattern})
    assert t.formatted(value) == string
    assert t.read(string) == value
    with pytest.raises(ValueError):
        t.read(string.replace('0', '', 1))


@pytest.mark.parametrize(
    'attr,bound,valid,invalid',
    [
        ('minimum', 0.1, '0.1', '0.09'),
        ('maximum', 0.7, '0.7', '0.71'),
        ('minimum', 2.0**60, str(2**60), str(2**60 - 1)),
    ]
)
def test_decimal_float_bounds(attr, bound, valid, invalid):
    dt = Datatype.fromvalue({'base': 'decimal', attr: bound})
    assert dt.read(valid) == decimal.Decimal(valid)
    with pytest.raises(ValueError):
        dt.read(invalid)
    assert getattr(Datatype.fromvalue(dt.asdict()), attr) == getattr(dt, attr)
