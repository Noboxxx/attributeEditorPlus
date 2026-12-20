import json
from PySide2 import QtWidgets, QtCore, QtGui
from PySide2.QtWidgets import QVBoxLayout
from maya import cmds
from . import plug_widgets as pw
from .xnode import XPlug, XNode, XDATA_TYPE_TO_LABEL, XATTRIBUTE_TYPE_TO_LABEL
from . import utils
from . import xui


class AddAttributeDialog(QtWidgets.QDialog):
    COMMON_ATTRIBUTE_TYPE_TO_LABEL = {
        'double': 'float',
        'long': 'integer',
        'bool': 'boolean',
        'enum': 'enum',
        'double3': 'vector3',
    }

    COMMON_DATA_TYPE_TO_LABEL = {
        'string': 'string',
    }

    def __init__(self, parent=None):
        if parent is None:
            parent = xui.get_maya_main_window()
        super().__init__(parent)

        self.setWindowTitle('Add Attribute')

        self.attribute_name_line = QtWidgets.QLineEdit()

        self.attribute_type_combo = QtWidgets.QComboBox()
        self.advanced_types_check = QtWidgets.QCheckBox('advanced')
        self.advanced_types_check.clicked.connect(self.reload_attribute_type_combo)

        type_layout = QtWidgets.QHBoxLayout()
        type_layout.addWidget(self.attribute_type_combo, stretch=1)
        type_layout.addWidget(self.advanced_types_check)

        form_layout = QtWidgets.QFormLayout()
        form_layout.addRow('name', self.attribute_name_line)
        form_layout.addRow('type', type_layout)

        main_layout = QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.setAlignment(QtCore.Qt.AlignTop)

        self.setLayout(main_layout)

        self.reload()

    def reload(self):
        self.reload_attribute_type_combo()

    def reload_attribute_type_combo(self):
        self.attribute_type_combo.clear()

        is_advanced_types = self.advanced_types_check.isChecked()

        if is_advanced_types:
            flag_attribute_data = (
                ('attributeType', 'at', XATTRIBUTE_TYPE_TO_LABEL),
                ('dataType', 'dt', XDATA_TYPE_TO_LABEL),
            )
        else:
            flag_attribute_data = (
                ('attributeType', 'at', self.COMMON_ATTRIBUTE_TYPE_TO_LABEL),
                ('dataType', 'dt', self.COMMON_DATA_TYPE_TO_LABEL),
            )

        for flag, flag_short_name, attribute_data in flag_attribute_data:
            for attribute_type, attribute_type_label in attribute_data.items():
                if is_advanced_types:
                    label = f'{flag_short_name} - {attribute_type} ({attribute_type_label})'
                else:
                    label = attribute_type_label
                self.attribute_type_combo.addItem(label, userData=(flag, attribute_type))


