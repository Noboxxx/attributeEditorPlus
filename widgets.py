from PySide2 import QtWidgets, QtCore, QtGui
from maya import cmds


class Vector3FloatWidget(QtWidgets.QWidget):
    valuesChanged = QtCore.Signal(float, float, float)

    def __init__(
            self,
            minimum=-1_000_000,
            maximum=1_000_000,
            step=0.1,
    ):
        super().__init__()

        self.x_spinbox = QtWidgets.QDoubleSpinBox()
        self.x_spinbox.setMinimum(minimum)
        self.x_spinbox.setMaximum(maximum)
        self.x_spinbox.setSingleStep(step)
        self.x_spinbox.valueChanged.connect(self.on_value_changed)

        self.y_spinbox = QtWidgets.QDoubleSpinBox()
        self.y_spinbox.setMinimum(minimum)
        self.y_spinbox.setMaximum(maximum)
        self.y_spinbox.setSingleStep(step)
        self.y_spinbox.valueChanged.connect(self.on_value_changed)

        self.z_spinbox = QtWidgets.QDoubleSpinBox()
        self.z_spinbox.setMinimum(minimum)
        self.z_spinbox.setMaximum(maximum)
        self.z_spinbox.setSingleStep(step)
        self.z_spinbox.valueChanged.connect(self.on_value_changed)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.addWidget(self.x_spinbox)
        main_layout.addWidget(self.y_spinbox)
        main_layout.addWidget(self.z_spinbox)

        self.setLayout(main_layout)

    def on_value_changed(self):
        self.valuesChanged.emit(*self.get_values())

    def get_values(self):
        x = self.x_spinbox.value()
        y = self.y_spinbox.value()
        z = self.z_spinbox.value()
        return x, y, z

    def set_values(self, values):
        self.x_spinbox.setValue(values[0])
        self.y_spinbox.setValue(values[1])
        self.z_spinbox.setValue(values[2])


class RGBWidget(QtWidgets.QWidget):
    valuesChanged = QtCore.Signal(float, float, float)

    def __init__(self, step=0.01, preview_size=(32, 32)):
        super().__init__()

        self.preview_size = preview_size

        self.color_preview_label = QtWidgets.QLabel()

        self.vector3_float_widget = Vector3FloatWidget(
            minimum=0,
            maximum=1,
            step=step,
        )
        self.vector3_float_widget.valuesChanged.connect(self.on_values_changed)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.addWidget(self.color_preview_label)
        main_layout.addWidget(self.vector3_float_widget)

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
        values = self.get_values()
        self.update_color_preview()
        self.valuesChanged.emit(*values)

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

        self.index_color_spin_box = QtWidgets.QSpinBox()
        self.index_color_spin_box.setMinimum(0)
        self.index_color_spin_box.setMaximum(31)
        self.index_color_spin_box.valueChanged.connect(self.on_value_changed)

        main_layout = QtWidgets.QHBoxLayout()
        main_layout.addWidget(self.color_preview_label)
        main_layout.addWidget(self.index_color_spin_box)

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
        print('PING')
        self.update_color_preview()
        self.valueChanged.emit(self.index_color_spin_box.value())

    def set_value(self, value):
        self.index_color_spin_box.setValue(value)

    def get_value(self):
        return self.index_color_spin_box.value()


class MatrixWidget(QtWidgets.QWidget):

    def __init__(self):
        super().__init__()