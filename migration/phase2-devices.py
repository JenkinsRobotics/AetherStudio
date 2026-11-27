"""Move the device schema and pairing operations into the Map service."""
from pathlib import Path
import sys,textwrap

root=Path(sys.argv[1]);platform=root/'aether-platform';maproot=root/'aether-map/service/aether_map_service'
p=platform/'core/host/state.py';source=p.read_text()
start=source.index('    # --- Aether Map output devices');end=source.index('    def user_for(',start)
methods=source[start:end];source=source[:start]+source[end:]
schema_start=source.index('            CREATE TABLE IF NOT EXISTS map_devices (');schema_end=source.index('        """)',schema_start)
schema=source[schema_start:schema_end];source=source[:schema_start]+source[schema_end:]
migrate_start=source.index('        device_columns = {');migrate_end=source.index('        columns = ',migrate_start)
migrate=source[migrate_start:migrate_end];source=source[:migrate_start]+source[migrate_end:]
p.write_text(source)
(maproot/'devices.py').write_text('''"""Map-owned device pairing state, stored in the platform's transaction database."""
import hmac
import secrets
import time
from core.host.state import Problem

class DeviceStore:
    def __init__(self, store):
        self.store = store
        self.db = store.db
        self.db.executescript("""
'''+schema+'''        """)
'''+migrate+'''
    def __getattr__(self, name):
        return getattr(self.store, name)

'''+methods)
p=maproot/'service.py';s=p.read_text().replace('from .cast import MapCast','from .cast import MapCast\nfrom .devices import DeviceStore')
s=s.replace('    def api(self, host, user, path, data):\n        store, uid = host.store, user["id"]','    def initialize(self, host):\n        self.devices = DeviceStore(host.store)\n\n    def api(self, host, user, path, data):\n        store, uid = self.devices, user["id"]')
for method in ['device_for_token','map_devices','announce_device']:
    s=s.replace('host.store.'+method,'self.service.devices.'+method)
p.write_text(s)
p=platform/'core/host/products.py';s=p.read_text().replace('    def get(self, app):','    def initialize(self, host):\n        for service in self.services.values():\n            if hasattr(service, "initialize"):\n                service.initialize(host)\n\n    def get(self, app):');p.write_text(s)
p=platform/'core/host/server.py';p.write_text(p.read_text().replace('        self.library = Library(self.store, self.products)','        self.library = Library(self.store, self.products)\n        self.products.initialize(self)'))
for p in (platform/'core/host/tests').glob('test_map*.py'):
    s=p.read_text()
    if 'from core.host.state import Problem, Store' in s:s=s.replace('from core.host.state import Problem, Store','from core.host.state import Problem, Store\nfrom aether_map_service.devices import DeviceStore')
    if 'Store(tmp_path)' in s and 'from aether_map_service.devices import DeviceStore' not in s:s='from aether_map_service.devices import DeviceStore\n'+s
    s=s.replace('Store(tmp_path)','DeviceStore(Store(tmp_path))').replace('Store.MAP_DEVICE','DeviceStore.MAP_DEVICE').replace('Store.MAP_CODE','DeviceStore.MAP_CODE')
    s=s.replace('store = host.store','store = host.products.get("map").devices')
    for method in ['device_for_token','map_devices','announce_device','claim_device','own_device','map_device_action']:
        s=s.replace('host.store.'+method,'host.products.get("map").devices.'+method)
    p.write_text(s)
