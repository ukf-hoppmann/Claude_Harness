# Project Backlog

Active project work: open, in progress, or awaiting a project-owner decision.
Completed and rejected items are moved to `archive.md`; per-item notes and
specs live in `items/<ID>/`.

Format: Claude_Harness backlog format version 3. The rules are defined in
`docs/techdocs/interfaces.md` of the ToDo Viewer.

## Work items

- `EPIC-008` **Backlog über die API des ToDo-Viewers**
  - Uid: 6da1ed5f-d947-48b4-b198-8bd2e96ef709.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-09-28.
  - Area: Konfiguration.
  - Priority: Normal.
  - Dependencies: None.
  - Goal: Agenten pflegen Backlogs standardmäßig über die HTTP-API des
    ToDo-Viewers statt die Markdown-Dateien direkt zu schreiben; der direkte
    Dateizugriff bleibt als wählbarer Modus und als Rückfall erhalten. Das
    Backlog-Format in `format.md` ist verbindlich, der Viewer setzt es um.
  - Completion criteria: Alle Pflicht-Stories sind abgeschlossen; ein
    Projekt mit Standard-Config arbeitet über die API, ein Projekt mit
    `backend = "files"` wie bisher; ist der Server nicht erreichbar, weist
    der Agent darauf hin und fragt, wie er vorgehen soll.
  - Summary: Der Backlog wird künftig über den ToDo-Viewer gepflegt. Der
    Server prüft Format und Regeln und vergibt IDs; direkter Dateizugriff
    bleibt als Rückfall.

- `STORY-050` **Skills auf den MCP-Server des ToDo-Viewers umstellen**
  - Uid: 4846f8a8-2123-46a5-b63f-8fe463446f92.
  - Type: Story.
  - Parent: `EPIC-008`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-10-19.
  - Area: Entwicklung.
  - Priority: Normal.
  - Dependencies: `STORY-049`.
  - Goal: Claude arbeitet im API-Modus über die MCP-Tools des Viewers an
    Backlog, Notes und Weckern, sobald der MCP-Server im Viewer überarbeitet
    ist. Das Projekt gibt Claude dabei nicht selbst an: Ein PreToolUse-Hook
    des Harness setzt das eigene Projekt deterministisch ein und fragt bei
    einem fremden Projekt nach.
  - Completion criteria: Das Plugin bringt eine .mcp.json mit
    http://localhost:5411/mcp mit; ein PreToolUse-Hook setzt das eigene
    Projekt ein (aus Config und Hauptarbeitskopie) und fragt bei fremdem
    Projekt nach; der Session-Start meldet Projekt und Erreichbarkeit des
    Viewers; die Skills todo und notes beschreiben die Tools, die Helfer
    bleiben als Rückfall; Lese-Tools lassen sich über init/update in den
    Projekt-Settings freigeben; Lese-, Schreib- und Notizfluss sind über MCP
    gegen den laufenden Viewer geprüft.
  - Summary: Spätere Umstellung von den Helfer-Skripten auf die nativen
    MCP-Tools des Viewers. Sie wartet auf STORY-049 und auf den Umbau des
    MCP-Servers im ToDo-Viewer.

- `EPIC-012` **Backlog auf eigenem Branch, unabhängig vom Code-Branch**
  - Uid: 106c1b87-21a5-4db5-9694-91bc3bb6fd43.
  - Type: Epic.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Der Backlog liegt auf einem eigenen Branch `backlog`, der parallel zu
    den Code-Branches läuft und nie in sie gemergt wird. Lokal und in der Cloud
    ist er als Worktree `.backlog/` eingehängt, wird automatisch committet und
    gepusht und ist damit auf jedem Code-Branch derselbe, neueste Stand.
    Details: Spec dieses Epics.
  - Completion criteria: 1. Ein Wechsel des Code-Branches (z. B. devAns →
    development) ändert die Dateien im Spiegel-Ordner des Viewers nicht.
    2. Lokal werden Backlog-Änderungen ohne Zutun committet und auf `backlog`
    gepusht (`push = "auto"`, Standard).
    3. Eine Cloud-Session arbeitet auf dem neuesten `origin/backlog` und merged
    ihre Backlog-Änderungen automatisch auf `backlog`.
    4. Ein Projekt lässt sich mit dem Skript in `human-scripts/` umstellen, die
    Historie des Backlogs bleibt erhalten.
    5. Skills und technische Doku beschreiben den neuen Ablauf.
  - Summary: Abgeschlossene Tasks wurden nach einem Branch-Wechsel wieder
    offen, weil der Viewer den alten Dateistand übernahm. Der Backlog bekommt
    deshalb einen eigenen Branch, der auf jedem Code-Branch gleich und aktuell
    ist.

- `STORY-064` **Config `[backlog]` für den Backlog-Branch**
  - Uid: 25f2c54f-b7fe-40bc-a244-947b508db879.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Important.
  - Dependencies: None.
  - Goal: Die Projekt-Config kennt `[backlog]` mit `branch` (Standard
    `backlog`), `worktree` (Standard `.backlog`) und `push` (`auto` oder
    `manual`, Standard `auto`); `todo.path` darf in den Worktree zeigen.
  - Completion criteria: 1. harness_config.py liest und prüft `[backlog]`,
    Fehler werden mit Schlüssel und Wert gemeldet.
    2. Ohne `[backlog]` verhält sich der Harness wie bisher.
    3. Template, `docs/techdocs/configuration.md` und Tests sind angepasst.

