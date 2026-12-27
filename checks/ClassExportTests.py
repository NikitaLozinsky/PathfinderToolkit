"""Check portable profiles against both local snapshots without changing either."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from class_export import export

with TemporaryDirectory() as directory:
    root = Path(directory)
    requests = [("KM", "FighterClass"), ("WOTR", "FighterClass"), ("WOTR", "BarbarianClass")]
    first, second = root / "first", root / "second"
    assert export(requests, first) == export(reversed(requests), second) == 3
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {p.name: p.read_bytes() for p in second.iterdir()}
    toc = (first / "README.md").read_text(encoding="utf8")
    assert "KM · FighterClass" in toc and "WOTR · FighterClass" in toc
    assert len(list(first.glob("*-48ac8db94d5de7645906c7d0ad3bcfbd.md"))) == 2
    links = 0
    for path in first.iterdir():
        body = path.read_text(encoding="utf8")
        assert not re.search(r"[A-Za-z]:[\\/]|\.zks|\.cs\b|file:|\x60{3}", body)
        if path.name != "README.md":
            assert "| 20 |" in body and "Ревизия" in body and "Пробелы" in body
        for link in re.findall(r"\]\(([^)]+)\)", body):
            assert Path(link).name == link and (first / link).is_file()
            links += 1
    assert links == 6
    try:
        export(requests, first)
    except FileExistsError:
        assert toc == (first / "README.md").read_text(encoding="utf8")
    else:
        raise AssertionError("Overwrote existing export")
    assert export([("KM", "UnknownClass.zks")], root / "empty") == 0
    empty = (root / "empty/README.md").read_text(encoding="utf8")
    assert "Нет доступных" in empty and ".zks" not in empty
    with patch("class_export.dossier", side_effect=OSError("private.zks / source.cs")):
        assert export(requests[:1], root / "partial") == 1
    partial = next((root / "partial").glob("KM-*.md")).read_text(encoding="utf8")
    assert "FighterFeatSelection" in partial and "недоступно" in partial
    assert "private" not in partial and "source.cs" not in partial
print("PASS: 3 profiles, 6 links, stable bytes, missing data and overwrite protection")
