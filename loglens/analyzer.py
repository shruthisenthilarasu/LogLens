"""
Log analysis engine.

Provides functionality to filter, detect patterns, and group
events for meaningful insights.
"""

from typing import Iterator, List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from loglens.events import Event, RetryGroup


class Analyzer:
    """
    Analyzes log events to extract insights.
    
    Features:
    - Error filtering
    - Retry pattern detection (ERROR and WARN events)
    - Event grouping by time proximity
    
    Design decisions:
    - Events are sorted once on initialization for efficiency (O(n log n))
    - Configuration is instance-level to avoid global state
    - Methods are deterministic and testable
    """
    
    def __init__(
        self,
        events: Iterator[Event],
        retry_window_seconds: int = 5,
        grouping_window_seconds: int = 2
    ):
        """
        Initialize analyzer with an iterator of events and configuration.
        
        Args:
            events: Iterator of Event objects (will be consumed)
            retry_window_seconds: Time window for detecting retries (default: 5 seconds)
                                 Events with same message within this window are considered retries
            grouping_window_seconds: Time window for grouping related events (default: 2 seconds)
                                    Useful for identifying failure cascades
        """
        # Convert to list for multiple passes
        # Tradeoff: We consume the iterator upfront to enable multiple analysis passes.
        # For very large logs, consider streaming alternatives (TODO: add streaming mode)
        self.events = sorted(events)  # Sort by timestamp
        self.retry_window_seconds = retry_window_seconds
        self.grouping_window_seconds = grouping_window_seconds
    
    def filter_errors(self) -> List[Event]:
        """
        Filter events to only include errors.
        
        Returns:
            List of error events, sorted by timestamp
        """
        return [event for event in self.events if event.is_error()]
    
    def detect_retries(self, time_window_seconds: Optional[int] = None) -> List[RetryGroup]:
        """
        Detect retry patterns (repeated ERROR or WARN events with same message).
        
        Heuristic: Events with identical message and level occurring within
        a time window are considered retries. This is a simple heuristic that
        works well for most cases but may have false positives/negatives.
        
        Tradeoffs:
        - Simple message matching: fast but may miss semantically similar retries
        - Time-based window: configurable but requires tuning for different systems
        - TODO: Add request-id based grouping for more accurate retry detection
        
        Args:
            time_window_seconds: Time window in seconds (defaults to instance config)
            
        Returns:
            List of RetryGroup objects representing collapsed retry patterns
        """
        if time_window_seconds is None:
            time_window_seconds = self.retry_window_seconds
        
        # Filter for ERROR and WARN events (both can indicate retries)
        retry_candidates = [
            event for event in self.events
            if event.is_error() or event.is_warning()
        ]
        
        if not retry_candidates:
            return []
        
        # Group by message and level (same error type)
        # Using (message, level) tuple to avoid grouping different severity levels
        events_by_key: Dict[Tuple[str, str], List[Event]] = defaultdict(list)
        for event in retry_candidates:
            key = (event.message, event.level)
            events_by_key[key].append(event)
        
        retry_groups: List[RetryGroup] = []
        
        # Detect retry sequences for each unique message+level combination
        for (message, level), events in events_by_key.items():
            if len(events) < 2:
                continue  # Need at least 2 events for a retry
            
            # Sort by timestamp to process chronologically
            sorted_events = sorted(events)
            
            # Group consecutive events within time window
            # Algorithm: sliding window that groups events within time_window_seconds
            current_group = [sorted_events[0]]
            
            for i in range(1, len(sorted_events)):
                time_diff = (sorted_events[i].timestamp - sorted_events[i-1].timestamp).total_seconds()
                
                if time_diff <= time_window_seconds:
                    current_group.append(sorted_events[i])
                else:
                    # End of current retry sequence, create RetryGroup if >= 2 events
                    if len(current_group) >= 2:
                        retry_group = RetryGroup(
                            message=message,
                            level=level,
                            retry_count=len(current_group),
                            first_timestamp=current_group[0].timestamp,
                            last_timestamp=current_group[-1].timestamp,
                            source=current_group[0].source,  # Use source from first event
                            events=current_group.copy()
                        )
                        retry_groups.append(retry_group)
                    
                    # Start new group
                    current_group = [sorted_events[i]]
            
            # Don't forget the last group
            if len(current_group) >= 2:
                retry_group = RetryGroup(
                    message=message,
                    level=level,
                    retry_count=len(current_group),
                    first_timestamp=current_group[0].timestamp,
                    last_timestamp=current_group[-1].timestamp,
                    source=current_group[0].source,
                    events=current_group.copy()
                )
                retry_groups.append(retry_group)
        
        # Sort by first timestamp for consistent output
        return sorted(retry_groups)
    
    def group_by_time(
        self,
        events: Optional[List[Event]] = None,
        window_seconds: Optional[int] = None
    ) -> List[List[Event]]:
        """
        Group events that occur within a time window of each other.
        
        Useful for identifying failure cascades and related events that happen
        in quick succession. Events are grouped chronologically, preserving
        original order within each group.
        
        Algorithm: Sequential grouping - events are added to current group
        if they're within window_seconds of the previous event. This creates
        contiguous time-based clusters.
        
        Args:
            events: List of events to group (defaults to self.events)
            window_seconds: Maximum time gap between events in a group
                           (defaults to instance config, default: 2 seconds)
            
        Returns:
            List of event groups, where each group is a list of events
            sorted by timestamp
        """
        if events is None:
            events = self.events
        
        if window_seconds is None:
            window_seconds = self.grouping_window_seconds
        
        if not events:
            return []
        
        # Ensure events are sorted (defensive programming)
        sorted_events = sorted(events)
        
        groups: List[List[Event]] = []
        current_group: List[Event] = [sorted_events[0]]
        
        for i in range(1, len(sorted_events)):
            time_diff = (sorted_events[i].timestamp - sorted_events[i-1].timestamp).total_seconds()
            
            if time_diff <= window_seconds:
                current_group.append(sorted_events[i])
            else:
                # Start a new group
                groups.append(current_group)
                current_group = [sorted_events[i]]
        
        # Add the last group
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def group_by_time_proximity(self, time_window_seconds: int = 300) -> List[List[Event]]:
        """
        Legacy method name - use group_by_time() instead.
        
        Kept for backward compatibility.
        """
        return self.group_by_time(window_seconds=time_window_seconds)
    
    def get_summary(self) -> Dict[str, int]:
        """
        Get a summary of event statistics.
        
        Returns:
            Dictionary with counts by level
        """
        summary = defaultdict(int)
        for event in self.events:
            summary[event.level] += 1
        
        return dict(summary)

