#!/usr/bin/env python3
"""Create a standalone Orbit component with its matching, vendored SDK."""
import argparse
from pathlib import Path
import re
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def scaffold(extension_id: str, destination: Path) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", extension_id):
        raise ValueError("ID must be 1–64 lowercase ASCII letters, digits or underscores, starting with a letter.")
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Destination already exists: {destination}")
    if not destination.parent.is_dir():
        raise FileNotFoundError(f"Parent directory does not exist: {destination.parent}")

    template = ROOT / "templates" / "component"
    manifest = (template / "Cargo.toml").read_text(encoding="utf-8")
    source = (template / "src" / "lib.rs").read_text(encoding="utf-8")
    # Fail rather than silently producing an incompatible scaffold if the
    # template changes its current package, SDK path, or metadata placeholders.
    for token in ('name = "orbit-component-template"', 'path = "../../sdk"'):
        if manifest.count(token) != 1:
            raise ValueError(f"Unexpected template manifest: {token!r}")
    if source.count('"my_orbit_extension"') != 1 or '"my_widget"' not in source:
        raise ValueError("Unexpected template metadata/widget identifiers")

    with tempfile.TemporaryDirectory(prefix=".orbit-scaffold-", dir=destination.parent) as tmp:
        stage = Path(tmp) / "component"
        (stage / "src").mkdir(parents=True)
        (stage / "Cargo.toml").write_text(
            manifest.replace('name = "orbit-component-template"', f'name = "{extension_id}"')
            .replace('path = "../../sdk"', 'path = "sdk"'),
            encoding="utf-8",
        )
        (stage / "src" / "lib.rs").write_text(
            source.replace('"my_orbit_extension"', f'"{extension_id}"')
            .replace("my_widget", f"{extension_id}_widget"),
            encoding="utf-8",
        )
        shutil.copytree(ROOT / "sdk" / "src", stage / "sdk" / "src")
        shutil.copy2(ROOT / "sdk" / "Cargo.toml", stage / "sdk" / "Cargo.toml")
        shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
        (stage / "README.md").write_text(
            f"# {extension_id}\n\n"
            "Standalone Orbit WASM component with a local copy of the registry SDK.\n\n"
            "```sh\n"
            "rustup target add wasm32-unknown-unknown\n"
            "cargo build --target wasm32-unknown-unknown --release\n"
            f"orbit link target/wasm32-unknown-unknown/release/{extension_id}.wasm\n"
            "```\n\n"
            f"With this extension enabled, add `{extension_id}_widget` to the dashboard layout. "
            "The link command changes your local Orbit configuration. "
            "Only link extensions you trust. No publishing is needed.\n",
            encoding="utf-8",
        )
        # copytree defaults to refusing an existing destination: never merge
        # into/overwrite another project, even if one appeared while staging.
        shutil.copytree(stage, destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", help="Extension and crate ID (lowercase snake_case)")
    parser.add_argument("destination", type=Path, help="New directory (must not exist)")
    args = parser.parse_args()
    try:
        scaffold(args.id, args.destination)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Scaffold failed: {exc}\n")
    print(f"Created {args.destination}")


if __name__ == "__main__":
    main()
