#!/usr/bin/env python3
"""Bringt ein Projekt auf den Stand dieses Claude_Harness-Checkouts, ohne KI.

Das Skript ist ein Wrapper: Es fuehrt dieselben Schritte aus wie der Skill
`/claude-harness:update` und ruft dafuer nur die vorhandenen Skripte in
`plugin/scripts/` auf (config_update.py, cloud_export.py, backlog_api.py,
backlog.py). Der Skill fragt, wo eine KI fragen soll; dieses Skript fragt
im Terminal. Es nimmt immer den Checkout, in dem es liegt, nie den
Plugin-Cache von Claude Code: ein veralteter Cache kann die Cloud-Kopie
also nicht zurueckstufen.

Aufruf (aus dem Zielprojekt heraus, egal aus welchem Unterordner):

    python3 /pfad/zu/Claude_Harness/human-scripts/harness_update.py

Das Projekt wird am aktuellen Verzeichnis erkannt (`git rev-parse
--show-toplevel`); alternativ den Projektordner als Argument angeben.

Optionen:
  PROJEKT          Projektordner (Standard: Git-Root des aktuellen Ordners)
  --subproject N   ein registriertes Teilprojekt (Name aus [projects]) statt
                   des Root-Projekts; ein Aufruf aendert nie mehr als ein
                   Projekt
  --dry-run        nur zeigen, was geschehen wuerde; schreibt nie
  --yes            alle Bestaetigungen mit ja und alle Entscheidungen mit der
                   Vorgabe beantworten (siehe Tabelle); fragt nie
  --set KEY=WERT   eine Entscheidung vorab beantworten (wiederholbar)
  --no-cloud       Schritt 6 (Cloud-Kopie) ueberspringen
  --color MODUS    auto (Standard), always oder never

Ablauf (jeder Schritt druckt seine Nummer):
  1. Ziel und Plugin-Stand zeigen.
  2. Schema-Version der Config pruefen. Abweichung: Abbruch, nichts
     geaendert (Migrationen und fremde Versionen braucht die KI).
  3. Config aus der Vorlage ergaenzen (config_update.py): Entscheidungen
     einholen, Diff zeigen, nach Bestaetigung schreiben.
  4. Backlog pruefen: Backend api -> Gesundheitscheck des ToDo-Viewers,
     Backend files -> Pruefung von TODO.md. Nur Bericht, keine Rueckfrage.
  5. Hinweise an die KI fuer das, was das Skript nicht kann.
  6. Cloud-Kopie (nur Root-Projekt): Status, Vorschau, nach Bestaetigung
     schreiben oder entfernen. Eine Kopie mit hoeherer Version als das Plugin
     wird nie angeruehrt.
  7. Zusammenfassung: was geschrieben wurde, was zu committen ist.

Wo das Skript fragt (und sonst nie):

  ENTSCHEIDUNG: Inhalt, den nur du festlegen kannst. Vorgabe in Klammern gilt
  bei --yes; --set KEY=WERT beantwortet vorab.
    modules.<name>           true|false     Modul, das die Config noch nicht
                                            kennt (Vorgabe false)
    todo.backend             api|files      Arbeitsweise am Backlog (Vorgabe
                                            api)
    harness.repo             Pfad oder -    Checkout dieses Repos auf dieser
                                            Maschine (Vorgabe leer; interaktiv
                                            schlaegt das Skript seinen
                                            Checkout vor)
    comment:<ort>            keep|replace   Kommentar in der Config weicht von
                                            der Vorlage ab (Vorgabe keep)
    cloud.enable             yes|no         Cloud-Kopie einschalten, obwohl
                                            cloud.export aus ist und keine
                                            Kopie existiert (Vorgabe no)
    cloud.copy_present       remove|enable|keep
                                            cloud.export ist aus, aber das
                                            Projekt hat eine Kopie (Vorgabe
                                            keep)
    cloud.overwrite_edited   yes|no         Die Vorschau enthaelt von Hand
                                            geaenderte Dateien (Vorgabe no:
                                            dann wird nichts geschrieben)

  BESTAETIGUNG: Ja/Nein vor jedem Schreiben (Config, Cloud-Kopie, Entfernen,
  Umschalten von cloud.export). Mit d zeigt das Skript Details an. --yes
  beantwortet sie mit ja, --dry-run mit nein (und fragt dann nicht).

  KI NOETIG (das Skript sagt es, tut es aber nicht): Dokumente fuer neu
  eingeschaltete Module (Vorlagen uebersetzen, vorhandene Doku einordnen) und
  Schema-Migrationen der Config. Beides macht `/claude-harness:init` bzw.
  `/claude-harness:update` im Projekt.

Ohne --yes und ohne --set liest das Skript Antworten von der Standardeingabe;
Eingabeende bricht ab (bis dahin Geschriebenes bleibt, die Zusammenfassung
nennt es).

Exit-Codes: 0 ok (auch wenn nichts zu tun war), 1 Abbruch oder Problem
(Schema, Rueckstufung, Fehler eines Skripts, Backlog-Pruefung), 2 Aufruf.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

sys.dont_write_bytecode = True
CHECKOUT = Path(__file__).resolve().parent.parent
PLUGIN = CHECKOUT / "plugin"
PLUGIN_SCRIPTS = PLUGIN / "scripts"
sys.path.insert(0, str(PLUGIN_SCRIPTS))
from harness_config import CONFIG_VERSION, MIGRATIONS  # noqa: E402

CONFIG = Path(".claude-harness/config.toml")

MODULE_INFO = {
    "todo": "Backlog mit Items, Memos und Topics",
    "daily": "ein Tagesbericht pro Arbeitstag",
    "techdocs": "technische Systemdoku (README, Architektur, Schnittstellen, Konfiguration)",
    "development": "Entwicklungsregeln (Architektur, Zerlegung, Worktree, Tests)",
    "semver": "Versionsnummer nach SemVer mit Release-Tags",
}


class Abort(Exception):
    """Der Lauf endet hier; die Meldung sagt warum."""


@dataclass
class Ui:
    yes: bool
    dry_run: bool
    sets: dict[str, str]
    color: bool
    written: list[str] = field(default_factory=list)
    ki: list[str] = field(default_factory=list)
    commit: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def c(self, text: str, code: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.color else text

    def say(self, text: str = "") -> None:
        print(text)

    def step(self, number: int, title: str) -> None:
        print()
        print(self.c(f"=== Schritt {number}: {title} ===", "1;35"))

    def ok(self, text: str) -> None:
        print(self.c(text, "32"))

    def warn(self, text: str) -> None:
        print(self.c(text, "33"))

    def problem(self, text: str) -> None:
        self.problems.append(text)
        print(self.c(f"PROBLEM: {text}", "1;31"))

    def _read(self, prompt: str) -> str:
        try:
            return input(prompt).strip()
        except EOFError:
            raise Abort("Eingabe beendet, es wurde nicht weiter gefragt.") from None

    def decide(self, key: str, question: str, choices: list[str] | None, default: str,
               interactive_default: str | None = None) -> str:
        """Eine ENTSCHEIDUNG: --set, bei --yes die Vorgabe, sonst fragen."""
        if key in self.sets:
            value = self.sets.pop(key)
            if choices and value not in choices:
                raise Abort(f"--set {key}={value}: erlaubt sind {', '.join(choices)}.")
            self.say(f"Entscheidung {key}: {value} (aus --set)")
            return value
        if self.yes:
            self.say(f"Entscheidung {key}: {default or '(leer)'} (Vorgabe wegen --yes)")
            return default
        proposal = default if interactive_default is None else interactive_default
        print()
        print(self.c(f"--- ENTSCHEIDUNG: {key} ---", "1;36"))
        print(question)
        shown = "/".join(choices) if choices else "Text"
        while True:
            answer = self._read(f"[{shown}] (Enter = {proposal or 'leer'}): ")
            value = answer or proposal
            if choices is None or value in choices:
                return value
            print(f"Bitte eine von: {', '.join(choices)}")

    def confirm(self, question: str, detail: str | None = None) -> bool:
        """Eine BESTAETIGUNG; --yes antwortet ja, --dry-run wird vorher abgefangen."""
        if self.yes:
            self.say(f"Bestaetigung: {question} -> ja (--yes)")
            return True
        options = "[j]a / [n]ein" + (" / [d]etails" if detail else "")
        print()
        while True:
            answer = self._read(self.c(f"BESTAETIGUNG: {question} {options}: ", "1;33")).lower()
            if answer in ("j", "ja", "y", "yes"):
                return True
            if answer in ("n", "nein", "no"):
                return False
            if answer in ("d", "details") and detail:
                print(detail)


def run_plugin(script: str, args: list[str], cwd: Path) -> tuple[int, str, str]:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "CLAUDE_PLUGIN_ROOT": str(PLUGIN)}
    p = subprocess.run([sys.executable, str(PLUGIN_SCRIPTS / script), *args], cwd=cwd, env=env,
                       capture_output=True, text=True)
    return p.returncode, p.stdout.rstrip("\n"), p.stderr.rstrip("\n")


def load_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise Abort(f"{path}: {exc}") from None


def plugin_version() -> str:
    import json
    try:
        return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "?"


def version_tuple(text: str) -> tuple[int, ...] | None:
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return None


# Schritt 3: Config --------------------------------------------------------------------------------------------


@dataclass
class Decision:
    key: str
    value: str
    pending: bool
    choices: str
    project: list[str] = field(default_factory=list)
    template: list[str] = field(default_factory=list)


@dataclass
class ConfigRun:
    decisions: list[Decision]
    changes: int
    diff: list[str]


_DECISION = re.compile(r"decision: (\S+) = (.*) \((pending|set); (.*)\)$")


def config_update(target: Path, subproject: bool, answers: dict[str, str], write: bool = False) -> ConfigRun:
    args = [str(target)] + (["--subproject"] if subproject else [])
    for key, value in answers.items():
        args += ["--set", f"{key}={value}"]
    if write:
        args.append("--write")
    rc, out, err = run_plugin("config_update.py", args, cwd=target)
    if rc != 0:
        raise Abort(f"config_update.py: {err or out}")
    decisions: list[Decision] = []
    changes, diff, in_diff = 0, [], False
    for line in out.splitlines():
        match = _DECISION.match(line)
        if match and not in_diff:
            decisions.append(Decision(match[1], match[2], match[3] == "pending", match[4]))
        elif line.startswith("  project: ") and decisions:
            decisions[-1].project.append(line[len("  project: "):])
        elif line.startswith("  template: ") and decisions:
            decisions[-1].template.append(line[len("  template: "):])
        elif line.startswith("changes: "):
            changes, in_diff = int(line.split()[1]), True
        elif in_diff and not line.startswith("written: "):
            diff.append(line)
    return ConfigRun(decisions, changes, diff)


def answer_decision(ui: Ui, d: Decision) -> str:
    bare = d.value.strip('"')
    if d.key.startswith("modules."):
        name = d.key.split(".", 1)[1]
        info = MODULE_INFO.get(name, "siehe docs/techdocs/configuration.md")
        return ui.decide(d.key, f"Das Modul '{name}' ({info}) steht noch nicht in der Config und ist aus.\n"
                                f"Einschalten?", ["true", "false"], "false")
    if d.key == "todo.backend":
        return ui.decide(d.key, "Wie arbeitet die KI am Backlog?\n"
                                "  api   ueber die HTTP-API des ToDo-Viewers (Standard)\n"
                                "  files direkt an TODO.md, archive.md und items/", ["api", "files"], bare)
    if d.key == "harness.repo":
        own = str(CHECKOUT)
        return ui.decide(d.key, "Pfad des Claude_Harness-Checkouts auf dieser Maschine (fuer Wuensche an den\n"
                                f"Harness-Backlog). Dieser Checkout: {own}\n"
                                "'-' = leer lassen.", None, "[]", interactive_default=own) or "[]"
    if d.key.startswith("comment:"):
        text = ("Der Kommentar in der Config weicht von der Vorlage ab.\n"
                + "Projekt:\n  " + "\n  ".join(d.project) + "\nVorlage:\n  " + "\n  ".join(d.template))
        return ui.decide(d.key, text, ["keep", "replace"], "keep")
    return ui.decide(d.key, f"Entscheidung {d.key} (erlaubt: {d.choices})", None, bare)


def step_config(ui: Ui, target: Path, subproject: bool, enabled: list[str]) -> None:
    ui.step(3, "Config aus der Vorlage ergaenzen")
    answers: dict[str, str] = {}
    while True:
        run = config_update(target, subproject, answers)
        pending = [d for d in run.decisions if d.pending]
        if not pending:
            break
        for d in pending:
            value = answer_decision(ui, d)
            if d.key == "harness.repo" and value in ("-", ""):
                value = "[]"
            answers[d.key] = value
    enabled.extend(k.split(".", 1)[1] for k, v in answers.items() if k.startswith("modules.") and v == "true")
    if run.changes == 0:
        ui.ok("Config ist aktuell, nichts zu aendern.")
        return
    ui.say(f"{run.changes} Aenderung(en) an {CONFIG}:")
    ui.say("\n".join(run.diff))
    if ui.dry_run:
        ui.warn("--dry-run: nichts geschrieben.")
        return
    if not ui.confirm(f"{CONFIG} schreiben?"):
        ui.warn("Config nicht geschrieben.")
        return
    config_update(target, subproject, answers, write=True)
    ui.ok(f"geschrieben: {CONFIG}")
    ui.written.append(str(CONFIG))
    ui.commit.append(str(CONFIG))


# Schritt 4: Backlog -------------------------------------------------------------------------------------------


def step_backlog(ui: Ui, root: Path, target: Path, name: str | None) -> None:
    ui.step(4, "Backlog pruefen")
    cfg = load_toml(target / CONFIG)
    if cfg.get("modules", {}).get("todo") is not True:
        ui.say("Modul todo ist aus: kein Backlog-Check.")
        return
    todo = cfg.get("todo", {})
    backend = todo.get("backend", "api")
    if backend == "api":
        rc, out, err = run_plugin("backlog_api.py", (["--project", name] if name else []) + ["health"], cwd=root)
        if rc == 0:
            ui.ok(f"ToDo-Viewer: {out}")
        elif rc == 3:
            ui.warn("ToDo-Viewer nicht erreichbar. Server starten und den Lauf wiederholen (Rest ist unabhaengig).")
        elif rc == 4:
            ui.warn("Backlog ist im ToDo-Viewer nicht registriert. Registrieren ist eine Entscheidung des Owners:\n"
                    "  python3 plugin/scripts/backlog_api.py register  (im Projekt, nach Absprache)")
        else:
            ui.problem(f"backlog_api.py health (Exit {rc}): {err or out}")
        return
    folder = target / cfg.get("docs", {}).get("root", "docs") / todo.get("path", "todo")
    rc, out, err = run_plugin("backlog.py", [str(folder)], cwd=root)
    last = (out.splitlines() or [""])[-1]
    if rc == 0:
        ui.ok(f"Backlog-Pruefung: {last}")
    else:
        ui.problem(f"Backlog-Pruefung fehlgeschlagen (Exit {rc}):\n{out or err}")


# Schritt 5: Hinweise an die KI --------------------------------------------------------------------------------


def step_hints(ui: Ui, enabled: list[str], subprojects: list[str], is_sub: bool) -> None:
    ui.step(5, "Hinweise")
    for name in enabled:
        ui.ki.append(f"Modul {name} wurde eingeschaltet: Dokumente dafuer (Vorlagen, vorhandene Doku einordnen) "
                     "legt `/claude-harness:init` im Projekt an; das Skript legt keine Dokumente an.")
    if subprojects and not is_sub:
        ui.say("Teilprojekte: " + ", ".join(subprojects) + ". Jedes einzeln aktualisieren mit --subproject <Name>.")
    if not enabled and not (subprojects and not is_sub):
        ui.say("Nichts weiter.")


# Schritt 6: Cloud-Kopie ---------------------------------------------------------------------------------------


def cloud(root: Path, *args: str) -> tuple[int, list[str]]:
    rc, out, err = run_plugin("cloud_export.py", [str(root), *args], cwd=root)
    return rc, (out or err).splitlines()


def summarize(ui: Ui, lines: list[str]) -> list[str]:
    """Zeigt Zaehler plus alle Zeilen ausser 'create'; gibt die Zeilen bis 'changes:' zurueck."""
    listing = [line for line in lines[:next((i for i, l in enumerate(lines) if l.startswith("changes: ")), len(lines))]
               if re.match(r"(create|update|delete|kept) ", line)]
    counts: dict[str, int] = {}
    for line in listing:
        counts[line.split()[0]] = counts.get(line.split()[0], 0) + 1
    ui.say(", ".join(f"{k} {v}" for k, v in counts.items()) or "keine Dateien")
    for line in listing:
        if not line.startswith("create "):
            ui.say("  " + line)
    return listing


def set_export(ui: Ui, root: Path, value: bool) -> bool:
    """Setzt export in [cloud] der Root-Config; False, wenn abgelehnt."""
    path = root / CONFIG
    lines = path.read_text(encoding="utf-8").splitlines()
    table, index = None, None
    for i, line in enumerate(lines):
        header = re.match(r"\s*\[([A-Za-z0-9_.-]+)\]", line)
        if header:
            table = header[1]
        elif table == "cloud" and re.match(r"\s*export\s*=", line):
            index = i
    if index is None:
        raise Abort(f"{CONFIG}: kein 'export' in [cloud] gefunden; bitte von Hand setzen.")
    new = re.sub(r"^(\s*export\s*=\s*)\w+", rf"\g<1>{'true' if value else 'false'}", lines[index])
    ui.say(f"[cloud]: {lines[index].strip()}  ->  {new.strip()}")
    if ui.dry_run:
        return True
    if not ui.confirm(f"{CONFIG} so aendern?"):
        return False
    lines[index] = new
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ui.written.append(f"{CONFIG} (cloud.export)")
    ui.commit.append(str(CONFIG))
    return True


def do_export(ui: Ui, root: Path, plugin_v: str, copy_v: str) -> None:
    old, new = version_tuple(copy_v), version_tuple(plugin_v)
    if old and new and new < old:
        ui.problem(f"Die Cloud-Kopie ({copy_v}) ist neuer als dieses Plugin ({plugin_v}) und wird nicht "
                   f"zurueckgestuft. Diesen Checkout ({CHECKOUT}) auf {copy_v} oder neuer bringen "
                   "(git pull) und den Lauf wiederholen.")
        return
    rc, lines = cloud(root)
    if rc != 0:
        ui.problem("cloud_export.py: " + " ".join(lines))
        return
    listing = summarize(ui, lines)
    if not listing:
        ui.ok("Cloud-Kopie: nichts zu aendern.")
        return
    if any(line.endswith("(edited)") for line in listing):
        ui.warn("Dateien mit (edited) wurden von Hand geaendert oder stammen nicht aus einer frueheren Kopie.")
        if ui.decide("cloud.overwrite_edited", "Duerfen sie ueberschrieben werden? Bei nein wird gar nichts "
                     "geschrieben.", ["yes", "no"], "no") != "yes":
            ui.warn("Cloud-Kopie nicht geschrieben.")
            return
    if ui.dry_run:
        ui.warn("--dry-run: nichts geschrieben.")
        return
    if not ui.confirm("Cloud-Kopie schreiben?", "\n".join(lines)):
        ui.warn("Cloud-Kopie nicht geschrieben.")
        return
    rc, out = cloud(root, "--write")
    if rc != 0:
        ui.problem("cloud_export.py --write: " + " ".join(out))
        return
    ui.ok(out[-1] if out else "geschrieben")
    ui.written.append("Cloud-Kopie")
    ui.commit.append("Cloud-Kopie (.claude/skills, .claude-harness/runtime, .claude/settings.json), am besten als "
                     "eigener Commit, damit `git revert` sie wieder herausnimmt")


def do_remove(ui: Ui, root: Path) -> None:
    rc, lines = cloud(root, "--remove")
    if rc != 0:
        ui.problem("cloud_export.py --remove: " + " ".join(lines))
        return
    listing = summarize(ui, lines)
    kept = [line for line in listing if line.startswith("kept ")]
    if kept:
        ui.warn("Diese Dateien bleiben stehen, weil sie von Hand geaendert wurden; entscheide selbst darueber.")
    if ui.dry_run:
        ui.warn("--dry-run: nichts entfernt.")
        return
    if not ui.confirm("Cloud-Kopie entfernen?", "\n".join(lines)):
        ui.warn("Cloud-Kopie nicht entfernt.")
        return
    rc, out = cloud(root, "--remove", "--write")
    if rc != 0:
        ui.problem("cloud_export.py --remove --write: " + " ".join(out))
        return
    ui.ok(out[-1] if out else "entfernt")
    ui.written.append("Cloud-Kopie entfernt")
    ui.commit.append("Entfernung der Cloud-Kopie")


def step_cloud(ui: Ui, root: Path) -> None:
    ui.step(6, "Cloud-Kopie")
    export = load_toml(root / CONFIG).get("cloud", {}).get("export", False)
    rc, lines = cloud(root, "--status")
    if rc != 0:
        ui.problem("cloud_export.py --status: " + " ".join(lines))
        return
    info = dict(line.split(": ", 1) for line in lines if ": " in line)
    plugin_v, copy_v, status = info.get("plugin", "?"), info.get("copy", "none"), info.get("status", "?")
    ui.say(f"Plugin {plugin_v}, Kopie {copy_v}, Status {status}, cloud.export = {str(export).lower()}")
    if export:
        if status == "current":
            ui.ok("Cloud-Kopie ist aktuell.")
        else:
            do_export(ui, root, plugin_v, copy_v)
    elif status != "missing":
        ui.warn("cloud.export ist aus, das Projekt hat aber noch eine Kopie.")
        choice = ui.decide("cloud.copy_present", "Was soll mit der Kopie geschehen?\n"
                           "  remove  Kopie entfernen\n  enable  cloud.export einschalten und Kopie aktualisieren\n"
                           "  keep    so lassen", ["remove", "enable", "keep"], "keep")
        if choice == "remove":
            do_remove(ui, root)
        elif choice == "enable" and set_export(ui, root, True):
            do_export(ui, root, plugin_v, copy_v)
    elif ui.decide("cloud.enable", "Cloud-Sitzungen laden das Plugin nicht; eine eingecheckte Kopie macht den\n"
                   "Harness dort wirksam. Cloud-Kopie fuer dieses Projekt einschalten?\n"
                   "(Wer keine Cloud-Sitzungen nutzt, antwortet no, oder startet mit --no-cloud.)",
                   ["yes", "no"], "no") == "yes" and set_export(ui, root, True):
        do_export(ui, root, plugin_v, copy_v)


# Hauptprogramm ------------------------------------------------------------------------------------------------


def find_project(arg: str | None) -> Path:
    if arg:
        return Path(arg).resolve()
    p = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if p.returncode != 0:
        raise Abort("kein Git-Repository im aktuellen Ordner; Projektordner als Argument angeben.")
    return Path(p.stdout.strip())


def step_schema(ui: Ui, target: Path) -> None:
    ui.step(2, "Schema-Version der Config")
    version = load_toml(target / CONFIG).get("version")
    if version == CONFIG_VERSION:
        ui.ok(f"Schema-Version {version} passt zum Plugin.")
        return
    if isinstance(version, int) and version > CONFIG_VERSION:
        raise Abort(f"Die Config hat Schema-Version {version}, dieses Plugin kennt nur {CONFIG_VERSION}. "
                    "Den Checkout aktualisieren (git pull); das Skript aendert nichts.")
    if isinstance(version, int) and any(m.from_version == version for m in MIGRATIONS):
        steps = "\n".join(f"  - {m.description}" for m in MIGRATIONS if m.from_version >= version)
        raise Abort(f"Die Config (Version {version}) braucht eine Migration auf {CONFIG_VERSION}:\n{steps}\n"
                    "Das braucht Entscheidungen mit Beschreibung: `/claude-harness:update` im Projekt ausfuehren.")
    raise Abort(f"Ungueltige Schema-Version {version!r} (Plugin: {CONFIG_VERSION}); keine Migration bekannt. "
                "Siehe `/claude-harness:init`. Das Skript aendert nichts.")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?")
    ap.add_argument("--subproject", metavar="NAME")
    ap.add_argument("--dry-run", "-n", action="store_true")
    ap.add_argument("--yes", "-y", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=WERT")
    ap.add_argument("--no-cloud", action="store_true")
    ap.add_argument("--color", choices=["auto", "always", "never"], default="auto")
    args = ap.parse_args(argv)
    for item in args.set:
        if not item.partition("=")[0] or "=" not in item:
            ap.error(f"--set erwartet KEY=WERT, nicht {item!r}")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    sets = dict(item.partition("=")[::2] for item in args.set)
    color = args.color == "always" or (args.color == "auto" and sys.stdout.isatty() and "NO_COLOR" not in os.environ)
    ui = Ui(args.yes, args.dry_run, sets, color)
    try:
        root = find_project(args.project)
        ui.step(1, "Ziel")
        root_cfg_path = root / CONFIG
        if not root_cfg_path.is_file():
            raise Abort(f"{root_cfg_path} fehlt: hier ist der Harness nicht eingerichtet. "
                        "`/claude-harness:init` im Projekt ausfuehren.")
        projects = load_toml(root_cfg_path).get("projects", {})
        target, name = root, None
        if args.subproject:
            name = args.subproject
            if name not in projects:
                raise Abort(f"Teilprojekt {name!r} ist nicht in [projects] eingetragen "
                            f"({', '.join(projects) or 'keine'}).")
            target = root / projects[name]
            if not (target / CONFIG).is_file():
                raise Abort(f"{target / CONFIG} fehlt.")
        ui.say(f"Plugin {plugin_version()} aus {CHECKOUT}")
        ui.say(f"Projekt: {target}" + (f" (Teilprojekt {name})" if name else ""))
        if args.dry_run:
            ui.warn("--dry-run: es wird nichts geschrieben.")
        step_schema(ui, target)
        enabled: list[str] = []
        step_config(ui, target, bool(name), enabled)
        step_backlog(ui, root, target, name)
        step_hints(ui, enabled, list(projects), bool(name))
        if not name and not args.no_cloud:
            step_cloud(ui, root)
        elif name:
            ui.step(6, "Cloud-Kopie")
            ui.say("Ein Teilprojekt hat keine Cloud-Kopie; sie gehoert dem Root-Projekt.")
    except Abort as stop:
        ui.problem(str(stop))
    summary(ui)
    return 1 if ui.problems else 0


def summary(ui: Ui) -> None:
    ui.step(7, "Zusammenfassung")
    ui.say("Geschrieben: " + (", ".join(ui.written) or "nichts"))
    for line in ui.commit:
        ui.say(f"  zu committen: {line}")
    for line in ui.ki:
        ui.warn(f"KI noetig: {line}")
    for left in ui.sets:
        ui.warn(f"--set {left} wurde nicht gebraucht (keine solche Entscheidung in diesem Lauf).")
    if ui.problems:
        ui.say(f"{len(ui.problems)} Problem(e), siehe oben.")


if __name__ == "__main__":
    sys.exit(main())
