from functools import partial

from PySide2 import QtWidgets
from maya import cmds
from .utils import get_maya_main_window


def create_passthrough_widget(layout):
    widget = QtWidgets.QWidget()
    widget.setLayout(layout)
    return widget


class PlugWidget(QtWidgets.QWidget):

    def __init__(self, plug):
        super().__init__()
        self.plug = plug

        self.source_connection_button = QtWidgets.QPushButton('in')
        self.source_connection_button.setMaximumSize(50, 50)

        self.destination_connection_button = QtWidgets.QPushButton('out')
        self.destination_connection_button.setMaximumSize(50, 50)

        self.value_widget = self.create_value_widget()
        self.post_create_value_widget()

        main_layout = QtWidgets.QHBoxLayout()
        # main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.value_widget)
        main_layout.addStretch()
        main_layout.addWidget(self.source_connection_button)
        main_layout.addWidget(self.destination_connection_button)

        self.setLayout(main_layout)

    def create_value_widget(self):
        raise NotImplementedError

    def post_create_value_widget(self):
        self.connect_update_scene_value()

        if cmds.getAttr(self.plug, lock=True):
            self.value_widget.setEnabled(False)

        source_connections = cmds.listConnections(self.plug, source=True, destination=False)
        if not source_connections:
            self.source_connection_button.setEnabled(False)

        destination_connections = cmds.listConnections(self.plug, source=False, destination=True)
        if not destination_connections:
            self.destination_connection_button.setEnabled(False)

    def connect_update_scene_value(self):
        raise NotImplementedError

    def set_widget_value(self, value):
        raise NotImplementedError

    def set_scene_value(self, value):
        cmds.setAttr(self.plug, value)

    def get_widget_value(self):
        raise NotImplementedError

    def get_scene_value(self):
        return cmds.getAttr(self.plug)

    def update_widget_value(self):
        scene_value = self.get_scene_value()
        self.set_widget_value(scene_value)

    def update_scene_value(self):
        widget_value = self.get_widget_value()
        self.set_scene_value(widget_value)


class StrWidget(PlugWidget):

    def create_value_widget(self):
        return QtWidgets.QLineEdit()

    def connect_update_scene_value(self):
        self.value_widget.textEdited.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.text()

    def set_widget_value(self, value):
        self.widget.setText(value)


class IntWidget(PlugWidget):

    def create_value_widget(self):
        return QtWidgets.QSpinBox()

    def connect_update_scene_value(self):
        self.widget.valueChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.widget.value()

    def set_widget_value(self, value):
        self.widget.setValue(value)


class FloatWidget(PlugWidget):

    def create_value_widget(self):
        return QtWidgets.QDoubleSpinBox()

    def connect_update_scene_value(self):
        self.value_widget.valueChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.value()

    def set_widget_value(self, value):
        self.value_widget.setValue(value)


class BoolWidget(PlugWidget):

    def create_value_widget(self):
        return QtWidgets.QCheckBox()

    def connect_update_scene_value(self):
        self.value_widget.stateChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.isChecked()

    def set_widget_value(self, value):
        self.value_widget.setChecked(value)


class EnumWidget(PlugWidget):

    def create_value_widget(self):
        plug_split = self.plug.split('.')
        full_path = plug_split[0]
        attribute = '.'.join(plug_split[1:])
        enum_names_str = cmds.attributeQuery(attribute, node=full_path, listEnum=True)[0]
        if enum_names_str is None:
            enum_names_str = ''
        enum_names = enum_names_str.split(':')

        combo_box = QtWidgets.QComboBox()
        combo_box.addItems(enum_names)

        return combo_box

    def connect_update_scene_value(self):
        self.value_widget.currentIndexChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.currentIndex()

    def set_widget_value(self, value):
        self.value_widget.setCurrentIndex(value)


class UnknownWidget(PlugWidget):
    def create_value_widget(self):
        label = QtWidgets.QLabel('Unknown')
        return label

    def connect_update_scene_value(self):
        ...

    def get_widget_value(self):
        return None

    def set_widget_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


ATTRIBUTE_TYPE_TO_PLUG_WIDGET_TYPE = {
    'doubleLinear': 'float',
    'doubleAngle': 'float',
    'double': 'float',
}

