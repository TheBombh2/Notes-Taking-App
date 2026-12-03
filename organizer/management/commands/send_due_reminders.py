import ctypes
import os
import time
from contextlib import contextmanager

from django.conf import settings
from django.core.management.base import BaseCommand

from organizer.services.dispatch import dispatch_due, recover_abandoned_claims


@contextmanager
def worker_lock():
    handle = None
    lock_file = None
    if os.name == "nt":
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        ctypes.set_last_error(0)
        handle = kernel.CreateMutexW(None, False, "Local\\StudentNotesReminderWorker")
        if not handle:
            raise OSError("Could not create reminder worker mutex.")
        if ctypes.get_last_error() == 183:
            kernel.CloseHandle(handle)
            raise RuntimeError("The reminder worker is already running.")
    else:
        import fcntl

        lock_file = open(settings.BASE_DIR / ".send_due_reminders.lock", "a+")
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock_file.close()
            raise RuntimeError("The reminder worker is already running.")
    try:
        yield
    finally:
        if handle:
            kernel.CloseHandle(handle)
        if lock_file:
            lock_file.close()


class Command(BaseCommand):
    help = "Poll and dispatch due appointment reminders."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run one scan and exit.")
        parser.add_argument(
            "--interval",
            type=int,
            default=10,
            help="Seconds between due scans (default: 10).",
        )

    def handle(self, *args, **options):
        interval = max(1, options["interval"])
        try:
            with worker_lock():
                recover_abandoned_claims()
                while True:
                    dispatch_due()
                    if options["once"]:
                        return
                    time.sleep(interval)
        except RuntimeError as error:
            raise SystemExit(str(error))
