# LogLens

A human-readable log analysis tool for Python. LogLens provides a clean, library-first design for parsing, analyzing, and visualizing log files programmatically or via CLI.

## Features

- **Multiple Parser Support**: JSON logs (JSONL) and plain text logs via regex
- **Event Model**: Normalized event representation with timestamps, levels, and metadata
- **Analysis Engine**: Error filtering, retry pattern detection, and event grouping
- **Timeline Output**: Human-readable timeline visualization
- **CLI Interface**: Simple command-line tool for quick log analysis
- **No External Dependencies**: Pure Python, works out of the box

## Installation

```bash
pip install -e .
```

## Usage

### CLI

```bash
# Analyze a log file
loglens analyze app.log

# Show only errors
loglens analyze app.log --errors-only

# Analyze JSON logs
loglens analyze app.jsonl
```

### Library Usage

```python
from loglens import Event, Analyzer, TimelineFormatter
from loglens.parsers import JSONParser

# Parse logs
parser = JSONParser("app.jsonl")
events = list(parser.parse())

# Analyze
analyzer = Analyzer(iter(events))
errors = analyzer.filter_errors()
retries = analyzer.detect_retries()

# Format timeline
formatter = TimelineFormatter(errors, retries)
print(formatter.format())
```

## Project Structure

```
loglens/
  ├── __init__.py          # Package exports
  ├── events.py            # Event dataclass
  ├── analyzer.py          # Analysis engine
  ├── timeline.py          # Timeline formatter
  ├── cli.py               # CLI interface
  ├── utils.py             # Utility functions
  └── parsers/
      ├── __init__.py
      ├── base.py          # Base parser interface
      ├── json_parser.py   # JSON log parser
      └── regex_parser.py  # Regex-based text parser
```

## Requirements

- Python 3.10+

## License

MIT

