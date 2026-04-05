#!/usr/bin/env python3
"""idea-funnel: Process captured ideas from macOS Reminders into Obsidian notes."""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CONFIG_PATH = Path.home() / ".idea_funnel_config.json"


def load_config():
    """Load config from disk, or run first-time setup if missing."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            return json.load(f)
    return first_run_setup()


def first_run_setup():
    """Prompt the user for config values and save them."""
    print("First-run setup for idea-funnel\n")
    vault_path = input("Obsidian vault path: ").strip()
    if not vault_path:
        print("Error: vault path cannot be empty.")
        sys.exit(1)
    vault_path = os.path.expanduser(vault_path)
    if not os.path.isdir(vault_path):
        print(f"Error: vault path does not exist: {vault_path}")
        sys.exit(1)
    subfolder = input("Subfolder name [idea-funnel]: ").strip() or "idea-funnel"
    config = {"vault_path": vault_path, "subfolder": subfolder}
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)
    print(f"Config saved to {CONFIG_PATH}\n")
    return config


def run_applescript(script):
    """Run an AppleScript and return stdout. Raises on failure."""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        stderr = result.stderr.strip()
        if "not permitted" in stderr.lower() or "not allowed" in stderr.lower():
            print(
                "Error: Reminders access denied.\n"
                "Grant access: System Settings → Privacy & Security → Reminders → enable Terminal"
            )
            sys.exit(1)
        raise RuntimeError(stderr)
    return result.stdout.strip()


def fetch_reminders():
    """Fetch all incomplete reminders from the 'idea-funnel' list.

    Returns a list of dicts with 'title' and 'notes' keys.
    """
    # Use a delimiter unlikely to appear in reminder text
    delim = "|||IDEA_DELIM|||"
    field_delim = "|||FIELD_DELIM|||"
    script = f'''
tell application "Reminders"
    try
        set theList to list "idea-funnel"
    on error
        return "ERROR_NO_LIST"
    end try
    set theReminders to (reminders in theList whose completed is false)
    set output to ""
    repeat with r in theReminders
        set rName to name of r
        try
            set rNotes to body of r
        on error
            set rNotes to ""
        end try
        if rNotes is missing value then set rNotes to ""
        set output to output & rName & "{field_delim}" & rNotes & "{delim}"
    end repeat
    return output
end tell
'''
    raw = run_applescript(script)
    if raw == "ERROR_NO_LIST":
        print(
            'Error: Reminders list "idea-funnel" not found.\n'
            "Create a list called \"idea-funnel\" in the Reminders app first."
        )
        sys.exit(1)
    if not raw:
        return []
    reminders = []
    for entry in raw.split(delim):
        entry = entry.strip()
        if not entry:
            continue
        parts = entry.split(field_delim, 1)
        title = parts[0].strip()
        notes = parts[1].strip() if len(parts) > 1 else ""
        if title:
            reminders.append({"title": title, "notes": notes})
    return reminders


def slugify(text):
    """Convert title to lowercase-hyphenated form."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def create_note(title, notes, output_dir):
    """Create an Obsidian markdown note. Returns the filename on success."""
    now = datetime.now()
    slug = slugify(title)
    if not slug:
        slug = "untitled"
    filename = f"{slug}.md"
    filepath = output_dir / filename

    thoughts_section = notes if notes else ""
    escaped_title = title.replace('"', '\\"')
    content = f"""---
title: "{escaped_title}"
date: {now.isoformat()}
status: raw
tags: [idea-funnel]
---

## Idea
{title}

## Thoughts
{thoughts_section}

## 4 Questions
**What is the problem, exactly?**


**Who already solved this, and why is their solution insufficient?**


**What would have to be true for this to be a real opportunity?**


**What do I uniquely bring that others don't?**


## Notes


## Related

"""
    filepath.write_text(content)
    return filename


def mark_complete(title):
    """Mark a reminder as completed by title."""
    escaped_title = title.replace('"', '\\"')
    script = f'''
tell application "Reminders"
    set theList to list "idea-funnel"
    set theReminder to first reminder in theList whose name is "{escaped_title}"
    set completed of theReminder to true
end tell
'''
    run_applescript(script)


def create_review_reminder(title):
    """Create a 'Review <title>' reminder in the default Reminders list."""
    escaped_title = title.replace('"', '\\"')
    script = f'''
tell application "Reminders"
    set theList to list "Reminders"
    tell theList
        make new reminder with properties {{name:"Review {escaped_title}"}}
    end tell
end tell
'''
    run_applescript(script)


def cmd_process():
    """Read unprocessed Reminders, create Obsidian notes, mark complete."""
    config = load_config()
    vault_path = Path(config["vault_path"])
    if not vault_path.is_dir():
        print(f"Error: vault path does not exist: {vault_path}")
        sys.exit(1)
    output_dir = vault_path / config["subfolder"]
    output_dir.mkdir(parents=True, exist_ok=True)

    reminders = fetch_reminders()
    if not reminders:
        print("No unprocessed ideas found.")
        return

    created = []
    failed = []

    for r in reminders:
        title = r["title"]
        notes = r["notes"]
        try:
            filename = create_note(title, notes, output_dir)
            # Verify file was written
            if not (output_dir / filename).exists():
                raise RuntimeError("File not found after write")
            mark_complete(title)
            create_review_reminder(title)
            created.append(filename)
        except Exception as e:
            failed.append((title, str(e)))

    # Summary
    if created:
        print(f"✓ processed {len(created)} idea{'s' if len(created) != 1 else ''}")
        for f in created:
            print(f"  → {f}")
    if failed:
        print(f"\n✗ {len(failed)} failed:")
        for title, reason in failed:
            print(f"  ✗ {title}: {reason}")
    if not created and not failed:
        print("No ideas to process.")


def cmd_list():
    """Print all incomplete Reminders in the idea-funnel list."""
    load_config()  # ensure config exists but we just need Reminders access
    reminders = fetch_reminders()
    if not reminders:
        print("No ideas in the funnel.")
        return
    print(f"{len(reminders)} idea{'s' if len(reminders) != 1 else ''} in the funnel:\n")
    for r in reminders:
        print(f"  • {r['title']}")
        if r["notes"]:
            print(f"    {r['notes']}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 idea_funnel.py <command>")
        print("Commands:")
        print("  process  — read Reminders, create Obsidian notes")
        print("  list     — show all incomplete ideas")
        sys.exit(1)

    command = sys.argv[1]
    if command == "process":
        cmd_process()
    elif command == "list":
        cmd_list()
    else:
        print(f"Unknown command: {command}")
        print("Use 'process' or 'list'.")
        sys.exit(1)


if __name__ == "__main__":
    main()
