# SUMOPy

SUMOPy is a python3 package which enables the use of SUMO ontology (expressed using SUO-KIF) to be utilized as native Python classes using the normal python importlib syntax.

## Installation

To install this module, clone it and use pip to install it

```sh
git clone https://github.com/theo-kim/sumopy
pip install sumopy
```

## A Note about type checking

Since this module overrides import behavior, it may create some false errors with type checking tools like MyPy and Pylance. Specifically, importing from the `sumo` pseudo-module leads to an error as the `sumo` module actually does not exist.

To get past this and make the type checking work nromally, you can create a pretend module in your project directory called.

1. Create a folder called `sumo`
2. Create a type stub file: `__init__.pyi`. This willl cover all symbols found in `Merge.kif`
3. Include the following code to silence submodule import errors:

```python
def __getattr__(name: str) -> Any: ...
```

An example of this pattern is included in this repository under the `sumo` folder. 

4. If you plan on using additional sub-ontologies (i.e. `Cars.kif`, `Anatomy.kif`, etc.), you will have to create additional `.pyi` files for each sub-ontology which you plan on importing. 

**Note** you can customize the name of the pseudo-module using the import configuration options to something other than the default `sumo` module name. In that case, the above instructions still work, just modify the directory name to match the custom pseudo-module name configured for the importer.

### Shortcut!

So, you are lazy and don't want to make each typing sub-file individually? If you import `sumopy.typing` it will automatically generate those type stubs for you based on your imports. 

If you wrap it in a check for `TYPE_CHECKING` it will only generate these files when being run by a static type checker.

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING :
    import sumopy.typing
```

## Example

Using SUMOPy is as easy as importing the base package, then importing any `.kif` file using the normal python import statement. You don't even need to have the SUMO ontology downloaded, the library will retrieve the most recent SUMO ontology is none exists in the current directory (all this behavior can be modified later)

```python
# import the base package, this does a lot of things to include adding the kif
#  import functionality as well as figuring out if your system path includes the ontology
#  then exposing very basic types
import sumopy

# import the file Food.kif. Any dependent kif files will also be imported
import sumo.Merge as Merge
import sumo.Food as Food 

# Use the classes provided in the ontology like they are Python classes
#   this is roughly equivalent to the SUO-KIF statement `instance Aeropress myAeropress` 
myAeropress = Food.Aeropress()

# You can even create new classes which implement existing objects defined in the ontolgoy
class MrCoffee(Food.PotOrPan) : # equivalent to `subclass MrCoffee PotOrPan
    """Docstrings are equivalent to the SUO-KIF pattern `documentation MrCoffee "docstring"`"""

myMrCoffee = MrCoffee() 

print(myMrCoffee.purpose)
```

## Configuring sumopy import behavior

This sample demonstrates how to configure the import behavior of the `sumopy` module.

To use the default behavior, simply import the default submodule

```python
import sumopy.default

import sumo.Merge
```

To specify the configuration of the module import plugin (i.e. still retain the functionality
introduced which allows for `import sumo...`), simply import the config submodule.

```python
import sumopy.config

sumopy.config.Configure(
    path="/path/to/sumo/ontology", # specify a path to the sumo ontology
    docstring=False, # do not add docstrings to generated classes
    annotations=False, # do not add annotations to generated class methods
    #  other configuration options
)

import sumo.Merge
```

To utilize the sumopy module WITHOUT introducing the automatic `import` behavior, simply import the 
importer submodule and call the Import method (and make sure to capture the result)

```python
import sumopy.importer

