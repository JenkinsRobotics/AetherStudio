"""Install candidate projects with isolated locks; logs each result, fails on errors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import json

p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();root=args.root.resolve()
projects=['aether-platform/core/ui','aether-platform/core/session','aether-platform/core/sketch','aether-platform/studio','aether-sketch','aether-vector','aether-io','aether-drive','aether-animation/web','aether-cad','aether-map']
def install(project):
    target=root/project;log=root/(project.replace('/','-')+'-install.log')
    with log.open('w') as output:
        result=subprocess.run(['npm','install','--ignore-scripts','--no-audit','--no-fund'],cwd=target,stdout=output,stderr=subprocess.STDOUT)
    print(f'{project}: {result.returncode}',flush=True)
    return project,result.returncode
with ThreadPoolExecutor(max_workers=3) as executor: results=dict(executor.map(install,projects))
# Installing the parent can prune the nested engine's development dependencies.
results['aether-cad/aether-engine']=install('aether-cad/aether-engine')[1]
(root/'install-results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(1 if any(results.values()) else 0)
