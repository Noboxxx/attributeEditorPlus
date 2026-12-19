import subprocess
import shiboken2
from PySide2 import QtWidgets
from maya import OpenMayaUI, cmds


def get_maya_main_window():
    pointer = OpenMayaUI.MQtUtil.mainWindow()
    widget = shiboken2.wrapInstance(
        int(pointer), QtWidgets.QMainWindow
    )
    return widget


class ScriptJob:

    def __init__(self, event_name: str, func):
        self.id = None
        self.event_name = event_name
        self.func = func

    def start(self, run=False):
        if self.id:
            cmds.warning(f'{self.__class__.__name__!r} already started')
            return

        self.id = cmds.scriptJob(event=(self.event_name, self.run))
        print(f'{self.__class__.__name__!r} started')

        if run:
            self.run()

    def stop(self):
        if not self.id:
            cmds.warning(f'{self.__class__.__name__!r} already stopped')
            return

        cmds.scriptJob(kill=self.id)
        self.id = None
        print(f'{self.__class__.__name__!r} stopped')

    def run(self):
        self.func()


def copy_to_clipboard(text):
    if not text:
        raise Exception('Text is empty')

    cmd = f'echo {text} | clip'
    subprocess.check_call(cmd, shell=True)


def create_passthrough_widget(layout):
    widget = QtWidgets.QWidget()
    widget.setLayout(layout)
    return widget


def items_in_value(items, value):
    for item in items:
        if item in value:
            return True
    return False
