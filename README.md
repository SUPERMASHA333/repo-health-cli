# repo-health-cli

A lightweight, zero-dependency Python CLI tool that checks whether a local repository includes essential open-source project files (`README`, `LICENSE`, `.gitignore`, and tests) and verifies that local Markdown links in the README resolve properly.

## Requirements

- Python 3.10+ (standard library only, no third-party dependencies)

## Usage

Audit the current directory:

```bash
python repo_health.py .
```

Output a JSON report:

```bash
python repo_health.py /path/to/repo --json
```

Exit codes:
- `0` — all checks passed
- `1` — one or more checks failed
- `2` — target directory does not exist

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

This project is licensed under the [MIT License](LICENSE).
