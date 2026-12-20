from PySide2 import QtWidgets, QtCore, QtGui
from maya import cmds
from . import utils

BACKGROUND_WIDGET_COLOR = QtGui.QColor(35, 35, 35)
WIDGET_MINIMUM_WIDTH = 100


class PlugStateWidget(QtWidgets.QLabel):
    class STATE:
        NONE = 0
        LOCKED = 1
        CONNECTED = 2
        KEYED = 3
        KEYED_ON_FRAME = 4
        CONSTRAINED = 5
        PAIR_BLENDED = 6
        EXPRESSIONED = 7

    STATE_TO_COLOR = {
        STATE.NONE: (0, 0, 0, 0),
        STATE.LOCKED: (125, 125, 125, 255),
        STATE.KEYED: (200, 0, 0, 255),
        STATE.KEYED_ON_FRAME: (255, 0, 0, 255),
        STATE.CONSTRAINED: (0, 255, 255, 255),
        STATE.EXPRESSIONED: (125, 0, 255, 255),
        STATE.PAIR_BLENDED: (0, 255, 0, 255),
        STATE.CONNECTED: (255, 255, 0, 255),
    }

    STATE_TO_LABEL = {
        STATE.NONE: '',
        STATE.LOCKED: 'locked',
        STATE.KEYED: 'keyed',
        STATE.KEYED_ON_FRAME: 'keyed (on frame)',
        STATE.CONSTRAINED: 'constrained',
        STATE.EXPRESSIONED: 'expression',
        STATE.PAIR_BLENDED: 'pair blend',
        STATE.CONNECTED: 'connected',
    }

    def __init__(self, width: int = 8, height: int = 32):
        super().__init__()
        self.width = width
        self.height = height

        self.set_state(self.STATE.NONE)

    def set_state(self, state: int):
        color = self.STATE_TO_COLOR[state]
        pixmap = QtGui.QPixmap(QtCore.QSize(self.width, self.height))
        pixmap.fill(QtGui.QColor(*color))
        self.setPixmap(pixmap)

        label = self.STATE_TO_LABEL[state]
        if label:
            self.setToolTip(label)


class VectorWidget(QtWidgets.QWidget):
    valuesChanged = QtCore.Signal(tuple)

    def __init__(
            self,
            minimum: int | float = -1_000_000,
            maximum: int | float = 1_000_000,
            step: int | float = 0.1,
            size: int = 3,
            value_type: type = float,
            title: str = ''
    ):
        super().__init__()

        if value_type is float:
            spinbox_cls = DoubleSpinBox
        elif value_type is int:
            spinbox_cls = SpinBox
        else:
            raise Exception(f'Type {type.__name__} is not valid. Expect int, float')

        self.spinboxes = list()
        for _ in range(size):
            spinbox = spinbox_cls()
            spinbox.setFixedWidth(WIDGET_MINIMUM_WIDTH)
            spinbox.setMinimum(minimum)
            spinbox.setMaximum(maximum)
            spinbox.setSingleStep(step)
            spinbox.valueChanged.connect(self.on_value_changed)

            self.spinboxes.append(spinbox)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.setSizeConstraint(main_layout.SetFixedSize)
        main_layout.setAlignment(QtCore.Qt.AlignLeft)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        if title:
            label = QtWidgets.QLabel(title)
            label.setFixedWidth(WIDGET_MINIMUM_WIDTH)
            main_layout.addWidget(label)
        for spinbox in self.spinboxes:
            main_layout.addWidget(spinbox)

        self.setLayout(main_layout)

    def on_value_changed(self):
        self.valuesChanged.emit(self.get_values())

    def get_values(self) -> list:
        values = [x.value() for x in self.spinboxes]
        return values

    def set_values(self, values: list | tuple):
        if len(values) != len(self.spinboxes):
            raise Exception(f'Got {len(values)}, expect {len(self.spinboxes)} values')

        for spinbox, value in zip(self.spinboxes, values):
            spinbox.setValue(value)


class RGBWidget(QtWidgets.QWidget):
    valuesChanged = QtCore.Signal(tuple)

    def __init__(self, step=0.01, preview_size=(32, 32)):
        super().__init__()

        self.preview_size = preview_size

        self.color_preview_label = QtWidgets.QLabel()

        self.vector3_float_widget = VectorWidget(
            minimum=0,
            maximum=1,
            step=step,
            size=3,
            value_type=float,
        )
        self.vector3_float_widget.valuesChanged.connect(self.on_values_changed)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.setAlignment(QtCore.Qt.AlignLeft)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.color_preview_label, stretch=0)
        main_layout.addWidget(self.vector3_float_widget, stretch=0)

        self.setLayout(main_layout)

        self.update_color_preview()

    def update_color_preview(self):
        values = [
            x * 255 for x in self.get_values()
        ]
        pixmap = QtGui.QPixmap(*self.preview_size)
        pixmap.fill(QtGui.QColor(*values))
        self.color_preview_label.setPixmap(pixmap)

    def on_values_changed(self):
        self.update_color_preview()
        self.valuesChanged.emit(self.get_values())

    def set_values(self, values):
        self.vector3_float_widget.set_values(values)

    def get_values(self):
        return self.vector3_float_widget.get_values()


