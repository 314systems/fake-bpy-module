##############################################################################
#
# gen_node_inputs_outputs_for_node_class.py
#
# Description:
#   gen_node_inputs_outputs_for_node_class.py generates
#   definition to add inputs and outputs argument and their class
#   as a modfile format.
#
# Note:
#   This script needs to run from blender.
#   So, you need to download blender binary from blender's official website.
#
# Usage:
#   blender -noaudio --factory-startup --background --python \
#     gen_node_inputs_outputs_for_node_class.py --
#     -o <output_dir> -f <output_format>
#
#     output_dir:
#       Generated definitions are output to files which will be located to
#       specified directory.
#       [Ex] gen_modules_modfile.generated
#
#     output_format:
#       Output format. Supported formats are "rst" and "json".
#
##############################################################################

# ruff: noqa: UP006, UP032, UP035, PTH103
# ruff: noqa: PTH123

import argparse
import json
import os
import sys
from typing import Dict, List, TextIO

import bpy  # pylint: disable=E0401


class GenerationConfig:
    first_import_module_name = None
    output_dir = None
    output_alias = False
    output_format = "rst"


# Node tree class which is used to create the nodes of the base class.
# By default, "<base class name>Tree" is used. Register the base class here
# if there is no such node tree class.
NODE_TREE_CLASS_NAMES = {
    # There is no FunctionNodeTree, function nodes are used in the geometry
    # node tree.
    "FunctionNode": "GeometryNodeTree",
}


# pylint: disable=C0209
def make_fallback_getitem_defs(sockets: List) -> List[Dict]:
    # Overloads specialized by the socket index/name hide __getitem__ of
    # bpy.types.bpy_prop_collection. Add the generic overloads again to
    # accept the keys which are not a literal (variable, negative index,
    # slice and so on).
    #
    # The order of overloads is important.
    #   1. Union of the valid indices/names. This accepts the key whose type
    #      is a union of the valid literals (ex. loop variable).
    #   2. Any other string literal. This is an unknown socket name (typo or
    #      renamed socket), so return the class which is not a socket to
    #      raise an error on the type checker.
    #   3. Key which is not a literal.
    #   4. Slice.
    indices = [str(i) for i in range(len(sockets))]
    names = []
    for socket in sockets:
        name = '"{}"'.format(socket.name)
        if name not in names:
            names.append(name)
    valid_keys = "typing.Literal[{}]".format(", ".join(indices + names))

    fallback_defs = []
    for key_data_type, return_data_type in (
        (valid_keys, ":class:`bpy.types.NodeSocket`"),
        ("typing_extensions.LiteralString",
         ":class:`bpy.types._UnknownNodeSocketName`"),
        ("int | str | tuple[str, ...]", ":class:`bpy.types.NodeSocket`"),
        ("slice", "list[:class:`bpy.types.NodeSocket`]"),
    ):
        fallback_defs.append({
            "name": "__getitem__",
            "description": None,
            "type": "method",
            "parameters": ["key"],
            "parameter_details": [{
                "name": "key",
                "description": None,
                "data_type": key_data_type,
                "mod_option": "skip-refine",
            }],
            "return": {
                "type": "return",
                "description": None,
                "data_type": return_data_type,
            },
            "options": ["overload"],
        })

    return fallback_defs


