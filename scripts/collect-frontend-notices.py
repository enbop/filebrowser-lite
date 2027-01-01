#!/usr/bin/env python3
"""Collect supplemental notices for the locked File Browser Lite frontend."""
from pathlib import Path
import base64
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / 'frontend'
DIST = FRONTEND / 'dist'
VENDOR = FRONTEND / 'third-party-notices'
PACKAGES = FRONTEND / 'node_modules' / '.pnpm'
REPORT = DIST / 'THIRD_PARTY_FRONTEND_LICENSES.md'
OUTPUT = DIST / 'THIRD_PARTY_FRONTEND_NOTICES.md'
REVIEWED_LOCK_SHA256 = '86593302a20ee749301055dae0f3ef90d1b44a819763fe424482a73c7c218a93'

# CSS-only assets, legacy output, and known dependencies of pre-bundled
# distributions (a conservative set, not a claim about exact linked modules).
SUPPLEMENT = {
    'material-icons': ('1.13.14',),
    'normalize.css': ('8.0.1',),
    'core-js': ('3.48.0',),
    'systemjs': ('6.15.1',),
    'regenerator-runtime': ('0.14.1',),
    'videojs-font': ('4.2.0',),
    'videojs-contrib-quality-levels': ('4.1.0',),
    'aes-decrypter': ('4.0.2',),
    'pkcs7': ('1.0.4',),
    'lie': ('3.1.1', '3.3.0'),
    'immediate': ('3.0.6',),
    'setimmediate': ('1.0.5',),
    'readable-stream': ('2.3.8',),
    'safe-buffer': ('5.1.2',),
    'string_decoder': ('1.1.1',),
    'inherits': ('2.0.4',),
    'isarray': ('1.0.0',),
    'core-util-is': ('1.0.3',),
    'process-nextick-args': ('2.0.1',),
    'util-deprecate': ('1.0.2',),
}
EXPECTED_WAIVERS = {
    '@vue/devtools-api - 6.6.4 (MIT)',
    'marks-pane - 1.0.9 (MIT)',
    'path-webpack - 0.0.3 (MIT)',
}


def package(name, version):
    safe_name = name.replace('/', '+')
    paths = sorted(PACKAGES.glob(f'{safe_name}@{version}*/node_modules/{name}'))
    matches = []
    for path in paths:
        metadata = json.loads((path / 'package.json').read_text())
        if metadata['name'] == name and metadata['version'] == version:
            matches.append((path, metadata))
    if not matches:
        raise RuntimeError(f'No installed locked package {name}@{version}; review notices')
    return matches[0]


def license_text(name, version):
    path, metadata = package(name, version)
    files = sorted(p for p in path.iterdir() if p.is_file() and
                   p.name.lower().startswith(('license', 'licence', 'copying', 'notice', 'copyright')))
    if name == 'isarray':
        readme = (path / 'README.md').read_text()
        if '## License\n' not in readme:
            raise RuntimeError('Missing isarray license section')
        return metadata['license'], readme.split('## License\n', 1)[1].strip()
    if not files:
        raise RuntimeError(f'No license/notice file for {name}@{version}')
    return metadata['license'], '\n\n'.join(f.read_text().strip() for f in files)


def add_section(parts, title, text):
    if not text.strip():
        raise RuntimeError(f'Empty notice: {title}')
    parts.extend([f'## {title}', text.strip()])



def verify_fonts():
    """Reject undocumented font additions, removals or byte changes."""
    expected = set()
    for line in (VENDOR / 'font-assets.sha256').read_text().splitlines():
        digest, relative = line.split('  ', 1)
        actual = hashlib.sha256((FRONTEND / relative).read_bytes()).hexdigest()
        if actual != digest:
            raise RuntimeError(f'Font source differs from reviewed bytes: {relative}')
        expected.add(digest)
    emitted = set()
    for file in DIST.rglob('*'):
        if file.is_file() and file.suffix.lower() in {'.woff', '.woff2', '.ttf', '.otf'}:
            emitted.add(hashlib.sha256(file.read_bytes()).hexdigest())
        if file.is_file() and file.suffix.lower() == '.css':
            for mime, encoded in re.findall(r'data:([^,]+);base64,([A-Za-z0-9+/=]+)', file.read_text()):
                if 'font' in mime:
                    emitted.add(hashlib.sha256(base64.b64decode(encoded)).hexdigest())
    if emitted != expected:
        raise RuntimeError(f'Undocumented or missing emitted fonts: {emitted ^ expected}')


