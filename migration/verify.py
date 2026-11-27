"""Run independent candidate checks with bounded concurrency and machine-readable results."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse,json,subprocess
p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();root=args.root.resolve()
projects=['aether-platform/studio','aether-sketch','aether-vector','aether-io','aether-drive','aether-animation/web','aether-cad','aether-map','aether-platform/core/ui']
def check(project):
    with (root/(project.replace('/','-')+'-build.log')).open('w') as log:
        result=subprocess.run(['npm','run','build'],cwd=root/project,stdout=log,stderr=subprocess.STDOUT)
    print(f'{project}: {result.returncode}',flush=True);return project,result.returncode
with ThreadPoolExecutor(max_workers=3) as executor: results=dict(executor.map(check,projects))
(root/'build-results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(1 if any(results.values()) else 0)
