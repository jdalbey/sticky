## Feature Specification: External File Change Detection for notes.json

  Overview

  Detect when notes.json is modified externally (by another process, sync service, or manual edit) and prompt the user to reload the notes in the UI.

  Technical Approach

  - Use Gio.FileMonitor (already available via existing Gio imports) to monitor ~/.config/sticky/notes.json
  - Monitor specific file only, not the entire CONFIG_DIR (to exclude backup files)
  - Integrate into existing FileHandler class (common.py)
  - Use existing GObject signal infrastructure

  Behavior

  External Change Detection

  When notes.json is modified externally:
  1. Cancel any pending save timer (prevent overwriting external changes)
  2. Show prompt dialog to user

  User Prompt

  If user has NO unsaved changes:
  "The notes have been changed on disk. Do you want to reload all notes?"
  [Reload] [Cancel]

  If user has unsaved changes (save_timer_id > 0):
  "The notes have been changed on disk, but you have unsaved changes.
  What would you like to do?"
  [Reload from disk] [Keep my changes]

  User Actions

  - Reload/Reload from disk: Call existing ReloadNotesFromFile() method, update UI
  - Cancel/Keep my changes: Keep current in-memory state, continue working

  Implementation Requirements

  Prevent False Positives

  - Set flag before app's own writes: self.ignore_next_change = True
  - Reset flag in monitor callback when triggered by own write
  - Only trigger prompt for genuinely external changes

  Race Condition Handling

  When external change detected:
  - Check if save_timer_id > 0 (indicates unsaved changes)
  - If yes: cancel timer with GLib.source_remove(), show conflict version of dialog
  - If no: show standard dialog

  File Monitor Setup

  - Monitor only CONFIG_PATH (notes.json)
  - Ignore backup-*.json files in same directory
  - React to Gio.FileMonitorEvent.CHANGES_DONE_HINT event type

  Code Changes

  Primary location: FileHandler class in /usr/lib/sticky/common.py
  - Add GFileMonitor initialization
  - Add monitor callback handler
  - Add ignore_next_change flag management
  - Emit new signal: external-change-detected

  Secondary location: Application class in /usr/lib/sticky/sticky.py
  - Connect to external-change-detected signal
  - Show appropriate dialog using existing confirm() function
  - Handle user response

  Dependencies

  None - all required APIs (Gio.FileMonitor, GObject signals, dialog functions) already present in codebase.