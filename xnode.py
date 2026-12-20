from typing import Any
from maya import cmds

XDATA_TYPE_TO_LABEL = {
    'string': 'string',
    'stringArray': 'array of strings',
    'matrix': '4x4 double matrix',
    'reflectanceRGB': 'reflectance',
    'spectrumRGB': 'spectrum',
    'float2': '2 floats',
    'float3': '3 floats',
    'double2': '2 doubles',
    'double3': '3 doubles',
    'long2': '2 32-bit integers',
    'long3': '3 32-bit integers',
    'short2': '2 16-bit integers',
    'short3': '3 16-bit integers',
    'doubleArray': 'array of doubles',
    'floatArray': 'array of floats',
    'Int32Array': 'array of 32-bit ints',
    'vectorArray': 'array of vectors',
    'nurbsCurve': 'nurbs curve',
    'nurbsSurface': 'nurbs surface',
    'mesh': 'polygonal mesh',
    'lattice': 'lattice',
    'pointArray': 'array of double 4D points'
}

XATTRIBUTE_TYPE_TO_LABEL = {
    'bool': 'boolean',
    'long': '32 bit integer',
    'short': '16 bit integer',
    'byte': '8 bit integer',
    'char': 'char',
    'enum': 'enum',
    'float': 'float',
    'double': 'double',
    'doubleAngle': 'angle value',
    'doubleLinear': 'linear value',
    'compound': 'compound',
    'message': 'message (no data)',
    'time': 'time',
    'fltMatrix': '4x4 float matrix',
    'reflectance': 'reflectance (compound)',
    'spectrum': 'spectrum (compound)',
    'float2': '2 floats (compound)',
    'float3': '3 floats (compound)',
    'double2': '2 doubles (compound)',
    'double3': '3 doubles (compound)',
    'long2': '2 32-bit integers (compound)',
    'long3': '3 32-bit integers (compound)',
    'short2': '2 16-bit integers (compound)',
    'short3': '3 16-bit integers (compound)'
}


class XNode:
    """
    Labels of node name parts :
        ↓ path --- ↓
        ↓ full_path ------------------------------------ ↓
        |path|path|root_namespace:namespace:namespace:name
                   ↑ name ------------------------------ ↑
                   ↑ namespaces -------------------- ↑
                                                      ↑--↑
                                                      short_name
    """

    @staticmethod
    def get_path(node_path: str) -> str:
        if '|' not in node_path:
            return ''

        node_path_split = node_path.split('|')
        path = '|'.join(node_path_split[:-1])
        path += '|'
        return path

    @staticmethod
    def get_namespaces(node_path: str) -> str:
        if ':' not in node_path:
            return ''

        node_name = XNode.get_name(node_path)
        name_split = node_name.split(':')
        namespaces = ':'.join(name_split[:-1])
        namespaces += ':'
        return namespaces

    @staticmethod
    def get_short_name(node_path: str) -> str:
        node_name = XNode.get_name(node_path)
        node_split = node_name.split(':')
        short_name = node_split[-1]
        return short_name

    @staticmethod
    def get_name(node_path: str) -> str:
        node_name = node_path.split('|')[-1]
        return node_name

    @staticmethod
    def get_top_level_plugs(node: str) -> tuple[str, ...]:
        attributes = cmds.listAttr(node)
        top_level_plugs = list()
        for attribute in attributes:
            plug = XPlug.format(node, attribute)

            # FIXME: some attributes with "." are not behaving well like → publishedNodeInfo.publishedNode
            if '.' in attribute:
                continue

            if not cmds.objExists(plug):
                continue

            if XPlug.get_parent(plug):
                continue

            top_level_plugs.append(plug)

        return top_level_plugs


