import json
from pathlib import Path
import tempfile
import unittest
from registry import build, ROOT


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.entry = json.loads((ROOT/'packages/kyro-script-demo/1.0.0/manifest.json').read_text())

    def add(self, **kw):
        e = dict(self.entry, **kw)
        path = self.root/e['name']/e['version']/'manifest.json'
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(e))
        return path

    def test_numeric_version_order_and_format(self):
        self.add(version='1.10.0')
        self.add(version='1.9.0')
        data = build(self.root)
        record = data['manifests/kyro-script-demo.kpm']
        self.assertIn(b'version=1.10.0\n',record)
        self.assertEqual(data['catalog.kpmidx'],b'KPM1\n'+len(record).to_bytes(2,'little')+record)
        self.assertEqual(len(json.loads(data['packages.json'])['packages']),2)

    def test_legacy_record_is_byte_stable(self):
        self.add()
        record = ('id={name}\nversion={version}\ntype={type}\nsource={download_url}\n'
                  'sha256={sha256}\n').format(**self.entry).encode('ascii')
        data = build(self.root)
        self.assertEqual(data['catalog.kpmidx'],b'KPM1\n'+len(record).to_bytes(2,'little')+record)
        self.assertNotIn('depends',json.loads(data['packages.json'])['packages'][0])

    def test_shared_dependencies(self):
        self.add(name='base')
        self.add(name='left',depends=['base'])
        self.add(name='right',depends=['base'])
        self.add(name='suite',depends=['right','left'])
        out = build(self.root)
        self.assertTrue(out['manifests/suite.kpm'].endswith(b'depends=right,left\n'))
        self.assertEqual(json.loads(out['packages.json'])['packages'][-1]['depends'],['right','left'])
        self.assertEqual(out['catalog.kpmidx'].count(b'id=base\n'),1)

    def test_invalid_dependencies(self):
        for deps in ([],None,True,'base',[None],[{}],['a','a'],['kyro-script-demo'],
                     ['a,b'],['a b'],['.foo'],['UPPER'],['x'*49],[c*48 for c in 'abcd']):
            with self.subTest(deps=deps):
                self.add(depends=deps)
                with self.assertRaisesRegex(ValueError,'invalid dependencies'):
                    build(self.root)

    def test_missing_dependency_and_cycle(self):
        self.add(name='a',depends=['b'])
        with self.assertRaisesRegex(ValueError,'missing package b'):
            build(self.root)
        self.add(name='b',depends=['c'])
        self.add(name='c',depends=['a'])
        with self.assertRaisesRegex(ValueError,'cycle'):
            build(self.root)
        self.add(name='c',version='2.0.0')
        self.assertNotIn(b'depends=',build(self.root)['manifests/c.kpm'])

    def test_guest_record_size_includes_dependencies(self):
        self.add(name='a'*48,depends=[c*45 for c in 'bcde'],
                 download_url='https://github.com/x/y/releases/download/v1/'+'x'*175)
        with self.assertRaisesRegex(ValueError,'exceeds 512'):
            build(self.root)

    def test_invalid_metadata(self):
        for fields in [dict(type='script'),dict(sha256='bad'),dict(download_url='http://127.0.0.1/'),
                       dict(extra='unrecognized'),dict(download_url='https://raw.githubusercontent.com/a/b/main/file')]:
            with self.subTest(fields=fields):
                self.add(**fields)
                with self.assertRaises(ValueError):
                    build(self.root)

    def test_nonmanifest_and_duplicate_keys(self):
        p = self.add()
        p.write_text('{"name":"first",'+p.read_text()[1:])
        with self.assertRaises(ValueError):
            build(self.root)
        self.add()
        (self.root/'binary').write_bytes(b'payload')
        with self.assertRaises(ValueError):
            build(self.root)

    def test_path_mismatch(self):
        p = self.add()
        p.write_text(p.read_text().replace('1.0.0','2.0.0'))
        with self.assertRaises(ValueError):
            build(self.root)


if __name__ == '__main__':
    unittest.main()
