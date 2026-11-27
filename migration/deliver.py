"""Copy reviewed migration candidates into empty sibling project directories.

Never overwrites a nonempty destination or changes the source installation.
"""
from pathlib import Path
import argparse,hashlib,json,shutil

PROJECTS=['aether-platform','aether-cad','aether-map','aether-animation','aether-sketch','aether-vector','aether-io','aether-drive']
EXCLUDED={'.git','node_modules','.venv','__pycache__','.pytest_cache','.ruff_cache','test-results','playwright-report','.DS_Store','.vite'}

def files(project):
    for source in sorted(project.rglob('*')):
        rel=source.relative_to(project)
        if any(part in EXCLUDED or part.endswith('.egg-info') for part in rel.parts):continue
        if source.is_symlink():raise ValueError(f'Unexpected symlink in deliverable: {source}')
        if not source.is_file() or source.suffix in {'.pyc','.tsbuildinfo'}:continue
        if source.suffix=='.tgz' and source.name.startswith('aether-') and '0.2.0-alpha.4' not in source.name:continue
        yield source,rel

def deliver(staging,parent):
    for name in PROJECTS:
        target=parent/name
        if target.is_symlink() or (target.exists() and any(target.iterdir())):raise ValueError(f'Refusing nonempty destination: {target}')
        if not (staging/name).is_dir():raise ValueError(f'Missing candidate: {name}')
    inventory={}
    for name in PROJECTS:
        target=parent/name;target.mkdir(parents=True,exist_ok=True)
        count=0
        for source,rel in files(staging/name):
            dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
            digest=hashlib.sha256(source.read_bytes()).hexdigest()
            if hashlib.sha256(dest.read_bytes()).hexdigest()!=digest:raise OSError(f'Copy mismatch: {dest}')
            inventory[f'{name}/{rel}']=digest;count+=1
        print(f'{name}: {count} files',flush=True)
    report=parent/'aether-platform/migration/delivery.json'
    report.write_text(json.dumps({'schema':1,'projects':PROJECTS,'fileHashes':inventory,'status':'candidate; production cutover not performed'},indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('staging',type=Path);p.add_argument('parent',type=Path);args=p.parse_args();deliver(args.staging.resolve(),args.parent.resolve())
