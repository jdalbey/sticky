
This Pull Request implements a new feature: External File Change Detection for notes.json

Overview

Detect when notes.json is modified externally (by another process, sync service, or manual edit) and prompt the user to reload the notes in the UI.



  Evidence of need
Requests for a feature similar to this appear multiple times in the current open issues list: 
https://github.com/linuxmint/sticky/issues/154
https://github.com/linuxmint/sticky/issues/102
https://github.com/linuxmint/sticky/issues/63
https://github.com/linuxmint/sticky/issues/2

  Use Case
  My use case for this feature is straightfoward: I have a desktop PC and a laptop that share the notes.json file in a folder that is synced to a local NAS device. When I update notes on the desktop they get synced to the laptop automatically. If the application running on the laptop could detect external changes to the notes.json file it could reload the updated version of the notes.

  Desired Behavior
  The application detects when the notes file is modified externally (by another process, sync service, or manual edit)
and displays a confirmation prompt to the user: 
  "The notes have been changed on disk. Do you want to reload all notes?"  [Reload] [Cancel]
  If the user chooses "Reload" the notes are updated from the notes.json file. If the user chooses "Cancel" no changes are made.
  The application will not display the confirmation prompt for its own writes.
  The application will also monitor the file timestamp to prevent unwanted overwrites.
  Additionally, track in-memory modifications ("dirty bit") to avoid unnecessary saves that would trigger false conflicts.
  The confirmation prompt is presented only if the notes are visible; if they are hidden the prompt is deferred until the notes become visible.
  The application will also correctly the handle race condition where an external modification occurs during the save "window."

  A suite of manual test cases exists at .......

  Implementation
  This feature is implemented in the dev branch of the fork at >>>
  If this feature request is deemed desirable I can submit a pull request.


Technical Approach

  - Use Gio.FileMonitor to monitor ~/.config/sticky/notes.json for external changes.
  - Use existing GObject signal infrastructure to emit external-change-detected signal.
  - The signal is handled by displaying a confirmation dialog to the user.
  - Additional checks prevent ...

The dialog strings are implemented in English using _() but no other translations are provided. 

