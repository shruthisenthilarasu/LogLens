"""
Command-line interface for loglens.

Provides a simple CLI for analyzing log files without writing code.
"""

import argparse
import sys
from pathlib import Path

from loglens.utils import detect_parser
from loglens.analyzer import Analyzer
from loglens.timeline import TimelineFormatter


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="LogLens - Human-readable log analysis tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  loglens analyze app.log
  loglens analyze app.log --errors-only
  loglens analyze app.jsonl
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Analyze command
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze a log file and display timeline"
    )
    analyze_parser.add_argument(
        "logfile",
        type=str,
        help="Path to log file to analyze"
    )
    analyze_parser.add_argument(
        "--errors-only",
        action="store_true",
        help="Show only error events"
    )
    analyze_parser.add_argument(
        "--retry-window",
        type=int,
        default=5,
        help="Time window in seconds for detecting retries (default: 5)"
    )
    analyze_parser.add_argument(
        "--group-window",
        type=int,
        default=2,
        help="Time window in seconds for grouping related events (default: 2)"
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == "analyze":
        analyze_log(
            args.logfile,
            args.errors_only,
            args.retry_window,
            args.group_window
        )


def analyze_log(
    logfile: str,
    errors_only: bool,
    retry_window: int,
    group_window: int
):
    """
    Analyze a log file and print the timeline.
    
    Args:
        logfile: Path to log file
        errors_only: If True, only show error events
        retry_window: Time window for retry detection in seconds
        group_window: Time window for grouping related events in seconds
    """
    try:
        # Detect and create parser
        parser = detect_parser(logfile)
        
        # Parse events
        events = list(parser.parse())
        
        if not events:
            print(f"No events found in {logfile}")
            sys.exit(0)
        
        # Create analyzer with configuration
        # Note: Analyzer is CLI-agnostic - config comes from CLI args
        analyzer = Analyzer(
            iter(events),
            retry_window_seconds=retry_window,
            grouping_window_seconds=group_window
        )
        
        # Filter if needed
        if errors_only:
            events = analyzer.filter_errors()
            if not events:
                print("No error events found.")
                sys.exit(0)
        
        # Detect retries (returns List[RetryGroup])
        retry_groups = analyzer.detect_retries()
        
        # Group events by time proximity (optional, for visualization)
        event_groups = analyzer.group_by_time(events=events)
        
        # Format and print timeline
        # TimelineFormatter handles collapsed retries and grouped events
        formatter = TimelineFormatter(
            events=events,
            retry_groups=retry_groups,
            event_groups=event_groups if len(event_groups) > 1 else None
        )
        timeline = formatter.format(collapse_retries=True)
        print(timeline)
        
        # Print summary
        if not errors_only:
            summary = analyzer.get_summary()
            summary_str = formatter.format_summary(summary)
            print("\n" + summary_str)
        
        # Print retry information if found
        if retry_groups:
            print("\n" + "=" * 100)
            print("RETRY PATTERNS DETECTED")
            print("=" * 100)
            for retry_group in retry_groups:
                print(f"\nMessage: {retry_group.message[:80]}...")
                print(f"  Level: {retry_group.level}")
                print(f"  Retries: {retry_group.retry_count} occurrences")
                print(f"  Duration: {retry_group.duration_seconds():.1f} seconds")
                print(f"  First: {retry_group.first_timestamp}")
                print(f"  Last:  {retry_group.last_timestamp}")
    
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

