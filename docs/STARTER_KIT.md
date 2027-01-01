# Orbit extension starter kit

This source-only kit contains the component, page and theme templates; their matching Rust SDK source; the component generator; and the repository's MIT license. It excludes the registry, compiled extensions, screenshots and unrelated files. No installation or publication happens when creating or unpacking the ZIP.

## Generate a component

After unpacking, run the bundled generator with Python 3.11 or later. It creates a new directory, vendors the matching SDK and sets consistent crate/metadata/widget names. It does not overwrite an existing project.

```sh
python3 /path/to/orbit-starter-kit/scripts/new-component.py my_extension ./my-extension
```

The new project is source only. To build it later, you need Rust, Cargo, the wasm32-unknown-unknown target and the dependencies declared in the generated Cargo manifests. Then consult its generated README. Building, linking into Orbit and selecting a widget are separate actions; the ZIP itself is not a compiled WASM extension or a complete offline Cargo dependency cache.

For a page or theme, start with the corresponding template in `templates/page/` or `templates/theme/`.

## Maintainer: create a fresh local kit

From the integrations checkout:

```sh
python3 scripts/package-starter-kit.py ./orbit-starter-kit.zip
```

This requires no additional Python libraries or network, and creates a new ZIP rather than clobbering an existing file. The output contains a SHA256SUMS file for the included source bytes; the command prints the ZIP's SHA-256 and size. Identical reviewed input files produce identical archive bytes with the fixed ZIP metadata and stored contents. The checksum is not a signature or proof of provenance; compare with an independently trusted digest from your reviewed build.

On systems with the standard SHA-256 utility, verify the internal checksums from the extracted `orbit-starter-kit` directory using `sha256sum -c SHA256SUMS`. A successful checksum verifies content identity, not compiled compatibility. The packaging tests exercise the actual extracted Python generator on Linux, not the Rust/WASM or native Orbit runtime.
