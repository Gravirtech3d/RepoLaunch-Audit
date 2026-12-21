"""Offline repository readiness checker. No network or command execution."""
import argparse
import json
from pathlib import Path
import sys
import re

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "coverage"}
SENSITIVE = re.compile(r"^(?:\.env(?:\..*)?|id_(?:rsa|ed25519)|credentials\.json|.*\.(?:pem|pfx|p12|key))$", re.I)

def inspect(root, max_mb=10):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Repository directory not found.")
    if not (0 < max_mb <= 10000):
        raise ValueError("max_mb must be positive and no greater than 10000.")
    paths = []
    skipped = 0
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if any(part in SKIP for part in rel.parts) or p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent != root):
            continue
        if p.is_file():
            paths.append(rel)
    names = {p.as_posix().lower() for p in paths}
    def nonempty(candidates):
        for p in paths:
            if p.as_posix().lower() in candidates:
                try:
                    if (root / p).stat().st_size:
                        return True
                except OSError:
                    pass
        return False

    items = []
    def add(key, status, message):
        items.append({"id": key, "status": status, "message": message})

    add("readme", "pass" if nonempty({"readme.md","readme.rst","readme.txt","readme"}) else "warn",
        "README present." if nonempty({"readme.md","readme.rst","readme.txt","readme"}) else "Add a README with installation and usage examples.")
    license_ok = nonempty({"license","license.md","license.txt","copying","copying.txt"})
    add("license", "pass" if license_ok else "warn", "License file present; review its terms." if license_ok else "Add a license only if you own or can license the source.")
    contributing = nonempty({"contributing.md",".github/contributing.md"})
    add("contributing", "pass" if contributing else "info", "Contribution guide present." if contributing else "Consider adding a contribution guide.")
    ignore = ".gitignore" in names
    add("gitignore", "pass" if ignore else "warn", "Git ignore file present." if ignore else "Add ignore rules appropriate to the project.")
    workflows = [p for p in names if p.startswith(".github/workflows/") and p.endswith((".yml",".yaml"))]
    add("ci", "pass" if workflows else "info", f"{len(workflows)} CI workflow file(s) found." if workflows else "No GitHub Actions workflow found; consider automated tests.")
    test_files = [p for p in names if p.startswith(("test/","tests/")) or Path(p).name.startswith("test_") or re.search(r"\.(?:test|spec)\.(?:[cm]?[jt]sx?)$", p)]
    add("tests", "pass" if test_files else "warn",f"{len(test_files)} candidate test file(s) found; tests were not run." if test_files else "No conventional test files found.")
    sensitive = []
    large = []
    for p in paths:
        if SENSITIVE.match(p.name) and not p.name.lower().endswith((".example",".sample",".template")):
            sensitive.append(p.as_posix())
        try:
            if (root / p).stat().st_size > max_mb * 1024 * 1024:
                large.append(p.as_posix())
        except OSError:
            skipped += 1
    add("sensitive_names", "fail" if sensitive else "pass",
        f"{len(sensitive)} potentially sensitive filename(s) found. Review locally before publishing; contents were not read." if sensitive else "No common sensitive filenames detected; this is not a secret scan.")
    add("large_files", "warn" if large else "pass", f"{len(large)} file(s) exceed {max_mb:g} MiB." if large else f"No files exceed {max_mb:g} MiB.")
    return {"checks":items, "total_files":len(paths),"unreadable_metadata":skipped,
            "sensitive_candidates":sensitive, "large_files":large,
            "summary":{status:sum(x["status"]==status for x in items) for status in ("pass","warn","fail","info")}}

def markdown(result):
    s = result["summary"]
    lines = ["# Repository readiness report", "", f"Files checked: {result['total_files']}", "",
             f"Pass: {s['pass']} | Warnings: {s['warn']} | Failures: {s['fail']} | Info: {s['info']}", "",
             "| Check | Status | Detail |", "|---|---|---|"]
    lines.extend(f"| {x['id']} | {x['status'].upper()} | {x['message'].replace('|','/')} |" for x in result["checks"])
    lines += ["", "This is a metadata and filename checklist, not a security audit or proof of quality. No tests were executed."]
    if result["unreadable_metadata"]:
        lines += ["", f"Metadata unavailable for {result['unreadable_metadata']} file(s)."]
    return "\n".join(lines)+"\n"

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--format", choices=["markdown","json"],default="markdown")
    parser.add_argument("--max-mb",type=float,default=10)
    parser.add_argument("--strict",action="store_true",help="Exit 1 for warnings or failures.")
    args=parser.parse_args(argv)
    try:
        result=inspect(args.path,args.max_mb)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,indent=2) if args.format=="json" else markdown(result),end="\n" if args.format=="json" else "")
    return 1 if result["summary"]["fail"] or (args.strict and result["summary"]["warn"]) else 0

if __name__=="__main__":
    sys.exit(main())
