"""Make Studio and Drive consume one platform-owned hosted-library client."""
from pathlib import Path
import json,re,shutil,sys

root=Path(sys.argv[1]);platform=root/'aether-platform';studio=platform/'studio/src';drive=root/'aether-drive/src';session=platform/'core/session'
target=session/'library';target.mkdir(exist_ok=True)
names=['api.ts','drive-api.ts','create-native-file.ts','LibraryToolMenu.tsx','ApplicationArtwork.tsx','studio.css','library.css','FileDetailsInspector.css']
for name in names:
    if (studio/name).read_bytes()!=(drive/name).read_bytes():raise ValueError(f'Diverged shared source: {name}')
    shutil.copy2(studio/name,target/name)
dialogs=(drive/'DriveDialogs.tsx').read_text();start=dialogs.index('export function DriveMembers(');end=dialogs.index('export function DriveMove(',start)
(target/'members.tsx').write_text('''import { useEffect, useState } from "react";
import { Button, Dialog } from "@aether/ui";
import { driveRequest, type DriveContext } from "./drive-api";

'''+dialogs[start:end])
(drive/'DriveDialogs.tsx').write_text(dialogs[:start]+'export { DriveMembers } from "@aether/session/library/members";\n\n'+dialogs[end:])
p=studio/'DriveAdministration.tsx';p.write_text(p.read_text().replace("'./DriveDialogs'",'"@aether/session/library/members"'))
p=studio/'main.tsx';s=p.read_text().replace('import { DriveHome } from "./DriveHome";\n','');s=re.sub(r'  if \(location.pathname.startsWith\("/drive/"\).*?return <DriveHome />;\n','',s);p.write_text(s)
for folder in [studio,drive]:
    for p in folder.rglob('*'):
        if p.suffix not in {'.ts','.tsx','.css'}:continue
        s=p.read_text()
        for name in names:
            spec=name if name.endswith('.css') else name.rsplit('.',1)[0]
            s=s.replace('"./'+spec+'"','"@aether/session/library/'+spec+'"').replace("'./"+spec+"'",'"@aether/session/library/'+spec+'"')
        p.write_text(s)
    for name in names:(folder/name).unlink()
for name in ['DriveHome.tsx','DriveHome.css','DriveWorkspaces.tsx','DriveWorkspaces.css','DriveRecycleToolbar.tsx','DriveSharedFilters.tsx','DriveFileTools.tsx','DriveDialogs.tsx','drive-listing.ts','drive-listing.test.ts','drive-upload.ts']:
    (studio/name).unlink()

# Compile the hosted-library presentation just like UI, so the archive works
# without requiring consumers to process JSX in installed packages.
emit=Path(__file__).with_name('emit-library.mjs').read_text()
emit=emit.replace("resolve(root,'src')","resolve(root,'library')").replace("resolve(root,'dist-lib')","resolve(root,'dist-library')").replace("outDir:'dist-lib'","outDir:'dist-library'").replace("rootDir:'src'","rootDir:'library'").replace("include:['src']","include:['library']").replace("exclude:['src/**/*.test.*']","exclude:['library/**/*.test.*']").replace('tsconfig.package.json','tsconfig.library.json')
(session/'emit-library.mjs').write_text(emit)
p=session/'package.json';pkg=json.loads(p.read_text());pkg['version']='0.2.0-alpha.5';pkg['files'].append('dist-library');pkg['scripts']['build:library']='node emit-library.mjs';pkg['devDependencies']['esbuild']='^0.25.0'
for name in [*names,'members.tsx']:
    if name.endswith('.css'):pkg['exports']['./library/'+name]='./dist-library/'+name
    else:
        stem=name.rsplit('.',1)[0];pkg['exports']['./library/'+stem]={'types':'./dist-library/'+stem+'.d.ts','default':'./dist-library/'+stem+'.js'}
p.write_text(json.dumps(pkg,indent=2)+'\n')
(target/'README.md').write_text('''# Hosted library client

Platform-owned HTTP client, file metadata, creation dispatch, membership UI and
library presentation shared by Studio and Drive. Product-specific editor commands
remain in their products. This module can use the platform API; the shared design
system cannot. Release through @aether/session/library/*, never source imports.
''')