# pylint: disable=C0209
def analyze() -> Dict:
    results = {
        "new": [],
        "append": [],
    }

    node_baseclass_names = [
        c.__name__ for c in bpy.types.NodeInternal.__subclasses__()
    ]
    for node_baseclass_name in NODE_TREE_CLASS_NAMES:
        if (hasattr(bpy.types, node_baseclass_name) and
                node_baseclass_name not in node_baseclass_names):
            node_baseclass_names.append(node_baseclass_name)

    for node_baseclass_name in node_baseclass_names:
        nodetree_class_name = NODE_TREE_CLASS_NAMES.get(
            node_baseclass_name, "{}Tree".format(node_baseclass_name))

        try:
            node_group = bpy.data.node_groups.new(
                "{}Tree".format(node_baseclass_name), nodetree_class_name)
        except TypeError:
            continue

        for node_class_name in dir(bpy.types):
            if not node_class_name.startswith(node_baseclass_name):
                continue

            try:
                node = node_group.nodes.new(node_class_name)
            except RuntimeError:
                continue

            append_class_def = {
                "name": node_class_name,
                "base_classes": [],
                "description": None,
                "type": "class",
                "module": "bpy.types",
                "methods": [],
                "attributes": [],
            }

            if node.inputs:
                # Add fake class for node inputs.
                fake_class_name = "_{}_NodeInputs".format(node_class_name)
                new_class_def = {
                    "name": fake_class_name,
                    "base_classes": ["bpy.types.NodeInputs"],
                    "description": None,
                    "type": "class",
                    "module": "bpy.types",
                    "methods": [],
                    "attributes": [],
                }

                for i, node_input in enumerate(node.inputs):
                    new_func_def = {
                        "name": "__getitem__",
                        "description": None,
                        "type": "method",
                        "parameters": ["key"],
                        "parameter_details": [],
                        "return": {},
                        "options": ["overload"],
                    }
                    new_func_def["parameter_details"].append({
                        "name": "key",
                        "description": None,
                        "data_type": (
                            'typing.Literal[{}] | typing.Literal["{}"]'
                            .format(i, node_input.name)
                        ),
                        "mod_option": "skip-refine",
                    })
                    new_func_def["return"] = {
                        "type": "return",
                        "description": None,
                        "data_type": (
                            ":class:`bpy.types.{}`"
                            .format(node_input.__class__.__name__)
                        ),
                    }
                    new_class_def["methods"].append(new_func_def)
                new_class_def["methods"].extend(
                    make_fallback_getitem_defs(node.inputs))

                results["new"].append(new_class_def)

                # Add attribute for input.
                new_attribute = {
                    "type": "attribute",
                    "name": "inputs",
                    "description": None,
                    "class": node_class_name,
                    "module": "bpy.types",
                    "data_type": (
                        ":class:`bpy.types.{}` (never None)"
                        .format(fake_class_name)
                    ),
                    "mod_option": "skip-refine",
                }
                append_class_def["attributes"].append(new_attribute)
                results["append"].append(append_class_def)

            if node.outputs:
                # Add fake class for node outputs.
                fake_class_name = "_{}_NodeOutputs".format(node_class_name)
                new_class_def = {
                    "name": fake_class_name,
                    "base_classes": ["bpy.types.NodeOutputs"],
                    "description": None,
                    "type": "class",
                    "module": "bpy.types",
                    "methods": [],
                    "attributes": [],
                }

                for i, node_output in enumerate(node.outputs):
                    new_func_def = {
                        "name": "__getitem__",
                        "description": None,
                        "type": "method",
                        "parameters": ["key"],
                        "parameter_details": [],
                        "return": {},
                        "options": ["overload"],
                    }
                    new_func_def["parameter_details"].append({
                        "name": "key",
                        "description": None,
                        "data_type": (
                            'typing.Literal[{}] | typing.Literal["{}"]'
                            .format(i, node_output.name)
                        ),
                        "mod_option": "skip-refine",
                    })
                    new_func_def["return"] = {
                        "type": "return",
                        "description": None,
                        "data_type": (
                            ":class:`bpy.types.{}`"
                            .format(node_output.__class__.__name__)
                        ),
                    }
                    new_class_def["methods"].append(new_func_def)
                new_class_def["methods"].extend(
                    make_fallback_getitem_defs(node.outputs))

                results["new"].append(new_class_def)

                # Add attribute for output.
                new_attribute_def = {
                    "type": "attribute",
                    "name": "outputs",
                    "description": None,
                    "class": node_class_name,
                    "module": "bpy.types",
                    "data_type": (
                        ":class:`bpy.types.{}` (never None)"
                        .format(fake_class_name)
                    ),
                }
                append_class_def["attributes"].append(new_attribute_def)
                results["append"].append(append_class_def)

    return results