def main():
    if hashlib.sha256((FRONTEND / 'pnpm-lock.yaml').read_bytes()).hexdigest() != REVIEWED_LOCK_SHA256:
        raise RuntimeError('Frontend lock changed; review pre-bundled dependency notices before publishing')
    verify_fonts()
    report = REPORT.read_text()
    # Vite's Markdown may include nested headings inside license text; only
    # headings with the package/version format delimit reported dependencies.
    blocks = re.split(r'^## ([^\n]+ - \d[^\n]*)\n', report, flags=re.M)
    if len(blocks) < 3:
        raise RuntimeError('Missing Vite package license report')
    incomplete = {name for name, body in zip(blocks[1::2], blocks[2::2]) if not body.strip()}
    if incomplete != EXPECTED_WAIVERS:
        raise RuntimeError(f'Changed missing Vite license texts; review: {sorted(incomplete)}')
    parts = ['# Supplemental frontend notices',
             'See THIRD_PARTY_FRONTEND_LICENSES.md for the Vite bundle report and '
             'FILEBROWSER_LICENSE.txt for the Apache-2.0 license. '
             'The extra package list is conservative and not an exact linked-code inventory. '
             'JSZip is used under its MIT alternative and DOMPurify under its Apache-2.0 alternative.']
    add_section(parts, 'Roboto 2 (normal and medium)',
                'Roboto by Google; Google Fonts metadata records Google Inc. copyright. The font name records specify Apache-2.0; '
                'the WOFF2 files are unmodified from File Browser.\n\n' +
                (VENDOR / 'Roboto-2-Apache-2.0.txt').read_text())
    add_section(parts, 'Roboto 3 (bold)',
                'The unmodified v3.004 WOFF2 files originate from File Browser commit '
                '98d79b8ed955df5691a306d709b4ab60d91da408.\n\n' +
                (VENDOR / 'Roboto-3-OFL-1.1.txt').read_text())
    add_section(parts, '@vue/devtools-api 6.6.4 (MIT)',
                (VENDOR / 'vue-devtools-api-6.6.4.txt').read_text())
    add_section(parts, 'path-webpack 0.0.3 (MIT)',
                'Author according to package metadata: Fred Chasen. Browser adaptation of '
                'Node.js 7.0.0 lib/path.js (Win32 methods removed).\n\n' +
                (VENDOR / 'node-7.0.0.txt').read_text())
    add_section(parts, '@videojs/http-streaming 3.17.3 (Apache-2.0 and SJCL BSD notice)',
                (VENDOR / 'videojs-http-streaming-3.17.3.txt').read_text())
    # Both declarations are present in source/package metadata. No upstream
    # separate copyright notice is fabricated for marks-pane.
    _, marks = package('marks-pane', '1.0.9')
    if marks.get('license') != 'MIT' or marks.get('author') != 'Fred Chasen':
        raise RuntimeError('marks-pane license metadata changed')
    mit_terms = (VENDOR / 'vue-devtools-api-6.6.4.txt').read_text().split('Permission is hereby granted', 1)[1]
    add_section(parts, 'marks-pane 1.0.9 (MIT)',
                'The upstream package.json declares MIT and names Fred Chasen as author; '
                'the package and source omit a separate copyright/permission text. '
                'Standard declared MIT terms follow.\n\nPermission is hereby granted' + mit_terms)
    add_section(parts, 'parse-headers 2.0.2 (MIT)',
                'Modified copy included by Video.js; its source banner identifies '
                'Copyright (c) 2014 David Björklund.\n\nPermission is hereby granted' + mit_terms)
    for name, versions in SUPPLEMENT.items():
        for version in versions:
            label, text = license_text(name, version)
            add_section(parts, f'{name} {version} ({label})', text)
    OUTPUT.write_text('\n\n'.join(parts) + '\n')
    shutil.copyfile(ROOT / 'LICENSE', DIST / 'FILEBROWSER_LICENSE.txt')
    print(f'Wrote frontend supplemental notices: {OUTPUT}')


if __name__ == '__main__':
    main()
