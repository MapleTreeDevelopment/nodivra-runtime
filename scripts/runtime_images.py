#!/usr/bin/env python3
"""Release metadata and read-only registry verification. This script never builds images.

Run against the public runtime checkout. Activation files are written to a separate
directory; the live config.yaml is never modified by this script.
"""
import argparse
import base64
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import build_opener, HTTPRedirectHandler, Request

IMAGE = 'ghcr.io/mapletreedevelopment/nodivra-runtime'
REPOSITORY = IMAGE.removeprefix('ghcr.io/')
PLATFORMS = {'amd64': 'linux/amd64', 'aarch64': 'linux/arm64'}
ACCEPT = ', '.join(['application/vnd.oci.image.index.v1+json',
                    'application/vnd.docker.distribution.manifest.list.v2+json',
                    'application/vnd.oci.image.manifest.v1+json',
                    'application/vnd.docker.distribution.manifest.v2+json'])

def require(value, message):
    if not value:
        raise ValueError(message)

def digest(value):
    require(isinstance(value, str) and re.fullmatch(r'sha256:[a-f0-9]{64}', value), 'Invalid image digest')
    return value

def identity(version, source):
    require(re.fullmatch(r'0|[1-9][0-9]*', version.split('.')[0]) and
            re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version), 'Expected a stable semantic version')
    require(re.fullmatch(r'[a-f0-9]{40}', source), 'Expected the reviewed full Git source SHA')

def scalar(text, name, optional=False):
    matches = re.findall(r'^' + re.escape(name) + r':\s*([^\n]+)$', text, re.M)
    require(len(matches) == 1 or optional and not matches, 'Missing or duplicate config key: ' + name)
    return matches[0].strip().strip('"\'') if matches else None

def metadata(root, version, source):
    identity(version, source)
    context = Path(root) / 'nodivra_runtime'
    config = (context / 'config.yaml').read_text()
    require(scalar(config, 'version') == version, 'Config version does not match the requested release')
    require(scalar(config, 'image', optional=True) in (None, IMAGE), 'Unexpected image repository')
    arch_section = re.search(r'^arch:\s*\n((?:[ \t]+- [^\n]+\n)+)', config, re.M)
    arches = re.findall(r'- (\S+)', arch_section[1]) if arch_section else []
    require(sorted(arches) == sorted(PLATFORMS), 'Both amd64 and aarch64 must be configured')
    server = (context / 'server/server.py').read_text()
    require(re.findall(r'^VERSION = "([^"]+)"$', server, re.M) == [version], 'Server version does not match config')
    files = [context / 'Dockerfile']
    for folder in ('Engine', 'server'):
        files.extend(p for p in (context / folder).rglob('*') if p.is_file() or p.is_symlink())
    fingerprint = hashlib.sha256()
    for path in sorted(files):
        require(not path.is_symlink(), 'Release contexts must not contain symlinks')
        data = path.read_bytes()
        fingerprint.update(path.relative_to(context).as_posix().encode() + b'\0')
        fingerprint.update(hashlib.sha256(data).digest())
    return dict(schemaVersion=1, image=IMAGE, version=version, source=source,
                contextSHA256=fingerprint.hexdigest())

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Registry:
    def __init__(self, authenticated=False):
        self.opener = build_opener(NoRedirect())
        headers = {}
        if authenticated:
            user, password = os.environ.get('REGISTRY_USER'), os.environ.get('REGISTRY_TOKEN')
            require(user and password, 'Registry credentials required for the no-overwrite check')
            headers['Authorization'] = 'Basic ' + base64.b64encode((user + ':' + password).encode()).decode()
        query = urlencode({'service': 'ghcr.io', 'scope': 'repository:' + REPOSITORY + ':pull'})
        body = self._get('https://ghcr.io/token?' + query, headers)
        self.token = json.loads(body)['token']

    def _get(self, url, headers, redirects=0):
        try:
            with self.opener.open(Request(url, headers=headers), timeout=30) as response:
                body = response.read(8 * 1024 * 1024 + 1)
                require(len(body) <= 8 * 1024 * 1024, 'Registry response is too large')
                return body
        except HTTPError as error:
            if error.code in (301, 302, 307, 308) and redirects < 3:
                target = error.headers.get('Location', '')
                parsed = urlparse(target)
                require(parsed.scheme == 'https' and parsed.hostname in ('ghcr.io', 'pkg-containers.githubusercontent.com')
                        and not parsed.username and not parsed.password, 'Unexpected registry redirect')
                # Never forward a bearer/basic credential to object storage.
                clean = {k: v for k, v in headers.items() if k != 'Authorization'}
                return self._get(target, clean, redirects + 1)
            raise

    def read(self, kind, reference):
        require(kind in ('manifests', 'blobs'), 'Invalid registry resource')
        require(re.fullmatch(r'[A-Za-z0-9_.:-]+', reference), 'Invalid registry reference')
        body = self._get(f'https://ghcr.io/v2/{REPOSITORY}/{kind}/{reference}',
                         {'Authorization': 'Bearer ' + self.token, 'Accept': ACCEPT})
        actual = 'sha256:' + hashlib.sha256(body).hexdigest()
        if reference.startswith('sha256:'):
            require(actual == digest(reference), 'Registry digest mismatch')
        return json.loads(body), actual

    def absent(self, version):
        try:
            self.read('manifests', version)
        except HTTPError as error:
            if error.code == 404:
                return
            raise
        raise ValueError('Release tag already exists; choose a new version. Existing tags are never overwritten.')