class AttributeTreeWidget(QtWidgets.QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setSelectionMode(self.SelectionMode.ExtendedSelection)
        self.setHeaderLabels(('attribute', 'value'))
        self.setIndentation(self.indentation() // 2)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # self.setRootIsDecorated(False)

        self.category_items = dict()
        self.plug_items = dict()
        self.plug_widgets = dict()

        palette = self.palette()
        palette.setColor(
            QtGui.QPalette.ColorRole.Base,
            QtGui.QColor(50, 50, 50)
        )
        self.setPalette(palette)

        self.copy_selected_plug_names_action = QtWidgets.QAction('Copy plug name', self)
        self.copy_selected_plug_names_action.setEnabled(False)

        self.copy_selected_attribute_names_action = QtWidgets.QAction('Copy attribute name', self)
        self.copy_selected_attribute_names_action.triggered.connect(self.copy_selected_attribute_names)

        self.copy_selected_attribute_types_action = QtWidgets.QAction('Copy attribute type', self)
        self.copy_selected_attribute_types_action.setEnabled(False)

        self.copy_selected_attribute_values_action = QtWidgets.QAction('Copy plug value', self)
        self.copy_selected_attribute_values_action.setEnabled(False)

        self.copy_selected_attribute_info_action = QtWidgets.QAction('Copy plug info', self)
        self.copy_selected_attribute_info_action.setEnabled(False)

        self.reset_selected_attributes_action = QtWidgets.QAction('Reset', self)
        self.reset_selected_attributes_action.triggered.connect(self.set_selected_attributes_to_default)

        self.key_selected_attributes_action = QtWidgets.QAction('Key', self)
        self.key_selected_attributes_action.setEnabled(False)

        self.toggle_lock_selected_attributes_action = QtWidgets.QAction('Lock (toggle)', self)
        self.toggle_lock_selected_attributes_action.setEnabled(False)

        self.toggle_mute_selected_attributes_action = QtWidgets.QAction('Mute (toggle)', self)
        self.toggle_mute_selected_attributes_action.setEnabled(False)

        self.toggle_keyable_selected_attributes_action = QtWidgets.QAction('Keyable (toggle)', self)
        self.toggle_keyable_selected_attributes_action.setEnabled(False)

        self.break_connection_selected_attributes_action = QtWidgets.QAction('Break connection', self)
        self.break_connection_selected_attributes_action.setEnabled(False)

        self.select_sources_action = QtWidgets.QAction('Select sources', self)
        self.select_sources_action.setEnabled(False)

        self.select_destinations_action = QtWidgets.QAction('Select destinations', self)
        self.select_destinations_action.setEnabled(False)

        self.delete_selected_attributes_action = QtWidgets.QAction('Delete Attribute', self)
        self.delete_selected_attributes_action.setEnabled(False)

        self.edit_selected_attributes_action = QtWidgets.QAction('Edit Attribute', self)
        self.edit_selected_attributes_action.setEnabled(False)

        self.add_attributes_action = QtWidgets.QAction('Create Attribute', self)
        self.add_attributes_action.triggered.connect(self.open_add_attribute_dialog)

        self.copy_menu = QtWidgets.QMenu('Copy', self)
        self.copy_menu.addAction(self.copy_selected_plug_names_action)
        self.copy_menu.addAction(self.copy_selected_attribute_names_action)
        self.copy_menu.addAction(self.copy_selected_attribute_types_action)
        self.copy_menu.addAction(self.copy_selected_attribute_values_action)
        self.copy_menu.addAction(self.copy_selected_attribute_info_action)

        self.set_menu = QtWidgets.QMenu('Set', self)
        self.set_menu.addAction(self.reset_selected_attributes_action)
        self.set_menu.addAction(self.key_selected_attributes_action)
        self.set_menu.addAction(self.break_connection_selected_attributes_action)
        self.set_menu.addAction(self.toggle_lock_selected_attributes_action)
        self.set_menu.addAction(self.toggle_keyable_selected_attributes_action)
        self.set_menu.addAction(self.toggle_mute_selected_attributes_action)

        self.select_menu = QtWidgets.QMenu('Select', self)
        self.select_menu.addAction(self.select_sources_action)
        self.select_menu.addAction(self.select_destinations_action)

        self.edit_menu = QtWidgets.QMenu('Edit', self)
        self.edit_menu.addAction(self.add_attributes_action)
        self.edit_menu.addAction(self.edit_selected_attributes_action)
        self.edit_menu.addAction(self.delete_selected_attributes_action)

    def open_add_attribute_dialog(self):
        ui = AddAttributeDialog(self)
        ui.show()
        return ui

    def clear(self):
        super().clear()
        self.plug_items.clear()
        self.plug_widgets.clear()
        self.category_items.clear()

    def add_plug(self, plug: str, parent_item: QtWidgets.QTreeWidgetItem):
        plug_info_str = json.dumps(XPlug.get_info(plug), indent=4)
        tool_tip = f'{XPlug.get_attribute(plug)} = {plug_info_str}'

        plug_item = QtWidgets.QTreeWidgetItem()
        plug_item.setSizeHint(0, QtCore.QSize(0, 35))
        plug_item.setText(0, XPlug.get_attribute_nice_name(plug))
        plug_item.setToolTip(0, tool_tip)

        plug_widget = pw.get_plug_widget(plug)

        parent_item.addChild(plug_item)

        self.plug_items[plug] = plug_item
        self.plug_widgets[plug] = plug_widget

        self.setItemWidget(plug_item, 1, plug_widget)

        plug_children = XPlug.get_children(plug)
        for plug_child in plug_children:
            self.add_plug(plug_child, plug_item)

    def add_category_item(self, category: str):
        category_item = QtWidgets.QTreeWidgetItem()
        category_item.setSizeHint(0, QtCore.QSize(0, 35))
        category_item.setText(0, category)
        self.addTopLevelItem(category_item)
        self.category_items[category] = category_item

        font = category_item.font(0)
        font.setBold(True)
        category_item.setFont(0, font)

        expanded = pw.CATEGORY_INFO[category].get('expanded', False)
        category_item.setExpanded(expanded)

        return category_item

    def contextMenuEvent(self, event):
        main_menu = QtWidgets.QMenu(self)
        main_menu.addMenu(self.set_menu)
        main_menu.addMenu(self.select_menu)
        main_menu.addMenu(self.edit_menu)
        main_menu.addMenu(self.copy_menu)

        main_menu.exec_(event.globalPos())

    def set_selected_attributes_to_default(self):
        for item in self.selectedItems():
            widget = self.itemWidget(item, 1)
            if isinstance(widget, pw.PlugWidget):
                default_value = XPlug.get_default_value(widget.plug)
                if default_value is not None:
                    widget.set_value(default_value)

    def copy_selected_attribute_names(self):
        attribute_names = list()
        for item in self.selectedItems():
            widget = self.itemWidget(item, 1)
            if isinstance(widget, pw.PlugWidget):
                attribute_names.append(XPlug.get_attribute(widget.plug))

        utils.copy_to_clipboard(', '.join(attribute_names))

    def filter_attributes(self, text, show_non_keyable, show_locked):
        text_split = [
            x.strip().lower() for x in text.split(',')
            if x.strip()
        ]

        name_filters = list()
        type_filters = list()
        for text in text_split:
            if text.startswith('#'):
                type_filters.append(text[1:])
            else:
                name_filters.append(text)

        for plug, plug_item in self.plug_items.items():
            plug_children = XPlug.get_children(plug)

            # non-keyable
            if plug_children:
                is_non_keyable = all(not XPlug.is_keyable(x) for x in plug_children)
            else:
                is_non_keyable = not XPlug.is_keyable(plug)

            # locked
            if plug_children:
                is_locked = all(XPlug.is_locked(x) for x in plug_children)
            else:
                is_locked = XPlug.is_locked(plug)

            if not show_non_keyable and is_non_keyable:
                is_visible = False
            elif not show_locked and is_locked:
                is_visible = False
            else:
                is_visible = True

            plug_item.setHidden(not is_visible)

            # plug_widget = self.plug_widgets[plug]
            # attribute_name = XPlug.get_attribute(plug_widget.plug).lower()
            # attribute_type = XPlug.get_type(plug_widget.plug).lower()
            #
            # in_name_filters = utils.items_in_value(name_filters, attribute_name)
            # in_type_filters = utils.items_in_value(type_filters, attribute_type)
            #
            # is_visible = (
            #         (in_name_filters or not name_filters)
            #         and
            #         (in_type_filters or not type_filters)
            # )
            #
            # if show_non_keyable and is_visible:
            #     is_visible = not XPlug.is_keyable(plug)
            #
            # if show_locked and is_visible:
            #     is_visible = XPlug.is_locked(plug)
            #

        for category_item in self.category_items.values():
            visible_plug_items = [
                category_item.child(i) for i in range(category_item.childCount())
                if not category_item.child(i).isHidden()
            ]
            category_item.setHidden(not visible_plug_items)


class AttributeEditorPlus(QtWidgets.QWidget):

    def __init__(self):
        super().__init__()

        self.selected_nodes_line = QtWidgets.QLineEdit()
        self.selected_nodes_line.setReadOnly(True)

        self.selected_nodes_list = QtWidgets.QListWidget()

        self.attribute_tree = AttributeTreeWidget()

        self.attribute_filter_line = QtWidgets.QLineEdit()
        self.attribute_filter_line.setPlaceholderText('attribute filter (#types, names): #matrix, world')
        self.attribute_filter_line.textChanged.connect(self.reload_attribute_filtering)

        self.non_keyable_checkbox = QtWidgets.QCheckBox('non-keyable')
        self.non_keyable_checkbox.clicked.connect(self.reload_attribute_filtering)

        self.locked_checkbox = QtWidgets.QCheckBox('locked')
        self.locked_checkbox.setChecked(True)
        self.locked_checkbox.clicked.connect(self.reload_attribute_filtering)

        filter_layout = QtWidgets.QHBoxLayout()
        filter_layout.addWidget(self.attribute_filter_line)
        filter_layout.addWidget(self.non_keyable_checkbox)
        filter_layout.addWidget(self.locked_checkbox)

        # scroll_area = QtWidgets.QScrollArea()
        # scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # scroll_area.setWidgetResizable(True)
        # scroll_area.setWidget(self.attribute_tree)

        menu_bar = QtWidgets.QMenuBar(self)
        menu_bar.addMenu(self.attribute_tree.set_menu)
        menu_bar.addMenu(self.attribute_tree.select_menu)
        menu_bar.addMenu(self.attribute_tree.edit_menu)
        menu_bar.addMenu(self.attribute_tree.copy_menu)

        main_layout = QtWidgets.QVBoxLayout()
        main_layout.addWidget(self.selected_nodes_line)
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.attribute_tree)
        main_layout.setMenuBar(menu_bar)

        self.setLayout(main_layout)

        self.script_jobs = [
            utils.ScriptJob(event_name='SelectionChanged', func=self.reload),
        ]

    def reload_attribute_filtering(self):
        text = self.attribute_filter_line.text()
        show_non_keyable = self.non_keyable_checkbox.isChecked()
        show_locked = self.locked_checkbox.isChecked()
        self.attribute_tree.filter_attributes(text, show_non_keyable, show_locked)

    def reload_nodes(self, node_paths):
        node_names = [XNode.get_name(node_path) for node_path in node_paths]
        self.selected_nodes_line.setText(', '.join(node_names))
        # self.selected_nodes_line.setToolTip('\n'.join(nodes.get_full_names()))

        self.selected_nodes_list.clear()
        for node_path in node_paths:
            list_item = QtWidgets.QListWidgetItem()
            list_item.setText(node_path)

            self.selected_nodes_list.addItem(list_item)

    def reload_attributes(self, node):
        self.attribute_tree.clear()

        if node is None:
            return

        category_to_plugs = dict()
        plugs = XNode.get_top_level_plugs(node)
        for plug in plugs:
            attribute = XPlug.get_attribute(plug)

            if XPlug.is_user_defined(plug):
                category = 'userDefined'
            else:
                category = pw.ATTRIBUTE_TO_CATEGORY.get(attribute, pw.DEFAULT_CATEGORY)

            if category not in category_to_plugs:
                category_to_plugs[category] = list()

            category_to_plugs[category].append(plug)

        category_to_plugs = dict(
            sorted(
                category_to_plugs.items(),
                key=lambda kv: pw.CATEGORY_INFO[kv[0]]['position']
            )
        )

        for category, plugs in category_to_plugs.items():
            category_item = self.attribute_tree.add_category_item(category)
            for plug in plugs:
                self.attribute_tree.add_plug(plug, category_item)

        self.reload_attribute_filtering()

    def reload(self):
        selection = cmds.ls(sl=True, long=True)
        self.reload_nodes(selection)

        node = selection[-1] if selection else None
        self.reload_attributes(node)

    def hideEvent(self, event):
        for script_job in self.script_jobs:
            script_job.stop()

        super().hideEvent(event)

    def showEvent(self, event):
        for script_job in self.script_jobs:
            script_job.start()

        super().showEvent(event)


class AttributeEditorPlusWindow(xui.DockableWidget):

    def __init__(self, parent=None):
        if parent is None:
            parent = utils.get_maya_main_window()
        super().__init__(parent)

        self.setWindowTitle('Attribute Editor +')

        widget = AttributeEditorPlus()
        widget.reload()

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(widget)

        self.resize(750, 1500)


def open_attribute_editor_plus():
    from maya.api import OpenMaya as om

    # generic data types (string, matrix, mesh, nurbsCurve...)
    data_types = {k: v for k, v in vars(om.MFnData).items() if k.startswith("k")}
    for name, value in sorted(data_types.items(), key=lambda x: x[1]):
        print(value, name)

    # numeric types (float3, double2, int...)
    num_types = {k: v for k, v in vars(om.MFnNumericData).items() if k.startswith("k")}
    for name, value in sorted(num_types.items(), key=lambda x: x[1]):
        print(value, name)
    ui = AttributeEditorPlusWindow.open_in_workspace()
    return ui
