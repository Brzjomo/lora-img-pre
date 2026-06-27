"""Config dataclass and JSON persistence."""

from dataclasses import dataclass, field
from pathlib import Path
import json

DEFAULT_CONFIG_PATH = Path.home() / ".imgre_config.json"


@dataclass
class Config:
    target_ratios: list = field(default_factory=lambda: [
        {"name": "16:9", "value": 16 / 9, "enabled": True},
        {"name": "4:3", "value": 4 / 3, "enabled": True},
        {"name": "1:1", "value": 1.0, "enabled": True},
        {"name": "3:2", "value": 3 / 2, "enabled": True},
        {"name": "21:9", "value": 21 / 9, "enabled": False},
    ])
    tolerance_pct: float = 2.0
    max_size: int = 1024
    output_format: str = "PNG"
    output_quality: int = 95
    pad_color: tuple = (0, 0, 0)
    pad_mode: str = "solid"
    pad_alignment: str = "center"
    output_dir: str = ""
    convert_unsupported: bool = True
    min_size: int = 16
    language: str = "zh"
    keep_subdirs: bool = True
    rename_sequential: bool = False

    def to_dict(self) -> dict:
        d = {}
        for k, v in self.__dataclass_fields__.items():
            val = getattr(self, k)
            if k == "pad_color":
                val = list(val)
            d[k] = val
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Config":
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in d.items() if k in valid_keys}
        if "pad_color" in filtered and isinstance(filtered["pad_color"], list):
            filtered["pad_color"] = tuple(filtered["pad_color"])
        return cls(**filtered)

    def save(self, path: str | Path = DEFAULT_CONFIG_PATH) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path = DEFAULT_CONFIG_PATH) -> "Config":
        path = Path(path)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls.from_dict(data)
        return cls()
