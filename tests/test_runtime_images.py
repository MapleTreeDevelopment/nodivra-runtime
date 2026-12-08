"""Offline release checks. No Docker, compilation, registry or HA access."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / 'ci/runtime_images.py'
if not HELPER.exists():
    HELPER = ROOT / 'scripts/runtime_images.py'
spec = importlib.util.spec_from_file_location('runtime_images', HELPER)
images = importlib.util.module_from_spec(spec)
spec.loader.exec_module(images)

SOURCE = 'a' * 40
VERSION = '1.2.3'
CONFIG = 'name: Nodivra Runtime\nversion: "1.2.3"\narch:\n  - amd64\n  - aarch64\noptions:\n  access_key: ""\n'


def sha(value):
    return 'sha256:' + hashlib.sha256(value).hexdigest()


class MemoryRegistry:
    def __init__(self, meta):
        self.objects = {}
        manifests = []
        for arch in ('amd64', 'arm64'):
            config = {'os': 'linux', 'architecture': arch, 'config': {'Labels': {
                'org.opencontainers.image.version': meta['version'],
                'org.opencontainers.image.revision': meta['source'],
                'org.opencontainers.image.source': 'https://github.com/MapleTreeDevelopment/nodivra-runtime',
                'org.nodivra.context-sha256': meta['contextSHA256'],
            }}}
            config_digest = self.add('blobs', config)
            child_digest = self.add('manifests', {'config': {'digest': config_digest}})
            manifests.append({'platform': {'os': 'linux', 'architecture': arch}, 'digest': child_digest})
        self.index = {'manifests': manifests}
        self.objects[('manifests', meta['version'])] = self.index

    def add(self, kind, value):
        key = sha(json.dumps(value).encode())
        self.objects[(kind, key)] = value
        return key

    def read(self, kind, reference):
        value = self.objects[(kind, reference)]
        return value, sha(json.dumps(value).encode())

    def config(self, index=0):
        child = self.objects[('manifests', self.index['manifests'][index]['digest'])]
        return self.objects[('blobs', child['config']['digest'])]


class RuntimeImageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.context = self.root / 'nodivra_runtime'
        for directory in ('Engine', 'server'):
            (self.context / directory).mkdir(parents=True)
        (self.context / 'config.yaml').write_text(CONFIG)
        (self.context / 'Dockerfile').write_text('FROM example\nCOPY Engine/ /source/\n')
        (self.context / 'Engine/Package.swift').write_text('// Fixture only\n')
        (self.context / 'server/server.py').write_text('VERSION = "1.2.3"\n')
        self.meta = images.metadata(self.root, VERSION, SOURCE)

    def metadata(self):
        return images.metadata(self.root, VERSION, SOURCE)

    def test_metadata_binds_version_source_and_context(self):
        self.assertEqual(self.meta['source'], SOURCE)
        self.assertEqual(self.meta['image'], images.IMAGE)
        self.assertEqual(self.meta, self.metadata())
        for relative in ('Dockerfile', 'Engine/Package.swift', 'server/server.py'):
            with self.subTest(relative=relative):
                path = self.context / relative
                before = path.read_text()
                path.write_text(before + '\n# changed\n')
                self.assertNotEqual(self.meta['contextSHA256'], self.metadata()['contextSHA256'])
                path.write_text(before)

    def test_release_identity_rejects_malformed_version_or_source(self):
        for version, source in [('1.2', SOURCE), ('01.2.3', SOURCE), ('1.2.3-dev', SOURCE),
                                (VERSION, 'short'), (VERSION, '../pegasus')]:
            with self.subTest(version=version, source=source), self.assertRaises(ValueError):
                images.identity(version, source)

    def test_config_version_and_architectures_must_match(self):
        for config in [CONFIG.replace(VERSION, '1.2.4'), CONFIG.replace('  - aarch64\n', ''),
                       CONFIG.replace('aarch64', 'armv7'), CONFIG + 'version: "1.2.3"\n',
                       CONFIG + 'image: "example.invalid/another-image"\n']:
            with self.subTest(config=config), self.assertRaises(ValueError):
                (self.context / 'config.yaml').write_text(config)
                self.metadata()

    def test_server_version_must_match(self):
        (self.context / 'server/server.py').write_text('VERSION = "1.2.4"\n')
        with self.assertRaises(ValueError):
            self.metadata()

    def test_context_rejects_symlink(self):
        (self.context / 'server/alias').symlink_to(self.context / 'Dockerfile')
        with self.assertRaises(ValueError):
            self.metadata()

    def receipts(self):
        return [self.meta | {'arch': arch, 'digest': sha(arch.encode())} for arch in images.PLATFORMS]

    def test_two_matching_receipts_produce_digest_references(self):
        refs = images.combine(self.meta, self.receipts())
        self.assertEqual(len(refs), 2)
        self.assertTrue(all(ref.startswith(images.IMAGE + '@sha256:') for ref in refs))

    def test_partial_duplicate_or_mixed_releases_cannot_publish(self):
        valid = self.receipts()
        cases = [valid[:1], valid + valid[:1], [valid[0], valid[0]]]
        for key, value in [('version', '2.0.0'), ('source', 'b' * 40), ('contextSHA256', 'c' * 64),
                           ('image', 'other'), ('arch', 'armv7'), ('digest', 'tag-not-digest')]:
            changed = copy.deepcopy(valid)
            changed[1][key] = value
            cases.append(changed)
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                images.combine(self.meta, case)

    def test_valid_multiarch_release_produces_verification_receipt(self):
        receipt = images.verify(MemoryRegistry(self.meta), self.meta)
        self.assertEqual(set(receipt['platforms']), {'linux/amd64', 'linux/arm64'})
        self.assertEqual(receipt['source'], SOURCE)
        self.assertTrue(receipt['anonymousRegistryCheck'])

    def test_missing_duplicate_or_unsupported_platform_is_rejected(self):
        for mode in ('missing', 'duplicate', 'unsupported', 'additional'):
            registry = MemoryRegistry(self.meta)
            if mode == 'missing':
                registry.index['manifests'].pop()
            elif mode == 'duplicate':
                registry.index['manifests'][1] = registry.index['manifests'][0]
            elif mode == 'unsupported':
                registry.index['manifests'][1]['platform']['architecture'] = 'arm'
            else:
                registry.index['manifests'].append(registry.index['manifests'][0])
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                images.verify(registry, self.meta)

    def test_wrong_platform_config_and_missing_labels_are_rejected(self):
        registry = MemoryRegistry(self.meta)
        registry.config()['architecture'] = 'arm64'
        with self.assertRaises(ValueError):
            images.verify(registry, self.meta)
        registry = MemoryRegistry(self.meta)
        del registry.config()['architecture']
        with self.assertRaises(ValueError):
            images.verify(registry, self.meta)
        for label in MemoryRegistry(self.meta).config()['config']['Labels']:
            for value in (None, 'mismatching-release'):
                registry = MemoryRegistry(self.meta)
                registry.config()['config']['Labels'][label] = value
                with self.subTest(label=label, value=value), self.assertRaises(ValueError):
                    images.verify(registry, self.meta)

    def test_digest_reference_validates_actual_response_bytes(self):
        registry = images.Registry.__new__(images.Registry)
        registry.token = 'test-fixture'
        body = b'{"architecture":"amd64"}'
        with patch.object(registry, '_get', return_value=body):
            value, actual = registry.read('blobs', sha(body))
            self.assertEqual(value['architecture'], 'amd64')
            self.assertEqual(actual, sha(body))
            with self.assertRaises(ValueError):
                registry.read('blobs', sha(b'other image'))

    def test_existing_version_is_never_overwritten(self):
        registry = images.Registry.__new__(images.Registry)
        with patch.object(registry, 'read', return_value=({}, sha(b'published'))):
            with self.assertRaisesRegex(ValueError, 'already exists'):
                registry.absent(VERSION)

    def test_only_404_means_version_absent(self):
        registry = images.Registry.__new__(images.Registry)
        for code in (401, 403, 404, 429, 500, 503):
            error = HTTPError('https://ghcr.io/fixture', code, 'Fixture', {}, None)
            with self.subTest(code=code), patch.object(registry, 'read', side_effect=error):
                if code == 404:
                    registry.absent(VERSION)
                else:
                    with self.assertRaises(HTTPError):
                        registry.absent(VERSION)
        with patch.object(registry, 'read', side_effect=TimeoutError('Fixture')):
            with self.assertRaises(TimeoutError):
                registry.absent(VERSION)

    def test_verification_does_not_use_environment_credentials(self):
        token = b'{"token":"anonymous-fixture"}'
        with patch.dict(images.os.environ, {'REGISTRY_USER': 'fixture', 'REGISTRY_TOKEN': 'not-used'}):
            with patch.object(images.Registry, '_get', return_value=token) as request:
                images.Registry()
                self.assertNotIn('Authorization', request.call_args.args[1])

    def test_activation_proposal_preserves_settings_and_version(self):
        proposed = images.activation(CONFIG)
        self.assertEqual(proposed.replace(f'image: "{images.IMAGE}"\n', ''), CONFIG)
        self.assertEqual(images.activation(proposed), proposed)
        self.assertEqual((self.context / 'config.yaml').read_text(), CONFIG)
        with self.assertRaises(ValueError):
            images.activation(CONFIG + 'image: "other"\n')
        with self.assertRaises(ValueError):
            images.activation('name: no-version\n')

    def test_verify_command_writes_proposal_without_changing_checkout(self):
        output = self.root / 'activation'
        args = ['runtime_images.py', 'verify', '--root', str(self.root), '--version', VERSION,
                '--source', SOURCE, '--output', str(output)]
        before = {p.relative_to(self.context): p.read_bytes() for p in self.context.rglob('*') if p.is_file()}
        with patch.object(images.sys, 'argv', args), patch.object(images, 'Registry', return_value=MemoryRegistry(self.meta)):
            images.main()
        after = {p.relative_to(self.context): p.read_bytes() for p in self.context.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual((output / 'config.yaml.before').read_text(), CONFIG)
        self.assertIn(f'+image: "{images.IMAGE}"', (output / 'activation.patch').read_text())
        self.assertEqual(json.loads((output / 'image-release.json').read_text())['version'], VERSION)

    def test_failed_registry_check_creates_no_activation_artifact(self):
        output = self.root / 'activation'
        args = ['runtime_images.py', 'verify', '--root', str(self.root), '--version', VERSION,
                '--source', SOURCE, '--output', str(output)]
        registry = MemoryRegistry(self.meta)
        registry.index['manifests'].pop()
        with patch.object(images.sys, 'argv', args), patch.object(images, 'Registry', return_value=registry):
            with self.assertRaises(ValueError):
                images.main()
        self.assertFalse(output.exists())
        self.assertEqual((self.context / 'config.yaml').read_text(), CONFIG)

    def test_manual_workflows_do_not_start_on_source_push(self):
        ci = HELPER.parent if HELPER.parent.name == 'ci' else ROOT / '.github/workflows'
        for name in ('runtime-images.yml', 'verify-runtime-image.yml'):
            workflow = (ci / name).read_text()
            triggers = workflow.split('\non:\n', 1)[1].split('\npermissions:', 1)[0]
            self.assertIn('  workflow_dispatch:', triggers)
            self.assertNotRegex(triggers, r'(?m)^  (push|pull_request|schedule|workflow_run):')
        build = (ci / 'runtime-images.yml').read_text()
        self.assertIn('default: false', build)
        self.assertIn('inputs.allow_builds == true', build)
        self.assertIn('runner: ubuntu-24.04-arm', build)
        self.assertIn('runner: ubuntu-24.04\n', build)
        self.assertIn('needs: build-test-candidate', build)
        self.assertLess(build.index('-m unittest discover'), build.index('docker push'))
        self.assertLess(build.index('assert-absent'), build.index('imagetools create'))
        verify_only = (ci / 'verify-runtime-image.yml').read_text()
        self.assertNotIn('packages: write', verify_only)
        self.assertNotIn('docker build', verify_only)
        self.assertNotIn('docker push', verify_only)
        self.assertNotIn('login-action', verify_only)


if __name__ == '__main__':
    unittest.main()
