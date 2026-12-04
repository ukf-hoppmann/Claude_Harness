# NEW-backlog-branch — Backlog auf eigenem Branch, unabhängig vom Code-Branch

## State

- Goal/Status: Backlog auf eigenem Branch `backlog`, als Worktree `.backlog/` eingehängt; Entwurf steht, Stories angelegt, nichts umgesetzt (2026-12-04)
- Next step: NEW-backlog-config umsetzen; vorher die offenen Punkte klären (2026-12-04)
- Open:
  - Auslöser für Commit/Push lokal: Stop-Hook und Session-Start (Empfehlung) oder der Viewer selbst (2026-12-04)
  - Ob Backlog-Änderungen eines abgelehnten Cloud-PRs zurückgenommen werden müssen (2026-12-04)
  - Schutz im Viewer (Auto-Sync nur auf festgelegtem Branch) im Viewer-Projekt anlegen (2026-12-04)
  - Test-Branches `harness-pushtest-backlog` und `claude/brave-mendel-apbd3u--backlog` auf GitHub löschen (Owner) (2026-12-04)
- Decided:
  - Eigener Branch `backlog` statt Worktree-Disziplin oder Submodul (2026-12-04)
  - Worktree unter `.backlog/`, nicht an `docs/todo` (2026-12-04)
  - Backlog wird automatisch gepusht, `push = "auto"` ist Standard (2026-12-04)
  - Cloud merged Backlog-Änderungen automatisch direkt auf `backlog` (2026-12-04)
  - Umstellung als Skript in `human-scripts/`, vom Owner ausgeführt (2026-12-04)
  - Daily-Reports später, als optionale Story (2026-12-04)
  - techdocs und development bleiben auf den Code-Branches (2026-12-04)
- References: NEW-backlog-branch_spec.md; NEW-backlog-config, NEW-backlog-local, NEW-backlog-cloud, NEW-backlog-migration, NEW-backlog-docs, NEW-daily-backlog-branch; plugin/skills/todo/sync-flow.md

State confirmed after entry 2026-12-04 — Ausarbeitung und Entscheidungen des Owners (5ac60663d893)

## 2026-12-04 — Anlass und Lösungsweg

### Discussed

- Anlass: In ezf-ui Wechsel von devAns (neu) auf development (deutlich älter). Die Backlog-Dateien fielen auf den alten Stand zurück, der Viewer übernahm sie per Auto-Sync, abgeschlossene Tasks waren wieder offen.
- Ursache: Der Viewer kann eine Dateiänderung durch `git checkout` nicht von einer echten Änderung unterscheiden.
- Varianten:
  - 1: Andere Branches nur in eigenen Worktrees bearbeiten. Kein Code, aber reine Disziplin; ein Checkout im Haupt-Checkout löst das Problem wieder aus.
  - 2: Backlog auf eigenem Branch, als Worktree eingehängt. Immer aktuell, voll versioniert; Preis: Backlog-Commit getrennt vom Code-Commit, Cloud-Ablauf muss neu.
  - 3: Schutz im Viewer: Auto-Sync nur, wenn der Spiegel-Ordner auf einem festgelegten Branch steht. Klein, fängt den Fall ab, gehört ins Viewer-Projekt.
  - Git-Submodul verworfen: hält pro Code-Branch einen festen Commit, das Problem bleibt.
- Empfehlung: 1 sofort, 3 kurzfristig im Viewer, 2 als Epic.
- Ausweitung: todo und daily beschreiben die Arbeit und passen auf den Branch; techdocs und development beschreiben den Code des Branches und bleiben dort.

### Decided

- Variante 2 wird ausgearbeitet und als Epic angelegt.
- techdocs und development bleiben auf den Code-Branches.

### Open

- Ausarbeitung, besonders des Cloud-Teils.

## 2026-12-04 — Ausarbeitung und Entscheidungen des Owners

### Discussed

- Pfad des Worktrees: an `docs/todo` riskant, weil Git ignorierte Dateien beim Checkout überschreibt und alte Branches `docs/todo` noch enthalten. Ein neuer Pfad `.backlog/` vermeidet das; alte Branches behalten eine tote Kopie.
- Push: Commits im Worktree landen von selbst auf `backlog`, gepusht wird nicht von selbst. Heute gilt „Die KI pusht nie“.
- Cloud: Vorschlag war ein Begleitbranch `claude/<session>--backlog`, der lokal importiert wird; Fallback eine Patch-Datei auf dem Code-Branch, falls der Proxy nur einen Branch erlaubt.
- Push-Test in der Cloud (mit Freigabe des Owners): Anlegen von `claude/brave-mendel-apbd3u--backlog` und `harness-pushtest-backlog` angenommen, Fast-Forward-Update eines bestehenden Branches außerhalb `claude/…` angenommen. Löschen von Remote-Branches blockiert: `git push --delete` bricht mit „remote end hung up“ ab, die GitHub-API antwortet 403. Die zwei Test-Branches bleiben stehen.

### Decided

- Der Backlog wird automatisch gepusht; `push = "auto"` ist Standard.
- In der Cloud werden Backlog-Änderungen automatisch auf `backlog` gemergt und gepusht. Der Begleitbranch und der Patch-Fallback entfallen; der Push-Test zeigt, dass das technisch geht.
- Die Umstellung liegt als Skript in `human-scripts/`; der Owner führt sie aus.
- Daily-Reports kommen später (optionale Story).
- Backlog-Einträge anlegen: Epic mit Stories für Config, lokal, Cloud, Umstellung, Doku, Daily.
- Neues Epic statt EPIC-010 wieder zu öffnen: EPIC-010 betrifft die Nutzung über claude.ai, nicht die Unabhängigkeit vom Code-Branch.

### Open

- Auslöser für Commit/Push lokal: Stop-Hook und Session-Start (Empfehlung) oder der Viewer.
- Müssen Backlog-Änderungen eines abgelehnten Cloud-PRs zurückgenommen werden?
- Viewer-Schutz (Variante 3) im Viewer-Projekt anlegen.
- Test-Branches auf GitHub löschen (Owner; die Cloud-Session kann es nicht).
