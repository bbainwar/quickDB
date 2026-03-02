import json
import os
import re
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class QueryResult:
    ok: bool
    action: str
    data: dict


class MiniJSONDB:
    def __init__(self, file_path: str = "db.json") -> None:
        self.file_path = os.path.abspath(file_path)
        self.state = {"collections": {}}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.file_path):
            self._save()
            return

        raw = open(self.file_path, "r", encoding="utf-8").read().strip()
        if not raw:
            self._save()
            return

        parsed = json.loads(raw)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("collections"), dict):
            raise ValueError("Invalid DB format: missing collections object")
        self.state = parsed

    def _save(self) -> None:
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=2)

    def _ensure_collection(self, name: str) -> list[dict]:
        collections = self.state["collections"]
        if name not in collections:
            raise ValueError(f"Collection does not exist: {name}")
        return collections[name]

    def _parse_value(self, raw: str) -> Any:
        value = raw.strip()

        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            return value[1:-1]

        if value == "true":
            return True
        if value == "false":
            return False
        if value == "null":
            return None

        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            return value

    def _parse_where(self, where_clause: str | None) -> Callable[[dict], bool]:
        if not where_clause:
            return lambda _doc: True

        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*(>=|<=|!=|=|>|<)\s*(.+)$", where_clause)
        if not m:
            raise ValueError(f"Invalid WHERE clause: {where_clause}")

        field, op, raw_value = m.groups()
        expected = self._parse_value(raw_value)

        def predicate(doc: dict) -> bool:
            actual = doc.get(field)
            if op == "=":
                return actual == expected
            if op == "!=":
                return actual != expected
            if op == ">":
                return actual > expected
            if op == "<":
                return actual < expected
            if op == ">=":
                return actual >= expected
            if op == "<=":
                return actual <= expected
            return False

        return predicate

    def _parse_set(self, set_clause: str) -> tuple[str, Any]:
        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.+)$", set_clause)
        if not m:
            raise ValueError(f"Invalid SET clause: {set_clause}")
        field, raw_value = m.groups()
        return field, self._parse_value(raw_value)

    def query(self, query_text: str) -> dict:
        q = re.sub(r"\s+", " ", query_text.strip())

        m = re.match(r"^CREATE\s+([a-zA-Z_][a-zA-Z0-9_]*)$", q, flags=re.IGNORECASE)
        if m:
            collection = m.group(1)
            if collection in self.state["collections"]:
                raise ValueError(f"Collection already exists: {collection}")
            self.state["collections"][collection] = []
            self._save()
            return {"ok": True, "action": "CREATE", "collection": collection}

        m = re.match(r"^INSERT\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+(.+)$", q, flags=re.IGNORECASE)
        if m:
            collection, payload = m.groups()
            docs = self._ensure_collection(collection)
            doc = json.loads(payload)
            if not isinstance(doc, dict):
                raise ValueError("INSERT payload must be a JSON object")
            docs.append(doc)
            self._save()
            return {"ok": True, "action": "INSERT", "inserted": 1}

        m = re.match(
            r"^SELECT\s+([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+WHERE\s+(.+))?$",
            q,
            flags=re.IGNORECASE,
        )
        if m:
            collection, where_clause = m.groups()
            docs = self._ensure_collection(collection)
            predicate = self._parse_where(where_clause)
            rows = [doc for doc in docs if predicate(doc)]
            return {"ok": True, "action": "SELECT", "count": len(rows), "rows": rows}

        m = re.match(
            r"^UPDATE\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+SET\s+(.+?)(?:\s+WHERE\s+(.+))?$",
            q,
            flags=re.IGNORECASE,
        )
        if m:
            collection, set_clause, where_clause = m.groups()
            docs = self._ensure_collection(collection)
            field, value = self._parse_set(set_clause)
            predicate = self._parse_where(where_clause)

            updated = 0
            for doc in docs:
                if predicate(doc):
                    doc[field] = value
                    updated += 1

            self._save()
            return {"ok": True, "action": "UPDATE", "updated": updated}

        m = re.match(
            r"^DELETE\s+([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+WHERE\s+(.+))?$",
            q,
            flags=re.IGNORECASE,
        )
        if m:
            collection, where_clause = m.groups()
            docs = self._ensure_collection(collection)
            predicate = self._parse_where(where_clause)

            kept = []
            deleted = 0
            for doc in docs:
                if predicate(doc):
                    deleted += 1
                else:
                    kept.append(doc)

            self.state["collections"][collection] = kept
            self._save()
            return {"ok": True, "action": "DELETE", "deleted": deleted}

        raise ValueError(f"Unknown query: {query_text}")
