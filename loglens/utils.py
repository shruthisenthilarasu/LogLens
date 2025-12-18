"""
Utility functions for loglens.

Helper functions for common operations.
"""

from pathlib import Path
from typing import Optional

from loglens.parsers import JSONParser, RegexParser, LogParser


def detect_parser(file_path: str | Path) -> LogParser:
    """
    Automatically detect the appropriate parser for a log file.
    
    Detection logic:
    - If file extension is .json or .jsonl, use JSONParser
    - Otherwise, try JSONParser first (for JSONL), fallback to RegexParser
    
    Args:
        file_path: Path to log file
        
    Returns:
        Appropriate LogParser instance
        
    Raises:
        ValueError: If no suitable parser can be determined
    """
    path = Path(file_path)
    
    # Check file extension
    if path.suffix.lower() in (".json", ".jsonl"):
        return JSONParser(file_path)
    
    # Try to detect by sampling first line
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            first_line = f.readline().strip()
            
            # Try parsing as JSON
            if first_line.startswith("{") and first_line.endswith("}"):
                try:
                    import json
                    json.loads(first_line)
                    return JSONParser(file_path)
                except (json.JSONDecodeError, ValueError):
                    pass
    except IOError:
        pass
    
    # Default to regex parser
    return RegexParser(file_path)

