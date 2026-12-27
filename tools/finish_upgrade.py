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


def check_main(visibility):
    require(api("", '[.visibility,.default_branch] | join("/")') == f"{visibility}/main",
            f"Expected the {visibility} project on main.")
    require(run("git", "branch", "--show-current") == "main", "Expected local main.")
    require(run("git", "remote", "get-url", "--push", "--all", "origin") == URL,
            "Unexpected push destination.")


def verify(visibility):
    check_main(visibility)
    commit = run("git", "rev-parse", "HEAD")
    require(api("/commits/main", ".sha") == commit, "GitHub main differs from local HEAD.")
    for name in ("README.md", "README-FINAL.md", "AGENTS.md"):
        sha = run("git", "rev-parse", "HEAD:" + name)
        require(api("/contents/" + name + "?ref=main", ".sha") == sha, name + " differs on GitHub.")
        print(name, sha)
    print("Verified",visibility,"main",commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-m", "--message")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--public", action="store_true",
                        help="Require the owner-confirmed public project instead of private")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    visibility = "public" if args.public else "private"
    if args.verify_only:
        return verify(visibility)
    require(args.message and "README.md" in args.files, "Supply -m and reviewed paths including README.md.")
    check_main(visibility)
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
    baseline = {name: (ROOT/name).read_bytes() for name in files}
    subprocess.run([sys.executable, "tools/release_tests.py"], cwd=ROOT, check=True)
    require(all((ROOT/name).read_bytes()==baseline[name] for name in files),
            "Reviewed files changed while testing. Review the new diff.")
    require(not run("git","diff","--cached","--name-only"), "Staged changes appeared while testing.")
    require(api("/commits/main", ".sha") == run("git","rev-parse","HEAD"),
            "Remote main changed during tests. Reconcile before publishing.")
    run("git", "--literal-pathspecs", "add", "--", *files)
    staged = set(run("git", "diff", "--cached", "--name-only").splitlines())
    require("README.md" in staged and staged <= set(files), "Check staged paths and README update.")
    run("git", "diff", "--cached", "--check")
    print(run("git", "commit", "-m", args.message))
    check_main(visibility)
    run("git", "push", "origin", "HEAD:refs/heads/main")
    verify(visibility)


if __name__ == "__main__":
    main()