WIDGET_TYPE_TO_PLUG_WIDGET_CLS = {
    'str': StrWidget,
    'float': FloatWidget,
    'int': IntWidget,
    'bool': BoolWidget,
    'enum': EnumWidget,
    'unknown': UnknownWidget
}


def get_value_widget(plug: str):
    print(f'{plug=}')
    attribute_type = cmds.getAttr(plug, type=True)
    print(f'{attribute_type=}')
    widget_type = ATTRIBUTE_TYPE_TO_PLUG_WIDGET_TYPE.get(attribute_type, attribute_type)
    print(f'{widget_type=}')
    widget_cls = WIDGET_TYPE_TO_PLUG_WIDGET_CLS.get(widget_type, None)
    if widget_cls is None:
        widget_cls = WIDGET_TYPE_TO_PLUG_WIDGET_CLS['unknown']
    print(f'{widget_cls=}')

    widget = widget_cls(plug)
    print(f'{widget=}')
    return widget


class Nodes(list):

    def get_names(self):
        return [x.name for x in self]

    def get_full_names(self):
        return [x.full_name for x in self]

    @classmethod
    def ls(cls, *args, **kwargs):
        full_paths = cmds.ls(*args, long=True, **kwargs)
        nodes = cls.get_nodes(full_paths)
        return nodes

    @classmethod
    def listRelatives(cls, *args, **kwargs):
        full_paths = cmds.listRelatives(*args, fullPath=True, **kwargs)
        nodes = cls.get_nodes(full_paths)
        return nodes

    @classmethod
    def get_nodes(cls, full_paths):
        nodes = cls()
        for full_path in full_paths:
            node = Node(full_path)
            nodes.append(node)
        return nodes


class Node(str):
    """
    ↓ path -- ↓
    ↓ full_path ------------------------------------ ↓
    |path|path|root_namespace:namespace:namespace:name
               ↑ full_name ------------------------- ↑
               ↑ namespaces -------------------- ↑
    """

    @property
    def path(self):
        full_path_split = self.split('|')
        full_path_split.pop()

        if full_path_split:
            return '|'.join(full_path_split)

        return ''

    @property
    def name(self):
        return self.full_name.split(':')[-1]

    @property
    def full_name(self):
        return self.split('|')[-1]


class AttributeLayout(QtWidgets.QFormLayout):

    def clear(self):
        for index in reversed(range(self.count())):
            widget = self.itemAt(index).widget()
            widget.deleteLater()


class AttributeEditorPlus(QtWidgets.QWidget):

    def __init__(self):
        super().__init__()

        self.selected_nodes_line = QtWidgets.QLineEdit()
        self.selected_nodes_line.setReadOnly(True)

        self.attribute_layout = AttributeLayout()

        attribute_layout_widget = create_passthrough_widget(self.attribute_layout)

        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(attribute_layout_widget)

        main_layout = QtWidgets.QVBoxLayout()
        main_layout.addWidget(self.selected_nodes_line)
        main_layout.addWidget(scroll_area)

        self.setLayout(main_layout)

    def reload(self):
        self.attribute_layout.clear()

        selection = Nodes.ls(sl=True)
        if not selection:
            return

        self.selected_nodes_line.setText(', '.join(selection.get_full_names()))
        self.selected_nodes_line.setToolTip('\n'.join(selection.get_full_names()))

        node = selection[-1]
        attributes = [
            x for x in cmds.listAttr(node)
            if cmds.objExists(f'{node}.{x}')
        ]
        attributes.sort()
        for attribute in attributes:
            plug = f'{node}.{attribute}'
            widget = get_value_widget(plug)
            widget.update_widget_value()
            self.attribute_layout.addRow(attribute, widget)


class AttributeEditorPlusWindow(QtWidgets.QDialog):

    def __init__(self, parent=None):
        if parent is None:
            parent = get_maya_main_window()
        super().__init__(parent)

        self.setWindowTitle('Attribute Editor +')

        widget = AttributeEditorPlus()
        widget.reload()

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.addWidget(widget)


def open_attribute_editor_plus():
    ui = AttributeEditorPlusWindow()
    ui.show()
    return ui
