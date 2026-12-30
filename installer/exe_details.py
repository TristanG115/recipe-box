"""Writes the details Windows shows for the program: publisher, name and version."""
import sys; sys.path.insert(0, 'app')
from version import VERSION
v = tuple(int(x) for x in VERSION.split('.')) + (0,)
says = {'CompanyName': 'TristanG115', 'FileDescription': 'Recipe Box', 'FileVersion': VERSION, 'LegalCopyright': 'TristanG115, GNU AGPL 3.0', 'OriginalFilename': 'Recipe Box.exe', 'ProductName': 'Recipe Box', 'ProductVersion': VERSION}
open('details.txt', 'w').write(f"VSVersionInfo(ffi=FixedFileInfo(filevers={v}, prodvers={v}), kids=[StringFileInfo([StringTable('040904B0', [{', '.join(f'StringStruct({k!r}, {x!r})' for k, x in says.items())}])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])")
