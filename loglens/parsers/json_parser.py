"""
JSON log parser for structured logs.

Expects one JSON object per line (JSONL format), which is
common in modern logging systems.
"""

import json
from datetime import datetime
from typing import Iterator, Optional, Dict, Any

from loglens.events import Event
from loglens.parsers.base import LogParser


class JSONParser(LogParser):
    """
    Parser for JSON logs (one JSON object per line).
    
    Expected JSON fields:
    - timestamp (ISO format string or Unix timestamp)
    - level (log level string)
    - message (log message)
    - source/service (optional service identifier)
    - Any other fields go into metadata
    """
    
    def parse(self) -> Iterator[Event]:
        """
        Parse JSON log file and yield Event objects.
        
        Yields:
            Event: Parsed log events
            
        Note:
            Skips lines that are not valid JSON or missing required fields.
        """
        for line_num, line in enumerate(self._read_lines(), start=1):
            if not line.strip():
                continue
            
            try:
                data = json.loads(line)
                event = self._parse_json_object(data, line_num)
                if event:
                    yield event
            except json.JSONDecodeError:
                # Skip invalid JSON lines
                continue
            except Exception:
                # Skip lines that cause unexpected errors
                continue
    
    def _parse_json_object(self, data: Dict[str, Any], line_num: int) -> Optional[Event]:
        """
        Convert a JSON object into an Event.
        
        Args:
            data: Parsed JSON object
            line_num: Line number for error reporting
            
        Returns:
            Event if parsing succeeds, None otherwise
        """
        # Extract required fields
        timestamp_str = data.get("timestamp") or data.get("time") or data.get("@timestamp")
        level = data.get("level") or data.get("severity") or data.get("log_level") or "INFO"
        message = data.get("message") or data.get("msg") or data.get("text") or ""
        
        if not timestamp_str:
            # Try to parse timestamp from other fields
            return None
        
        # Parse timestamp
        timestamp = self._parse_timestamp(timestamp_str)
        if timestamp is None:
            return None
        
        # Extract optional fields
        source = data.get("source") or data.get("service") or data.get("service_name")
        
        # Build metadata from remaining fields
        metadata = {}
        excluded_keys = {"timestamp", "time", "@timestamp", "level", "severity", 
                        "log_level", "message", "msg", "text", "source", "service", 
                        "service_name"}
        
        for key, value in data.items():
            if key not in excluded_keys:
                metadata[key] = value
        
        return Event(
            timestamp=timestamp,
            level=str(level).upper(),
            message=str(message),
            source=source,
            metadata=metadata
        )
    
    def _parse_timestamp(self, timestamp_str: Any) -> Optional[datetime]:
        """
        Parse timestamp from various formats.
        
        Supports:
        - ISO format strings
        - Unix timestamps (int or float)
        - Unix timestamps as strings
        
        Args:
            timestamp_str: Timestamp in various formats
            
        Returns:
            datetime object or None if parsing fails
        """
        if isinstance(timestamp_str, (int, float)):
            # Unix timestamp
            return datetime.fromtimestamp(timestamp_str)
        
        if isinstance(timestamp_str, str):
            # Try ISO format first
            try:
                return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            except ValueError:
                pass
            
            # Try Unix timestamp as string
            try:
                return datetime.fromtimestamp(float(timestamp_str))
            except (ValueError, OSError):
                pass
        
        return None

