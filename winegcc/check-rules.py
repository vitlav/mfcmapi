import json
from pathlib import Path

empty = json.loads(Path("empty.json").read_bytes())
assert empty == dict(
    schemaVersion=1, scope="standard-rule metadata only", complete=True, rules=[]
)
partial = json.loads(Path("partial.json").read_bytes())
assert partial["complete"] is False and partial["tableStatus"] == "0x80004005"
assert len(partial["rules"]) == 2
for row in partial["rules"]:
    assert set(row) == {"id", "name", "provider", "sequence", "state"}
    assert row["name"]["value"] == '"\\\r\n\tЯ😀'
    assert row["name"]["decoded"] == "x\0y"
    assert row["name"]["property"] == "PR_RULE_NAME"
    assert row["name"]["tag"] == "0x6682001F"
    assert row["id"]["status"] == "0x00000001" and row["id"]["value"] == "123"
    assert (
        row["provider"]["value"] is None and row["provider"]["status"] == "0x8004010F"
    )
print("Rules JSON OK")
