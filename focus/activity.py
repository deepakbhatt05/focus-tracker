"""Front app and input idle time. Neither needs special macOS permission."""

import Quartz
from AppKit import NSWorkspace

LOCKED_APPS = {"loginwindow", "ScreenSaverEngine"}


def front_app():
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return str(app.localizedName()) if app else ""


def _idle(event_type):
    return Quartz.CGEventSourceSecondsSinceLastEventType(
        Quartz.kCGEventSourceStateCombinedSessionState, event_type)


def input_idle():
    return _idle(Quartz.kCGAnyInputEventType)


def key_idle():
    """Time since the last key press. Which key is never read."""
    return _idle(Quartz.kCGEventKeyDown)
