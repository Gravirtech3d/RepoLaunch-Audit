# RepoLaunch Audit

A small offline CLI for preparing repositories for public releases. It checks common project hygiene and flags potentially sensitive filenames without reading their contents or making network requests.

## Run

Python 3.10+; no third-party dependencies.

```bash
python repo_audit.py path/to/repository
python repo_audit.py path/to/repository --format json
python repo_audit.py path/to/repository --strict --max-mb 10
python -m unittest -v
```

By default errors flagged by the checker produce exit code 1; warnings also do so with --strict. An invalid invocation produces exit code 2. Markdown reports omit potentially sensitive file paths; JSON reports include candidate paths for local review. Do not publish JSON output without reviewing it.

## What it checks

README, license, contribution guide, gitignore, CI workflow files, conventional test filenames, common sensitive filenames, large files. It does not interpret .gitignore patterns or execute tests, inspect secret contents, validate license ownership, or determine whether a project is safe to release. It is a checklist and not a security scan.

## Intended use

Use the output to plan actual improvements to your own repository, then rerun the checker. File existence is not proof of quality. Report bugs with sample repository layouts and corresponding unit tests.

## License

Use the license chosen by the repository owner before publishing code; no third-party dependencies are bundled.
