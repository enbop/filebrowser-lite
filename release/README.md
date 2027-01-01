# Reviewed WASIp2 runtime notices

`filebrowser-lite-wasi-rust-notices.zip` is a deterministic archive containing
all application Rust dependency notice files from the 74 verified registry
archives in `filebrowser-lite-wasi/Cargo.lock`, plus selected source-level
copyright and permission notices, and the Rust 1.98.1/wasm32-wasip2 runtime
notices. The selected source-level notices include the IJG translation in image
and the BSD-licensed queue in futures-channel. All source archive checksums,
license expressions, notice source paths and content digests, and the separately
resolved target graph are recorded in the archive's `manifest.json`; its
`SHA256SUMS` covers the internal files. Runtime notice sources are identified by
exact compiler, SDK, libc, LLVM, and component producer revisions.

The target resolution contains 70 dependencies plus the root package. The
archive deliberately covers the full lockfile and toolchain conservatively,
not only the exact linked objects. It does not assert that every locked crate
or every SDK runtime object is present in the component.

When the Rust lockfile, target or pinned compiler changes, repeat the notice
review from the new exact crate archives and runtime sources. Preserve original
license text and source-level notices. Update the release verifier only after
checking the new manifest and checksums. Frontend notices are collected during
the build with the frozen lockfile and explicit reviewed font byte hashes.
