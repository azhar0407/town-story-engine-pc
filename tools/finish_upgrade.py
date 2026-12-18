"""Publish a reviewed engine upgrade from main and verify GitHub's copy."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "azhar0407/town-story-engine-pc"
URL = f"https://github.com/{REPO}.git"


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def api(path, field):
    return run("gh", "api", f"repos/{REPO}{path}", "--jq", field)


def private_main():
    require(api("", '[.visibility,.default_branch] | join("/")') == "private/main",
            "Expected the private project on main.")
    require(run("git", "branch", "--show-current") == "main", "Expected local main.")
    require(run("git", "remote", "get-url", "--push", "--all", "origin") == URL,
            "Unexpected push destination.")


def verify():
    private_main()
    commit = run("git", "rev-parse", "HEAD")
    require(api("/commits/main", ".sha") == commit, "GitHub main differs from local HEAD.")
    for name in ("README.md", "README-FINAL.md", "AGENTS.md"):
        sha = run("git", "rev-parse", "HEAD:" + name)
        require(api("/contents/" + name + "?ref=main", ".sha") == sha, name + " differs on GitHub.")
        print(name, sha)
    print("Verified private main", commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-m", "--message")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.verify_only:
        return verify()
    require(args.message and "README.md" in args.files, "Supply -m and reviewed paths including README.md.")
    private_main()
    require(api("/commits/main", ".sha") == run("git", "rev-parse", "HEAD"),
            "Reconcile local and remote history before publishing.")
    require(not run("git", "diff", "--cached", "--name-only"), "Review existing staged work first.")
    files = []
    for name in args.files:
        path = ROOT / name
        relative = path.resolve().relative_to(ROOT)
        parts = [p.lower() for p in relative.parts]
        require(path.is_file() and not path.is_symlink() and
                path.suffix.lower() in {".md", ".py", ".ps1", ".sh", ".toml", ".yml", ".yaml"} and
                not any(p.startswith(".") or p in {"clips","out","scripts","upload-packages",
                        "cache","__pycache__","secrets"} for p in parts),
                f"Outside engine publication scope: {name}")
        files.append(relative.as_posix())
        if path.suffix.lower() == ".py":
            compile(path.read_bytes(), name, "exec")
    subprocess.run([sys.executable, "setup_check.py"], cwd=ROOT, check=True)
    run("git", "--literal-pathspecs", "add", "--", *files)
    staged = set(run("git", "diff", "--cached", "--name-only").splitlines())
    require("README.md" in staged and staged <= set(files), "Check staged paths and README update.")
    run("git", "diff", "--cached", "--check")
    print(run("git", "commit", "-m", args.message))
    private_main()
    run("git", "push", "origin", "HEAD:refs/heads/main")
    verify()


if __name__ == "__main__":
    main()
