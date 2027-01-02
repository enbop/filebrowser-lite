<p align="center">
  <img src="branding/banner.png" width="550" alt="File Browser Lite"/>
</p>

# File Browser Lite

File Browser Lite is a WASI Preview 2 fork of
[File Browser](https://github.com/filebrowser/filebrowser).

It combines a minimal Rust/WASI backend with an adapted File Browser frontend
and packages them into a single `.wasm` component.

## Status

File Browser Lite is experimental and currently intended for local,
trusted-network, and embedded use.

Authentication is not currently included. Do not expose it directly to an
untrusted network.

## Quick Start

Requires a recent version of [Wasmtime](https://wasmtime.dev/) with WASIp2 TCP
support.

Download the latest release:

```bash
curl -L \
  https://github.com/enbop/filebrowser-lite/releases/latest/download/filebrowser-lite-wasi.wasm \
  -o filebrowser-lite-wasi.wasm
```

Create a directory and serve it:

```bash
mkdir -p data

wasmtime run \
  -Scli -Stcp -Sinherit-network \
  --dir data \
  ./filebrowser-lite-wasi.wasm \
  --listen 127.0.0.1:8082
```

Open <http://localhost:8082/>.

Only the directory mounted with `--dir` is exposed to the WASI component.

## Supported Features

- Directory listing
- File metadata
- File download and upload
- Create directories
- Rename and copy files
- Delete files and directories
- Overwrite existing file content

The current WASI build does not include authentication, users, shares, search,
previews, or TUS uploads.

## Development

See [`filebrowser-lite-wasi/README.md`](filebrowser-lite-wasi/README.md) for
source builds and implementation notes.

## License

Licensed under the [Apache License 2.0](LICENSE).

## Release assets

The `lite-v*` release workflow uses Rust 1.98.1, Node.js 24.24.0 and pnpm
10.30.3, with both lockfiles enforced. It verifies the reviewed runtime and
frontend notices, checks the target-filtered Cargo graph and confirms that
all nonempty frontend build files are embedded unchanged in the WASM.

- `filebrowser-lite-wasi.wasm` and `.wasm.sha256` (existing asset names).
- `LICENSE`: the project license.
- `filebrowser-lite-wasi-notices.zip`: project, runtime, and frontend notices.
- `filebrowser-lite-wasi-provenance.json`: source commit, toolchains, target
  dependency resolution, asset and lockfile digests.
- `filebrowser-lite-wasi-release.sha256`: checksums for the above assets.

Verify with `sha256sum --check filebrowser-lite-wasi-release.sha256`.
The Rust dependency inventory is conservative, not an exact linked-binary SBOM.
The frontend license report and supplemental notes are also available from the
embedded server at `/THIRD_PARTY_FRONTEND_LICENSES.md` and
`/THIRD_PARTY_FRONTEND_NOTICES.md`, with this project's license at
`/FILEBROWSER_LICENSE.txt`.

This software is based in part on the work of the Independent JPEG Group.
When dependencies, fonts or toolchain change, review the notice archive and
frontend notice inputs before creating a release.
