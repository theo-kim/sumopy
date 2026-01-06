"""
This module handles locating SUMO files for import
including
"""
import sys
import os

from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec
from typing import Optional

from .loader import KifLoader

class KifFinder(MetaPathFinder):
    def __init__(
            self,
            path: Optional[list[str] | str | list[os.PathLike] | os.PathLike ] = None,
            docstring: bool = True,
            annotations: bool = True,
            lazy: bool = True,
            package_name: str = "ontologies",
    ) :
        """
        Initialize an instance of the module resolver
        
        :param self:
        :param path: Path(s) to search for ontology in (instead of system path)
        :type path: Optional[list[str] | str | list[os.PathLike] | os.PathLike ]
        :param docstring: Whether to auto generate docstrings
        :type docstring: bool
        :param annotations: Whether to generate annotations
        :type annotations: bool
        :param lazy: Whether to enable lazy class generation
        :type lazy: bool
        :param package_name: Package name to use to indicate imports (default: "sumo")
        :type package_name: str
        """
        super().__init__()
        if path is None :
        
            self.path = None
        elif isinstance(path, str) or isinstance(path, os.PathLike) :
            self.path = [ str(path) ]
        elif isinstance(path, list) and all(isinstance(p, str) or isinstance(p, os.PathLike) for p in path) :
            self.path = [ str(p) for p in path ]
        else :
            raise TypeError("Path must be a string, pathlike, or list of")
        self.docstring = docstring
        self.annotations = annotations
        self.lazy = lazy
        self.package_name = package_name

    def find_spec(self, fullname, _path, _target=None):
        # 'path' is None for top-level imports, or a list of paths for sub-packages.
        # If None, we fall back to sys.path        
        if fullname == self.package_name:
            if self.path is None:
                path = list(sys.path)
                current = os.path.abspath(os.getcwd())
                try:
                    home = os.path.expanduser("~")
                except Exception:
                    home = None

                while True:
                    if current not in path:
                        path.append(current)
                    parent = os.path.dirname(current)
                    if current == home or current == parent:
                        break
                    current = parent
            else:
                for f in self.path:
                    if not os.path.exists(f):
                        raise ValueError(f"The import path ({f}) does not exist")
                path = self.path
            
            spec = ModuleSpec(fullname, KifLoader(None), is_package=True)
            spec.submodule_search_locations = path
            return spec

        elif fullname.startswith(self.package_name + "."):
            subname = fullname.split(".")[-1]
            filename = f"{subname}.kif"
            search_paths = _path if _path else (self.path if self.path else sys.path)
            for p in search_paths:
                filepath = os.path.join(p, filename)
                if os.path.exists(filepath):
                    return ModuleSpec(fullname, KifLoader(filepath))
        
        return None