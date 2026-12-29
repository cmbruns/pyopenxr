"""
File xrg.__init__.py

This module contains code to help generate the code in pyopenxr.
"""

# TODO:
#  * generate docstrings

import enum
import os
import platform
from typing import Generator

import clang.cindex
from clang.cindex import Cursor, CursorKind, Index, TranslationUnit, TypeKind

from .resources import resource_filename, resource_string
from .xrtypes import *
from .declarations import *


if platform.system() == "Windows":
    lib_clang = resource_filename("xrg", "libclang.dll")
elif platform.system() == "Linux":
    # TODO: don't hardcode this file name
    lib_clang = resource_filename("xrg", "libclang-12.so")
elif platform.system() == "Darwin":
    # Not copied by CMake: normally the file does not exist, and the library
    # bundled in the "libclang" pip package is used instead
    lib_clang = resource_filename("xrg", "libclang.dylib")
else:
    raise NotImplementedError
if os.path.isfile(lib_clang):
    clang.cindex.Config.set_library_file(lib_clang)


class Header(enum.Enum):
    OPENXR = "openxr.h",
    PLATFORM = "openxr_platform.h",

    def file_name(self) -> str:
        return self.value[0]


class CodeGenerator(object):
    def __init__(
            self,
            kinds: list[CursorKind] = None,
            header: Header = Header.OPENXR,
            compiler_args=None,
            header_preamble: str = None,
    ):
        self.cursor_kinds = kinds
        self._items = None
        self.header = header
        self.compiler_args = compiler_args
        self.ctypes_names = set()
        self.header_preamble = header_preamble
        self.all_list = set()
        self._flag_types = {}

    @property
    def items(self) -> list[CodeItem]:
        if self._items is None:  # Populate list just in time
            self._items = list(generate_code_items(
                kinds=self.cursor_kinds,
                header=self.header,
                compiler_args=self.compiler_args,
                header_preamble=self.header_preamble,
            ))
        return self._items

    def print_all_list(self, api=Api.PYTHON) -> None:
        for t in self.items:
            self.all_list.add(t.name(api))
        print("\n\n__all__ = [")
        for t in sorted(self.all_list):
            print(f'    "{t}",')
        print("]")

    def print_header(self, api=Api.PYTHON) -> None:
        for t in self.items:
            self.ctypes_names.update(t.used_ctypes(api))
        print("""# Warning: this file is auto-generated. Do not edit.""")
        print("")
        max_ctypes_per_line = 8
        if len(self.ctypes_names) == 0:
            pass
        elif len(self.ctypes_names) <= max_ctypes_per_line:
            print(f"from ctypes import {', '.join(sorted(self.ctypes_names))}")
        else:
            print(f"from ctypes import (")
            offset = 0
            all_names = sorted(self.ctypes_names)
            while offset < len(all_names):
                max_ix = min(len(all_names), offset + max_ctypes_per_line)
                these_names = all_names[offset:max_ix]
                print(f"    {', '.join(these_names)},")
                offset += max_ctypes_per_line
            print(f")")

    def print_items(self, api=Api.PYTHON) -> None:
        blanks2 = 0
        for t in self.items:
            blanks1 = t.blank_lines_before()
            for b in range(max(blanks1, blanks2)):
                print("")
            print(t.code(api))
            blanks2 = t.blank_lines_after()


def generate_cursors(
        header: Header = Header.OPENXR,
        compiler_args=None,
        header_preamble=None,
) -> Generator[Cursor, None, None]:
    header_file_name = resource_filename("xrg.headers", f"{header.value[0]}")
    header_text = resource_string("xrg.headers", f"{header.value[0]}")
    if header_preamble is not None:
        header_text = f"{header_preamble}\n" + header_text.decode()
    if compiler_args is None:
        compiler_args = []
    tu = Index.create().parse(
        path=header_file_name,
        unsaved_files=((header_file_name, header_text), ),
        options=TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD,
        args=compiler_args,
    )
    tu_file_name = str(tu.cursor.spelling)
    for child in tu.cursor.get_children():
        if not str(child.location.file) == tu_file_name:
            continue  # Don't leave this file
        yield child


_CursorHandlers = {
    CursorKind.ENUM_DECL: EnumItem,
    CursorKind.FUNCTION_DECL: FunctionItem,
    CursorKind.INCLUSION_DIRECTIVE: None,
    CursorKind.MACRO_DEFINITION: DefinitionItem,
    CursorKind.MACRO_INSTANTIATION: None,
    CursorKind.TYPEDEF_DECL: TypeDefItem,
    CursorKind.STRUCT_DECL: StructItem,
    CursorKind.VAR_DECL: VariableItem,
}


