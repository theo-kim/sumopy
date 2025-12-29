import sys
import os.path
from importlib.abc import MetaPathFinder, Loader
from importlib.machinery import ModuleSpec

from sumopy.parser import KifParser

class KifLoader(Loader):
    def __init__(self, filename):
        self.filename = filename

    def create_module(self, spec):
        # Return None to use the default module creation mechanism
        return None

    def exec_module(self, module):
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

class KifFinder(MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        # 'path' is None for top-level imports, or a list of paths for sub-packages.
        # If None, we fall back to sys.path
        if path is None:
            path = sys.path

        # The module name might have dots (pkg.mod), get the last part
        module_name = fullname.split('.')[-1]
        filename = f"{module_name}.kif"

        # Search the paths for our .kif file
        for entry in path:
            full_path = os.path.join(entry, filename)
            if os.path.exists(full_path):
                # We found it! Return the spec with our custom loader.
                return ModuleSpec(fullname, KifLoader(full_path))

        return None
    
sys.meta_path.insert(0, KifFinder())