# idea-funnel

A local macOS tool that reads captured ideas from Reminders and creates structured markdown notes in an Obsidian vault.

Capture happens separately via iOS/macOS Shortcuts. This script is the processing layer — it runs on Mac, reads unprocessed ideas from Reminders, and creates Obsidian notes with a structured template for evaluation.

## Usage

```
python3 idea_funnel.py process   # read Reminders → create Obsidian notes
python3 idea_funnel.py list      # show all incomplete ideas
```

## Setup

1. Requires Python 3.8 or higher — check with `python3 --version`
2. Clone the repo and navigate to the project folder
3. Run `python3 idea_funnel.py process` once to trigger first-run config
4. Enter your Obsidian vault path when prompted
   (vault must be in iCloud Drive for cross-device access,
   e.g. `/Users/yourname/Library/Mobile Documents/com~apple~CloudDocs/MyVault`)
5. Grant Reminders access: System Settings → Privacy & Security → Reminders → enable Terminal

## iOS/macOS Capture Shortcut setup

Create this Shortcut on each device (iPhone, iPad, Mac) in the Shortcuts app:

1. Add action: "Ask for Input" — prompt: "What's the idea?" → save to variable: `IdeaTitle`
2. Add action: "Ask for Input" — prompt: "Any extra thoughts?" → save to variable: `IdeaThoughts`
3. Add action: "Add New Reminder"
   - Title: `IdeaTitle` variable
   - Notes: `IdeaThoughts` variable
   - List: "idea-funnel"
   - No due date
4. Name the Shortcut **"Capture Idea"**
5. On iPhone/iPad: add to home screen for one-tap access
6. On Mac: assign a global keyboard shortcut e.g. ⌥Space

## macOS Process Shortcut setup

Create this Shortcut on Mac only:

1. Add action: "Run Shell Script"
2. Set script to:
   ```
   /usr/bin/python3 /full/path/to/idea_funnel.py process
   ```
   (run `pwd` in the project folder to find the full path)
3. Name the Shortcut **"Process Idea Funnel"**
4. Assign a keyboard shortcut e.g. ⌥⌘Space

## Review workflow

- Run `python3 idea_funnel.py process` (or hit your shortcut)
- The script creates Obsidian notes and adds a "Review \<Idea-name\>" reminder to your default Reminders list (no due date)
- When you see the review reminder, open Obsidian and navigate to the `idea-funnel/` folder
- Fill in the 4 questions for each note directly in Obsidian
- When done, change `status: raw` to `status: reviewed` in the note frontmatter
- Mark the review reminder as complete in Reminders

## Versioning notes

- Config (`~/.idea_funnel_config.json`) is excluded from Git — machine specific
- Obsidian vault lives in iCloud — version separately if needed
- Tag Git releases when the tool feels stable so you can roll back cleanly
