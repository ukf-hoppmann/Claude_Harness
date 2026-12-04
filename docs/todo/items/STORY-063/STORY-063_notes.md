# STORY-063 — Mindmap nach Arbeitszusammenhang ordnen und feiner gliedern

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-03 bestätigt; Abnahmefall ezf-ui nicht in der Sitzung geprüft (2026-12-03)
- Next step: keiner; enthalten in v0.15.1 (2026-12-04)
- Open: keine (2026-12-03)
- Decided: Mindmap gliedert nach Arbeitszusammenhang, nicht nach Epic; Items werden direkt zugeordnet statt über das Epic geerbt (2026-12-03)
- Decided: Ablauf „Mindmap ordnen“ auf Anfrage, Vorschlag vorher/nachher, ein Ja, dann Ausführung (2026-12-03)
- Decided: Unterknoten ohne Frage; Hauptäste, Umbenennen, Verschieben nur nach Ja; Löschen, Markieren, andere Maps nur auf ausdrücklichen Wunsch (2026-12-03)
- Decided: Eingaben der neuen Viewer-Tools stehen nicht in `api.md`, Verweis auf `tools/list` (2026-12-03)
- Decided: Kein eigenes Release; die Änderung läuft im nächsten Release mit, das wurde v0.15.1 (2026-12-04)
- References: `plugin/skills/todo/SKILL.md` (Topic tree), `api.md` (Tool-Tabelle), Test `test_todo_skill_topic_tree.py`; Vorgänger `STORY-061` (2026-12-03)

State confirmed after entry 2026-12-04 — Korrektur: Release v0.15.1, nicht 0.15.0 (7ec016063c19)

## 2026-12-03 — Mindmap gruppiert nach Arbeitszusammenhang

### Discussed

- Problem: Die Mindmap von ezf-ui wiederholt nur die Epics; fast alle Items hängen „geerbt“ am Knoten ihres Epics. Zusammengehörende Arbeit liegt so weit auseinander, z. B. `STORY-026` (EPIC-004) und `STORY-027` (EPIC-005).
- Optionen: (1) Unterknoten vorschlagen, wenn ein Knoten viele Items hat; (2) Ablauf „Mindmap ordnen“ auf Anfrage; (3) mehr Freiheit beim Anlegen von Knoten. Option 1 verworfen: Viele Items an einem Knoten heißen nicht, dass sie nicht zusammenpassen.
- Der Viewer bietet alle nötigen Tools (update, move, unassign, get_item_node, Maps, Löschen/Wiederherstellen); `format.md` kann Verschieben und Zuordnen im Dateimodus schon (Regeln 3 und 5). Es fehlten nur die Regeln im Skill.

### Decided

- Optionen 2 und 3 umsetzen; Gruppierung nach Abhängigkeiten, gleichem Feature über Epics und gemeinsamer Infrastruktur; mindestens 2 Items je Unterknoten, höchstens 4 Ebenen.
- Grenze: Unterknoten unter bestehenden Knoten ohne Frage (danach melden); neue Hauptäste, Umbenennen, Verschieben nur nach Ja oder in einem bestätigten Vorschlag; Löschen, Markieren, Entfernen der Zuordnung, andere Maps nur auf ausdrücklichen Wunsch. Owner hat die Grenze bestätigt.
- Abnahmefall: ezf-ui, Selenium als Unterknoten von „Frontend-Grundlage“, `STORY-026` und `STORY-027` am selben Knoten.

### Open

- keine

## 2026-12-03 — Release

### Discussed

- Es gibt noch keinen Release-Tag; 0.15.0 wartet auf die Bestätigung von `STORY-061`. Optionen: im 0.15.0 mitlaufen oder eigenes 0.15.1.

### Decided

- Im 0.15.0 mitlaufen (Entscheidung des Owners); die Version bleibt unverändert.

## 2026-12-04 — Korrektur: Release v0.15.1, nicht 0.15.0

### Discussed

- Am 2026-12-03 galt 0.15.0 als noch nicht getaggt (die Cloud-Kopie kannte keine Tags, `semver.py status` meldete „kein Tag“). Tatsächlich war `v0.15.0` seit 2026-11-24 getaggt; die Mindmap-Regeln (33ca513) kamen danach und stecken erst in `v0.15.1` (dd6f873, 2026-12-03).

### Decided

- Entscheidung „im nächsten Release mitlaufen“ bleibt; die Release-Angabe in Summary, Resolution und Notes ist auf v0.15.1 berichtigt. Der frühere Eintrag vom 2026-12-03 bleibt als Verlauf stehen.
