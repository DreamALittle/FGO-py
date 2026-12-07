import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication

from fgoGuiTeamup import Teamup


_app = QApplication.instance() or QApplication([])


def test_team_profile_selection_loads_and_reset_updates_selection():
    dialog = Teamup()
    assert dialog.CBB_TEAM.currentText() == 'DEFAULT'

    dialog.CBB_TEAM.setCurrentText('Lancer')
    assert dialog.TXT_MASTER_1_0.value() == 1

    dialog.reset()
    assert dialog.CBB_TEAM.currentText() == 'DEFAULT'
    assert dialog.TXT_MASTER_1_0.value() == 0
    dialog.close()
