"""
This module provides the user to actually configure
the behavior of the importer
"""

import sys
from typing import Optional

from .finder import KifFinder

def Configure(
        path: Optional[str] = None,
        docstring: bool = True,
        annotations: bool = True,
        lazy: bool = True,
        package_name: str = "sumo"
) : 
    """
    Instatiate the KIF importer with the configured
    options
    
    :param path: Configure where the ontology is found, if None, default to the system path
    :param docstring: Whether to add docstrings to generated classes and methods
    :param annotations: Whether to configure annotations for generated classes and methods
    :param lazy: Whether to enable lazy evaluation
    :param package_name: The label to apply to the "pseudo" package which will be created by the import
    """
    sys.meta_path.insert(0, KifFinder(
        path,
        docstring,
        annotations,
        lazy,
        package_name
    ))