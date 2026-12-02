"""Add home adapters to each app's pinned SDK, preserving its existing exports/peers."""
from pathlib import Path
import json,tarfile,tempfile,shutil,re,subprocess,argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--revision",type=int,required=True,help="New immutable home SDK revision; never reuse a shipped number")
revision=parser.parse_args().revision
if revision<1:raise SystemExit("Revision must be positive")
ROOT=Path(__file__).resolve().parents[3]
APPS=[ROOT.parent/'Aether-CAD',ROOT.parent/'Aether-Map',ROOT.parent/'Aether-Animation/web',ROOT.parent/'Aether-IO',ROOT.parent/'Aether-Sketch',ROOT.parent/'Aether-Vector']
PATCHES={
'applications.ts':[("useStudioApplications():","useStudioApplications(enabled = true):"),("  useEffect(() => {","  useEffect(() => {\n    if (!enabled) return;"),("  }, []);","  }, [enabled]);")],
'autosave.ts':[("export async function sessionOwner(allowCached = true): Promise<string> {", "export async function sessionOwner(allowCached = true): Promise<string> {\n  if (isLocalDocument()) return `local:${location.origin}`;")],
'documents.ts':[("  return serviceRequest<T>(\"library\", app, action, data);", "  if (isLocalDocument()) return localDocumentRequest<T>(app, action, data);\n  return serviceRequest<T>(\"library\", app, action, data);")],
'useHostedDocument.ts':[("location.pathname.startsWith(`/${options.app}/`);", "(isLocalDocument() || location.pathname.startsWith(`/${options.app}/`));")],
'useDocumentConnection.ts':[("subscribeChanges: id ?", "subscribeChanges: id && !isLocalDocument() ?")],
}
subprocess.run(['/usr/local/bin/node',str(ROOT/'core/session/emit-home.mjs')],check=True)
for app in APPS:
    package=json.loads((app/'package.json').read_text()); current=package['dependencies']['@aether/session'].removeprefix('file:')
    original=current.split('.home.')[0]+'.tgz' if '.home.' in current else current
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        with tarfile.open(app/original) as tar:tar.extractall(tmp,filter='data')
        target=tmp/'package'; meta=json.loads((target/'package.json').read_text())
        version=meta['version']+f'.home.{revision}';meta['version']=version
        for key,path in {'./home':'home/index.ts','./home/artwork':'home/AppUpdateArtwork.tsx','./home/types':'home/types.ts','./home/runtime':'home/runtime.ts','./home/storage':'home/storage.ts','./home/settings-catalog':'home/settings-catalog.tsx','./local-documents':'local-documents.ts'}.items():meta['exports'][key]={'types':'./'+path,'default':'./dist-home/'+path.removeprefix('home/').replace('.tsx','.js').replace('.ts','.js')} if path.startswith('home/') else './'+path
        meta.setdefault('peerDependencies',{})['@aether/files']='0.1.0-alpha.2'
        meta['files']+=['home','dist-home','local-documents.ts']
        (target/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
        shutil.copytree(ROOT/'core/session/home',target/'home')
        shutil.copytree(ROOT/'core/session/dist-home',target/'dist-home')
        shutil.copy2(ROOT/'core/session/local-documents.ts',target/'local-documents.ts')
        for file,patches in PATCHES.items():
            path=target/file
            if not path.exists(): continue
            t=path.read_text()
            for before,after in patches:
                if before not in t:
                    if file=='useDocumentConnection.ts':continue
                    if file=='autosave.ts':
                        t=re.sub(r'(export async function sessionOwner\([^\n]*\{)',r'\1\n  if (isLocalDocument()) return `local:${location.origin}`;',t);continue
                    if app.name=='Aether-Vector':continue
                    raise RuntimeError(f'{app}/{file}: patch target missing')
                t=t.replace(before,after)
            if file != "applications.ts": t="import {isLocalDocument"+(",documentURL" if file in ("useHostedDocument.ts","useDocumentConnection.ts") else "")+"} from './home/runtime';\n"+t
            if file=='documents.ts':t="import {localDocumentRequest} from './local-documents';\n"+t
            if file=='useHostedDocument.ts':t=t.replace('location.assign(`${location.pathname}?document=${encodeURIComponent(queue.base.id)}`)','location.assign(documentURL(queue.base.id))')
            if file=='useDocumentConnection.ts':
                t=t.replace('location.assign(`/${current.current.app}/index.html?document=${encodeURIComponent(next)}`)','location.assign(documentURL(next))')
                t=t.replace('        const file = current.current.id', "        if(isLocalDocument()){location.assign(new URL('./',location.href).href);return;}\n        const file = current.current.id")
            path.write_text(t)
        dest=app/'vendor'/f'aether-session-{version}.tgz'
        # Never change an archive already pinned by a consumer.
        if dest.exists():raise RuntimeError(f"Archive exists; choose a new revision: {dest}")
        with tarfile.open(dest,'w:gz') as tar:tar.add(target,arcname='package')
        package['dependencies']['@aether/session']='file:vendor/'+dest.name
        (app/'package.json').write_text(json.dumps(package,indent=2)+'\n')
        print(app.name,version)
