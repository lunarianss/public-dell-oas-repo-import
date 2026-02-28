# QuinlansClaw 🦋

A tool for crawling and collecting Public OpenAPI specifications.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the crawler
python -m quinlans_claw
```

## Project Structure

```
quinlans_claw/
├── quinlans_claw/     # Main package
│   ├── __init__.py
│   ├── crawler.py     # Core crawling logic
│   ├── parsers.py     # OpenAPI parsing
│   └── storage.py     # Storage utilities
├── tests/             # Tests
├── requirements.txt   # Dependencies
└── README.md
```

## Features

- [ ] Find public OpenAPI specs from various sources
- [ ] Parse and validate OpenAPI 3.x specifications
- [ ] Store collected specs
- [ ] Support multiple sources (APIs.guru, GitHub, etc.)