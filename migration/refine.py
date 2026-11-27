"""Explicit architecture changes applied only to the extracted candidates."""
from pathlib import Path
import argparse,json,re
from prepare import prepare

def save(path,data): path.write_text(json.dumps(data,indent=2)+'\n')
def refine(root):
    platform=root/'aether-platform';ui=platform/'core/ui';session=platform/'core/session'
    agent=session/'agent.ts'; text=agent.read_text()
    if 'export interface AgentJob' in text:
        contract=text[text.index('export interface AgentJob'):text.index('export const studioAgentService')]
        (ui/'src/AgentServices.ts').write_text('/** UI-facing agent contract; adapters own transport. */\n'+contract)
        agent.write_text('import type { AgentService } from "@aether/ui/AgentServices";\nexport type { AgentService, AgentPlugin, AgentJob } from "@aether/ui/AgentServices";\n'+text[text.index('export const studioAgentService'):])
    for name in ['WorkspaceAgent.tsx','WorkspaceAgent.test.tsx']:
        file=ui/'src'/name;file.write_text(file.read_text().replace('@aether/session/agent','./AgentServices'))
    data=json.loads((ui/'package.json').read_text());data['exports']['./AgentServices']='./src/AgentServices.ts'
    data['dependencies']['@types/three']=data['devDependencies'].pop('@types/three','^0.180.0')
    save(ui/'package.json',data)
    data=json.loads((root/'aether-cad/package.json').read_text());data['scripts']['build']='tsc -b && vite build';save(root/'aether-cad/package.json',data)
    # Release a new archive revision, rather than changing a package under the same version.
    for package in ['assets','ui','session','sketch']:
        p=platform/'core'/package/'package.json';data=json.loads(p.read_text());data['version']='0.2.0-alpha.2'
        for section in ['dependencies','devDependencies']:
            for name in data.get(section,{}):
                if name in ['@aether/assets','@aether/ui','@aether/session','@aether/sketch']:
                    data[section][name]='0.2.0-alpha.2'
        save(p,data)
    prepare(root)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);refine(p.parse_args().root.resolve())
