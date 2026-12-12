from PySide2 import QtWidgets, QtGui, QtCore
from . import widgets, utils
from maya import cmds


def get_plug_widget(node: utils.Node, attribute: str):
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

    def __init__(self, node: utils.Node, attribute: str):
        super().__init__()
        self.node = node
        self.attribute = attribute

        self.source_connection_button = QtWidgets.QPushButton('in')
        self.source_connection_button.setMaximumSize(50, 50)

        self.destination_connection_button = QtWidgets.QPushButton('out')
        self.destination_connection_button.setMaximumSize(50, 50)

        self.value_widget = self.create_value_widget()

        is_writable = cmds.attributeQuery(self.attribute, node=self.node, writable=True)
        is_storable = cmds.attributeQuery(self.attribute, node=self.node, storable=True)

        is_locked = cmds.getAttr(self.plug, lock=True)
        if is_locked or not is_writable or not is_storable:
            self.set_enabled(False)

        if not is_writable:
            self.source_connection_button.setVisible(False)

        source_connections = cmds.listConnections(self.plug, source=True, destination=False)
        if not source_connections:
            self.source_connection_button.setEnabled(False)

        destination_connections = cmds.listConnections(self.plug, source=False, destination=True)
        if not destination_connections:
            self.destination_connection_button.setEnabled(False)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.setAlignment(QtCore.Qt.AlignLeft)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.value_widget, stretch=0)
        main_layout.addStretch(stretch=1)
        # main_layout.addWidget(self.source_connection_button)
        # main_layout.addWidget(self.destination_connection_button)

        self.setLayout(main_layout)

    def create_value_widget(self):
        return QtWidgets.QWidget()

    def set_enabled(self, state):
        self.value_widget.setEnabled(state)

    @property
    def default_values(self):
        try:
            default_values = cmds.attributeQuery(self.attribute, node=self.node, listDefault=True)
        except Exception:
            default_values = None

        return default_values

    @property
    def attribute_type(self):
        try:
            attribute_type = cmds.getAttr(self.plug, type=True)
        except Exception:
            attribute_type = None

        if attribute_type is None:
            attribute_type = ''

        return attribute_type

    @property
    def plug(self):
        return f'{self.node}.{self.attribute}'

    @property
    def attribute_nice_name(self):
        return cmds.attributeQuery(self.attribute, node=self.node, niceName=True)

    @property
    def value(self):
        try:
            value = cmds.getAttr(self.plug)
        except Exception:
            value = None

        return value

    def get_info(self):
        info = {
            'longName': self.attribute,
            'type': self.attribute_type,
            # 'attributeType': cmds.addAttr(self.plug, q=True, attributeType=True),
            # 'dataType': cmds.addAttr(self.plug, q=True, dataType=True),
            'value': self.value,
            'writable': cmds.attributeQuery(self.attribute, node=self.node, writable=True),
            'storable': cmds.attributeQuery(self.attribute, node=self.node, storable=True),
            'readable': cmds.attributeQuery(self.attribute, node=self.node, readable=True),
            'defaultValue': self.default_value,
            # 'defaultValue2': cmds.addAttr(self.plug, q=True, defaultValue=True),
        }
        return info

    def get_scene_value(self):
        value = self.value
        if isinstance(value, (list, tuple)):
            return value[0]
        return value

    def set_scene_value(self, *values):
        cmds.setAttr(self.plug, *values)

    def update_scene_value(self):
        widget_value = self.get_value()
        self.set_scene_value(widget_value)

    def get_value(self):
        raise NotImplementedError

    def set_value(self, value):
        raise NotImplementedError

    def update_value(self):
        scene_value = self.get_scene_value()
        self.set_value(scene_value)


