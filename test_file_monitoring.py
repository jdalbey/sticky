#!/usr/bin/env python3
"""
Automated tests for external file change detection feature.

Tests the file monitoring logic without requiring GUI interaction.
Verifies that signals are emitted correctly when files change.
"""

import os
import sys
import json
import time
import tempfile
import shutil
import gi
gi.require_version('Gtk', '3.0')  # common.py uses GTK 3 classes (e.g. Gtk.EventBox)
from gi.repository import GLib, Gio

# Add the sticky module path
sys.path.insert(0, 'usr/lib/sticky')

# Mock the translation function before importing common
import builtins
builtins._ = lambda s: s

from common import FileHandler

class TestResults:
    def __init__(self):
        self.external_change_detected = False
        self.file_modified_before_save = False
        self.saved = False
        self.test_passed = True
        self.error_message = None

def run_test(test_name, test_func):
    """Run a single test and report results"""
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print('='*60)

    try:
        test_func()
        print(f"✓ PASSED: {test_name}")
        return True
    except AssertionError as e:
        print(f"✗ FAILED: {test_name}")
        print(f"  Error: {e}")
        return False
    except Exception as e:
        print(f"✗ ERROR: {test_name}")
        print(f"  Exception: {e}")
        return False

def test_external_change_detection():
    """Test that external file changes trigger the signal"""
    print("Setting up test environment...")

    # Create temporary directory for test files
    test_dir = tempfile.mkdtemp(prefix='sticky_test_')
    test_file = os.path.join(test_dir, 'notes.json')

    # Create initial test file
    initial_data = {
        "Group 1": [
            {"text": "Test note", "title": "Test", "color": "yellow", "x": 20, "y": 20}
        ]
    }
    with open(test_file, 'w') as f:
        json.dump(initial_data, f)

    print(f"Test file created: {test_file}")

    # Mock settings object
    class MockSettings:
        def __init__(self):
            self.settings = {
                'automatic-backups': False,
                'backup-interval': 24
            }

        def get_boolean(self, key):
            return self.settings.get(key, False)

        def get_uint(self, key):
            return self.settings.get(key, 0)

        def set_uint(self, key, value):
            self.settings[key] = value

        def connect(self, signal, callback):
            pass

    # Temporarily override CONFIG_PATH
    import common
    original_config_path = common.CONFIG_PATH
    common.CONFIG_PATH = test_file

    results = TestResults()

    # Create mock window
    from gi.repository import Gtk
    window = Gtk.Window()

    try:
        # Create FileHandler
        print("Creating FileHandler...")
        settings = MockSettings()
        file_handler = FileHandler(settings, window)

        # Connect to signals
        def on_external_change(handler):
            print("  → external-change-detected signal received!")
            results.external_change_detected = True

        def on_file_modified_before_save(handler):
            print("  → file-modified-before-save signal received!")
            results.file_modified_before_save = True
            return False  # Don't block save

        def on_saved(handler):
            print("  → saved signal received!")
            results.saved = True

        file_handler.connect('external-change-detected', on_external_change)
        file_handler.connect('file-modified-before-save', on_file_modified_before_save)
        file_handler.connect('saved', on_saved)

        print("Signals connected, waiting for file monitoring to initialize...")

        # Give the file monitor time to initialize
        context = GLib.MainContext.default()
        for _ in range(10):
            context.iteration(False)
            time.sleep(0.1)

        print(f"Initial mtime: {file_handler.file_mtime}")

        # Modify the file externally
        print("\nModifying file externally (changing color to red)...")
        modified_data = {
            "Group 1": [
                {"text": "Test note", "title": "Test", "color": "red", "x": 20, "y": 20}
            ]
        }

        # Small delay before writing
        time.sleep(0.5)

        with open(test_file, 'w') as f:
            json.dump(modified_data, f, indent=4)

        print("File modified, waiting for signal...")

        # Wait for the file monitor to detect the change
        # GFileMonitor signals are asynchronous
        max_wait = 5  # seconds
        start_time = time.time()
        while not results.external_change_detected and (time.time() - start_time) < max_wait:
            context.iteration(False)
            time.sleep(0.1)

        print(f"\nResults after {time.time() - start_time:.2f}s:")
        print(f"  external_change_detected: {results.external_change_detected}")

        # Verify signal was emitted
        assert results.external_change_detected, \
            "external-change-detected signal was not emitted after external file modification"

        print("\n✓ External change detection working correctly")

    finally:
        # Cleanup
        print("\nCleaning up...")
        common.CONFIG_PATH = original_config_path
        shutil.rmtree(test_dir)
        print(f"Removed test directory: {test_dir}")