class IndexColorWidget(QtWidgets.QWidget):
    valueChanged = QtCore.Signal(int)

    def __init__(self, preview_size=(32, 32)):
        super().__init__()

        self.preview_size = preview_size

        self.color_preview_label = QtWidgets.QLabel()

        self.index_color_spin_box = SpinBox()
        self.index_color_spin_box.setMinimum(0)
        self.index_color_spin_box.setMaximum(31)
        self.index_color_spin_box.valueChanged.connect(self.on_value_changed)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.setAlignment(QtCore.Qt.AlignLeft)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.color_preview_label, stretch=0)
        main_layout.addWidget(self.index_color_spin_box, stretch=0)

        self.setLayout(main_layout)

        self.update_color_preview()

    def update_color_preview(self):
        values = [
            x * 255 for x in
            cmds.colorIndex(self.index_color_spin_box.value(), q=True)
        ]
        pixmap = QtGui.QPixmap(*self.preview_size)
        pixmap.fill(QtGui.QColor(*values))
        self.color_preview_label.setPixmap(pixmap)

    def on_value_changed(self):
        self.update_color_preview()
        self.valueChanged.emit(self.get_value())

    def set_value(self, value):
        self.index_color_spin_box.setValue(value)

    def get_value(self):
        return self.index_color_spin_box.value()


class MatrixWidget(QtWidgets.QWidget):
    valuesChanged = QtCore.Signal(tuple)

    def __init__(self):
        super().__init__()

        self.t_vector_widget = VectorWidget(title='translate', size=3, value_type=float)
        self.r_vector_widget = VectorWidget(title='rotate', size=3, value_type=float)
        self.s_vector_widget = VectorWidget(title='scale', size=3, value_type=float)
        self.shear_vector_widget = VectorWidget(title='shear', size=3, value_type=float)

        self.x_vector_widget = VectorWidget(size=4, value_type=float)
        self.x_vector_widget.valuesChanged.connect(self.on_matrix_values_changed)
        self.y_vector_widget = VectorWidget(size=4, value_type=float)
        self.y_vector_widget.valuesChanged.connect(self.on_matrix_values_changed)
        self.z_vector_widget = VectorWidget(size=4, value_type=float)
        self.z_vector_widget.valuesChanged.connect(self.on_matrix_values_changed)
        self.p_vector_widget = VectorWidget(size=4, value_type=float)
        self.p_vector_widget.valuesChanged.connect(self.on_matrix_values_changed)

        transformation_layout = QtWidgets.QVBoxLayout()
        transformation_layout.setAlignment(QtCore.Qt.AlignLeft)
        transformation_layout.setSpacing(0)
        transformation_layout.setContentsMargins(0, 0, 0, 0)
        transformation_layout.addWidget(self.t_vector_widget, stretch=0)
        transformation_layout.addWidget(self.r_vector_widget, stretch=0)
        transformation_layout.addWidget(self.s_vector_widget, stretch=0)
        transformation_layout.addWidget(self.shear_vector_widget, stretch=0)

        matrix_layout = QtWidgets.QVBoxLayout()
        matrix_layout.setAlignment(QtCore.Qt.AlignLeft)
        matrix_layout.setSpacing(0)
        matrix_layout.setContentsMargins(0, 0, 0, 0)
        matrix_layout.addWidget(self.x_vector_widget, stretch=0)
        matrix_layout.addWidget(self.y_vector_widget, stretch=0)
        matrix_layout.addWidget(self.z_vector_widget, stretch=0)
        matrix_layout.addWidget(self.p_vector_widget, stretch=0)

        matrix_layout_widget = utils.create_passthrough_widget(matrix_layout)
        transformation_layout_widget = utils.create_passthrough_widget(transformation_layout)

        tab_widget = QtWidgets.QTabWidget()
        tab_widget.addTab(transformation_layout_widget, 'composition')
        tab_widget.addTab(matrix_layout_widget, 'matrix')

        main_layout = QtWidgets.QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setAlignment(QtCore.Qt.AlignLeft)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(tab_widget, stretch=0)

        self.setLayout(main_layout)

    def on_composition_values_changed(self):
        ...

    def on_matrix_values_changed(self):
        self.valuesChanged.emit(self.get_values())

    def get_values(self):
        x_vector = self.x_vector_widget.get_values()
        y_vector = self.y_vector_widget.get_values()
        z_vector = self.z_vector_widget.get_values()
        p_vector = self.p_vector_widget.get_values()

        values = [
            *x_vector,
            *y_vector,
            *z_vector,
            *p_vector,
        ]
        return values

    def set_values(self, values):
        self.x_vector_widget.set_values(values[:4])
        self.y_vector_widget.set_values(values[4:8])
        self.z_vector_widget.set_values(values[8:12])
        self.p_vector_widget.set_values(values[12:])


class SpinBox(QtWidgets.QSpinBox):

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.setButtonSymbols(self.ButtonSymbols.NoButtons)
        self.setFixedWidth(WIDGET_MINIMUM_WIDTH)

        palette = self.palette()
        palette.setColor(QtGui.QPalette.ColorRole.Base, BACKGROUND_WIDGET_COLOR)
        self.setPalette(palette)


class DoubleSpinBox(QtWidgets.QDoubleSpinBox):

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.setButtonSymbols(self.ButtonSymbols.NoButtons)
        self.setFixedWidth(WIDGET_MINIMUM_WIDTH)
        palette = self.palette()
        palette.setColor(QtGui.QPalette.ColorRole.Base, BACKGROUND_WIDGET_COLOR)
        self.setPalette(palette)
