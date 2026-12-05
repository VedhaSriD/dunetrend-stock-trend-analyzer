"""Custom exceptions used across DuneTrend."""
from __future__ import annotations


class DataError(Exception):
    """Raised when price data is missing, malformed or invalid."""


class SymbolNotFound(DataError):
    """Raised when no data can be found for a ticker symbol."""
