#!/usr/bin/env python3
"""
Example script demonstrating LogLens library usage.

This shows how to use LogLens programmatically without the CLI.
"""

from loglens import Event, Analyzer, TimelineFormatter
from loglens.parsers import JSONParser, RegexParser
from loglens.utils import detect_parser


def example_json_analysis():
    """Example: Analyze JSON logs."""
    print("=" * 80)
    print("Example 1: Analyzing JSON logs")
    print("=" * 80)
    
    parser = JSONParser("test_log.jsonl")
    events = list(parser.parse())
    
    analyzer = Analyzer(iter(events))
    errors = analyzer.filter_errors()
    retries = analyzer.detect_retries()
    
    formatter = TimelineFormatter(errors, retries)
    print(formatter.format())


def example_text_analysis():
    """Example: Analyze plain text logs."""
    print("\n" + "=" * 80)
    print("Example 2: Analyzing plain text logs")
    print("=" * 80)
    
    parser = RegexParser("test_log.txt")
    events = list(parser.parse())
    
    analyzer = Analyzer(iter(events))
    summary = analyzer.get_summary()
    
    formatter = TimelineFormatter(events)
    print(formatter.format())
    print("\n" + formatter.format_summary(summary))


def example_auto_detect():
    """Example: Auto-detect parser type."""
    print("\n" + "=" * 80)
    print("Example 3: Auto-detecting parser")
    print("=" * 80)
    
    # Automatically detect the right parser
    parser = detect_parser("test_log.jsonl")
    print(f"Detected parser: {type(parser).__name__}")
    
    events = list(parser.parse())
    analyzer = Analyzer(iter(events))
    
    # Group events by time proximity
    groups = analyzer.group_by_time_proximity(time_window_seconds=60)
    print(f"\nFound {len(groups)} time-based groups")
    for i, group in enumerate(groups, 1):
        print(f"  Group {i}: {len(group)} events")


if __name__ == "__main__":
    try:
        example_json_analysis()
        example_text_analysis()
        example_auto_detect()
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Make sure test_log.jsonl and test_log.txt exist in the current directory")

