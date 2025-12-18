"""
Event model for representing log entries.

Events are normalized representations of log lines, making them
sortable and comparable regardless of their original format.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List


@dataclass
class Event:
    """
    Represents a single log event with normalized fields.
    
    Events are designed to be:
    - Sortable by timestamp
    - Comparable for deduplication
    - Rich enough to support various analysis patterns
    """
    
    timestamp: datetime
    level: str
    message: str
    source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __lt__(self, other: "Event") -> bool:
        """Enable sorting by timestamp."""
        if not isinstance(other, Event):
            return NotImplemented
        return self.timestamp < other.timestamp
    
    def __le__(self, other: "Event") -> bool:
        """Enable sorting by timestamp."""
        if not isinstance(other, Event):
            return NotImplemented
        return self.timestamp <= other.timestamp
    
    def __gt__(self, other: "Event") -> bool:
        """Enable sorting by timestamp."""
        if not isinstance(other, Event):
            return NotImplemented
        return self.timestamp > other.timestamp
    
    def __ge__(self, other: "Event") -> bool:
        """Enable sorting by timestamp."""
        if not isinstance(other, Event):
            return NotImplemented
        return self.timestamp >= other.timestamp
    
    def is_error(self) -> bool:
        """Check if this event represents an error."""
        error_levels = {"ERROR", "FATAL", "CRITICAL", "ERR"}
        return self.level.upper() in error_levels
    
    def is_warning(self) -> bool:
        """Check if this event represents a warning."""
        warning_levels = {"WARN", "WARNING"}
        return self.level.upper() in warning_levels


@dataclass
class RetryGroup:
    """
    Represents a collapsed retry pattern - multiple similar events grouped together.
    
    This is a logical event that represents N retries of the same error/warning
    within a time window. Used to reduce noise in timeline output while preserving
    important information about retry frequency and duration.
    
    Design decision: We use a separate dataclass rather than modifying Event
    to keep the Event model clean and avoid coupling analysis logic with the
    core data model. This also makes it easier to test retry detection separately.
    """
    
    message: str
    level: str
    retry_count: int
    first_timestamp: datetime
    last_timestamp: datetime
    source: Optional[str] = None
    events: List[Event] = field(default_factory=list)
    
    def duration_seconds(self) -> float:
        """Calculate the duration of the retry window in seconds."""
        return (self.last_timestamp - self.first_timestamp).total_seconds()
    
    def __lt__(self, other: "RetryGroup") -> bool:
        """Enable sorting by first timestamp."""
        if not isinstance(other, RetryGroup):
            return NotImplemented
        return self.first_timestamp < other.first_timestamp

