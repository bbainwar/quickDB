import json
import os
from minijsondb import MiniJSONDB


if os.path.exists("example.db.json"):
    os.remove("example.db.json")

db = MiniJSONDB("example.db.json")


def run(q: str) -> None:
    result = db.query(q)
    print(f"> {q}")
    print(json.dumps(result, indent=2))


try:
    run("CREATE users")
except ValueError as e:
    print("> CREATE users")
    print(str(e))

run('INSERT users {"id": 1, "name": "Ava", "age": 24}')
run('INSERT users {"id": 2, "name": "Milo", "age": 31}')
run("SELECT users WHERE age >= 25")
run('UPDATE users SET age = 32 WHERE name = "Milo"')
run("DELETE users WHERE id = 1")
run("SELECT users")
