"""Stage the one-time Studio host upgrade. Does not stop, install or restart anything."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / '.verification/app-updates-2026-10-24'
INSTALL = Path.home() / 'Library/Application Support/Aether Studio Native'
sha = lambda data: hashlib.sha256(data).hexdigest()

def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise RuntimeError(f'Immutable build contains a symlink: {path.name}')
        if path.is_file():
            result[str(path.relative_to(root))] = sha(path.read_bytes())
    return result

def stage():
    os.umask(0o077)
    gate = json.loads((EVIDENCE / 'qualification.json').read_text())
    frozen = json.loads((EVIDENCE / 'build-inputs.json').read_text())
    assert gate['sources'] == frozen, 'Source changed during qualification'
    for name, expected in frozen.items():
        assert sha((ROOT / name).read_bytes()) == expected, f'Source changed: {name}'
    prior = json.loads((ROOT / '.verification/cad-functional-audit-2026-10-23/release-gates.json').read_text())
    for name, expected in prior['host_sources'].items():
        if not (EVIDENCE / 'source-before' / name).exists():
            assert sha((ROOT / name).read_bytes()) == expected, f'Unclaimed host source changed: {name}'
    binary = ROOT / 'target/release/aether-native-host'
    assert sha(binary.read_bytes()) == gate['host_sha256']
    marker_path = INSTALL / 'current-installation.json'
    marker_bytes = marker_path.read_bytes()
    assert sha(marker_bytes) == gate['parent_marker_sha256'], 'Installation changed: restage and requalify from its current marker'
    marker = json.loads(marker_bytes)
    assert sha(Path(marker['binary']).read_bytes()) == marker['binary_sha256']
    config_bytes = Path(marker['config']).read_bytes()
    configuration = json.loads(config_bytes)
    env = configuration['environment']
    assert 'AETHER_NATIVE_APP_UPDATES' not in env, 'The one-time update host is already enabled'
    front_path = Path(env['AETHER_NATIVE_FRONTENDS'])
    front_bytes = front_path.read_bytes()
    front = json.loads(front_bytes)
    before = {app: inventory(Path(path)) for app, path in front['apps'].items()}
    shared = {name: inventory(Path(front[name])) for name in ['session','icons','branding']}
    old_configs = {key: sha(Path(env[key]).read_bytes()) for key in ['AETHER_NATIVE_PRODUCTS','AETHER_NATIVE_MAP_DOWNLOADS','AETHER_NATIVE_ANIMATION']}
    releases = [int(m[1]) for p in INSTALL.iterdir() if (m := re.fullmatch(r'studio-alpha-0\.1\.([1-9][0-9]*)', p.name))]
    release = f'alpha-0.1.{max([0,*releases])+1}'
    generation = INSTALL / f'studio-{release}'
    generation.mkdir(mode=0o700)
    (generation / 'bin').mkdir(mode=0o700)
    copied = generation / 'bin/aether-native-host'
    shutil.copyfile(binary, copied); copied.chmod(0o700)
    shutil.copytree(ROOT / 'studio/dist', generation / 'studio')
    assert inventory(ROOT/'studio/dist') == inventory(generation/'studio')
    front['studio'] = str(generation / 'studio')
    (generation/'frontends.json').write_text(json.dumps(front,indent=2)+'\n')
    updates = INSTALL / 'app-updates'
    assert not updates.exists(), 'Update state already exists; review it before host enablement'
    updates.mkdir(mode=0o700)
    env['AETHER_NATIVE_FRONTENDS'] = str(generation/'frontends.json')
    env['AETHER_NATIVE_APP_UPDATES'] = str(updates)
    (generation/'installation.json').write_text(json.dumps(configuration,indent=2)+'\n')
    plist_path = Path.home()/'Library/LaunchAgents/com.aether.studio.native.server.plist'
    plist_bytes = plist_path.read_bytes()
    plist = plistlib.loads(plist_bytes)
    assert plist['ProgramArguments'] == [marker['binary'],'serve','--config',marker['config']]
    plist['ProgramArguments'] = [str(copied),'serve','--config',str(generation/'installation.json')]
    # All scheduling, network, working-directory and log fields are unchanged.
    (generation/'server.plist').write_bytes(plistlib.dumps(plist))
    (generation/'previous-server.plist').write_bytes(plist_bytes)
    (generation/'previous-installation.json').write_bytes(marker_bytes)
    assert marker_path.read_bytes() == marker_bytes and Path(marker['config']).read_bytes() == config_bytes
    assert front_path.read_bytes() == front_bytes and plist_path.read_bytes() == plist_bytes
    assert before == {app: inventory(Path(path)) for app,path in front['apps'].items()}
    assert shared == {name: inventory(Path(front[name])) for name in shared}
    assert old_configs == {key: sha(Path(env[key]).read_bytes()) for key in old_configs}
    assert sha(copied.read_bytes()) == gate['host_sha256']
    new_marker = dict(marker, generation=str(generation), binary=str(copied), binary_sha256=gate['host_sha256'], config=str(generation/'installation.json'))
    (generation/'candidate-installation.json').write_text(json.dumps(new_marker,indent=2)+'\n')
    report = {'release':release,'generation':str(generation),'host_sha256':gate['host_sha256'],
              'parent_marker_sha256':sha(marker_bytes),'parent_plist_sha256':sha(plist_bytes),
              'parent_config_sha256':sha(config_bytes),'configuration_sha256':sha((generation/'installation.json').read_bytes()),
              'frontends_sha256':sha((generation/'frontends.json').read_bytes()),
              'studio_files':inventory(generation/'studio'),'preserved_apps':before,'preserved_shared':shared,
              'preserved_adapter_manifests':old_configs,'qualified_source_sha256':sha((EVIDENCE/'qualification.json').read_bytes()),
              'database_changed':False,'installed':False}
    (generation/'stage-report.json').write_text(json.dumps(report,indent=2)+'\n')
    (EVIDENCE/'host-stage.json').write_text(json.dumps({k:v for k,v in report.items() if not isinstance(v,dict)},indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['release','generation','host_sha256','installed']},indent=2))

if __name__ == '__main__':
    stage()
