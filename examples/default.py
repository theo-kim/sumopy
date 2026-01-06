"""
This demonstrates the basic, default usage of the module
to import SUMO ontologies as executable Python code
"""
# Simply import the default sumopy importer, no additional
#  steps required
import sumopy.default

# Import some utilities for defining your own classes
import sumopy.utils as s

# Import classes from 
from sumo.sumo.Cars import (
    Automobile,
    Vehicle,
    MilesPerHour,
    MeasureFn,
    Pound,
    Inch
)

# You can create a subclass of a class 
class ToyotaPrius2012(Automobile) :
    """A 2012 Toyota Prius"""
    # Define default class relation instances
    @s.classrelation
    def personTransportCapability(cls) :
        return 5
    
    @s.classrelation
    def topSpeed(cls) :
        return MeasureFn(10, MilesPerHour)
    
    @s.classrelation
    def maximumPayloadCapacity(cls) :
        return MeasureFn(915, Pound)
    
    @s.classrelation
    def maximumPayloadHeightWidth(cls) :
        return (MeasureFn(20, Inch),
                MeasureFn(43.5, Inch))

# You can instastiate you new class
myClunker = ToyotaPrius2012()


# Now these functions work
assert issubclass(ToyotaPrius2012, Vehicle) # True
assert isinstance(myClunker, Automobile) # True
assert isinstance(myClunker, Vehicle) # True

# Additionally, we can not perform some inference
#  using relations
# assert 
