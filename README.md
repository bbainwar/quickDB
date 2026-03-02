# Minimal JSON Storage DB

A tiny file-based JSON database with a minimal query language.

## Files
- `minijsondb.py`: core engine
- `example.py`: sample usage
- `example.db.json`: created when running the example

## Query language
- `CREATE <collection>`
- `INSERT <collection> <json-object>`
- `SELECT <collection> [WHERE <field> <op> <value>]`
- `UPDATE <collection> SET <field> = <value> [WHERE <field> <op> <value>]`
- `DELETE <collection> [WHERE <field> <op> <value>]`

Supported `WHERE` operators: `=`, `!=`, `>`, `<`, `>=`, `<=`

## Run
```bash
python3 example.py
```

## Quick usage
```python
from minijsondb import MiniJSONDB

db = MiniJSONDB("db.json")
db.query("CREATE products")
db.query('INSERT products {"id": 1, "name": "Pen", "price": 2.5}')
rows = db.query("SELECT products WHERE price > 2")
print(rows)
```
