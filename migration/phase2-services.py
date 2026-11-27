"""Extract existing product service behavior behind installed entry points.

Run once against the local candidates. Original source installation is untouched.
"""
from pathlib import Path
import argparse,ast,json,shutil,textwrap

def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

def segment(source,node):
    return textwrap.dedent(''.join(source.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))

def main(root):
    platform=root/'aether-platform';server=platform/'core/host/server.py';source=server.read_text()
    if 'from core.host.products import Products' in source:raise ValueError('Service extraction already applied')
    for name in ['server.py','library.py','state.py']:
        dest=platform/'migration/phase2-baseline'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(platform/'core/host'/name,dest)
    tree=ast.parse(source);host=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='StudioHost')
    dispatch=next(n for n in host.body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
    handler=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_handler').body[0]
    methods={n.name:n for n in handler.body if isinstance(n,ast.FunctionDef)}
    dispatch_blocks=[n for n in dispatch.body if isinstance(n,ast.If)]
    cad_blocks=[n for n in dispatch_blocks if '/api/cad/' in ast.unparse(n.test)]
    map_block=next(n for n in dispatch_blocks if '/api/map/devices/' in ast.unparse(n.test))
    top_functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    cad=root/'aether-cad/service/aether_cad_service';mp=root/'aether-map/service/aether_map_service'
    for path in [cad,mp]:write(path/'__init__.py','')
    write(platform/'core/host/products.py','''"""Installed product services. The platform owns authentication and storage.

Only operator-installed Python distributions can register services. HTTP input
never chooses a module, filesystem location, or entry point to import.
"""
from importlib.metadata import entry_points
from .state import Problem

class Products:
    def __init__(self, factories=None):
        self.services = {}
        entries = factories.items() if factories is not None else ((entry.name, entry.load()) for entry in entry_points(group="aether.products"))
        for name, factory in entries:
            if name in self.services:
                raise ValueError(f"Duplicate product service: {name}")
            service = factory()
            if service.app != name:
                raise ValueError(f"Product service identity mismatch: {name}")
            self.services[name] = service

    def get(self, app):
        if app not in self.services:
            raise Problem(503, f"The {app} service is not installed.")
        return self.services[app]

    def api(self, host, user, app, path, data):
        host.require_app(app, user)
        return self.get(app).api(host, user, path, data)

    def http(self, handler, host, method, path):
        if not path.startswith("/api/"):
            return False
        app = path.split("/", 3)[2]
        service = self.services.get(app)
        if service is None or not hasattr(service, "http"):
            return False
        return service.http(handler, host, method, path)

    def rpc(self, host, user, app, token, data):
        host.require_app(app, user)
        service = self.get(app)
        if not hasattr(service, "rpc"):
            raise Problem(404, "This application has no runtime RPC endpoint.")
        return service.rpc(host, user, app, token, data)

    def seed_workspace(self, root):
        for service in self.services.values():
            if hasattr(service, "seed_workspace"):
                service.seed_workspace(root)

    def document(self, library, action, user, data, row=None):
        service = self.get(data.get("app"))
        if not hasattr(service, "document"):
            raise Problem(400, "This application does not support that document operation.")
        return service.document(library, action, user, data, row)
''')
    # CAD owns validation, engine lifecycle and serialization of its HTTP replies.
    engine_function=segment(source,top_functions['freecad_engine_module']).replace('project_path("cad")','Path(__file__).resolve().parents[2]')
    geometry=segment(source,next(n for n in host.body if isinstance(n,ast.FunctionDef) and n.name=='geometry_engine'))
    cad_api='\n'.join(segment(source,n) for n in cad_blocks).replace('self.geometry_engine()','self.geometry_engine()')
    write(cad/'service.py','''"""CAD-owned host adapter; FreeCAD remains behind its existing JSON boundary."""
from pathlib import Path
import sys
from core.host.state import Problem

'''+engine_function+'''
class CADService:
    app = "cad"
    def __init__(self):
        self.engines = {}

'''+textwrap.indent(geometry,'    ')+'''
    def api(self, host, user, path, data):
'''+textwrap.indent(cad_api,'        ')+'''
        raise Problem(404, "Unknown CAD endpoint.")

    def rpc(self, host, user, app, token, data):
        # Compatibility for existing CAD workspace clients. The serializer and
        # legacy workspace protocol still reside in Animation until format ownership
        # is migrated; the platform no longer imports that implementation.
        from aether_animation.host_service import AnimationService
        return AnimationService().rpc(host, user, app, token, data)

    def document(self, library, action, user, data, row=None):
        from .documents import dispatch
        return dispatch(library, action, user, data, row)
''')
    # Animation owns sessions, evaluation RPC, and its starter sample.
    rpc_node=next(n for n in dispatch.body if isinstance(n,ast.If) and ast.unparse(n.test)=="route == 'rpc'")
    rpc_code='\n'.join(segment(source,n) for n in rpc_node.body).replace('self.engines','host.engines')
    write(root/'aether-animation/aether_animation/host_service.py','''"""Animation runtime adapter for the Aether platform."""
from pathlib import Path
import shutil
import time
from core.host.state import Problem
from .bridge import Session, handle_request

class AnimationService:
    app = "animation"
    def rpc(self, host, user, app, token, data):
        store = host.store
        root = host.root_for(user["id"])
'''+textwrap.indent(rpc_code,'        ')+'''

    def api(self, host, user, path, data):
        raise Problem(404, "Unknown Animation endpoint.")

    def seed_workspace(self, root):
        source = Path(__file__).resolve().parents[1] / "examples"
        target = root / "examples"
        target.mkdir(exist_ok=True)
        sample = source / "pan_tilt_head.character.anima"
        if sample.is_file():
            shutil.copy2(sample, target / sample.name)
            for name in ("base.stl", "yoke.stl", "head.usdz"):
                asset = source / "assets" / name
                if asset.is_file():
                    (target / "assets").mkdir(exist_ok=True)
                    shutil.copy2(asset, target / "assets" / name)
''')
    # Move CAD's native document operations behind the same registration boundary.
    library=platform/'core/host/library.py';ls=library.read_text();lt=ast.parse(ls)
    ld=next(n for n in next(n for n in lt.body if isinstance(n,ast.ClassDef)).body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
    blocks=[n for n in ld.body if isinstance(n,ast.If) and any(x in ast.unparse(n.test) for x in ['project_create','project_read','cad_metadata'])]
    doc_code='\n'.join(segment(ls,n) for n in blocks).replace('from .cad_settings import dispatch','from .settings import dispatch')
    write(cad/'documents.py','''"""CAD project operations; platform library owns revisions and access checks."""
import base64
import json
from core.host.state import Problem

def dispatch(library, action, user, data, row=None):
    self = library
    uid, app = user["id"], data["app"]
'''+textwrap.indent(doc_code,'    ')+'''
    raise Problem(400, "Unsupported CAD document operation.")
''')
    write(cad/'settings.py',(platform/'core/host/cad_settings.py').read_text().replace('from .state import Problem','from core.host.state import Problem'))
    for node in reversed(blocks):
        lines=ls.splitlines(keepends=True);lines[node.lineno-1:node.end_lineno]=['        if '+ast.unparse(node.test)+':\n            return self.products.document(self, action, user, data'+(', row' if 'project_create' not in ast.unparse(node.test) else '')+')\n'];ls=''.join(lines)
    ls=ls.replace('def __init__(self, store):','def __init__(self, store, products=None):\n        from .products import Products\n        self.products = products if products is not None else Products()')
    write(library,ls);(platform/'core/host/cad_settings.py').unlink()
    # Map owns its provisioning, cast signaling, media streams and project export.
    map_names=['base_url','map_provisioning','map_device_cast','map_device_show','bearer','map_user','map_project_bundle','map_app_bundle','map_media_get','do_DELETE','do_PUT','map_announce']
    constants=source[source.index('#: Aether Map media.'):source.index('def freecad_engine_module')]
    constants=constants.replace('from core.host.map_project','from .project')
    write(mp/'media.py','import json\nfrom core.host.state import Problem\n\n'+constants)
    for old,new in [('map_project.py','project.py'),('map_provisioning.py','provisioning.py'),('map_cast.py','cast.py')]:
        write(mp/new,(platform/'core/host'/old).read_text());(platform/'core/host'/old).unlink()
    get=methods['do_GET'];get_blocks=[n for n in get.body if isinstance(n,ast.If) and '/api/map/' in ast.unparse(n.test)]
    map_get='\n'.join(segment(source,n) for n in get_blocks).replace('return\n','return True\n')
    map_get+='''\nif fast_path == "/api/map/devices":
    with host.lock:
        _, token = self.context()
        user = host.require_user(token)
        host.require_app("map", user)
        self.reply(200, {"devices": host.store.map_devices(user["id"])})
    return True
return False
'''
    imports='''from pathlib import Path
import base64, io, json, mimetypes, socket, time, zipfile
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import Request as UrlRequest, urlopen
from core.host.state import Problem
from . import provisioning as map_provisioning
from .media import (ANNOUNCE_LIMIT, MEDIA_CHUNK, MEDIA_MAX_BYTES,
                    safe_folder_header, media_target, media_in_use)
from .cast import MapCast

ROOT = Path(__file__).resolve().parents[2]

class MapService:
    app = "map"
    def __init__(self):
        self.cast = MapCast()

    def api(self, host, user, path, data):
        store, uid = host.store, user["id"]
'''
    api=segment(source,map_block).replace('self.require_app','host.require_app').replace('self.map_cast','self.cast')
    imports+=textwrap.indent(api,'        ')+'''\n        raise Problem(404, "Unknown Map endpoint.")

    def http(self, handler, host, method, path):
        request = MapRequest(handler, host, self)
        try:
            if method == "GET":
                return request.get(path)
            if method in ("PUT", "DELETE") and path.startswith("/api/map/media/"):
                getattr(request, "do_" + method)()
                return True
            if method == "POST" and path == "/api/map/device/cast":
                request.map_device_cast(write=True)
                return True
            if method == "POST" and path == "/api/map/devices/announce":
                request.map_announce()
                return True
            return False
        except Problem as error:
            handler.reply(error.status, {"error": str(error)})
            return True

class MapRequest:
    def __init__(self, handler, host, service):
        self.handler, self.host, self.service = handler, host, service

    def __getattr__(self, name):
        return getattr(self.handler, name)

    def get(self, fast_path):
        host = self.host
'''+textwrap.indent(map_get,'        ')
    for name in map_names:
        code=segment(source,methods[name]);lines=code.splitlines(keepends=True)
        lines.insert(1,'    host = self.host\n');code=''.join(lines)
        code=code.replace('project_path("map")','ROOT').replace('host.map_cast','self.service.cast').replace('from core.host.map_project','from .project')
        imports+='\n'+textwrap.indent(code,'    ')
    imports=imports.replace('return host.require_user(token)','user = host.require_user(token)\n            host.require_app("map", user)\n            return user')
    write(mp/'service.py',imports)
    # AST spans let the platform lose product code without reformatting unrelated
    # authentication, headers, storage or administrator flows.
    removals=[top_functions[n] for n in ['safe_folder_header','media_in_use','media_target','freecad_engine_module']]
    removals+=[next(n for n in host.body if isinstance(n,ast.FunctionDef) and n.name=='geometry_engine')]
    removals+=cad_blocks+[map_block]+[methods[n] for n in map_names]+get_blocks
    edits=[(n.lineno,n.end_lineno,'') for n in removals]
    edits.append((rpc_node.lineno,rpc_node.end_lineno,'        if route == "rpc":\n            return self.products.rpc(self, user, app, token, data)\n'))
    # The Map devices GET is nested in the platform's authenticated GET block.
    device_get=next(n for n in ast.walk(get) if isinstance(n,ast.If) and ast.unparse(n.test)=="path == '/api/map/devices'")
    edits.append((device_get.lineno,device_get.end_lineno,''))
    for start,end,replacement in sorted(edits,reverse=True):
        lines=source.splitlines(keepends=True);lines[start-1:end]=[replacement];source=''.join(lines)
    start=source.index('#: Aether Map media.');end=source.index('def safe_path(',start);source=source[:start]+source[end:]
    source=source.replace('from aether_animation.bridge import Session, handle_request\n','').replace('from core.host import map_provisioning\n','').replace('from core.host.map_cast import MapCast\n','from core.host.products import Products\n')
    source=source.replace('def __init__(self, directory: Path, packages=None):\n        self.map_cast = MapCast()','def __init__(self, directory: Path, packages=None, products=None):\n        self.products = products if products is not None else Products()')
    source=source.replace('self.library = Library(self.store)','self.library = Library(self.store, self.products)')
    seed_start=source.index('            examples = root / "examples"');seed_end=source.index('        return root',seed_start);source=source[:seed_start]+'            self.products.seed_workspace(root)\n'+source[seed_end:]
    anchor='        if path == "/api/preferences":'
    source=source.replace(anchor,'''        if path.startswith("/api/"):
            product = path.split("/", 3)[2]
            if product in self.products.services:
                return self.products.api(self, user, product, path, data)
'''+anchor)
    post_start=source.index('                if urlsplit(self.path).path == "/api/map/device/cast":');post_end=source.index('                origin, token = self.context()',post_start)
    source=source[:post_start]+'''                if host.products.http(self, host, "POST", urlsplit(self.path).path):
                    return
'''+source[post_end:]
    source=source.replace('            fast_path = unquote(urlsplit(self.path).path)','            fast_path = unquote(urlsplit(self.path).path)\n            if host.products.http(self, host, "GET", fast_path):\n                return',1)
    anchor='        def do_POST(self):'
    source=source.replace(anchor,'''        def do_PUT(self):
            if not host.products.http(self, host, "PUT", unquote(urlsplit(self.path).path)):
                self.reply(404, {"error": "Not found."})

        def do_DELETE(self):
            if not host.products.http(self, host, "DELETE", unquote(urlsplit(self.path).path)):
                self.reply(404, {"error": "Not found."})

'''+anchor)
    write(server,source)
    # Editable installs register services; no sys.path into a sibling product.
    for name,module in [('cad','aether_cad_service'),('map','aether_map_service')]:
        dependencies='["aether_animation>=0.1.0"]' if name=='cad' else '[]'
        write(root/f'aether-{name}/pyproject.toml',f'''[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"
[project]
name = "aether-{name}-service"
version = "0.2.0a1"
requires-python = ">=3.11,<3.13"
dependencies = {dependencies}
[project.entry-points."aether.products"]
{name} = "{module}.service:{'CADService' if name=='cad' else 'MapService'}"
[tool.setuptools.packages.find]
where = ["service"]
''')
    p=root/'aether-animation/pyproject.toml';p.write_text(p.read_text()+'''\n[project.entry-points."aether.products"]
animation = "aether_animation.host_service:AnimationService"
''')
    p=platform/'pyproject.toml';p.write_text(p.read_text().replace('"aether_animation>=0.1.0", ',''))
    p=platform/'bootstrap.py';s=p.read_text().replace("'-e',str(root)+'[dev]'","'-e',str(projects['cad']),'-e',str(projects['map']),'-e',str(root)+'[dev]'");p.write_text(s)
    # Carried-over product tests follow their moved imports. Keep the existing
    # host integration suite in place until history ownership is reconciled.
    for p in (platform/'core/host/tests').glob('test*.py'):
        s=p.read_text().replace('from core.host.server import MEDIA_EXTENSIONS, media_in_use, media_target','from aether_map_service.media import MEDIA_EXTENSIONS, media_in_use, media_target').replace('from core.host.map_project','from aether_map_service.project').replace('from core.host.map_cast','from aether_map_service.cast').replace('from core.host import map_provisioning as provisioning','from aether_map_service import provisioning').replace('from core.host.server import ANNOUNCE_LIMIT, StudioHost, make_handler','from aether_map_service.media import ANNOUNCE_LIMIT\n    from core.host.server import StudioHost, make_handler')
        p.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root.resolve())
