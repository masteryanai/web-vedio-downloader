"""Exercise real viewport layout, delegate painting and motion preferences in isolation."""
import os
from pathlib import Path
import subprocess
import sys
import unittest


class SteamShelfTests(unittest.TestCase):
    def test_shelf_layout_and_feedback(self):
        subprocess.run([sys.executable, str(Path(__file__).resolve())], check=True,
                       env=dict(os.environ, QT_QPA_PLATFORM='offscreen'), timeout=20)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from unittest.mock import patch
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from steam_widgets import CoverShelf, collection_caption
    from steam_theme import STYLE

    app = QApplication([])
    app.setStyleSheet(STYLE)
    assert collection_caption(dict(title='A', season='A')) == 'A'
    assert collection_caption(dict(title='A', season='B')) == 'A · B'
    view = CoverShelf()
    view.addItems([f'Film {i}\n1 / 10' for i in range(40)])
    view.show()
    for width in (2171, 620, 1100, 2171):
        view.resize(width, 730)
        for _ in range(4):
            app.processEvents()
        size = view.gridSize()
        assert abs((size.width()-20)*1.5 - (size.height()-26)) <= 1
        assert view.horizontalScrollBar().maximum() == 0
        if width == 2171:
            assert view.visualItemRect(view.item(8)).top() == 0
            assert view.visualItemRect(view.item(9)).top() > 0
    delegate = view.itemDelegate()
    with patch('motion.enabled', return_value=True):
        delegate.point(0)
        QTest.qWait(90)
        assert 0 < delegate.levels[0] < 1
        delegate.point(1)
        QTest.qWait(230)
        assert delegate.levels == {1: 1.0}
        assert not view.grab().isNull()
    with patch('motion.enabled', return_value=False):
        delegate.point(2)
        assert delegate.levels == {2: 1}
        view.clear()
        assert not delegate.levels
