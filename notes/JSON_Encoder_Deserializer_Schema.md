# JSON Encoder/Deserializer with Per-Field Import/Export Overrides

This pattern uses a schema instead of a single giant `JSONEncoder.default()` chain.

Goals:
- Only serialize whitelisted attributes/properties.
- Allow each field to override export behavior separately.
- Allow each field to override import behavior separately.
- Keep mapping logic explicit and testable.

---

## Core Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Type, TypeVar
import json

T = TypeVar("T")

ExportFn = Callable[[Any, Any], Any]               # (obj, value) -> json-safe value
ImportFn = Callable[[Any, Dict[str, Any]], Any]    # (raw_value, full_json_dict) -> final value


@dataclass(frozen=True)
class FieldSpec:
    attr: str
    key: Optional[str] = None
    export: Optional[ExportFn] = None
    import_: Optional[ImportFn] = None
    required: bool = False
    default: Any = None

    def json_key(self) -> str:
        return self.key or self.attr


class Schema:
    def __init__(self, fields: list[FieldSpec]):
        self.fields = fields

    def to_json_dict(self, obj: Any) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for f in self.fields:
            value = getattr(obj, f.attr, f.default)

            if value is None and not f.required:
                continue

            out[f.json_key()] = f.export(obj, value) if f.export else value

        return out

    def from_json_dict(self, data: Dict[str, Any], cls: Type[T]) -> T:
        kwargs: Dict[str, Any] = {}

        for f in self.fields:
            key = f.json_key()

            if key not in data:
                if f.required:
                    raise ValueError(f"Missing required field: {key}")
                kwargs[f.attr] = f.default
                continue

            raw = data[key]
            kwargs[f.attr] = f.import_(raw, data) if f.import_ else raw

        # Constructor-based hydration. If your class does not support kwargs,
        # instantiate empty and setattr manually.
        return cls(**kwargs)


class RegistryCodec:
    """
    Optional wrapper when serializing multiple object types.
    Adds a __type__ discriminator to payloads.
    """

    def __init__(self):
        self._schemas: Dict[Type[Any], Schema] = {}
        self._name_to_cls: Dict[str, Type[Any]] = {}

    def register(self, cls: Type[Any], schema: Schema, type_name: Optional[str] = None):
        self._schemas[cls] = schema
        self._name_to_cls[type_name or cls.__name__] = cls

    def dumps(self, obj: Any, **json_kwargs) -> str:
        cls = type(obj)
        schema = self._schemas[cls]
        payload = schema.to_json_dict(obj)
        payload["__type__"] = cls.__name__
        return json.dumps(payload, **json_kwargs)

    def loads(self, text: str) -> Any:
        data = json.loads(text)
        type_name = data.pop("__type__", None)

        if not type_name:
            return data

        cls = self._name_to_cls[type_name]
        schema = self._schemas[cls]
        return schema.from_json_dict(data, cls)
```

---

## Example: Separate Overrides per Field

```python
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class ComicRecord:
    id: str
    title: str
    filepath: Path
    created_at: datetime
    tags: set[str]


comic_schema = Schema([
    FieldSpec("id", required=True),
    FieldSpec("title", required=True),

    # Different export/import logic for same field:
    FieldSpec(
        "filepath",
        export=lambda obj, v: str(v),
        import_=lambda raw, _: Path(raw),
        required=True,
    ),

    # Different JSON key + custom transforms:
    FieldSpec(
        "created_at",
        key="created",
        export=lambda obj, v: v.isoformat(),
        import_=lambda raw, _: datetime.fromisoformat(raw),
        required=True,
    ),

    # set <-> list transform:
    FieldSpec(
        "tags",
        export=lambda obj, v: sorted(v),
        import_=lambda raw, _: set(raw),
        default=set(),
    ),
])
```

---

## Typical Usage

```python
codec = RegistryCodec()
codec.register(ComicRecord, comic_schema)

record = ComicRecord(
    id="C123",
    title="Demo",
    filepath=Path("C:/Comics/demo.cbz"),
    created_at=datetime.now(),
    tags={"action", "fantasy"},
)

json_text = codec.dumps(record, ensure_ascii=False, indent=2)
loaded = codec.loads(json_text)
```

---

## Why This Is Better Than One Global `default()` Chain

- Whitelist first: only fields you declare are persisted.
- Per-field control: each attribute can have different import/export behavior.
- Explicit contracts: easier migration/versioning.
- Better tests: each field transform can be unit tested independently.

---

## Applying This to `DatabaseModules.py`

You can keep `ComicJSONEncoder` for broad compatibility, but use schema-based encode/decode for high-value objects (`ComicFile`, `Comic`, `Volume`, filter objects) where import and export need strict control.

A practical migration path:
1. Introduce schema classes in a new module.
2. Start with one object type (for example `ComicFile`).
3. Route root DB write/read through the schema for that type.
4. Expand to `Comic`, `Volume`, and filters.
5. Keep old fallback serialization only for legacy compatibility.
