# Orbit Extension Template

A starter template for building custom WASM micro-extensions for [Orbit](https://github.com/ziuus/orbit-tui).

## Start a standalone extension

Do not copy this directory by itself: its Cargo SDK path is relative to the
registry workspace. From a directory containing the cloned integration repo:

```sh
python3 orbit-integrations/scripts/new-component.py my_extension my-extension
cd my-extension
```

This creates a standalone crate with a vendored SDK, matching metadata and
artifact IDs, and a unique widget ID. On Windows use `py -3` instead of `python3`.

## Prerequisites
- Rust and Cargo installed
- `wasm32-unknown-unknown` target installed:
  ```bash
  rustup target add wasm32-unknown-unknown
  ```

## Building
Compile your extension to WebAssembly:
```bash
cargo build --target wasm32-unknown-unknown --release
```
The compiled plugin will be at `target/wasm32-unknown-unknown/release/my_extension.wasm`.

## Testing Locally
You can test your extension instantly without publishing it:
```bash
# Link the compiled WASM to Orbit
orbit link ./target/wasm32-unknown-unknown/release/my_extension.wasm

# Start Orbit and configure your layout to use 'my_extension_widget'
orbit
```

## Publishing
To share your extension with the community:
1. Push your repository to GitHub.
2. Publish a GitHub Release containing your `.wasm` file.
3. Open a Pull Request on the [orbit-integrations](https://github.com/ziuus/orbit-integrations) repository to add your extension to the community registry.