def combine(meta, receipts):
    require(len(receipts) == 2, 'Exactly two successful architecture receipts are required')
    found = {}
    for receipt in receipts:
        require(all(receipt.get(k) == v for k, v in meta.items()), 'Architecture receipt source/version mismatch')
        arch = receipt.get('arch')
        require(arch in PLATFORMS and arch not in found, 'Duplicate or unsupported architecture')
        found[arch] = IMAGE + '@' + digest(receipt.get('digest'))
    require(set(found) == set(PLATFORMS), 'An architecture is missing')
    return [found[a] for a in sorted(PLATFORMS)]

def verify(registry, meta):
    index, index_digest = registry.read('manifests', meta['version'])
    manifests = index.get('manifests', [])
    require(len(manifests) == 2, 'Release must contain exactly two platform manifests')
    found = {}
    for item in manifests:
        platform = item.get('platform', {})
        name = platform.get('os', '') + '/' + platform.get('architecture', '')
        require(name in PLATFORMS.values() and name not in found, 'Unexpected or duplicate image platform')
        child_digest = digest(item.get('digest'))
        child, _ = registry.read('manifests', child_digest)
        config, _ = registry.read('blobs', digest(child.get('config', {}).get('digest')))
        require(config.get('os', '') + '/' + config.get('architecture', '') == name, 'Image config platform mismatch')
        labels = config.get('config', {}).get('Labels') or {}
        expected = {'org.opencontainers.image.version': meta['version'],
                    'org.opencontainers.image.revision': meta['source'],
                    'org.nodivra.context-sha256': meta['contextSHA256'],
                    'org.opencontainers.image.source': 'https://github.com/MapleTreeDevelopment/nodivra-runtime'}
        require(all(labels.get(k) == v for k, v in expected.items()), 'Image labels do not match tested source')
        found[name] = child_digest
    require(set(found) == set(PLATFORMS.values()), 'Release is missing a platform')
    return meta | {'manifestDigest': index_digest, 'platforms': found, 'anonymousRegistryCheck': True}

def activation(config):
    scalar(config, 'version')
    existing = scalar(config, 'image', optional=True)
    require(existing in (None, IMAGE), 'Unexpected existing image setting')
    if existing:
        return config
    return re.sub(r'^(version:[^\n]*\n)', lambda m: m[0] + f'image: "{IMAGE}"\n', config, count=1, flags=re.M)

def write_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('prepare', 'verify'):
        p = sub.add_parser(name); p.add_argument('--root', default='.'); p.add_argument('--version', required=True)
        p.add_argument('--source', required=True); p.add_argument('--output', required=True)
    p = sub.add_parser('candidate'); p.add_argument('--meta', required=True); p.add_argument('--arch', choices=PLATFORMS, required=True)
    p.add_argument('--digest', required=True); p.add_argument('--output', required=True)
    p = sub.add_parser('combine'); p.add_argument('--meta', required=True); p.add_argument('--receipts', required=True); p.add_argument('--output', required=True)
    p = sub.add_parser('assert-absent'); p.add_argument('--version', required=True)
    args = parser.parse_args()
    if args.command == 'assert-absent':
        identity(args.version, '0' * 40); Registry(authenticated=True).absent(args.version)
    elif args.command == 'candidate':
        meta = json.loads(Path(args.meta).read_text())
        write_json(args.output, meta | {'arch': args.arch, 'digest': digest(args.digest)})
    elif args.command == 'combine':
        meta = json.loads(Path(args.meta).read_text())
        receipts = [json.loads(p.read_text()) for p in sorted(Path(args.receipts).glob('*.json'))]
        Path(args.output).write_text('\n'.join(combine(meta, receipts)) + '\n')
    else:
        meta = metadata(args.root, args.version, args.source)
        if args.command == 'prepare':
            write_json(args.output, meta)
        else:
            receipt = verify(Registry(), meta)  # Deliberately anonymous, even if CI has credentials.
            out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
            config = (Path(args.root) / 'nodivra_runtime/config.yaml').read_text()
            proposed = activation(config)
            write_json(out / 'image-release.json', receipt)
            (out / 'config.yaml.prebuilt').write_text(proposed)
            (out / 'config.yaml.before').write_text(config)
            (out / 'activation.patch').write_text(''.join(difflib.unified_diff(config.splitlines(True), proposed.splitlines(True),
                fromfile='a/nodivra_runtime/config.yaml', tofile='b/nodivra_runtime/config.yaml')))
            print('Verified both architectures. Activation proposal written; repository configuration is unchanged.')

if __name__ == '__main__':
    try:
        main()
    except HTTPError as error:
        print(f'Registry check failed (HTTP {error.code}). Check package visibility and permissions.', file=sys.stderr)
        sys.exit(1)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f'Release validation failed: {error}', file=sys.stderr)
        sys.exit(1)
