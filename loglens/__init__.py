"""
LogLens - A human-readable log analysis tool.

A library-first design for parsing, analyzing, and visualizing log files.
"""

__version__ = "0.1.0"

from loglens.events import Event, RetryGroup
from loglens.analyzer import Analyzer
from loglens.timeline import TimelineFormatter
from loglens.parsers import LogParser, JSONParser, RegexParser

__all__ = [
    "Event",
    "RetryGroup",
    "Analyzer",
    "TimelineFormatter",
    "LogParser",
    "JSONParser",
    "RegexParser",
]

