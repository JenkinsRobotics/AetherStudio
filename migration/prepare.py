"""Pack shared libraries and bind each candidate to immutable local archives."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess

VERSION='0.2.0-alpha.1'

def write_json(path,data): path.write_text(json.dumps(data,indent=2)+'\n')

def prepare(root):
    releases=root/'aether-platform/releases'; releases.mkdir(exist_ok=True)
    packages={name:root/f'aether-platform/core/{name}' for name in ['assets','ui','session','sketch']}
    archives={}
    for name,path in packages.items():
        result=subprocess.run(['npm','pack','--ignore-scripts','--cache','/tmp/aether-migration-npm-cache','--json','--pack-destination',str(releases)],cwd=path,capture_output=True,text=True)
        if result.returncode: raise RuntimeError(result.stderr or result.stdout)
        archive=releases/json.loads(result.stdout)[0]['filename']
        archives['@aether/'+name]=archive
    roots=list(packages.values())+[root/'aether-platform/studio',root/'aether-cad',root/'aether-cad/aether-engine',root/'aether-map',root/'aether-animation/web',root/'aether-sketch',root/'aether-vector',root/'aether-io',root/'aether-drive']
    for path in roots:
        file=path/'package.json'; data=json.loads(file.read_text())
        needed={name for section in ['dependencies','devDependencies'] for name in data.get(section,{}) if name in archives}
        # All consumers of session/ui get their transitive packages from the same release.
        if '@aether/ui' in needed or '@aether/session' in needed: needed.add('@aether/assets')
        for name in sorted(needed):
            vendor=path/'vendor';vendor.mkdir(exist_ok=True)
            archive=archives[name];shutil.copy2(archive,vendor/archive.name)
            section='dependencies' if name in data.get('dependencies',{}) else 'devDependencies'
            data.setdefault(section,{})[name]='file:vendor/'+archive.name
        write_json(file,data)
        # Existing locks refer to the old layout. A fresh install generates standalone locks.
        (path/'package-lock.json').unlink(missing_ok=True)
    print(json.dumps({name:str(path) for name,path in archives.items()},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);prepare(p.parse_args().root.resolve())
