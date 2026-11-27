"""Make development fixtures and test dependencies local to their owning product."""
from pathlib import Path
import argparse,json,re,shutil

def edit(path,old,new):
    path.write_text(path.read_text().replace(old,new))

def fix(root):
    cad=root/'aether-cad';platform=root/'aether-platform'
    p=cad/'package.json';data=json.loads(p.read_text());data.setdefault('devDependencies',{})['@types/node']='^22.20.1';p.write_text(json.dumps(data,indent=2)+'\n')
    p=cad/'aether-engine/package.json';data=json.loads(p.read_text())
    data['exports']['./package.json']='./package.json'
    data['exports']['./sketch/curves/parameterization']='./src/sketch/curves/parameterization.ts'
    p.write_text(json.dumps(data,indent=2)+'\n')
    for name in ['text-panel.dom.test.jsx','text-retained.dom.test.jsx']:
        edit(cad/'src/sketch'/name,'new URL("../../aether-engine/package.json", import.meta.url)','require.resolve("@aether/core/package.json")')
        edit(cad/'src/sketch'/name,'import.meta.resolve("@aether/core/package.json")','require.resolve("@aether/core/package.json")')
    edit(cad/'src/sketch-workspace.dom.test.jsx','../aether-engine/src/sketch/curves/parameterization','@aether/core/sketch/curves/parameterization')
    edit(cad/'scripts/smoke-step.mjs','new URL("../../core/engine/package.json", import.meta.url)','new URL(import.meta.resolve("@aether/core/package.json"))')
    edit(cad/'scripts/smoke-step.mjs','new URL("./node_modules/replicad/dist/replicad.js", corePackageURL)','pathToFileURL(coreRequire.resolve("replicad"))')
    for name in ['feature-errors.test.ts','freecad-workflow.integration.test.ts']:
        p=cad/'src/modeling'/name;s=p.read_text().replace('../../../','../../').replace('`${root}Aether CAD/freecad-engine`','`${root}freecad-engine`').replace('`${root}.venv/bin/python`','process.env.AETHER_PYTHON ?? "python3"');p.write_text(s)
    p=cad/'src/sketch/text-fonts.dom.test.jsx';s=p.read_text();s=re.sub(r'new URL\(\s*`../../../core/assets/fonts/noto-sans/NotoSans-\$\{style\}.ttf`,\s*import.meta.url,\s*\)',r'require.resolve(`@aether/assets/fonts/noto-sans/NotoSans-${style}.ttf`)',s);p.write_text(s)
    # Catalog lookup keys intentionally keep their original path prefix.
    edit(platform/'core/ui/src/ToolIcon.test.tsx','@aether/assets/icon-packs/graphite-ribbon','../../assets/icon-packs/graphite-ribbon')
    for name in ['gifs/DinoRun2.gif','png/colorwheel.png']:
        target=platform/'core/ui/gallery/fixtures'/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(root/'aether-animation/examples/assets/2d'/name,target)
    shutil.copy2(root/'aether-animation/examples/assets/2d/README.md',platform/'core/ui/gallery/fixtures/ATTRIBUTION.md')
    edit(platform/'core/ui/gallery/StudioAdditionalWorkspaces.tsx','../../../examples/assets/2d/','./fixtures/')
    p=root/'aether-drive/vite.config.ts';s=p.read_text()
    if 'base:' not in s:s=s.replace('export default defineConfig({','export default defineConfig({\n  base: "./",')
    s=s.replace('fs: { allow: ["..", "../core"] }','fs: { allow: ["."] }').replace('fs: { allow: [".", "."] }','fs: { allow: ["."] }');p.write_text(s)
    # These browser libraries include CSS and SVG imports. Vitest must run them
    # through Vite, just as production builds do, rather than native Node ESM.
    for p in [root/'aether-map/vitest.config.ts',cad/'vite.config.ts']:
        s=p.read_text()
        if 'inline: [/@aether\\//' not in s:
            s=s.replace('test: {','test: { server: { deps: { inline: [/@aether\\//] } },',1)
        p.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);fix(p.parse_args().root.resolve())
