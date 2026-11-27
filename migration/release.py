"""Release compiled UI to independent consumers after the initial extraction."""
from pathlib import Path
import argparse,json,shutil,subprocess
from prepare import prepare

def release(root,version):
    platform=root/'aether-platform';ui=platform/'core/ui'
    if (platform/'releases'/f'aether-ui-{version}.tgz').exists():
        raise ValueError('Release already exists; choose a new version')
    shutil.copy2(Path(__file__).with_name('emit-library.mjs'),ui/'emit-library.mjs')
    subprocess.run(['node','emit-library.mjs'],cwd=ui,check=True)
    p=ui/'package.json';data=json.loads(p.read_text())
    for key,value in data['exports'].items():
        if isinstance(value,str) and value.startswith('./src/'):
            path=value.replace('./src/','./dist-lib/')
            if path.endswith(('.ts','.tsx')):
                stem=path.rsplit('.',1)[0]
                data['exports'][key]={'types':stem+'.d.ts','default':stem+'.js'}
            else: data['exports'][key]=path
    data['main']='./dist-lib/index.js';data['types']='./dist-lib/index.d.ts'
    data['files']=['dist-lib','tokens']
    data['scripts']['build:package']='node emit-library.mjs'
    data['devDependencies']['esbuild']='^0.25.0'
    p.write_text(json.dumps(data,indent=2)+'\n')
    for name in ['assets','ui','session','sketch']:
        p=platform/'core'/name/'package.json';data=json.loads(p.read_text());data['version']=version
        for section in ['dependencies','devDependencies']:
            for dep in data.get(section,{}):
                if dep in ['@aether/assets','@aether/ui','@aether/session','@aether/sketch']:data[section][dep]=version
        p.write_text(json.dumps(data,indent=2)+'\n')
    prepare(root)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--version',required=True);args=p.parse_args();release(args.root.resolve(),args.version)
