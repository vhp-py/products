import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase


class EnvironmentSettingsTests(SimpleTestCase):
    def load_settings(self, **env):
        """Import the settings in a clean process; real variables override .env."""
        code = 'from app import settings as s; print(s.DEBUG, s.ALLOWED_HOSTS)'
        return subprocess.run(
            [sys.executable, '-c', code],
            cwd=settings.BASE_DIR,
            env={**os.environ, **env},
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_missing_secret_key_stops_startup(self):
        result = self.load_settings(DJANGO_SECRET_KEY='')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY', result.stderr)

    def test_reads_debug_and_hosts(self):
        result = self.load_settings(
            DJANGO_SECRET_KEY='test-only',
            DJANGO_DEBUG='False',
            DJANGO_ALLOWED_HOSTS='example.com, www.example.com',
        )
        self.assertEqual(
            result.stdout.strip(), "False ['example.com', 'www.example.com']"
        )

    def test_whatsapp_number_has_country_code_by_default(self):
        self.assertRegex(settings.WHATSAPP_NUMBER, r'^55\d{10,11}$')
