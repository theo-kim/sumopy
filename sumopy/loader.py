"""
This module performs the logic of transforming a 
parsed KIF file into Python modules
"""
from importlib.abc import Loader

from sumopy.parser import KifParser

class KifLoader(Loader):
    def __init__(self, filename):
        self.filename = filename

    def create_module(self, _spec):
        # Return None to use the default module creation mechanism
        return None

    def exec_module(self, module):
        if self.filename is None:
            return

        # 1. Read the .kif file
        with open(self.filename, 'r') as f:
            content = f.read()

        # 2. Parse it using your tool
        # (Assuming KifParser returns a dict of {name: class})
        classes = KifParser.parse(content)

        # 3. Inject the classes into the module's namespace
        # This makes them available as 'my_file.MyClass'
        for name, cls in classes.items():
            setattr(module, name, cls)
        
        # Optional: Add file metadata so tracebacks work
        module.__file__ = self.filename
