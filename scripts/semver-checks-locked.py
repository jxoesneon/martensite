#!/usr/bin/env python3
"""Run cargo-semver-checks against lockfile-pinned rustdoc JSON.

cargo-semver-checks' registry-baseline mode builds both arms inside a fresh
placeholder package and re-resolves transitive dependencies without either
workspace's Cargo.lock. That is unsound for this repository's pre-release
winit pin: `winit = "0.31.0-beta.3"` admits later beta builds, whose API
intentionally differs. This script instead generates rustdoc JSON directly
in the current checkout and in an exported baseline tag, both with
`--locked`, then asks cargo-semver-checks to compare those two documents.

Usage (from the current checkout root):

    scripts/semver-checks-locked.py \
        --crate martensite-test \
        --baseline-version 0.22.0 \
        --baseline-root /path/to/exported/v0.22.0
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

EXTRA_RUSTDOCFLAGS = (
    "-Z unstable-options --document-private-items --document-hidden-items "
    "--output-format=json --cap-lints=allow"
)
RUSTFLAGS = "--cap-lints=warn -Awarnings"
LIB_LIKE_KINDS = {"lib", "rlib", "dylib", "cdylib", "staticlib", "proc-macro"}


def run(cmd, *, cwd=None, env=None, capture=False):
    printable = " ".join(str(part) for part in cmd)
    print(f"+ {printable}", flush=True)
    if capture:
        return subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
        ).stdout
    subprocess.run(cmd, cwd=cwd, env=env, check=True)
    return None


def metadata(root: Path):
    return json.loads(
        run(
            [
                "cargo",
                "metadata",
                "--format-version",
                "1",
                "--no-deps",
                "--manifest-path",
                str(root / "Cargo.toml"),
            ],
            cwd=root,
            capture=True,
        )
    )


def package(meta, crate: str):
    workspace_members = set(meta["workspace_members"])
    matches = [
        pkg
        for pkg in meta["packages"]
        if pkg["name"] == crate and pkg["id"] in workspace_members
    ]
    if len(matches) != 1:
        raise SystemExit(
            f"expected exactly one workspace package named {crate}, found {len(matches)}"
        )
    return matches[0]


def lib_target_name(pkg, crate: str):
    for target in pkg["targets"]:
        if any(kind in LIB_LIKE_KINDS for kind in target["kind"]):
            return target["name"].replace("-", "_")
    raise SystemExit(f"{crate} has no lib-like target")


def generate_rustdoc(
    root: Path, target_root: Path, crate: str, expected_version: str | None = None
):
    meta = metadata(root)
    pkg = package(meta, crate)
    version = pkg["version"]
    if expected_version is not None and version != expected_version:
        raise SystemExit(
            f"{crate} version mismatch in {root}: expected {expected_version}, found {version}"
        )
    target_name = lib_target_name(pkg, crate)
    pkg_spec = f"{crate}@{version}"

    env = dict(os.environ)
    env["RUSTC_BOOTSTRAP"] = "1"
    env["RUSTFLAGS"] = RUSTFLAGS
    prior_rustdocflags = os.environ.get("RUSTDOCFLAGS", "").strip()
    env["RUSTDOCFLAGS"] = (
        f"{prior_rustdocflags} {EXTRA_RUSTDOCFLAGS}".strip()
    )

    run(
        [
            "cargo",
            "doc",
            "--manifest-path",
            str(root / "Cargo.toml"),
            "--locked",
            "--package",
            pkg_spec,
            "--lib",
            "--no-deps",
            "--target-dir",
            str(target_root),
        ],
        cwd=root,
        env=env,
    )

    json_path = target_root / "doc" / f"{target_name}.json"
    if not json_path.exists():
        raise SystemExit(f"expected rustdoc JSON was not produced: {json_path}")
    return json_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--crate", dest="crate", required=True)
    parser.add_argument("--baseline-version", required=True)
    parser.add_argument("--baseline-root", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()

    current_root = Path.cwd()
    baseline_root = args.baseline_root.resolve()
    work_root = args.work_root.resolve()
    if not baseline_root.joinpath("Cargo.toml").exists():
        raise SystemExit(f"baseline root has no Cargo.toml: {baseline_root}")

    current_json = generate_rustdoc(
        current_root, work_root / "current-target", args.crate
    )
    baseline_json = generate_rustdoc(
        baseline_root,
        work_root / "baseline-target",
        args.crate,
        expected_version=args.baseline_version,
    )

    result = subprocess.run(
        [
            "cargo",
            "semver-checks",
            "--current-rustdoc",
            str(current_json),
            "--baseline-rustdoc",
            str(baseline_json),
        ],
        cwd=current_root,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