class XPlug:
    @staticmethod
    def format(node: str, attribute: str) -> str:
        return f'{node}.{attribute}'

    @staticmethod
    def split(plug: str) -> tuple[str, str]:
        return XPlug.get_node(plug), XPlug.get_attribute(plug)

    @staticmethod
    def get_node(plug: str) -> str:
        return plug.split('.')[0]

    @staticmethod
    def get_attribute(plug: str) -> str:
        return '.'.join(plug.split('.')[1:])

    @staticmethod
    def get_attribute_nice_name(plug: str) -> str:
        node, attribute = XPlug.split(plug)
        return cmds.attributeQuery(attribute, node=node, niceName=True)

    @staticmethod
    def set_value(plug: str, value: Any):
        # type flag for special attributes
        attribute_type = XPlug.get_type(plug)
        setAttr_kwargs = dict()
        if attribute_type == 'string':
            setAttr_kwargs['type'] = 'string'
        elif attribute_type == 'matrix':
            setAttr_kwargs['type'] = 'matrix'

        # set
        if isinstance(value, (list, tuple)):  # FIXME: I dont know if its good to do it this way
            cmds.setAttr(plug, *value, **setAttr_kwargs)
        else:
            cmds.setAttr(plug, value, **setAttr_kwargs)

    @staticmethod
    def get_value(plug: str) -> Any:
        # return None if plug has no value
        types_with_no_values = ('message',)
        attribute_type = XPlug.get_type(plug)
        if attribute_type in types_with_no_values:
            return None

        # get value
        try:
            value = cmds.getAttr(plug)
        except RuntimeError:
            value = None

        # unpack packed value
        to_unpack_attribute_types = (
            'double3',
            'float3',
        )
        if attribute_type in to_unpack_attribute_types:  # FIXME: I dont know if its good to do it this way
            value, = value

        return value

    @staticmethod
    def get_type(plug: str) -> str:
        try:
            plug_type = cmds.getAttr(plug, type=True)
        except RuntimeError:
            plug_type = None

        if plug_type is None:
            plug_type = ''

        return plug_type

    @staticmethod
    def is_locked(plug) -> bool:
        return cmds.getAttr(plug, lock=True)

    @staticmethod
    def is_keyable(plug: str) -> bool:
        is_keyable = cmds.getAttr(plug, keyable=True)
        return is_keyable

    @staticmethod
    def is_user_defined(plug: str) -> bool:
        # FIXME: not efficient but I dont know how to do otherwise
        user_defined_attributes = cmds.listAttr(XPlug.get_node(plug), userDefined=True) or list()
        return XPlug.get_attribute(plug) in user_defined_attributes

    @staticmethod
    def get_default_value(plug: str) -> Any:
        # get default value
        node, attribute = XPlug.split(plug)
        try:
            default_value = cmds.attributeQuery(attribute, node=node, listDefault=True)
        except RuntimeError:
            default_value = None

        attribute_type = XPlug.get_type(plug)

        # unpack packed values
        to_unpack_attribute_types = (
            'bool', 'enum', 'byte', 'long', 'float', 'doubleLinear', 'doubleAngle', 'double'
        )
        if attribute_type in to_unpack_attribute_types:
            default_value, = default_value

        # cast default values to its attribute type
        if attribute_type == 'bool':
            default_value = bool(default_value)

        # default value for types without one
        attribute_type_to_default_value = {
            'matrix': (
                1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                0.0, 0.0, 0.0, 1.0,
            ),
            'string': ''
        }

        if attribute_type in attribute_type_to_default_value and default_value is None:
            default_value = attribute_type_to_default_value[attribute_type]

        return default_value

    @staticmethod
    def get_children(plug: str) -> tuple[str, ...]:
        node, attribute = XPlug.split(plug)
        child_attributes = cmds.attributeQuery(attribute, node=node, listChildren=True) or list()

        child_plugs = list()
        for child_attribute in child_attributes:
            child_plug = XPlug.format(node, child_attribute)
            if cmds.objExists(child_plug):
                child_plugs.append(child_plug)

        return tuple(child_plugs)

    @staticmethod
    def get_parent(plug: str) -> str:
        node, attribute = XPlug.split(plug)
        parent_attributes = cmds.attributeQuery(attribute, node=node, listParent=True) or list()
        if not parent_attributes:
            return ''

        return XPlug.format(node, parent_attributes[0])

    @staticmethod
    def get_info(plug: str) -> dict:
        return {
            'node': XPlug.get_node(plug),
            'attribute': XPlug.get_attribute(plug),
            'attribute_nice_name': XPlug.get_attribute_nice_name(plug),
            'type': XPlug.get_type(plug),
            'default_value': XPlug.get_default_value(plug),
            'value': XPlug.get_value(plug),
            'children': XPlug.get_children(plug),
            'keyable': XPlug.is_keyable(plug),
            'locked': XPlug.is_locked(plug)
        }
