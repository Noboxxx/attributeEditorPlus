import shiboken2
from PySide2 import QtWidgets
from maya import OpenMayaUI


def get_maya_main_window():
    pointer = OpenMayaUI.MQtUtil.mainWindow()
    widget = shiboken2.wrapInstance(
        int(pointer), QtWidgets.QMainWindow
    )
    return widget
