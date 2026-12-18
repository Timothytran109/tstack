#!/usr/bin/env python3
"""Compare Git and file state before and after a review. Ignored files are out of scope.

Refs and stash are repository-wide. A commit on another branch is reported as a
change. Rerun the review if this happens.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile


DIGEST_FIELDS = ("index", "refs", "stash")
FIELDS = ("worktree", "head", "ref", *DIGEST_FIELDS, "status", "files")
SPECIAL_FILE_MARKERS = {stat.S_IFIFO: "special:fifo", stat.S_IFSOCK: "special:socket"}
FILE_MARKERS = ("missing", "directory", "unreadable", "special", *SPECIAL_FILE_MARKERS.values())


def git(root, *args, absent_ok=False):
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        capture_output=True,
    )
    if result.returncode == 1 and absent_ok:
        return None
    if result.returncode:
        raise ValueError(f"git {' '.join(args)} failed: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def status_records(entries):
    records = iter(entries)
    for entry in records:
        if not isinstance(entry, str) or len(entry) < 4 or entry[2] != " ":
            raise ValueError("invalid status entry")
        if "R" in entry[:2] or "C" in entry[:2]:
            source = next(records, None)
            if not isinstance(source, str) or not source:
                raise ValueError("missing source path in status entry")
            yield entry, source
        else:
            yield (entry,)


def status_paths(entries):
    return {name for entry, *sources in status_records(entries) for name in (entry[3:], *sources)}


def exclude_allowed_paths(data, prefix):
    # Keep a rename or copy record if either path is outside the allowed directory.
    data["status"] = [
        (entry, *sources) for entry, *sources in status_records(data["status"])
        if not all(name.startswith(prefix) for name in (entry[3:], *sources))
    ]
    data["files"] = {
        name: digest for name, digest in data["files"].items() if not name.startswith(prefix)
    }


def file_digest(root, name):
    path = root / name
    try:
        # A tracked descendant may appear deleted when a symlink replaces its directory.
        if any((root / parent).is_symlink() for parent in reversed(path.relative_to(root).parents)):
            return "missing"
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            return "directory"
        file_type = stat.S_IFMT(mode)
        if file_type not in (stat.S_IFREG, stat.S_IFLNK):
            return SPECIAL_FILE_MARKERS.get(file_type, "special")
        digest = hashlib.sha256(bytes([mode & 0o111]))
        if stat.S_ISLNK(mode):
            digest.update(os.fsencode(os.readlink(path)))
            return "symlink:" + digest.hexdigest()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    except OSError:
        return "unreadable"


def snapshot(root):
    ref = git(root, "symbolic-ref", "--no-recurse", "-q", "HEAD", absent_ok=True)
    head = git(root, "rev-parse", "--verify", "-q", "HEAD", absent_ok=ref is not None)
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    entries = os.fsdecode(status).split("\0")[:-1]
    return {
        "worktree": str(root),
        "head": os.fsdecode(head.removesuffix(b"\n")) if head is not None else None,
        "ref": os.fsdecode(ref.removesuffix(b"\n")) if ref is not None else None,
        "index": hashlib.sha256(git(root, "ls-files", "-s")).hexdigest(),
        "refs": hashlib.sha256(git(root, "for-each-ref")).hexdigest(),
        "stash": hashlib.sha256(git(root, "stash", "list")).hexdigest(),
        "status": entries,
        "files": {name: file_digest(root, name) for name in sorted(status_paths(entries))},
    }


def read_snapshot(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.keys() != set(FIELDS):
        raise ValueError("invalid snapshot fields")
    if not isinstance(data["worktree"], str) or not os.path.isabs(data["worktree"]):
        raise ValueError("invalid snapshot worktree")
    if data["head"] is not None and (
        not isinstance(data["head"], str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", data["head"])
    ):
        raise ValueError("invalid snapshot HEAD")
    if data["ref"] is not None and (
        not isinstance(data["ref"], str) or not data["ref"].startswith("refs/")
    ):
        raise ValueError("invalid snapshot ref")
    for field in DIGEST_FIELDS:
        if not isinstance(data[field], str) or not re.fullmatch(r"[0-9a-f]{64}", data[field]):
            raise ValueError(f"invalid snapshot {field} digest")
    if (not isinstance(data["status"], list) or not isinstance(data["files"], dict)
            or data["files"].keys() != status_paths(data["status"])):
        raise ValueError("invalid snapshot status or files")
    for digest in data["files"].values():
        if not isinstance(digest, str) or (
            digest not in FILE_MARKERS and not re.fullmatch(r"(?:symlink:)?[0-9a-f]{64}", digest)
        ):
            raise ValueError("invalid snapshot file digest")
    return data


def write_snapshot(path, data):
    # Replace the destination so an existing hard link cannot change another file.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = pathlib.Path(stream.name)
        try:
            json.dump(data, stream, indent=2)
            stream.write("\n")
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("snapshot", "verify"))
    parser.add_argument("worktree", type=pathlib.Path)
    parser.add_argument("snapshot", type=pathlib.Path, metavar="SNAPSHOT.json")
    parser.add_argument("--allow", metavar="DIR/", help="ignore file changes under this directory")
    args = parser.parse_args()
    if args.allow is not None:
        if args.command != "verify":
            parser.error("--allow is only for verify")
        if (not args.allow.endswith("/") or "\\" in args.allow
                or pathlib.PureWindowsPath(args.allow).drive
                or any(part in ("", ".", "..") for part in args.allow[:-1].split("/"))):
            parser.error("--allow requires a worktree-relative directory ending in '/'")
    try:
        root = args.worktree.resolve(strict=True)
        git_root = git(root, "rev-parse", "--show-toplevel").removesuffix(b"\n")
        if not root.samefile(os.fsdecode(git_root)):
            raise ValueError("WORKTREE must be the root of a Git worktree")
        if args.command == "snapshot":
            output = args.snapshot.resolve()
            for path in (pathlib.Path(os.path.abspath(args.snapshot)),
                         args.snapshot.parent.resolve() / args.snapshot.name, output):
                if path == root or any(parent.exists() and parent.samefile(root) for parent in path.parents):
                    raise ValueError("snapshot output must be outside the worktree")
            write_snapshot(output, snapshot(root))
            return 0

        before = read_snapshot(args.snapshot)
        if before["worktree"] != str(root):
            raise ValueError("snapshot is from a different worktree")
        after = snapshot(root)
        if args.allow is not None:
            for data in (before, after):
                exclude_allowed_paths(data, args.allow)
        differences = [f"{key} changed" for key in FIELDS if key != "files" and before[key] != after[key]]
        for name in sorted(before["files"].keys() | after["files"].keys()):
            if before["files"].get(name) != after["files"].get(name):
                differences.append(f"status file changed: {name!r}")
        if differences:
            print("\n".join(differences))
            return 1
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"review-guard: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