class StrWidget(PlugWidget):

    def create_value_widget(self):
        widget = QtWidgets.QLineEdit()
        widget.setMinimumWidth(widgets.WIDGET_MINIMUM_WIDTH * 2)
        palette = widget.palette()
        palette.setColor(
            QtGui.QPalette.ColorRole.Base,
            QtGui.QColor(widgets.BACKGROUND_WIDGET_COLOR)
        )
        widget.setPalette(palette)
        widget.textEdited.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.text()

    def set_value(self, value):
        self.value_widget.setText(value)


class IntWidget(PlugWidget):

    def create_value_widget(self):
        widget = widgets.SpinBox()
        widget.valueChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.value()

    def set_value(self, value):
        self.value_widget.setValue(value)


class FloatWidget(PlugWidget):

    def create_value_widget(self):
        widget = widgets.DoubleSpinBox()
        widget.valueChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.value()

    def set_value(self, value):
        self.value_widget.setValue(value)


class Vector3FloatWidget(PlugWidget):

    def create_value_widget(self):
        widget = widgets.VectorWidget(size=3, value_type=float)
        widget.valuesChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.get_values()

    def set_value(self, value):
        print(self.plug, value)
        self.value_widget.set_values(value)


class BoolWidget(PlugWidget):

    def create_value_widget(self):
        widget = QtWidgets.QCheckBox()

        palette = widget.palette()
        palette.setColor(
            QtGui.QPalette.ColorRole.Base,
            QtGui.QColor(widgets.BACKGROUND_WIDGET_COLOR)
        )

        widget.setPalette(palette)
        widget.stateChanged.connect(self.update_scene_value)

        return widget

    def get_value(self):
        return self.value_widget.isChecked()

    def set_value(self, value):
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

        widget = QtWidgets.QComboBox()
        widget.setMinimumWidth(widgets.WIDGET_MINIMUM_WIDTH)
        widget.addItems(enum_names)
        widget.currentIndexChanged.connect(self.update_scene_value)

        return widget

    def get_value(self):
        return self.value_widget.currentIndex()

    def set_value(self, value):
        self.value_widget.setCurrentIndex(value)


class UnreadableWidget(PlugWidget):

    def create_value_widget(self):
        widget = QtWidgets.QLabel()
        widget.setText(str(self.attribute_type))
        return widget

    def get_value(self):
        return None

    def set_value(self, value):
        ...

    def get_scene_value(self):
        return None

    def set_scene_value(self, value):
        ...


class RGBWidget(PlugWidget):
    def create_value_widget(self):
        widget = widgets.RGBWidget()
        widget.valuesChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.get_values()

    def set_value(self, value):
        self.value_widget.set_values(value)


class IndexColorWidget(PlugWidget):

    def create_value_widget(self):
        widget = widgets.IndexColorWidget()
        widget.valueChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.get_value()

    def set_value(self, value):
        self.value_widget.set_value(value)


class MatrixWidget(PlugWidget):

    def create_value_widget(self):
        widget = widgets.MatrixWidget()
        widget.valuesChanged.connect(self.update_scene_value)
        return widget

    def get_value(self):
        return self.value_widget.get_values()

    def set_value(self, value):
        self.value_widget.set_values(value)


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
    'outlinerColor': RGBWidget,
    'ghostColorPre': RGBWidget,
    'ghostColorPost': RGBWidget,
    'objectColorRGB': RGBWidget,
    'wireColorRGB': RGBWidget,
    'overrideColorRGB': RGBWidget,
    'overrideColor': IndexColorWidget,

}

DEFAULT_WIDGET_CLS = UnreadableWidget

ATTRIBUTE_TYPE_TO_WIDGET_CLS = {
    'string': StrWidget,
    'float': FloatWidget,
    'doubleLinear': FloatWidget,
    'doubleAngle': FloatWidget,
    'double': FloatWidget,
    'int': IntWidget,
    'long': IntWidget,
    'short': IntWidget,
    'byte': IntWidget,
    'bool': BoolWidget,
    'enum': EnumWidget,
    'vector3float': Vector3FloatWidget,
    'float3': Vector3FloatWidget,
    'double3': Vector3FloatWidget,
    'matrix': MatrixWidget,
}