Merge = sumopy.importer.Import("Merge.kif") # this is the equivalent of `import sumo.Merge`
```

## General approach

The interpretation process consists of a **parsing** stage, followed by an **interpretation** phase.

During parsing, the referenced KIF file is searched for (and downloaded to the running system if not explicitly
prohibitted during the configuration of the importer) and parsed according to the syntax and semantics of SUO-KIF
abstract syntax tree (AST) and specific keywords that are defined external to the knowledge base (i.e. arithmatic
and boolean operations, `true`/`false` constants, `instance`, `exists`, etc) are tokenized into their respective
token constants. It is also during this parsing stage that any crossreferenced knowledge bases are referenced,
parsed and added to the AST, such that the AST contains all symbols necessary to fully define a concept from the 
imported knowledge base. A full description of SUO-KIF is found in (Pease, 2004), whereas a full specification for 
KIF is found in (Niles & Pease, 2001).

Following the creation of the AST, all symbols are scanned and coallated such that a symbol table can be constructed.
As SUO-KIF does not require explicit initialization of symbols as in most programming languages (think needing to 
explcitly declare `int i = 0` in C or `i = 0` in python, before being able to utilize `i` in an expression), this 
symbol table is required to cross reference uses and later construct the classes with their appropriate methods and
attributes. If lazy evaluation is enabled (by default it is enabled), these symbols are then converted to dummy classes
which will only resolve to actual class implementations when first referenced by the calling code -- this is done to 
improve performance as the memory cost of holding the symbol table (a dictionary) is minimal compared to the memory and
computational overhead of converting each symbol (numbered at 10^6) into a class and holding that in memory in the 
event it is ever referenced by the code. This behavior can be configured off in the importer configuration so that 
all the symbols are evaluated to python classes upon import (this is the recommended behvior in applications which 
expect high memory usage and a single, computational heavy initialization function such as an application server
or game).

Converting SUO-KIF axioms and terms into execuation python classes is challenging and is described further in 
subsequent sections. A *very* rudamentary overview of the process is described here.

### SUO-KIF includes **functions**, **relations**, **classes**, and **instances**

#### Classes

Classes are straightforward in their implementation in python - they are converted to pythonic classes. For example:

```lisp
; From Hotel.kif
; This indicates that the class HotelBuilding is a subclass of 
;  ResidentialBuilding. From this, we can infer that
;  HotelBuilding and ResidentialBuilding are classes
(subclass HotelBuilding ResidentialBuilding)
(documentation HotelBuilding EnglishLanguage "A &%ResidentialBuilding which provides 
temporary accommodations to guests in exchange for money.")
(termFormat EnglishLanguage HotelBuilding "hotel")

; In the next axiom, it is stated that if an entity is 
;  a HotelBuilding, there exists another entity which is a 
;  properPart of said entity and is an instance of the class
;  HotelRoom, another class
(=> 
  (instance ?HOTEL HotelBuilding)
  (exists (?ROOM)
    (and
      (instance ?ROOM HotelRoom)
      (properPart ?ROOM ?HOTEL))))   
```

This would roughly equate to the following python code:
```python
class HotelBuilding(ResidentialBuilding) :
    """A &%ResidentialBuilding which provides temporary
    accommodations to guests in exchange for money."""
    def __init__(self, properPart: Set[HotelRoom]) :
        assert all([ isinstance(p, HotelRoom) for p in properPart ])
        self.properPart

    @classmethod
    def termFormat(cls, language: HumanLanguage) :
        assert isinstance(language, HumanLanguage) 
        return SymbolicString("hotel")
```

Note that the `documentation` relation is converted to the python docstring, and any relation on the class itself is converted to a class method.

One main limitation of converting SUMO to python is properly handling the procedural nature of python with the non-temporal nature of SUMO. That is, SUMO describes facts that may not be able to be true at all times during execution given the step-by-step nature of python. For example, in the above code segment, the relation `properPart` asserts that the relation exists on both the `HotelRoom` and `HotelBuilding`, and is only true if the relation holds for both entities. This relation is expressed using an instance method on both classes `HotelBuilding` and `HotelRoom`. However, the relation is not satisfied for `HotelRoom` when it is intatiated until it is assigned to a `HotelBuilding` when it is instatiated. Therefore, at some point during the execution of a program, a `HotelRoom` will exist that is not `properPart` of a `HotelBuilding`, which breaks the provided ontology. 