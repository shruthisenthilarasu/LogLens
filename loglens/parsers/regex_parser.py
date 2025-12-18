"""
Regex-based parser for plain text logs.

Uses configurable regex patterns to extract structured information
from unstructured log lines.
"""

import re
from datetime import datetime
from typing import Iterator, Optional, Pattern

from loglens.events import Event
from loglens.parsers.base import LogParser


class RegexParser(LogParser):
    """
    Parser for plain text logs using regex patterns.
    
    Supports common log formats like:
    - ISO timestamp with level and message
    - Apache/Nginx access logs
    - Standard syslog format
    """
    
    # Common regex patterns for different log formats
    ISO_PATTERN = re.compile(
        r"(?P<timestamp>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)"
        r"\s+(?P<level>\w+)\s+(?P<message>.*)"
    )
    
    SYSLOG_PATTERN = re.compile(
        r"(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})"
        r"\s+(?P<source>\S+)\s+(?P<level>\w+):\s+(?P<message>.*)"
    )
    
    SIMPLE_PATTERN = re.compile(
        r"\[(?P<timestamp>[^\]]+)\]\s+\[(?P<level>\w+)\]\s+(?P<message>.*)"
    )
    
    def __init__(self, file_path: str, pattern: Optional[Pattern] = None):
        """
        Initialize regex parser.
        
        Args:
            file_path: Path to log file
            pattern: Custom regex pattern. If None, tries common patterns.
                     Pattern should have named groups: timestamp, level, message
        """
        super().__init__(file_path)
        self.pattern = pattern or self._detect_pattern()
    
    def parse(self) -> Iterator[Event]:
        """
        Parse log file using regex pattern and yield Event objects.
        
        Yields:
            Event: Parsed log events
            
        Note:
            Lines that don't match the pattern are skipped.
        """
        for line in self._read_lines():
            if not line.strip():
                continue
            
            event = self._parse_line(line)
            if event:
                yield event
    
    def _parse_line(self, line: str) -> Optional[Event]:
        """
        Parse a single log line using regex.
        
        Args:
            line: Raw log line
            
        Returns:
            Event if parsing succeeds, None otherwise
        """
        match = self.pattern.match(line)
        if not match:
            return None
        
        groups = match.groupdict()
        timestamp_str = groups.get("timestamp", "")
        level = groups.get("level", "INFO")
        message = groups.get("message", line)
        source = groups.get("source")
        
        timestamp = self._parse_timestamp(timestamp_str)
        if timestamp is None:
            return None
        
        return Event(
            timestamp=timestamp,
            level=level.upper(),
            message=message.strip(),
            source=source,
            metadata={"raw_line": line}
        )
    
    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """
        Parse timestamp string into datetime object.
        
        Args:
            timestamp_str: Timestamp string from regex match
            
        Returns:
            datetime object or None if parsing fails
        """
        if not timestamp_str:
            return None
        
        # Try ISO format
        try:
            return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except ValueError:
            pass
        
        # Try common formats
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%b %d %H:%M:%S",  # syslog format (without year)
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue
        
        return None
    
    def _detect_pattern(self) -> Pattern:
        """
        Detect the best regex pattern by sampling the file.
        
        Returns:
            Best matching regex pattern
        """
        # Sample first few lines to detect pattern
        sample_lines = []
        try:
            with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
                for i, line in enumerate(f):
                    if i >= 10:  # Sample first 10 lines
                        break
                    if line.strip():
                        sample_lines.append(line.strip())
        except IOError:
            pass
        
        # Try patterns in order of specificity
        patterns = [
            (self.ISO_PATTERN, "ISO"),
            (self.SYSLOG_PATTERN, "syslog"),
            (self.SIMPLE_PATTERN, "simple"),
        ]
        
        for pattern, name in patterns:
            matches = sum(1 for line in sample_lines if pattern.match(line))
            if matches > len(sample_lines) * 0.5:  # At least 50% match
                return pattern
        
        # Default to ISO pattern
        return self.ISO_PATTERN

