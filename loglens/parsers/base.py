"""
Base parser interface for log parsing.

All parsers must implement this interface to ensure consistent
behavior across different log formats.
"""

from abc import ABC, abstractmethod
from typing import Iterator, Optional
from pathlib import Path

from loglens.events import Event


class LogParser(ABC):
    """
    Abstract base class for log parsers.
    
    Parsers are responsible for reading log files and converting
    raw log lines into normalized Event objects.
    """
    
    def __init__(self, file_path: str | Path):
        """
        Initialize parser with a log file path.
        
        Args:
            file_path: Path to the log file to parse
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Log file not found: {self.file_path}")
    
    @abstractmethod
    def parse(self) -> Iterator[Event]:
        """
        Parse the log file and yield Event objects.
        
        Yields:
            Event: Normalized log events
            
        Raises:
            IOError: If the file cannot be read
        """
        pass
    
    def _read_lines(self) -> Iterator[str]:
        """
        Read lines from the log file.
        
        Yields:
            str: Raw log lines
            
        Raises:
            IOError: If the file cannot be read
        """
        try:
            with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    yield line.rstrip("\n\r")
        except IOError as e:
            raise IOError(f"Failed to read log file {self.file_path}: {e}")

