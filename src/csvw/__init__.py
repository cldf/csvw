"""
csvw - https://w3c.github.io/csvw/primer/
"""

from .dsv import (
    NamedTupleReader,
    UnicodeDictReader,
    UnicodeReader,
    UnicodeReaderWithLineNumber,
    UnicodeWriter,
    iterrows,
    rewrite,
)
from .metadata import (
    CSVW,
    Column,
    Datatype,
    Dialect,
    ForeignKey,
    Link,
    NaturalLanguage,
    Table,
    TableGroup,
    URITemplate,
)

__all__ = [
    'CSVW',
    'Column',
    'Datatype',
    'Dialect',
    'ForeignKey',
    'Link',
    'NamedTupleReader',
    'NaturalLanguage',
    'Table',
    'TableGroup',
    'URITemplate',
    'UnicodeDictReader',
    'UnicodeReader',
    'UnicodeReaderWithLineNumber',
    'UnicodeWriter',
    'iterrows',
    'rewrite',
]
