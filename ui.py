import json
from PySide2 import QtWidgets, QtCore
from PySide2.QtWidgets import QHBoxLayout
from maya import cmds
from . import plug_widgets as pw
from .xnode import XPlug, XNode
from . import utils


class AttributeTreeWidget(QtWidgets.QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setSelectionMode(self.SelectionMode.ExtendedSelection)
        self.setHeaderLabels(('attribute', 'value'))
        self.setIndentation(30)
        self.category_items = dict()
        self.plug_items = dict()
        self.plug_widgets = dict()

    def clear(self):
        super().clear()
        self.plug_items.clear()
        self.plug_widgets.clear()

    def add_plug(self, plug: str, parent_item: QtWidgets.QTreeWidgetItem):
        plug_info_str = json.dumps(XPlug.get_info(plug), indent=4)
        tool_tip = f'{XPlug.get_attribute(plug)} = {plug_info_str}'

        plug_item = QtWidgets.QTreeWidgetItem()
        plug_item.setSizeHint(0, QtCore.QSize(0, 50))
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

    # def get_category_item(self, plug):
    #     attribute = XPlug.get_attribute(plug)
    #     category = pw.ATTRIBUTE_TO_CATEGORY.get(attribute, pw.DEFAULT_CATEGORY)
    #
    #     if category in self.category_items:
    #         return self.category_items[category]
    #
    #     category_item = QtWidgets.QTreeWidgetItem()
    #     category_item.setSizeHint(0, QtCore.QSize(0, 50))
    #     category_item.setText(0, category)
    #     self.addTopLevelItem(category_item)
    #     self.category_items[category] = category_item
    #
    #     expanded = pw.CATEGORY_INFO[category].get('expanded', False)
    #     category_item.setExpanded(expanded)
    #     return category_item

    def add_category_item(self, category: str):
        category_item = QtWidgets.QTreeWidgetItem()
        category_item.setSizeHint(0, QtCore.QSize(0, 50))
        category_item.setText(0, category)
        self.addTopLevelItem(category_item)
        self.category_items[category] = category_item

        expanded = pw.CATEGORY_INFO[category].get('expanded', False)
        category_item.setExpanded(expanded)

        return category_item

    # def add_plug_widget(self, plug_widget: pw.PlugWidget, category_item: QtWidgets.QTreeWidgetItem):
    #     plug_info_str = json.dumps(XPlug.get_info(plug_widget.plug), indent=4)
    #     tool_tip = f'{XPlug.get_attribute(plug_widget.plug)} = {plug_info_str}'
    #
    #     plug_item = QtWidgets.QTreeWidgetItem()
    #     plug_item.setSizeHint(0, QtCore.QSize(0, 50))
    #     plug_item.setText(0, XPlug.get_attribute_nice_name(plug_widget.plug))
    #     plug_item.setToolTip(0, tool_tip)
    #
    #     category_item.addChild(plug_item)
    #     self.plug_items[plug_widget.plug] = plug_item
    #     self.plug_widgets[plug_widget.plug] = plug_widget
    #
    #     self.setItemWidget(plug_item, 1, plug_widget)
    #     return plug_item

    def contextMenuEvent(self, event):
        copy_selected_attribute_names_action = QtWidgets.QAction(
            'Copy attribute names',
            self
        )
        copy_selected_attribute_names_action.triggered.connect(self.copy_selected_attribute_names)

        set_selected_attributes_to_default_action = QtWidgets.QAction(
            'Set to Default',
            self
        )
        set_selected_attributes_to_default_action.triggered.connect(self.set_selected_attributes_to_default)

        menu = QtWidgets.QMenu(self)
        menu.addAction(set_selected_attributes_to_default_action)
        menu.addAction(copy_selected_attribute_names_action)
        menu.exec_(event.globalPos())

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

        utils.copy_to_clipboard(str(attribute_names))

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
        self.attribute_filter_line.setPlaceholderText('attribute filter (types, names): #matrix, world')
        self.attribute_filter_line.textChanged.connect(self.reload_attribute_filtering)

        self.non_keyable_checkbox = QtWidgets.QCheckBox('non-keyable')
        self.non_keyable_checkbox.clicked.connect(self.reload_attribute_filtering)

        self.locked_checkbox = QtWidgets.QCheckBox('locked')
        self.locked_checkbox.clicked.connect(self.reload_attribute_filtering)

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(self.attribute_filter_line)
        filter_layout.addWidget(self.non_keyable_checkbox)
        filter_layout.addWidget(self.locked_checkbox)

        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.attribute_tree)

        main_layout = QtWidgets.QVBoxLayout()
        main_layout.addWidget(self.selected_nodes_line)
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(scroll_area)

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


class AttributeEditorPlusWindow(QtWidgets.QDialog):

    def __init__(self, parent=None):
        if parent is None:
            parent = utils.get_maya_main_window()
        super().__init__(parent)

        self.setWindowTitle('Attribute Editor +')

        widget = AttributeEditorPlus()
        widget.reload()

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.addWidget(widget)

        self.resize(1000, 1500)


def open_attribute_editor_plus():
    ui = AttributeEditorPlusWindow()
    ui.show()
    return ui
