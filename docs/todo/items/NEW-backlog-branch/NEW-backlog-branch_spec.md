# NEW-backlog-branch — Backlog auf eigenem Branch, unabhängig vom Code-Branch

## Problem

Der ToDo-Viewer spiegelt seine Datenbank in den Backlog-Ordner des
Haupt-Checkouts und übernimmt mit Auto-Sync jede Dateiänderung, die zwei
Prüfungen lang gleich bleibt. Ein `git checkout` auf einen älteren
Code-Branch legt alte Backlog-Dateien in den Ordner; der Viewer übernimmt sie
als echte Änderung, abgeschlossene Items sind wieder offen (Anlass: ezf-ui,
Wechsel von devAns auf development, 2026-12-04).

## Lösung

- Branch `backlog` mit eigener Historie (aus `git subtree split`), der parallel
  zu den Code-Branches läuft und nie in sie gemergt wird.
- Er ist als Git-Worktree in `.backlog/` im Projekt eingehängt; `.backlog/`
  steht in `.gitignore` der Code-Branches. Inhalt: `todo/` (später `daily/`).
- Bewusst ein neuer Pfad statt `docs/todo`: Git überschreibt ignorierte Dateien
  beim Checkout ohne Rückfrage. Ein alter Branch, der `docs/todo` noch enthält,
  könnte sonst in den Worktree schreiben. Mit `.backlog/` behalten alte
  Branches ihre veraltete `docs/todo`-Kopie, die niemand mehr liest.
- Der Viewer bekommt `.backlog/todo` als Spiegel-Ordner; sonst ändert sich für
  ihn nichts.

## Config

```toml
[backlog]
branch = "backlog"     # Standard
worktree = ".backlog"  # Standard, relativ zum Projekt-Root
push = "auto"          # "auto" (Standard) oder "manual"
```

`todo.path` zeigt in den Worktree. Ohne `[backlog]` bleibt alles wie bisher.

## Lokal

- Session-Start: Worktree fehlt → anlegen; sonst `git pull --ff-only`.
  Auseinandergelaufene Stände werden gemeldet, nicht automatisch gemergt.
- Commits im Worktree landen von selbst auf `backlog` (Message `Backlog: …`).
- `push = "auto"`: der Harness pusht `backlog` ohne Nachfrage. Abgelehnter
  Push → fetch, merge, erneuter Versuch; ein Textkonflikt hält an und wird
  gemeldet. Das ist eine dokumentierte Ausnahme von „Die KI pusht nie“, nur
  für den Backlog-Branch.
- Die Regel „Backlog-Änderung wird mit der Code-Änderung committet“ entfällt;
  die Verbindung zum Code entsteht über Item-IDs in Commit-Messages.

## Cloud

- Session-Start der Cloud-Kopie (neben `cloud_sync.py`): `git fetch origin
  backlog`, dann `git worktree add .backlog` auf einem lokalen `backlog`, der
  `origin/backlog` folgt. Backend wie heute `files`, Pfad `.backlog/todo`.
- Backlog-Änderungen werden automatisch committet, mit `origin/backlog`
  gemergt und direkt auf `backlog` gepusht, getrennt vom Code-Branch
  `claude/…`. Abgelehnter Push → fetch, merge, erneuter Versuch; Textkonflikt
  → anhalten, Owner informieren, nichts erzwingen.
- Platzhalter (`NEW-…`, `new-….md`) und Uid-Regeln bleiben; sie machen
  parallele Sessions sicher. Labels vergibt der Viewer beim nächsten Sync
  lokal, nachdem `backlog` gezogen wurde.
- Folge: Backlog-Änderungen einer Session sind sofort auf `backlog`, auch wenn
  ihr Code-PR später abgelehnt wird.
- Technisch geprüft (2026-12-04): Eine Cloud-Session kann Branches außerhalb
  von `claude/…` anlegen und per Fast-Forward aktualisieren. Remote-Branches
  löschen kann sie nicht (git push --delete bricht ab, die GitHub-API antwortet
  403).

## Umstellung

Skript in `human-scripts/`, vom Owner ausgeführt, Probelauf als Standard:
`git subtree split` → Branch `backlog` (mit Historie, Inhalt nach `todo/`),
alten Ordner auf den angegebenen Code-Branches entfernen, `.gitignore` und
`[backlog]` setzen, Push-Befehle ausgeben, Viewer-Schritte nennen.

## Nicht in diesem Epic

- `techdocs` und `development` bleiben auf den Code-Branches: Sie beschreiben
  den Code des jeweiligen Branches.
- Ein Schutz im Viewer (Auto-Sync nur, wenn der Spiegel-Ordner auf dem
  festgelegten Branch steht) gehört ins Viewer-Projekt.
