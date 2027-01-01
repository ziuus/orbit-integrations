#!/usr/bin/env python3
"""Create a small deterministic, source-only Orbit extension starter ZIP."""

import argparse
import hashlib
import io
import os
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "orbit-starter-kit/"
FILES = (
    ("LICENSE", "LICENSE"),
    ("docs/STARTER_KIT.md", "START-HERE.md"),
    ("scripts/new-component.py", "scripts/new-component.py"),
    ("sdk/Cargo.toml", "sdk/Cargo.toml"),
    ("sdk/src/history.rs", "sdk/src/history.rs"),
    ("sdk/src/lib.rs", "sdk/src/lib.rs"),
    ("sdk/src/telemetry.rs", "sdk/src/telemetry.rs"),
    ("sdk/src/ui.rs", "sdk/src/ui.rs"),
    ("sdk/src/viz.rs", "sdk/src/viz.rs"),
    ("templates/component/Cargo.toml", "templates/component/Cargo.toml"),
    ("templates/component/README.md", "templates/component/README.md"),
    ("templates/component/src/lib.rs", "templates/component/src/lib.rs"),
    ("templates/page/README.md", "templates/page/README.md"),
    ("templates/page/page.toml", "templates/page/page.toml"),
    ("templates/theme/README.md", "templates/theme/README.md"),
    ("templates/theme/theme.toml", "templates/theme/theme.toml"),
)


def source_bytes(root, relative):
    path = root / relative
    if not path.is_file() or path.is_symlink() or any(
            parent.is_symlink() for parent in path.parents if parent.is_relative_to(root)):
        raise ValueError(f"Missing or non-regular starter file: {relative}")
    return path.read_bytes()


def deterministic_zip(root):
    root = root.resolve(strict=True)
    files = {dest: source_bytes(root, source) for source, dest in FILES}
    # Content manifest is intentionally unsigned. Verify an independently
    # trusted whole-archive digest when comparing to a reviewed build.
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(files.items())
    ).encode("ascii")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(PREFIX + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, data)
    return out.getvalue()


def package(root, output):
    output = output.absolute()
    if output.suffix.lower() != ".zip":
        raise ValueError("Output must have a .zip extension")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Output already exists: {output}")
    if not output.parent.is_dir():
        raise FileNotFoundError("Output parent directory must exist")
    # Build all bytes before touching the destination; publish with an atomic
    # non-clobber hard link from the same parent filesystem.
    data = deterministic_zip(root)
    with tempfile.TemporaryDirectory(prefix=".orbit-starter-", dir=output.parent) as tmp:
        staged = Path(tmp) / "starter.zip"
        staged.write_bytes(data)
        os.link(staged, output)
    return hashlib.sha256(data).hexdigest(), len(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New ZIP file in an existing directory")
    args = parser.parse_args()
    try:
        digest, size = package(ROOT, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Starter packaging failed: {exc}\n")
    print(f"{digest}  {args.output.name} ({size} bytes; source only)")


if __name__ == "__main__":
    main()
