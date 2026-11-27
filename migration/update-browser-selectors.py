"""Align carried-over integration selectors with the current accessible UI."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'aether-map/e2e/drive.spec.ts'
s=p.read_text().replace("getByRole('dialog',{name:'Review.txt'})","getByRole('dialog',{name:'Review.txt',exact:true})")
# FilePreview intentionally wraps the text editor dialog. Inspect the top dialog
# rather than letting a broad locator match both the scrim and editor.
s=s.replace("getByRole('dialog').", "getByRole('dialog').last().")
s=s.replace("getByRole('menuitem',{name:'Upload files',exact:true})", "getByRole('menuitem',{name:'Files upload',exact:true})")
s=s.replace("getByRole('menuitem',{name:'Upload folder',exact:true})", "getByRole('menuitem',{name:'Folder upload',exact:true})")
p.write_text(s)
