from PySide2 import QtWidgets
import random
import string
from maya import OpenMayaUI, cmds
import shiboken2
import inspect


def get_maya_main_window():
    pointer = OpenMayaUI.MQtUtil.mainWindow()
    widget = shiboken2.wrapInstance(
        int(pointer), QtWidgets.QMainWindow
    )
    return widget


def create_passthrough_widget(layout):
    widget = QtWidgets.QWidget()
    widget.setLayout(layout)
    return widget


class DockableWidget(QtWidgets.QWidget):

    def __init__(self, parent=None):
        if parent is None:
            parent = get_maya_main_window()
        super().__init__(parent)

        self.id = ''.join(random.choice(string.ascii_uppercase) for _ in range(4))

        class_name = self.__class__.__name__
        object_name = f'{class_name}_{self.id}'

        self.setObjectName(object_name)

    @classmethod
    def open_in_workspace(cls, workspace_name=None):
        # widget
        widget = cls()
        widget_pointer = OpenMayaUI.MQtUtil.findControl(widget.objectName())

        # workspace
        if workspace_name is None:
            # create workspace control
            workspace_name = cmds.workspaceControl(
                f'{widget.objectName()}_workspaceControl',
                initialWidth=widget.width(),
                initialHeight=widget.height(),
                label=widget.windowTitle(),
            )

            # ui script
            module_name = inspect.getmodule(widget).__name__
            class_name = widget.__class__.__name__

            command = f'import {module_name}; {module_name}.{class_name}.open_in_workspace({workspace_name!r})'
            command = f'cmds.evalDeferred({command!r}, lowestPriority=True)'

            cmds.workspaceControl(workspace_name, e=True, uiScript=command)

        workspace_control = OpenMayaUI.MQtUtil.findControl(workspace_name)

        # parent widget to workspace control
        OpenMayaUI.MQtUtil.addWidgetToMayaLayout(int(widget_pointer), int(workspace_control))

        return widget