- `STORY-065` **Backlog-Worktree lokal: anlegen, aktualisieren, automatisch committen und pushen**
  - Uid: 873ee4d5-351a-4772-b74b-eff0fc566a1a.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Important.
  - Dependencies: `STORY-064`.
  - Goal: Lokal hängt der Harness den Branch `backlog` als Worktree ein, holt
    beim Session-Start den neuesten Stand und committet und pusht die Dateien,
    die der Viewer schreibt, automatisch auf `backlog`.
  - Completion criteria: 1. Fehlt der Worktree, legt der Session-Start ihn an;
    sonst `git pull --ff-only`, bei auseinandergelaufenen Ständen eine
    Meldung statt eines automatischen Merges.
    2. Änderungen im Worktree werden mit `Backlog: …` committet und bei
    `push = "auto"` gepusht; ein abgelehnter Push wird per fetch und merge
    nachgezogen und erneut versucht, ein Textkonflikt hält an und wird gemeldet.
    3. Ein Wechsel des Code-Branches lässt den Worktree unverändert (Test).
    4. Die Regel „Die KI pusht nie“ hat eine dokumentierte Ausnahme nur für
    den Backlog-Branch.

- `STORY-066` **Backlog-Branch in Cloud-Sessions: einhängen und automatisch mergen**
  - Uid: 31ccef3b-5f4b-45ac-acc5-65a84181ef61.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Important.
  - Dependencies: `STORY-064`.
  - Goal: Eine Cloud-Session holt beim Start `origin/backlog`, hängt ihn als
    Worktree ein, arbeitet dort im Backend `files` und merged ihre
    Backlog-Änderungen automatisch auf `backlog` und pusht sie, getrennt vom
    Code-Branch `claude/…`.
  - Completion criteria: 1. Der Session-Start der Cloud-Kopie (bei
    cloud_sync.py) legt `.backlog/` aus `origin/backlog` an.
    2. Backlog-Änderungen werden committet, mit `origin/backlog` gemergt und
    auf `backlog` gepusht; bei abgelehntem Push fetch, merge, erneuter
    Versuch; ein Textkonflikt hält an und wird dem Owner gemeldet.
    3. Platzhalter- und Uid-Regeln bleiben unverändert.
    4. Die Prüfung im Backend `files` und `cloud_export.py` arbeiten mit dem
    neuen Pfad.

- `STORY-067` **Umstellungsskript in human-scripts**
  - Uid: b5bcb69a-ed7d-443e-8aa4-0345d75e094a.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Important.
  - Dependencies: `STORY-064`.
  - Goal: Ein Skript in `human-scripts/`, das der Owner selbst ausführt,
    stellt ein Projekt auf den Backlog-Branch um.
  - Completion criteria: 1. Erzeugt `backlog` per `git subtree split` aus dem
    bisherigen Backlog-Ordner, mit Historie.
    2. Entfernt den alten Ordner auf den angegebenen Code-Branches, trägt
    `.backlog/` in `.gitignore` ein und setzt `[backlog]` in der Config.
    3. Zeigt vor jedem schreibenden Schritt, was passiert (Probelauf als
    Standard), und druckt Push-Befehle statt selbst zu pushen.
    4. Nennt am Ende die Schritte im Viewer (Spiegel-Ordner neu melden).

- `STORY-068` **Skills und Doku auf den Backlog-Branch umstellen**
  - Uid: 221ac071-d357-4c22-a0f0-4d69fb3914d0.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: Yes.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Normal.
  - Dependencies: `STORY-065`, `STORY-066`.
  - Goal: Skills und technische Doku beschreiben den Ablauf mit dem
    Backlog-Branch.
  - Completion criteria: 1. `todo/SKILL.md` (Committen), `sync-flow.md` und
    der worktree-Skill (Backlog nicht mehr im Merge) sind angepasst.
    2. `docs/techdocs` beschreibt Aufbau, Config und Umstellung.

- `STORY-069` **Daily-Reports auf den Backlog-Branch verlegen**
  - Uid: f420d5f7-e186-4386-8894-a7c5c08c4a9a.
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: No.
  - Status: Open.
  - Created: 2026-12-04.
  - Priority: Prospective.
  - Dependencies: `STORY-068`.
  - Goal: Die Daily-Reports liegen als `.backlog/daily/` im selben Branch,
    weil sie wie der Backlog die Arbeit beschreiben und nicht einen Code-Stand.
  - Completion criteria: 1. `daily.path` darf in den Worktree zeigen.
    2. Das Umstellungsskript kann die Daily-Reports mit umziehen.

- `NEW-eintrag-dateien` **Prüfen: eine Datei pro Backlog-Eintrag statt TODO.md/archive.md**
  - Type: Story.
  - Parent: `EPIC-012`.
  - Required for parent: No.
  - Status: Open.
  - Priority: Normal.
  - Dependencies: `STORY-066`.
  - Goal: Anhand der Erfahrungen mit dem automatischen Mergen auf `backlog`
    entscheiden, ob jeder Eintrag eine eigene Datei bekommt und `TODO.md`/
    `archive.md` nur noch eine erzeugte Übersicht sind, damit parallele
    Sessions sich beim Mergen seltener in die Quere kommen.
  - Completion criteria: 1. Es ist belegt, wie oft und wo beim automatischen
    Mergen auf `backlog` Konflikte in `TODO.md`/`archive.md` auftreten.
    2. Der Projektverantwortliche hat entschieden, ob umgebaut wird.
    3. Falls ja: Eine Spec für Format-Version 4 liegt vor, mit genau einer
    Quelle pro Eintrag, einer nur per Skript erzeugten Übersicht, der
    Migration und den nötigen Änderungen am ToDo-Viewer.
  - Summary: Statt zweier großer Dateien könnte jeder Eintrag eine eigene
    Datei bekommen. Wegen der Dateigröße lohnt das nicht; es lohnt sich nur,
    wenn beim Mergen des Backlog-Branches echte Konflikte auftreten. Das wird
    nach STORY-066 geprüft.