def generate_code_items(
    kinds: list[CursorKind] = None,
    header: Header = Header.OPENXR,
    compiler_args=None,
    header_preamble=None,
) -> Generator[CodeItem, None, None]:
    # This first pass assembles Flag types
    flag_types = {}
    # Which are accumulated from TYPEDEF and VAR_DECL cursors
    if kinds is None or len(kinds) == 0 or (
            CursorKind.TYPEDEF_DECL in kinds
            and CursorKind.VAR_DECL in kinds):
        for cursor in generate_cursors(
                header=header,
                compiler_args=compiler_args,
                header_preamble=header_preamble,
        ):
            if cursor.kind == CursorKind.TYPEDEF_DECL:
                ut = cursor.underlying_typedef_type
                if ut.spelling != "XrFlags64":
                    continue
                flag_types[cursor.spelling] = FlagsItem(cursor)
            elif cursor.kind == CursorKind.VAR_DECL:
                ct = cursor.type
                if ct.kind == TypeKind.ELABORATED:
                    ct = ct.get_named_type()  # unpack elaborated type, whatever that is
                if ct.kind != TypeKind.TYPEDEF:
                    continue
                ut = ct.get_declaration().underlying_typedef_type
                if ut.spelling != "XrFlags64":
                    continue
                flags_type_name = ct.spelling.replace("const ", "")
                flag_types[flags_type_name].add_value(cursor)
    # This next pass stores regular function names, so we can skip them in the extension function pass
    known_functions = set()
    if kinds is None or len(kinds) == 0 or CursorKind.FUNCTION_DECL in kinds:
        for cursor in generate_cursors(
                header=header,
                compiler_args=compiler_args,
                header_preamble=header_preamble,
        ):
            if cursor.kind != CursorKind.FUNCTION_DECL:
                continue
            if cursor.spelling.startswith("xr"):
                known_functions.add(cursor.spelling)  # TODO: test this code path
    # This pass sets aside XrFutureCompletionBaseHeaderEXT for early declaration
    fcb_item = None
    for cursor in generate_cursors(
            header=header,
            compiler_args=compiler_args,
            header_preamble=header_preamble,
    ):
        if cursor.spelling == "XrFutureCompletionBaseHeaderEXT":
            handler = _CursorHandlers[cursor.kind]
            fcb_item = handler(cursor)
            break
    # This next pass emits everything else
    has_functions = kinds is None or len(kinds) == 0 or CursorKind.FUNCTION_DECL in kinds
    has_typedefs = kinds is None or len(kinds) == 0 or CursorKind.TYPEDEF_DECL in kinds
    for cursor in generate_cursors(
            header=header,
            compiler_args=compiler_args,
            header_preamble=header_preamble,
    ):
        is_extension_function = False
        if (has_functions and
            cursor.kind == CursorKind.TYPEDEF_DECL and
            cursor.spelling.startswith("PFN_xr") and
            cursor.spelling[len("PFN_"):] not in known_functions
        ):
            is_extension_function = True
        elif kinds is not None and cursor.kind not in kinds:
            continue
        handler = _CursorHandlers[cursor.kind]
        if handler is None:
            continue

        try:
            item = handler(cursor)
            if item.name() == "CreateSpatialAnchorsCompletionML":
                yield fcb_item  # Wrap hard coded prerequisite early
            if item.name() == "FutureCompletionBaseHeaderEXT":
                continue  # Skip later instantiation
            if cursor.kind == CursorKind.TYPEDEF_DECL and not has_typedefs:
                pass  # We only let this typedef through for the extension function
            else:
                yield item
            if cursor.kind == CursorKind.TYPEDEF_DECL and has_typedefs:
                if cursor.underlying_typedef_type.spelling == "XrFlags64":
                    if cursor.spelling in flag_types:
                        yield flag_types[cursor.spelling]
            if is_extension_function:
                yield FunctionItem(cursor)
        except SkippableCodeItemException:
            continue


def get_header_as_string(header: Header = Header.OPENXR) -> str:
    header_file = resource_filename("xrg", f"headers/{header.value[0]}")
    with open(header_file) as f:
        file_string = f.read()
    return file_string


__all__ = [
    "Api",
    "CodeGenerator",
    "get_header_as_string",
    "Header",
]
