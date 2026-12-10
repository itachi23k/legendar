"""Persistência de pins e histórico recente por campo de texto."""

import json
from pathlib import Path

RECENT_LIMIT = 8


class PinsStore:
    """Mantém, por campo, uma lista de valores fixados (pins) e recentes.

    Estrutura em memória:
        {
            "servico": {"pinned": [...], "recent": [...]},
            "obra":    {"pinned": [...], "recent": [...]},
            "lado":    {"pinned": [...], "recent": [...]},
        }
    """

    def __init__(self, path: Path, fields: list[str], recent_limit: int = RECENT_LIMIT):
        self._path = Path(path)
        self._fields = list(fields)
        self._recent_limit = recent_limit
        self._data: dict[str, dict[str, list[str]]] = {
            f: {"pinned": [], "recent": []} for f in self._fields
        }
        self.load()

    # ------------------------------------------------------------------ IO

    def load(self) -> None:
        if not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        if not isinstance(raw, dict):
            return
        for field in self._fields:
            entry = raw.get(field, {}) or {}
            self._data[field] = {
                "pinned": [str(v) for v in entry.get("pinned", []) if str(v).strip()],
                "recent": [str(v) for v in entry.get("recent", []) if str(v).strip()],
            }

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {f: self._data[f] for f in self._fields}
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(self._path)  # escrita atômica

    # ------------------------------------------------------------ consulta

    def get_pinned(self, field: str) -> list[str]:
        return list(self._data.get(field, {}).get("pinned", []))

    def get_recent(self, field: str) -> list[str]:
        pinned = set(self._data.get(field, {}).get("pinned", []))
        return [v for v in self._data.get(field, {}).get("recent", []) if v not in pinned]

    # ------------------------------------------------------------ mutação

    def _ensure(self, field: str) -> None:
        if field not in self._data:
            self._data[field] = {"pinned": [], "recent": []}

    def add_pinned(self, field: str, value: str) -> None:
        value = value.strip()
        if not value:
            return
        self._ensure(field)
        pinned = self._data[field]["pinned"]
        if value in pinned:
            pinned.remove(value)
        pinned.insert(0, value)
        # remove duplicata da lista de recentes
        recent = self._data[field]["recent"]
        while value in recent:
            recent.remove(value)
        self.save()

    def remove_pinned(self, field: str, value: str) -> None:
        self._ensure(field)
        pinned = self._data[field]["pinned"]
        if value in pinned:
            pinned.remove(value)
            self.save()

    def record_usage(self, field: str, value: str) -> None:
        value = value.strip()
        if not value:
            return
        self._ensure(field)

        pinned = self._data[field]["pinned"]
        if value in pinned:                       # já é pin → sobe ao topo
            pinned.remove(value)
            pinned.insert(0, value)
            self.save()
            return

        recent = self._data[field]["recent"]
        while value in recent:
            recent.remove(value)
        recent.insert(0, value)
        del recent[self._recent_limit:]
        self.save()

    def clear_field(self, field: str) -> None:
        self._ensure(field)
        self._data[field] = {"pinned": [], "recent": []}
        self.save()