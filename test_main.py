import pickle
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from atop_report import AtopReport
from main import load_report, parse_args
from matplotlib_plotter import MatplotlibPlotter


class TestReportPath(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'report.pck'
        report = AtopReport.__new__(AtopReport)
        report.file = '/old/monitor.atop'
        report.resources = ['cpu']
        report.processes = []
        with self.path.open('wb') as f:
            pickle.dump(report, f)

    def load(self, *extra):
        with patch('sys.argv', ['main.py', '-pickle', str(self.path), *extra]):
            return load_report(parse_args())

    def test_override_does_not_reparse_or_change_saved_report(self):
        with patch('main.AtopReport') as parse:
            report = self.load('-atop_path', 'new host/monitor.atop')
            parse.assert_not_called()
        self.assertEqual(report.file, 'new host/monitor.atop')
        self.assertEqual(report.resources, ['cpu'])
        self.assertEqual(self.load().file, '/old/monitor.atop')

    def test_override_requires_pickle(self):
        with patch('sys.argv', ['main.py', '-atop', 'one', '-atop_path', 'two']):
            with self.assertRaises(SystemExit) as error:
                parse_args()
        self.assertEqual(error.exception.code, 2)

    def test_open_atop_preserves_spaces(self):
        moved = self.path.with_name('moved monitor.atop')
        moved.touch()
        report = self.load('-atop_path', str(moved))
        with patch('distutils.spawn.find_executable', side_effect=lambda name: '/usr/bin/' + name), \
                patch('subprocess.call') as launch:
            MatplotlibPlotter(report)._MatplotlibPlotter__open_atop('12:34:56')
        launch.assert_called_once_with(
            ['/usr/bin/gnome-terminal', '--maximize', '--', '/usr/bin/atop',
             '-b', '1234', '-r', str(moved)]
        )
