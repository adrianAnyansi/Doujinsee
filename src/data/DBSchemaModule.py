# Implementing the JSON spec for Database objects
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from functools import partial
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Generic
import json

T = TypeVar("T")
# self should not be needed for export
ExportFn = Callable[[Any], Any]
ImportFn = Callable[[T, Dict[str, Any]], None]


@dataclass(frozen=True)
class DBField:
    """
    Contains a single Field to write to file
    """
    attr: str
    export: Optional[ExportFn] = None
    import_: Optional[ImportFn] = None
    required: bool = False
    isDBRef: bool = False
    default: Optional[Any] = None

    def __post_init__(self):
        "Handle default values"
        # if not self.import_:
        #     self.import_ = partial(defaultImport, self=self)

    def json_key(self) -> str:
        return self.attr 
    
    @staticmethod
    def DefaultDateExport(value_date:datetime|None) -> str:
        "Default export for date"
        return value_date.isoformat() if value_date else None
    
    @staticmethod
    def DefaultDateImport(self:T, value_date_iso:str) -> datetime:
        "Default import for date objects"
        return datetime.fromisoformat(value_date_iso)
    
    @staticmethod
    def DefaultInit(db_class:T, kwarg_dict:Dict[str, Any]) -> T:
        "Default init function which returns an instance of the object"
        return db_class(**kwarg_dict)

def defaultImport(self:DBField, inst:T, value:Any) -> None:
    "Default import sets the attribute to this value"
    setattr(inst, self.attr, value)

def DefaultExport(value:Any) -> Any:
    "Default export gets the repr of the object"
    return str(value) or value.__repr__()
    
@dataclass(frozen=True)
class DBRef:
    """
    Reference that DB_Manager needs to resolve before using BuildSchema
    """

    class Type(Enum):
        ComicFile = 0
        Comic = 1

    reference:str
    ref_type: "DBRef.Type"

class DBSchema(Generic[T]):
    """
    Contains the schema of a single DBClass
    """
    def __init__(self, fields: list[DBField], 
                 db_class:Type[T],
                 init_fn: Callable[[Dict[str,Any]], T]=None):
        self.fields = fields
        self.init_fn = init_fn
        self.db_class = db_class

    def to_json_dict(self, obj: T) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for f in self.fields:
            try:
                value = getattr(obj, f.attr)
            # If not required, capture the signal
            except AttributeError as ae:
                if f.required:
                    raise ae
            out[f.json_key()] = f.export(value) if f.export else value

        return out
    
    def from_json_dict(self, json:Dict[str, str]) -> T:
        "Return a class with all attributes created"

        # Check that no DBRef are contained here
        for ref_key in [key for key in self.fields if key.isDBRef]:
            if isinstance(json.get(ref_key.attr), DBRef):
                raise ValueError("DBRef was not dereferenced")

        # Mandatory, so raise KeyError if not found
        # kwarg_dict = {kwarg : json[kwarg]
        #                 for kwarg in self.init_fn}

        if self.init_fn:
            db_class_inst = self.init_fn(json)
        else:
            db_class_inst = self.db_class()

        # Set the remaining attributes
        for field in self.fields:
            json_value = json.get(field.attr, field.default)
            if json_value is not None:
                norm_value = field.import_(db_class_inst, json_value) if field.import_ else json_value
            elif not field.required:
                continue
            else:
                raise ValueError(f"Missing required field {field.attr}")
            setattr(db_class_inst, field.attr, norm_value)
        
        return db_class_inst

class DBClass():
    """
    Super class that contains a schema 
    """

    SCHEMA:DBSchema = None
    
    def schema_dump(self):
        if not self.SCHEMA:
            raise NotImplementedError(f"Schema not implemented for DBClass {type(self)}")
        return self.SCHEMA(self)

# build props right now
# The Build function tends to init, then set attributes
# So I should set an init function with kwargs that goes into init, 
# then set all other attributes
# ComicFile -> Build -> Create(filepath) <- set byte_size, animated
# Comic -> Build