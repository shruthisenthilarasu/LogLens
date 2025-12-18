"""
Timeline formatter for human-readable log visualization.

Converts analyzed events into a readable timeline format.
"""

from typing import List, Dict, Optional
from datetime import datetime

from loglens.events import Event, RetryGroup


class TimelineFormatter:
    """
    Formats events into a human-readable timeline string.
    
    Features:
    - Collapsed retry display (shows retries as single logical events)
    - Grouped event display (shows related events together)
    - Clean, readable output without JSON dumps
    
    Design: Separates formatting logic from analysis logic, making it easy
    to add new output formats (e.g., JSON, HTML) without changing analysis.
    """
    
    def __init__(
        self,
        events: List[Event],
        retry_groups: Optional[List[RetryGroup]] = None,
        event_groups: Optional[List[List[Event]]] = None
    ):
        """
        Initialize formatter with events and optional analysis results.
        
        Args:
            events: List of events to format
            retry_groups: Optional list of RetryGroup objects (collapsed retries)
            event_groups: Optional list of event groups (temporal clusters)
        """
        self.events = events
        self.retry_groups = retry_groups or []
        self.event_groups = event_groups
        
        # Build lookup for quick retry group access by message
        self._retry_by_message: Dict[str, RetryGroup] = {
            rg.message: rg for rg in self.retry_groups
        }
    
    def format(self, max_message_length: int = 80, collapse_retries: bool = True) -> str:
        """
        Format events into a timeline string.
        
        Args:
            max_message_length: Maximum length for message preview
            collapse_retries: If True, show retries as collapsed logical events
            
        Returns:
            Formatted timeline string
        """
        if not self.events:
            return "No events found.\n"
        
        lines = []
        lines.append("=" * 100)
        lines.append("LOG TIMELINE")
        lines.append("=" * 100)
        lines.append("")
        
        if collapse_retries and len(self.retry_groups) > 0:
            # Show retries as collapsed events, then non-retry events
            formatted_events = self._format_with_retries(max_message_length)
        elif self.event_groups and self._has_meaningful_groups():
            # Show events grouped by time proximity (only if events are actually grouped)
            formatted_events = self._format_with_groups(max_message_length)
        else:
            # Standard formatting
            formatted_events = [
                self._format_event(event, max_message_length)
                for event in self.events
            ]
        
        lines.extend(formatted_events)
        lines.append("")
        lines.append("=" * 100)
        
        return "\n".join(lines)
    
    def _format_with_retries(self, max_message_length: int) -> List[str]:
        """
        Format events with retries collapsed into logical events.
        
        Returns list of formatted lines, with retries shown as single entries.
        """
        lines = []
        
        # Track which events are part of retries using (timestamp, message, level) tuple
        # This is more reliable than id() since events might be different instances
        retry_event_keys = set()
        for retry_group in self.retry_groups:
            for event in retry_group.events:
                key = (event.timestamp, event.message, event.level)
                retry_event_keys.add(key)
        
        # First, show collapsed retries (sorted by first timestamp)
        for retry_group in sorted(self.retry_groups):
            line = self._format_retry_group(retry_group, max_message_length)
            lines.append(line)
        
        # Then show non-retry events (preserving original order)
        for event in self.events:
            key = (event.timestamp, event.message, event.level)
            if key not in retry_event_keys:
                line = self._format_event(event, max_message_length)
                lines.append(line)
        
        return lines
    
    def _has_meaningful_groups(self) -> bool:
        """
        Check if event groups represent actual clustering (not just one event per group).
        
        Returns:
            True if there are groups with multiple events or fewer groups than total events
        """
        if not self.event_groups:
            return False
        
        total_events_in_groups = sum(len(group) for group in self.event_groups)
        # Groups are meaningful if:
        # 1. There are groups with multiple events, OR
        # 2. There are fewer groups than total events (some grouping occurred)
        has_multi_event_groups = any(len(group) > 1 for group in self.event_groups)
        fewer_groups_than_events = len(self.event_groups) < total_events_in_groups
        
        return has_multi_event_groups or fewer_groups_than_events
    
    def _format_with_groups(self, max_message_length: int) -> List[str]:
        """
        Format events grouped by time proximity.
        
        Shows groups separated by blank lines for visual clarity.
        """
        lines = []
        
        for i, group in enumerate(self.event_groups):
            if i > 0:
                lines.append("")  # Blank line between groups
            
            # Format group header if group has multiple events
            if len(group) > 1:
                first_time = group[0].timestamp.strftime("%H:%M:%S")
                last_time = group[-1].timestamp.strftime("%H:%M:%S")
                duration = (group[-1].timestamp - group[0].timestamp).total_seconds()
                lines.append(f"  └─ Event cluster ({len(group)} events, {duration:.1f}s)")
            
            # Format events in group
            for event in group:
                line = self._format_event(event, max_message_length)
                # Indent grouped events slightly
                if len(group) > 1:
                    line = "  " + line
                lines.append(line)
        
        return lines
    
    def _format_event(self, event: Event, max_message_length: int) -> str:
        """
        Format a single event into a timeline line.
        
        Args:
            event: Event to format
            max_message_length: Maximum message length
            
        Returns:
            Formatted event string
        """
        timestamp_str = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        level_str = f"[{event.level:^7}]"
        
        # Truncate message if too long
        message = event.message
        if len(message) > max_message_length:
            message = message[:max_message_length - 3] + "..."
        
        # Build the line
        parts = [
            timestamp_str,
            level_str,
            message
        ]
        
        if event.source:
            parts.insert(2, f"[{event.source}]")
        
        return "  ".join(parts)
    
    def _format_retry_group(self, retry_group: RetryGroup, max_message_length: int) -> str:
        """
        Format a RetryGroup as a collapsed logical event.
        
        Example: "[10:21:05] DB connection failed (retried 3 times over 6s)"
        
        Args:
            retry_group: RetryGroup to format
            max_message_length: Maximum message length
            
        Returns:
            Formatted retry group string
        """
        # Use first timestamp for display
        timestamp_str = retry_group.first_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        level_str = f"[{retry_group.level:^7}]"
        
        # Truncate message if too long
        message = retry_group.message
        if len(message) > max_message_length:
            message = message[:max_message_length - 3] + "..."
        
        # Format retry annotation
        duration = retry_group.duration_seconds()
        # Show fractional seconds if < 1s, otherwise whole seconds
        if duration < 1.0:
            duration_str = f"{duration:.1f}s"
        else:
            duration_str = f"{duration:.0f}s"
        retry_info = f" (retried {retry_group.retry_count} times over {duration_str})"
        
        # Build the line
        parts = [
            timestamp_str,
            level_str,
            message + retry_info
        ]
        
        if retry_group.source:
            parts.insert(2, f"[{retry_group.source}]")
        
        return "  ".join(parts)
    
    def format_summary(self, summary: Dict[str, int]) -> str:
        """
        Format a summary statistics dictionary.
        
        Args:
            summary: Dictionary with level -> count mapping
            
        Returns:
            Formatted summary string
        """
        lines = []
        lines.append("SUMMARY")
        lines.append("-" * 50)
        
        total = sum(summary.values())
        lines.append(f"Total events: {total}")
        lines.append("")
        
        for level, count in sorted(summary.items()):
            percentage = (count / total * 100) if total > 0 else 0
            lines.append(f"  {level:10} {count:6} ({percentage:5.1f}%)")
        
        return "\n".join(lines)

