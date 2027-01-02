"""Verify the locked, audited File Browser Lite WASIp2 release and its notices."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'filebrowser-lite-wasi'
FRONTEND = ROOT / 'frontend'
TARGET = 'wasm32-wasip2'
NAME = 'filebrowser-lite-wasi'
NOTICE = ROOT / 'release/filebrowser-lite-wasi-rust-notices.zip'
NOTICE_SHA256 = '92296cfe412cdc0cf70aa0247090be47c25b1e00de15d519ba71bbceafd9d805'
FRONTEND_LOCK_SHA256 = '86593302a20ee749301055dae0f3ef90d1b44a819763fe424482a73c7c218a93'
RUSTC_VERSION = '1.98.1'
RUSTC_COMMIT = '48a229ceaefd4985c50990b14116b6d856af0985'
NODE_VERSION = 'v24.24.0'
PNPM_VERSION = '10.30.3'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha256(path.read_bytes())


def run(*args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_archive(path, checksum):
    require(digest(path) == checksum, 'Reviewed Rust notice archive changed')
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(set(names)) == len(names), 'Duplicate notice entries')
        require(z.testzip() is None, 'Notice archive corrupt')
        entries = {}
        for line in z.read('SHA256SUMS').decode().splitlines():
            expected, name = line.split('  ', 1)
            require(name not in entries, f'Duplicate checksum entry: {name}')
            entries[name] = expected
        require(set(entries) == set(names) - {'SHA256SUMS'}, 'Incomplete internal notice checksums')
        for name, expected in entries.items():
            require(sha256(z.read(name)) == expected, f'Notice checksum mismatch: {name}')
        files = {name: z.read(name) for name in entries}
    return files, json.loads(files['manifest.json'])


def metadata_inventory(metadata):
    by_id = {p['id']: p for p in metadata['packages']}
    return sorted(({'name': by_id[node['id']]['name'], 'version': by_id[node['id']]['version'],
                    'source': by_id[node['id']]['source'], 'license': by_id[node['id']]['license'],
                    'features': sorted(node['features'])}
                   for node in metadata['resolve']['nodes']),
                  key=lambda p: (p['name'], p['version'], p['source'] or ''))


def zip_notices(path, files):
    checksums = ''.join(f'{sha256(data)}  {name}\n' for name, data in sorted(files.items()))
    contents = {**files, 'SHA256SUMS': checksums.encode()}
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(contents.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def component_producers(wasm):
    # Top-level Wasm custom producers section: lengths are unsigned LEB128.
    def uleb(data, pos):
        value = shift = 0
        while pos < len(data) and shift <= 35:
            b = data[pos]
            value |= (b & 127) << shift
            pos += 1
            if b < 128:
                return value, pos
            shift += 7
        raise RuntimeError('Invalid Wasm section length')

    def string(data, pos):
        size, pos = uleb(data, pos)
        require(pos + size <= len(data), 'Invalid Wasm string')
        return data[pos:pos + size].decode(), pos + size

    out = []
    pos = 8
    while pos < len(wasm):
        section = wasm[pos]
        size, pos = uleb(wasm, pos + 1)
        end = pos + size
        require(end <= len(wasm), 'Truncated Wasm section')
        if section == 0:
            data = wasm[pos:end]
            name, at = string(data, 0)
            if name == 'producers':
                fields, at = uleb(data, at)
                for _ in range(fields):
                    field, at = string(data, at)
                    count, at = uleb(data, at)
                    for _ in range(count):
                        tool, at = string(data, at)
                        version, at = string(data, at)
                        out.append({'field': field, 'name': tool, 'version': version})
                require(at == len(data), 'Unexpected producers data')
        pos = end
    return out


def prepare():
    source = run('git', 'rev-parse', 'HEAD')
    require(not run('git', 'status', '--porcelain', '--untracked-files=no'), 'Tracked source has changes')
    require(not os.environ.get('GITHUB_SHA') or os.environ['GITHUB_SHA'] == source,
            'Checkout does not match workflow SHA')
    files, manifest = verify_archive(NOTICE, NOTICE_SHA256)
    require(files['LICENSE'] == (ROOT / 'LICENSE').read_bytes(), 'Project license changed')
    lock_digest = digest(APP / 'Cargo.lock')
    require(lock_digest == manifest['lockfile_sha256'], 'Cargo.lock changed; update reviewed notices')
    require(digest(FRONTEND / 'pnpm-lock.yaml') == FRONTEND_LOCK_SHA256,
            'Frontend lock changed; audit notices again')
    require(manifest['target'] == TARGET and manifest['rustc_release'] == RUSTC_VERSION and
            manifest['toolchain']['rust_commit'] == RUSTC_COMMIT, 'Rust notice toolchain mismatch')
    compiler = run('rustc', '-Vv', cwd=APP)
    require(f'release: {RUSTC_VERSION}' in compiler.splitlines() and
            f'commit-hash: {RUSTC_COMMIT}' in compiler.splitlines(), 'Unexpected rustc')
    node, pnpm = run('node', '--version'), run('pnpm', '--version', cwd=FRONTEND)
    require(node == NODE_VERSION and pnpm == PNPM_VERSION, 'Unexpected frontend toolchain')
    metadata = json.loads(run('cargo', 'metadata', '--locked', '--filter-platform', TARGET,
                              '--format-version', '1', cwd=APP))
    root = next(p for p in metadata['packages'] if p['id'] == metadata['resolve']['root'])
    require(root['name'] == NAME and root['version'] == manifest['package_version'], 'Package version mismatch')
    resolution = metadata_inventory(metadata)
    require(resolution == manifest['target_resolution'], 'Target resolution changed; update notices')
    ref = os.environ.get('GITHUB_REF', '')
    if ref.startswith('refs/tags/'):
        require(ref == f"refs/tags/lite-v{root['version']}", 'Tag must match WASI package version')
    wasm = APP / 'target' / TARGET / 'release' / (NAME + '.wasm')
    wasm_bytes = wasm.read_bytes()
    require(wasm_bytes[:8] == b'\0asm\x0d\0\x01\0', 'Expected WASM component')
    producers = component_producers(wasm_bytes)
    component_version = manifest['toolchain']['wit_component_producer']['version']
    require(any(p['name'] == 'wit-component' and p['version'] == component_version for p in producers),
            'Unexpected component encoder; update toolchain notices')
    dist = FRONTEND / 'dist'
    assets = []
    for path in sorted(dist.rglob('*')):
        if not path.is_file() or not path.stat().st_size:
            continue
        data = path.read_bytes()
        relative = path.relative_to(dist).as_posix()
        require(data in wasm_bytes, f'Frontend asset absent from WASM: {relative}')
        assets.append({'path': relative, 'bytes': len(data), 'sha256': sha256(data)})
    for name in ('FILEBROWSER_LICENSE.txt', 'THIRD_PARTY_FRONTEND_LICENSES.md', 'THIRD_PARTY_FRONTEND_NOTICES.md'):
        data = (dist / name).read_bytes()
        require(bool(data) and data in wasm_bytes, f'Embedded notice missing: {name}')
        files['frontend/' + name] = data
    require(files['frontend/FILEBROWSER_LICENSE.txt'] == files['LICENSE'], 'Embedded project license mismatch')
    files['frontend/font-assets.sha256'] = (FRONTEND / 'third-party-notices/font-assets.sha256').read_bytes()
    files['frontend/provenance.json'] = (json.dumps({'pnpm_lock_sha256': FRONTEND_LOCK_SHA256,
        'node': node, 'pnpm': pnpm, 'assets': assets}, indent=2) + '\n').encode()
    outputs = [NAME + '.wasm', NAME + '.wasm.sha256', NAME + '-notices.zip', NAME + '-provenance.json', 'LICENSE']
    shutil.copyfile(wasm, ROOT / outputs[0])
    (ROOT / outputs[1]).write_text(f'{sha256(wasm_bytes)}  ./{outputs[0]}\n')
    zip_notices(ROOT / outputs[2], files)
    provenance = {'source_commit': source, 'source_tree': run('git', 'rev-parse', 'HEAD^{tree}'),
        'ref': ref, 'package': NAME, 'version': root['version'], 'target': TARGET,
        'rustc': compiler, 'cargo': run('cargo', '--version', cwd=APP), 'node': node, 'pnpm': pnpm,
        'cargo_lock_sha256': lock_digest, 'pnpm_lock_sha256': FRONTEND_LOCK_SHA256,
        'wasm_sha256': sha256(wasm_bytes), 'rust_notice_archive_sha256': NOTICE_SHA256,
        'release_notice_archive_sha256': digest(ROOT / outputs[2]), 'component_producers': producers,
        'frontend_assets': assets, 'packages': resolution,
        'dependency_inventory_scope': 'Cargo target-filtered resolution, not an exact linked-binary SBOM'}
    (ROOT / outputs[3]).write_text(json.dumps(provenance, indent=2) + '\n')
    (ROOT / (NAME + '-release.sha256')).write_text(''.join(f'{digest(ROOT / name)}  {name}\n' for name in outputs))
    print(f'Prepared {NAME} {root["version"]}; verified {len(assets)} embedded frontend assets and notices')


if __name__ == '__main__':
    prepare()
