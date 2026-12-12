import json
from PySide2 import QtWidgets, QtGui, QtCore
from maya import cmds
from . import plug_widgets as pw
from . import utils
from .utils import items_in_value


# class AttributeLayout(QtWidgets.QFormLayout):
#
#     def clear(self):
#         for index in reversed(range(self.count())):
#             widget = self.itemAt(index).widget()
#             widget.deleteLater()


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

    def add_category_item(self, name: str, expanded: bool):
        category_item = QtWidgets.QTreeWidgetItem()
        category_item.setSizeHint(0, QtCore.QSize(0, 50))
        category_item.setText(0, name)
        self.addTopLevelItem(category_item)
        self.category_items[name] = category_item

        category_item.setExpanded(expanded)

        return category_item

    def add_plug_widget(self, plug_widget: pw.PlugWidget, category_item: QtWidgets.QTreeWidgetItem):
        tool_tip = f'{plug_widget.attribute} = {json.dumps(plug_widget.get_info(), indent=4)}'

        plug_item = QtWidgets.QTreeWidgetItem()
        plug_item.setSizeHint(0, QtCore.QSize(0, 50))
        plug_item.setText(0, plug_widget.attribute_nice_name)
        plug_item.setToolTip(0, tool_tip)

        category_item.addChild(plug_item)
        self.plug_items[plug_widget.plug] = plug_item
        self.plug_widgets[plug_widget.plug] = plug_widget

        self.setItemWidget(plug_item, 1, plug_widget)
        return plug_item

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
                if widget.default_value is not None:
                    print(widget.plug, widget.attribute_type, widget.default_value)
                    widget.set_value(widget.default_value)

    def copy_selected_attribute_names(self):
        attribute_names = list()
        for item in self.selectedItems():
            widget = self.itemWidget(item, 1)
            if isinstance(widget, pw.PlugWidget):
                attribute_names.append(widget.attribute)

        utils.copy_to_clipboard(str(attribute_names))

    def filter_attributes_by_pattern(self, text):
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
            plug_widget = self.plug_widgets[plug]
            attribute_name = plug_widget.attribute.lower()
            attribute_type = plug_widget.attribute_type.lower()

            in_name_filters = items_in_value(name_filters, attribute_name)
            in_type_filters = items_in_value(type_filters, attribute_type)

            is_visible = (
                    (in_name_filters or not name_filters)
                    and
                    (in_type_filters or not type_filters)
            )

            plug_item.setHidden(not is_visible)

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
        self.attribute_filter_line.textChanged.connect(self.attribute_tree.filter_attributes_by_pattern)

        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.attribute_tree)

        main_layout = QtWidgets.QVBoxLayout()
        main_layout.addWidget(self.selected_nodes_line)
        main_layout.addWidget(self.attribute_filter_line)
        main_layout.addWidget(scroll_area)

        self.setLayout(main_layout)

        self.script_jobs = [
            utils.ScriptJob(event_name='SelectionChanged', func=self.reload),
        ]

    def reload_nodes(self, nodes):
        self.selected_nodes_line.setText(', '.join(nodes.get_full_names()))
        # self.selected_nodes_line.setToolTip('\n'.join(nodes.get_full_names()))

        self.selected_nodes_list.clear()
        for node in nodes:
            list_item = QtWidgets.QListWidgetItem()
            list_item.setText(str(node))

            self.selected_nodes_list.addItem(list_item)

    def reload_attributes(self, node):
        self.attribute_tree.clear()

        if node is None:
            return

        attributes = [
            x for x in cmds.listAttr(node)
            if cmds.objExists(f'{node}.{x}')
            if '.' not in x
        ]

        category_to_plug_widgets = dict()
        for attribute in attributes:
            category = pw.ATTRIBUTE_TO_CATEGORY.get(attribute, pw.DEFAULT_CATEGORY)

            plug_widget = pw.get_plug_widget(node, attribute)
            plug_widget.update_value()

            if not category in category_to_plug_widgets:
                category_to_plug_widgets[category] = list()

            category_to_plug_widgets[category].append(plug_widget)

        category_to_plug_widgets = dict(
            sorted(
                category_to_plug_widgets.items(),
                key=lambda kv: pw.CATEGORY_INFO[kv[0]]['position']
            )
        )

        for category, plug_widgets in category_to_plug_widgets.items():
            category_item = self.attribute_tree.add_category_item(
                name=category,
                expanded=pw.CATEGORY_INFO[category].get('expanded', False)
            )

            for plug_widget in plug_widgets:
                self.attribute_tree.add_plug_widget(
                    plug_widget=plug_widget,
                    category_item=category_item
                )

    def reload(self):
        selection = utils.Nodes.ls(sl=True)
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
