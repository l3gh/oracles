import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from engine import Engine
from main import App


class AppTests(unittest.TestCase):
    def test_final_templar_order_survives_idle_and_partial_detector_output(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Mock()
            app.encounter.get.return_value = 'Templar'
            app.sequence = []
            app.started = time.monotonic()
            app.engine = Engine()
            app.engine.process = Mock()
            app.engine.process.poll.return_value = None
            app.engine.folder = Path(folder)
            sequence_file = app.engine.folder / 'sequence.txt'
            sequence_file.write_text('7-4-1-3-6-5-2', encoding='ascii')
            old_timestamp = time.time() - 60
            os.utime(sequence_file, (old_timestamp, old_timestamp))

            App.poll(app)

            self.assertEqual(app.sequence, ['7', '4', '1', '3', '6', '5', '2'])
            app.order.set.assert_called_once_with(' \u2192 '.join(app.sequence))
            app.paint.assert_called_once_with()

            sequence_file.write_text('7-4-1', encoding='ascii')
            App.poll(app)
            sequence_file.write_text('', encoding='ascii')
            App.poll(app)

            self.assertEqual(app.sequence, ['7', '4', '1', '3', '6', '5', '2'])
            app.paint.assert_called_once_with()
            app.reset_listener.assert_not_called()
