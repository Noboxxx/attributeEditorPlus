import json
from PySide2 import QtWidgets
from maya import cmds

from .plug_widget import (
    ATTRIBUTE_TO_CATEGORY,
    DEFAULT_CATEGORY,
    CATEGORY_INFO,
    get_plug_widget, PlugWidget
)
from .utils import (
    get_maya_main_window,
    Nodes,
    ScriptJob,
    copy_to_clipboard
)


def create_passthrough_widget(layout):
    widget = QtWidgets.QWidget()
    widget.setLayout(layout)
    return widget


class AttributeLayout(QtWidgets.QFormLayout):

    def clear(self):
        for index in reversed(range(self.count())):
            widget = self.itemAt(index).widget()
            widget.deleteLater()


class AttributeTreeWidget(QtWidgets.QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setSelectionMode(self.SelectionMode.ExtendedSelection)
        self.setHeaderLabels(('attribute', 'value'))

        self.category_items = dict()
        self.plug_items = dict()
        self.plug_widgets = dict()

    def add_category_item(self, name: str, expanded: bool):
        category_item = QtWidgets.QTreeWidgetItem()
        category_item.setText(0, name)

        self.addTopLevelItem(category_item)
        self.category_items[name] = category_item

        category_item.setExpanded(expanded)

        return category_item

    def add_plug_widget(self, plug_widget: PlugWidget, category_item:QtWidgets.QTreeWidgetItem):
        tool_tip = f'{plug_widget.attribute} = {json.dumps(plug_widget.get_info(), indent=4)}'

        plug_item = QtWidgets.QTreeWidgetItem()
        plug_item.setText(0, plug_widget.attribute)
        plug_item.setToolTip(0, tool_tip)

        category_item.addChild(plug_item)
        self.plug_items[plug_widget.plug] = plug_item
        self.plug_widgets[plug_widget.plug] = plug_widget

        self.setItemWidget(plug_item, 1, plug_widget)
        return plug_item

    def contextMenuEvent(self, event):
        copy_selected_attribute_names_action = QtWidgets.QAction(
            'Copy attribute names to clipboard',
            self
        )
        copy_selected_attribute_names_action.triggered.connect(self.copy_selected_attribute_names)

        menu = QtWidgets.QMenu(self)
        menu.addAction(copy_selected_attribute_names_action)
        menu.exec_(event.globalPos())

    def copy_selected_attribute_names(self):
        attribute_names = list()
        for item in self.selectedItems():
            widget = self.itemWidget(item, 1)
            if isinstance(widget, PlugWidget):
                attribute_names.append(widget.attribute)

        copy_to_clipboard(str(attribute_names))

    def filter_attributes_by_pattern(self, text):
        for plug_item in self.plug_items.values():
            text_in_item_text = text.lower() in plug_item.text(0).lower()
            plug_item.setHidden(not text_in_item_text)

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
        self.attribute_filter_line.setPlaceholderText('filter')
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
            ScriptJob(event_name='SelectionChanged', func=self.reload),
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
            # TODO : maybe its better to parent children to their parents instead of ignoring them
            # if not cmds.attributeQuery(x, node=node, listParent=True)
        ]

        category_to_plug_widgets = dict()
        for attribute in attributes:
            category = ATTRIBUTE_TO_CATEGORY.get(attribute, DEFAULT_CATEGORY)

            plug_widget = get_plug_widget(node, attribute)
            plug_widget.update_widget_value()

            if not category in category_to_plug_widgets:
                category_to_plug_widgets[category] = list()

            category_to_plug_widgets[category].append(plug_widget)

        category_to_plug_widgets = dict(
            sorted(
                category_to_plug_widgets.items(),
                key=lambda kv: CATEGORY_INFO[kv[0]]['position']
            )
        )

        for category, plug_widgets in category_to_plug_widgets.items():
            category_item = self.attribute_tree.add_category_item(
                name=category,
                expanded=CATEGORY_INFO[category].get('expanded', False)
            )

            for plug_widget in plug_widgets:
                self.attribute_tree.add_plug_widget(
                    plug_widget=plug_widget,
                    category_item=category_item
                )


    def reload(self):
        selection = Nodes.ls(sl=True)
        self.reload_nodes(selection)

        node = selection[-1] if selection else None
        self.reload_attributes(node)

    def hideEvent(self, event):
        for script_job in self.script_jobs:
            script_job.stop()

        super().hideEvent(event)

    def showEvent(self, event):
        print('ping')
        for script_job in self.script_jobs:
            script_job.start()

        super().showEvent(event)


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
