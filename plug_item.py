from PySide2 import QtWidgets
from PySide2 import QtGui
from PySide2 import QtCore
from .utils import Node
from maya import cmds


def get_plug_widget(node: Node, attribute: str):
    plug = f'{node}.{attribute}'
    try:
        attribute_type = cmds.getAttr(plug, type=True)
    except Exception as e:
        cmds.warning(f'Unable to get type of {plug!r} → {e}')
        attribute_type = None

    # attr name to widget
    widget_cls = ATTRIBUTE_NAME_TO_WIDGET_CLS.get(attribute, None)

    # attribute type to widget
    if widget_cls is None:
        widget_cls = ATTRIBUTE_TYPE_TO_WIDGET_CLS.get(attribute_type, DEFAULT_WIDGET_CLS)

    widget = widget_cls(node, attribute)
    return widget


class PlugWidget(QtWidgets.QWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QWidget

    def __init__(self, node: Node, attribute: str):
        super().__init__()
        self.node = node
        self.attribute = attribute

        self.source_connection_button = QtWidgets.QPushButton('in')
        self.source_connection_button.setMaximumSize(50, 50)

        self.destination_connection_button = QtWidgets.QPushButton('out')
        self.destination_connection_button.setMaximumSize(50, 50)

        self.value_widget = self.VALUE_WIDGET_TYPE()

        is_writable = cmds.attributeQuery(self.attribute, node=self.node, writable=True)
        is_storable = cmds.attributeQuery(self.attribute, node=self.node, storable=True)

        is_locked = cmds.getAttr(self.plug, lock=True)
        if is_locked or not is_writable or not is_storable:
            self.value_widget.setEnabled(False)

        if not is_writable:
            self.source_connection_button.setVisible(False)

        source_connections = cmds.listConnections(self.plug, source=True, destination=False)
        if not source_connections:
            self.source_connection_button.setEnabled(False)

        destination_connections = cmds.listConnections(self.plug, source=False, destination=True)
        if not destination_connections:
            self.destination_connection_button.setEnabled(False)

        main_layout = QtWidgets.QHBoxLayout()
        # main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.value_widget)
        main_layout.addStretch()
        main_layout.addWidget(self.source_connection_button)
        main_layout.addWidget(self.destination_connection_button)

        self.setLayout(main_layout)

    @property
    def plug(self):
        return f'{self.node}.{self.attribute}'

    def get_info(self):
        try:
            value = cmds.getAttr(self.plug)
        except Exception:
            value = None

        try:
            type_ = cmds.getAttr(self.plug, type=True)
        except Exception:
            type_ = None

        print(self.plug)
        info = {
            'longName': self.attribute,
            'type': type_,
            'attributeType': cmds.addAttr(self.plug, q=True, attributeType=True),
            'dataType': cmds.addAttr(self.plug, q=True, dataType=True),
            'value': value,
            'writable': cmds.attributeQuery(self.attribute, node=self.node, writable=True),
            'storable': cmds.attributeQuery(self.attribute, node=self.node, storable=True),
            'readable': cmds.attributeQuery(self.attribute, node=self.node, readable=True),
            # 'defaultValue': cmds.attributeQuery(self.attribute, node=self.node, listDefault=True),
            # 'defaultValue2': cmds.addAttr(self.plug, q=True, defaultValue=True),
        }
        return info

    def set_widget_value(self, value):
        raise NotImplementedError

    def set_scene_value(self, value):
        if isinstance(value, (list, tuple)):
            cmds.setAttr(self.plug, *value)
        else:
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
    VALUE_WIDGET_TYPE = QtWidgets.QLineEdit

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.value_widget.textEdited.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.text()

    def set_widget_value(self, value):
        self.value_widget.setText(value)


class IntWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QSpinBox

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.value_widget.valueChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.value()

    def set_widget_value(self, value):
        self.value_widget.setValue(value)


class FloatWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QDoubleSpinBox

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.value_widget.valueChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.value()

    def set_widget_value(self, value):
        self.value_widget.setValue(value)


class Vector3FloatWidget(PlugWidget):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.x_spinbox = QtWidgets.QDoubleSpinBox()
        self.y_spinbox = QtWidgets.QDoubleSpinBox()
        self.z_spinbox = QtWidgets.QDoubleSpinBox()

        vector3_layout = QtWidgets.QHBoxLayout()
        vector3_layout.addWidget(self.x_spinbox)
        vector3_layout.addWidget(self.y_spinbox)
        vector3_layout.addWidget(self.z_spinbox)

        self.value_widget.setLayout(vector3_layout)

        self.x_spinbox.valueChanged.connect(self.update_scene_value)
        self.y_spinbox.valueChanged.connect(self.update_scene_value)
        self.z_spinbox.valueChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        x = self.x_spinbox.value()
        y = self.y_spinbox.value()
        z = self.z_spinbox.value()
        return x, y, z

    def set_widget_value(self, value):
        value, = value  # TODO
        self.x_spinbox.setValue(value[0])
        self.y_spinbox.setValue(value[1])
        self.z_spinbox.setValue(value[2])


class BoolWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QCheckBox

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        palette = self.value_widget.palette()
        palette.setColor(
            QtGui.QPalette.ColorRole.Base,
            QtGui.QColor(QtCore.Qt.GlobalColor.black)
        )
        self.value_widget.setPalette(palette)

        self.value_widget.stateChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.isChecked()

    def set_widget_value(self, value):
        self.value_widget.setChecked(value)


class EnumWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QComboBox

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        plug_split = self.plug.split('.')
        full_path = plug_split[0]
        attribute = '.'.join(plug_split[1:])
        enum_names_str = cmds.attributeQuery(attribute, node=full_path, listEnum=True)[0]
        if enum_names_str is None:
            enum_names_str = ''
        enum_names = enum_names_str.split(':')

        self.value_widget.addItems(enum_names)
        self.value_widget.currentIndexChanged.connect(self.update_scene_value)

    def get_widget_value(self):
        return self.value_widget.currentIndex()

    def set_widget_value(self, value):
        self.value_widget.setCurrentIndex(value)


class UnknownWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QLabel

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.value_widget.setText('Unknown')

    def get_widget_value(self):
        return None

    def set_widget_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


class MessageWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QLabel

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # palette = self.value_widget.palette()
        # palette.setColor(
        #     QtGui.QPalette.ColorRole.Base,
        #     QtGui.QColor(QtCore.Qt.GlobalColor.darkCyan)
        # )
        # self.value_widget.setPalette(palette)

        self.value_widget.setText('message')

    def get_widget_value(self):
        return None

    def set_widget_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


class MeshWidget(PlugWidget):
    VALUE_WIDGET_TYPE = QtWidgets.QLabel

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.value_widget.setText('mesh')

    def get_widget_value(self):
        return None

    def set_widget_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


class RGBWidget(PlugWidget):
    ...
    VALUE_WIDGET_TYPE = QtWidgets.QLabel

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.value_widget.setText('color')

    def get_widget_value(self):
        return None

    def set_widget_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


ATTRIBUTE_TO_CATEGORY = {
    'translate': 'transform',
    'rotate': 'transform',
    'scale': 'transform',
    'shear': 'transform',
    'visibility': 'transform',
    'rotateOrder': 'transform',
    'inheritsTransform': 'transform',
    'offsetParentMatrix': 'transform',

    'overrideEnabled': 'display',
    'overrideRGBColors': 'display',
    'overrideColor': 'display',
    'overrideColorRGB': 'display',
    'displayHandle': 'display',
    'displayLocalAxis': 'display',
    'lodVisibility': 'display',
    'hideOnPlayback': 'display',
    'template': 'display',
    'hiddenInOutliner': 'display',
    'useOutlinerColor': 'display',
    'outlinerColor': 'display',

    'boundingBox': 'boundingBox',
    'boundingBoxMin': 'boundingBox',
    'boundingBoxMax': 'boundingBox',
    'boundingBoxSize': 'boundingBox',
    'center': 'boundingBox',

    'matrix': 'matrix',
    'inverseMatrix': 'matrix',
    'worldMatrix': 'matrix',
    'worldInverseMatrix': 'matrix',
    'parentMatrix': 'matrix',
    'parentInverseMatrix': 'matrix',
    'dagLocalMatrix': 'matrix',
    'dagLocalInverseMatrix': 'matrix',
    'xformMatrix': 'matrix',

    'ghosting': 'ghost',
    'ghostingMode': 'ghost',
    'ghostCustomSteps': 'ghost',
    'ghostPreFrames': 'ghost',
    'ghostPostFrames': 'ghost',
    'ghostsStep': 'ghost',
    'ghostFrames': 'ghost',
    'ghostOpacityRange': 'ghost',
    'ghostFarOpacity': 'ghost',
    'ghostNearOpacity': 'ghost',
    'ghostColorPre': 'ghost',
    'ghostColorPost': 'ghost',
    'ghostDriver': 'ghost',
    'ghostUseDriver': 'ghost',

    'minTransLimit': 'transformLimit',
    'maxTransLimit': 'transformLimit',
    'minTransLimitEnable': 'transformLimit',
    'maxTransLimitEnable': 'transformLimit',
    'minRotLimit': 'transformLimit',
    'maxRotLimit': 'transformLimit',
    'minRotLimitEnable': 'transformLimit',
    'maxRotLimitEnable': 'transformLimit',
    'minScaleLimit': 'transformLimit',
    'maxScaleLimit': 'transformLimit',
    'minScaleLimitEnable': 'transformLimit',
    'maxScaleLimitEnable': 'transformLimit',

    'message': 'nodeBehavior',
    'caching': 'nodeBehavior',
    'frozen': 'nodeBehavior',
    'isHistoricallyInteresting': 'nodeBehavior',
    'nodeState': 'nodeBehavior',
    'binMembership': 'nodeBehavior',
    'affects': 'nodeBehavior',
    'affectedBy': 'nodeBehavior',

    'rotatePivot': 'pivot',
    'rotatePivotTranslate': 'pivot',
    'scalePivot': 'pivot',
    'scalePivotTranslate': 'pivot',
    'transMinusRotatePivot': 'pivot',
    'displayScalePivot': 'pivot',
    'displayRotatePivot': 'pivot',

    'geometry': 'mesh',
    'intermediateObject': 'mesh',
    'worldMesh': 'mesh',
    'outMesh': 'mesh',
    'inMesh': 'mesh',

}

DEFAULT_CATEGORY = 'unknown'

CATEGORY_INFO = {
    'transform': {
        'position': 0,
        'expanded': True,
    },
    'transformLimit': {
        'position': 10,
    },
    'mesh': {
        'position': 20,
    },
    'display': {
        'position': 30,
    },
    'matrix': {
        'position': 40,
    },
    'ghost': {
        'position': 50,
    },
    'pivot': {
        'position': 60,
    },
    'boundingBox': {
        'position': 70,
    },
    'nodeBehavior': {
        'position': 80,
    },
    DEFAULT_CATEGORY: {
        'position': 10_000,
    },
}

ATTRIBUTE_NAME_TO_WIDGET_CLS = {
    'outlinerColor': RGBWidget
}

DEFAULT_WIDGET_CLS = UnknownWidget

ATTRIBUTE_TYPE_TO_WIDGET_CLS = {
    'string': StrWidget,
    'float': FloatWidget,
    'doubleLinear': FloatWidget,
    'doubleAngle': FloatWidget,
    'double': 'float',
    'int': IntWidget,
    'long': IntWidget,
    'short': IntWidget,
    'byte': IntWidget,
    'bool': BoolWidget,
    'enum': EnumWidget,
    'message': MessageWidget,
    'vector3float': Vector3FloatWidget,
    'float3': Vector3FloatWidget,
    'double3': Vector3FloatWidget,
    'mesh': MeshWidget,
}
