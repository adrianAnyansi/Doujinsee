# Generic Utility class
# Moving generic classes out of this project

from typing import Dict, TypeVar, Iterable, Tuple, Generic, Iterator

K = TypeVar('K')
V = TypeVar('V')

class BiMap(Generic[K,V]):
    "Bi Directional Hash Map with synced Dictionaries"

    def __init__(self, iter:Dict[K, V]=None):
        self.keyHash:Dict[K, V] = {}
        self.valueHash:Dict[V, K] = {}

        if iter:
            for k,v in iter.items():
                self.setKeyValue(k,v)

    def getFromKey(self, key:K) -> V:
        "Get Key from key hashmap"
        return self.keyHash.get(key)
    
    def getFromValue(self, value:V) -> K:
        "Get Value from value hashmap"
        return self.valueHash.get(value)

    def setKeyValue(self, key:K, value:V) -> None:
        "Set both key & value together"
        self.keyHash[key] = value
        self.valueHash[value] = key

    def keys(self) -> Iterator[K]:
        """
        Return the key iterator for the bi-map.
        NOTE: This will skip values if multiple values point to the same key
        """
        return self.keyHash.keys()
    