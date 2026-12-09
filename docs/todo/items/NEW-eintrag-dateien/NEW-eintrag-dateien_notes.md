# NEW-eintrag-dateien — Prüfen: eine Datei pro Backlog-Eintrag statt TODO.md/archive.md

## State

- Goal/Status: Story angelegt, Bewertung steht, nichts umgesetzt (2026-12-09)
- Next step: Nach STORY-066 die Merge-Konflikte im Backlog-Branch auswerten (2026-12-09)
- Open:
  - Ob umgebaut wird; abhängig von den realen Konflikten beim Mergen auf `backlog` (2026-12-09)
- Decided:
  - Kein Umbau wegen der Dateigröße allein (2026-12-09)
  - Wenn umgebaut wird: eine Quelle pro Eintrag, Übersicht nur per Skript erzeugt, Format-Version 4 gemeinsam mit dem Viewer (2026-12-09)
- References: EPIC-012, STORY-066; plugin/skills/todo/format.md

State confirmed after entry 2026-12-09 — Eine Datei pro Eintrag? (4cd7e055f2d0)

## 2026-12-09 — Eine Datei pro Eintrag?

### Discussed

- Frage des Projektverantwortlichen: Jeder Eintrag in eine eigene Datei, `TODO.md`
  und `archive.md` nur noch als schlanke Übersicht, damit die Dateien kleiner
  und besser handhabbar sind.
- Größe: `TODO.md` hat rund 190 Zeilen (~9 KB), unkritisch. `archive.md` hat
  ~112 KB, wird aber nie ganz gelesen; `backlog.py --index` und `--show`
  liefern Übersicht und Einzeleinträge. Notizen und Specs liegen schon pro
  Eintrag in `items/<ID>/`. Im Modus `api` liest die AI die Dateien gar nicht.
- Nachteil einer von Hand gepflegten Übersicht: Titel und Status stehen doppelt
  und laufen auseinander.
- Kosten: Format-Version 4, Anpassung des ToDo-Viewers (Markdown-Spiegel),
  `format.md`, `backlog.py`, `check_backlog.py`, Tests, Migration.
- Echter Vorteil: Im Modus `files` (Cloud) und beim automatischen Mergen auf
  `backlog` (EPIC-012) erzeugen zwei große gemeinsame Dateien Merge-Konflikte;
  Archivieren verschiebt Blöcke zwischen Dateien. Mit einer Datei pro Eintrag
  berühren Sessions nur ihre eigenen Dateien; `git log` zeigt die Historie
  eines Eintrags.

### Decided

- Kein Umbau wegen der Dateigröße; die Frage wird als Story unter EPIC-012
  geprüft, sobald das automatische Mergen (STORY-066) Erfahrungen liefert.
- Falls umgebaut wird: eine Datei pro Eintrag als einzige Quelle, `TODO.md`/
  `archive.md` nur erzeugt oder ganz durch `--index` ersetzt, als
  Format-Version 4 zusammen mit dem Viewer.

### Open

- Ob umgebaut wird.
