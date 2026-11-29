"""A dolgozat kiértékelési fejezetének eszközei (M4).

- scenarios: a hat mesterséges beteg-forgatókönyv (tiszta adat, adatbázis nélkül);
- baseline: az egyszerű küszöbfigyelés (alapvonal), tiszta függvény;
- simulate: a forgatókönyvek lejátszása a valódi szolgáltatásokon, szimulált idővel;
- run_scenarios: az összevetés futtatása (uv run python -m evaluation.run_scenarios);
- perf: a teljesítménymérés (uv run python -m evaluation.perf);
- report: az EREDMENYEK.md összeállítása a nyers eredményekből.

Demonstrációs rendszer, kizárólag mesterséges adat; nem orvostechnikai eszköz,
a forgatókönyvek nem klinikai validálás.
"""
