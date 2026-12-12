"""Build the client distribution from the published fork and pinned metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

BASE_SHA = '2a518a06a7f6b1a4181b1db70055baa6ab6e52dba208d407d2535a0719abf8a6'
RELEASE = '0.20.1-magma.2'
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(base, out, javac):
    if sha(base) != BASE_SHA:
        raise ValueError('Expected the original Magma Core 0.20.1-magma.1 client jar')
    meta = json.loads((HERE / 'matrix.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    table = ''.join(f"{mc}={p['java']},{'intermediary' if 'mapping' in p else 'official'}\n"
                    for mc, p in meta['versions'].items())
    jar = out / f'magma-core-{RELEASE}.jar'
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([javac, '--release', '17', '-cp', str(base), '-d', tmp,
                        str(HERE / 'MagmaClient.java')], check=True)
        cls = 'io/github/magma/launch/MagmaClient.class'
        extra = {cls: (Path(tmp) / cls).read_bytes(), 'magma-versions.properties': table.encode(),
                 'NOTICE_magma-launcher': b'Beluvu 0.20.1-magma.2 adds a client entrypoint and version checks.\n'}
        with ZipFile(base) as src, ZipFile(jar, 'w') as dst:
            for name in src.namelist():
                dst.writestr(ZipInfo(name), src.read(name), compress_type=ZIP_DEFLATED)
            for name, data in extra.items():
                dst.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    meta.update(version=RELEASE, sha256=sha(jar), size=jar.stat().st_size)
    (out / 'matrix.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    for mc, cfg in meta['versions'].items():
        libraries = list(meta['common'])
        if 'mapping' in cfg:
            libraries.append(cfg['mapping'])
        libraries.append({'name': 'io.github.magma:magma-core:' + RELEASE, 'size': meta['size']})
        profile = {'id': f'magma-core-{RELEASE}-{mc}', 'type':'release', 'inheritsFrom':mc,
                   'mainClass':'io.github.magma.launch.MagmaClient', 'libraries':libraries,
                   'arguments':{'game':[], 'jvm':[*meta['jvm'], '-Dmagma.minecraft=' + mc]}}
        (out / f'{mc}.json').write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('jar', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--javac', default='javac')
    args = parser.parse_args()
    build(args.jar, args.out, args.javac)

