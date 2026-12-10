#!/usr/bin/env python3
"""Build a deterministic, manifest-only stable registry using the standard library."""
import argparse
from graphlib import TopologicalSorter
import hashlib
import json
from pathlib import Path
import re
from urllib.request import build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'name','version','description','maintainer','download_url','sha256','type'}
NAME = re.compile(r'[a-z0-9][a-z0-9-]{0,47}')
RELEASE = re.compile(r'https://github\.com/[\w.-]+/[\w.-]+/releases/download/[\w.+-]+/[\w.+-]+',re.ASCII)
RAW = re.compile(r'https://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[a-f0-9]{40}/[\w./+-]+',re.ASCII)


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f'duplicate key {key}')
        result[key] = value
    return result


def validate(path, base):
    if path.is_symlink() or path.stat().st_size > 8192:
        raise ValueError(f'invalid file {path}')
    entry = json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique)
    if not isinstance(entry,dict):
        raise ValueError('manifest must be an object')
    entry.setdefault('type','bin')
    if set(entry)-{'depends'} != FIELDS or any(
            not isinstance(entry[key],str) or not entry[key].strip() for key in FIELDS):
        raise ValueError(f'invalid fields in {path}')
    name, version = entry['name'],entry['version']
    if path.relative_to(base).parts != (name,version,'manifest.json'):
        raise ValueError(f'path mismatch {path}')
    if not NAME.fullmatch(name) or entry['type'] not in ('bin','module'):
        raise ValueError('invalid name or type')
    if 'depends' in entry:
        deps = entry['depends']
        if (not isinstance(deps,list) or not deps or
                any(not isinstance(d,str) or not NAME.fullmatch(d) for d in deps) or
                len(set(deps)) != len(deps) or name in deps or len(','.join(deps)) > 191):
            raise ValueError(f'invalid dependencies for {name}')
    if len(version)>31 or not re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}',version):
        raise ValueError('stable versions must be MAJOR.MINOR.PATCH')
    if not re.fullmatch('[a-f0-9]{64}',entry['sha256']):
        raise ValueError('expected lowercase SHA-256')
    url = entry['download_url']
    if (len(url)>223 or '..' in url or '/./' in url or
            not (RAW.fullmatch(url) or RELEASE.fullmatch(url))):
        raise ValueError('expected pinned raw GitHub URL or GitHub release asset')
    if len(entry['description'])>512 or not re.fullmatch('[A-Za-z0-9-]{1,39}',entry['maintainer']):
        raise ValueError('bad metadata')
    return entry


def encode(e):
    data = ('id={name}\nversion={version}\ntype={type}\nsource={download_url}\nsha256={sha256}\n'.format(**e)).encode('ascii')
    if 'depends' in e:
        data += ('depends='+','.join(e['depends'])+'\n').encode('ascii')
    if len(data)>512:
        raise ValueError('guest manifest exceeds 512 bytes')
    return data


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(('https://release-assets.githubusercontent.com/',
                                  'https://objects.githubusercontent.com/')):
            raise ValueError('unexpected redirect host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def verify(e):
    limit = 8*1024*1024
    with build_opener(ReleaseRedirect()).open(e['download_url'],timeout=25) as response:
        payload = response.read(limit+1)
    if not 0 < len(payload) <= limit or hashlib.sha256(payload).hexdigest()!=e['sha256']:
        raise ValueError(f"unavailable or corrupt artifact for {e['name']}")
    if not payload.startswith(b'\x7fELF\x02\x01') and not (e['type']=='bin' and payload.startswith(b'#!')):
        raise ValueError('expected ELF64 little-endian or a script')
    if payload.startswith(b'\x7fELF') and (len(payload)<64 or payload[18:20]!=b'\x3e\x00' or
            int.from_bytes(payload[16:18],'little') != (1 if e['type']=='module' else 2)):
        raise ValueError('wrong ELF architecture or file type')


def build(base, network=False):
    if base.is_symlink():
        raise ValueError('package root must not be a symlink')
    all_versions = []
    for path in sorted(base.rglob('*')):
        if path.is_symlink():
            raise ValueError('symlinks are not allowed')
        if path.is_dir():
            continue
        entry = validate(path,base)
        encode(entry)
        if network:
            verify(entry)
        all_versions.append(entry)
    all_versions.sort(key=lambda e:(e['name'],tuple(map(int,e['version'].split('.')))))
    latest = {e['name']:e for e in all_versions}
    if not 1 <= len(latest) <= 128:
        raise ValueError('KPM1 requires 1 to 128 distinct packages')
    for entry in all_versions:
        for dep in entry.get('depends',[]):
            if dep not in latest:
                raise ValueError(f"{entry['name']} requires missing package {dep}")
    # Only the selected versions form the guest's installable dependency graph.
    graph = {name:e.get('depends',[]) for name,e in latest.items()}
    TopologicalSorter(graph).prepare()  # raises CycleError (ValueError)
    records = [encode(e) for e in latest.values()]
    binary = b'KPM1\n' + b''.join(len(data).to_bytes(2,'little')+data for data in records)
    digest = hashlib.sha256(binary).hexdigest()
    outputs = {
        'packages.json': (json.dumps({'format':1,'packages':all_versions},ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode(),
        'catalog.kpmidx': binary,
        'catalog.kpmidx.sha256': f'{digest}  catalog.kpmidx\n'.encode()
    }
    outputs.update({f'manifests/{name}.kpm':data for name,data in zip(latest,records)})
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-downloads',action='store_true')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'dist')
    args = parser.parse_args()
    outputs = build(ROOT/'packages',args.verify_downloads)
    dest = args.output.resolve()
    if dest == ROOT or dest.is_relative_to(ROOT/'packages'):
        parser.error('use a separate generated directory')
    for name,data in outputs.items():
        path = dest/name
        if not path.resolve().is_relative_to(dest) or path.is_symlink():
            raise ValueError('unsafe output path')
        if args.check:
            if path.read_bytes()!=data:
                raise ValueError(f'stale output {name}')
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
    if any(p.relative_to(dest).as_posix() not in outputs for p in (dest/'manifests').glob('*.kpm')):
        raise ValueError('stale manifests, rebuild in a fresh directory')
    print(outputs['catalog.kpmidx.sha256'].decode().strip())


if __name__ == '__main__':
    main()