def test_modification_time_tracking():
    """Test that file modification time is tracked correctly"""
    print("Setting up test environment...")

    # Create temporary directory for test files
    test_dir = tempfile.mkdtemp(prefix='sticky_test_')
    test_file = os.path.join(test_dir, 'notes.json')

    # Create initial test file
    initial_data = {"Group 1": []}
    with open(test_file, 'w') as f:
        json.dump(initial_data, f)

    initial_mtime = os.path.getmtime(test_file)
    print(f"Initial mtime: {initial_mtime}")

    # Mock settings
    class MockSettings:
        def __init__(self):
            self.settings = {'automatic-backups': False, 'backup-interval': 24}
        def get_boolean(self, key):
            return self.settings.get(key, False)
        def get_uint(self, key):
            return self.settings.get(key, 0)
        def set_uint(self, key, value):
            self.settings[key] = value
        def connect(self, signal, callback):
            pass

    # Temporarily override CONFIG_PATH
    import common
    original_config_path = common.CONFIG_PATH
    common.CONFIG_PATH = test_file

    try:
        from gi.repository import Gtk
        window = Gtk.Window()
        settings = MockSettings()
        file_handler = FileHandler(settings, window)

        # Verify mtime was recorded
        print(f"FileHandler mtime: {file_handler.file_mtime}")
        assert file_handler.file_mtime is not None, "file_mtime should be set after initialization"
        assert abs(file_handler.file_mtime - initial_mtime) < 0.1, \
            f"file_mtime ({file_handler.file_mtime}) should match initial mtime ({initial_mtime})"

        print("✓ File modification time tracking initialized correctly")

        # Modify file and reload
        time.sleep(0.1)  # Ensure mtime changes
        modified_data = {"Group 1": [{"text": "New note", "color": "blue", "x": 10, "y": 10}]}
        with open(test_file, 'w') as f:
            json.dump(modified_data, f)

        new_mtime = os.path.getmtime(test_file)
        print(f"New mtime after modification: {new_mtime}")

        # Reload notes
        file_handler.load_notes()

        print(f"FileHandler mtime after reload: {file_handler.file_mtime}")
        assert file_handler.file_mtime is not None, "file_mtime should be updated after reload"
        assert abs(file_handler.file_mtime - new_mtime) < 0.1, \
            f"file_mtime should be updated to match new mtime"

        print("✓ File modification time updates correctly after reload")

    finally:
        common.CONFIG_PATH = original_config_path
        shutil.rmtree(test_dir)

def test_save_conflict_detection():
    """Test that attempting to save after external modification triggers warning"""
    print("Setting up test environment...")

    test_dir = tempfile.mkdtemp(prefix='sticky_test_')
    test_file = os.path.join(test_dir, 'notes.json')

    initial_data = {"Group 1": [{"text": "Original", "color": "yellow", "x": 0, "y": 0}]}
    with open(test_file, 'w') as f:
        json.dump(initial_data, f)

    class MockSettings:
        def __init__(self):
            self.settings = {'automatic-backups': False, 'backup-interval': 24}
        def get_boolean(self, key):
            return self.settings.get(key, False)
        def get_uint(self, key):
            return self.settings.get(key, 0)
        def set_uint(self, key, value):
            self.settings[key] = value
        def connect(self, signal, callback):
            pass

    import common
    original_config_path = common.CONFIG_PATH
    original_config_dir = common.CONFIG_DIR
    common.CONFIG_PATH = test_file
    common.CONFIG_DIR = test_dir

    results = TestResults()

    try:
        from gi.repository import Gtk
        window = Gtk.Window()
        settings = MockSettings()
        file_handler = FileHandler(settings, window)

        def on_file_modified_before_save(handler):
            print("  → file-modified-before-save signal received!")
            results.file_modified_before_save = True
            return True  # Block the save

        file_handler.connect('file-modified-before-save', on_file_modified_before_save)

        print(f"Initial mtime: {file_handler.file_mtime}")

        # Make in-memory changes
        file_handler.notes_lists["Group 1"][0]["text"] = "Modified in memory"
        file_handler.dirty = True  # Simulate real usage where Note class sets this

        # Modify file externally (simulate another process)
        print("\nModifying file externally...")
        time.sleep(0.1)  # Ensure mtime changes
        external_data = {"Group 1": [{"text": "External change", "color": "red", "x": 0, "y": 0}]}
        with open(test_file, 'w') as f:
            json.dump(external_data, f)

        new_mtime = os.path.getmtime(test_file)
        print(f"New file mtime: {new_mtime}")
        print(f"FileHandler still has old mtime: {file_handler.file_mtime}")

        # Attempt to save
        print("\nAttempting to save in-memory changes...")
        file_handler.save_note_list()

        print(f"\nResults:")
        print(f"  file_modified_before_save signal emitted: {results.file_modified_before_save}")

        assert results.file_modified_before_save, \
            "file-modified-before-save signal should be emitted when file was modified since load"

        # Verify file was NOT overwritten (because signal handler returned True)
        with open(test_file, 'r') as f:
            current_data = json.load(f)

        print(f"  File content after blocked save: {current_data['Group 1'][0]['text']}")
        assert current_data["Group 1"][0]["text"] == "External change", \
            "File should still contain external changes (save was blocked)"

        print("\n✓ Save conflict detection working correctly")

    finally:
        common.CONFIG_PATH = original_config_path
        common.CONFIG_DIR = original_config_dir
        shutil.rmtree(test_dir)

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("STICKY NOTES - FILE MONITORING AUTOMATED TESTS")
    print("="*60)

    tests = [
        ("File Modification Time Tracking", test_modification_time_tracking),
        ("Save Conflict Detection", test_save_conflict_detection),
        ("External Change Detection (requires inotify)", test_external_change_detection),
    ]

    results = []
    for test_name, test_func in tests:
        passed = run_test(test_name, test_func)
        results.append((test_name, passed))

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    total = len(results)
    passed = sum(1 for _, p in results if p)
    failed = total - passed

    for test_name, passed_flag in results:
        status = "✓ PASS" if passed_flag else "✗ FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {total} tests, {passed} passed, {failed} failed")

    if failed > 0:
        print("\n⚠ Some tests failed!")
        sys.exit(1)
    else:
        print("\n✓ All tests passed!")
        sys.exit(0)

if __name__ == '__main__':
    main()
