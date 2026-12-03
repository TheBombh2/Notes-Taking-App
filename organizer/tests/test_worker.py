import os
from unittest import skipUnless

from django.test import SimpleTestCase

from organizer.management.commands.send_due_reminders import worker_lock


class WorkerLockTests(SimpleTestCase):
    @skipUnless(os.name == "nt", "Windows mutex behavior is platform-specific.")
    def test_second_worker_cannot_acquire_existing_mutex(self):
        with worker_lock():
            with self.assertRaisesRegex(RuntimeError, "already running"):
                with worker_lock():
                    self.fail("A duplicate worker acquired the mutex.")