# pylint: disable=C0209
def write_class_info(f: TextIO, mod_kind: str, class_info: Dict) -> None:
    f.write(".. mod-type:: {}\n\n".format(mod_kind))
    f.write(".. module:: {}\n\n".format(class_info["module"]))
    if len(class_info["base_classes"]) != 0:
        f.write("base classes --- {}\n\n".format(
            ', '.join(class_info["base_classes"])))
    f.write(".. class:: {}\n\n".format(class_info["name"]))
    for attr_info in class_info["attributes"]:
        f.write("   .. attribute:: {}\n\n".format(attr_info["name"]))
        f.write("      :type: {}\n\n".format(attr_info["data_type"]))
    for func_info in class_info["methods"]:
        f.write("   .. {}:: {}({})\n\n".format(
            func_info["type"], func_info["name"],
            ", ".join(func_info["parameters"])))
        if "overload" in func_info["options"]:
            f.write("      :option function: overload\n")
        for param_info in func_info["parameter_details"]:
            f.write("      :type {}: {}\n"
                    .format(param_info["name"], param_info["data_type"]))
            f.write("      :mod-option arg {}: {}\n"
                    .format(param_info["name"], param_info["mod_option"]))
        ret_info = func_info["return"]
        f.write("      :rtype: {}\n\n".format(ret_info["data_type"]))
        f.write("\n")


# pylint: disable=C0209
def write_to_rst_modfile(data: Dict, config: 'GenerationConfig') -> None:
    os.makedirs(config.output_dir, exist_ok=True)

    for info in data["new"]:
        assert info["type"] == "class"

        output_dir = "{}/new".format(config.output_dir)
        os.makedirs(output_dir, exist_ok=True)

        mod_filename = "{}/{}.{}.mod.rst".format(
            output_dir, info["module"], info["name"])
        with open(mod_filename, "w", encoding="utf-8") as f:
            write_class_info(f, "new", info)
    for info in data["append"]:
        assert info["type"] == "class"

        output_dir = "{}/append".format(config.output_dir)
        os.makedirs(output_dir, exist_ok=True)

        mod_filename = "{}/{}.{}.mod.rst".format(
            output_dir, info["module"], info["name"])
        with open(mod_filename, "w", encoding="utf-8") as f:
            write_class_info(f, "append", info)


# pylint: disable=C0209
def write_to_json_modfile(data: Dict, config: 'GenerationConfig') -> None:
    os.makedirs(config.output_dir, exist_ok=True)

    for info in data["new"]:
        output_dir = "{}/new".format(config.output_dir)
        os.makedirs(output_dir, exist_ok=True)
        mod_filename = "{}/{}.{}.mod.json".format(
            output_dir, info["module"], info["name"])
        with open(mod_filename, "w", encoding="utf-8") as f:
            json.dump(info, f, indent=4, sort_keys=True, separators=(",", ": "))

    for info in data["append"]:
        output_dir = "{}/append".format(config.output_dir)
        os.makedirs(output_dir, exist_ok=True)
        mod_filename = "{}/{}.{}.mod.json".format(
            output_dir, info["module"], info["name"])
        with open(mod_filename, "w", encoding="utf-8") as f:
            json.dump(info, f, indent=4, sort_keys=True, separators=(",", ": "))


def write_to_modfile(data: Dict, config: 'GenerationConfig') -> None:
    if config.output_format == "rst":
        write_to_rst_modfile(data, config)
    elif config.output_format == "json":
        write_to_json_modfile(data, config)


# pylint: disable=C0209
def parse_options() -> 'GenerationConfig':
    # Start after "--" option if we run this script from blender binary.
    argv = sys.argv
    try:
        index = argv.index("--") + 1
    except:     # noqa: E722 # pylint: disable=W0702
        index = len(argv)
    argv = argv[index:]

    usage = (
        "Usage: blender -noaudio --factory-startup --background "
        "--python {} -- [-f <output_format>] "
        "[-o <output_dir>]".format(__file__)
    )
    parser = argparse.ArgumentParser(usage)
    parser.add_argument(
        "-o", dest="output_dir", type=str, help="Output directory.",
        required=True
    )
    parser.add_argument("-f", dest="output_format", type=str,
                        help="Output format (rst, json).", required=True)
    args = parser.parse_args(argv)

    config = GenerationConfig()
    config.output_dir = args.output_dir
    config.output_format = args.output_format

    if config.output_format not in ["rst", "json"]:
        raise ValueError(
            "Unsupported output format: {}".format(config.output_format))

    return config


def main() -> None:
    config = parse_options()

    # Analyze modules.
    results = analyze()

    # Write module info to file.
    write_to_modfile(results, config)


if __name__ == "__main__":
    main()
