# This script creates an updated version of xr/platform/macos.py

import inspect

import xrg


def main():
    compiler_args = [
        "-DXR_USE_GRAPHICS_API_METAL",
        "-DXR_USE_GRAPHICS_API_VULKAN",
        "-DXR_USE_TIMESPEC",
        "-DXR_CPP_NULLPTR_SUPPORTED",
    ]
    cg = xrg.CodeGenerator(
        header=xrg.Header.PLATFORM,
        compiler_args=compiler_args,
        header_preamble=inspect.cleandoc("""
            #include <time.h>
            #include <vulkan/vulkan.h>
        """),
    )

    cg.ctypes_names.add("Array")
    cg.ctypes_names.add("byref")
    cg.ctypes_names.add("c_long")
    cg.ctypes_names.add("cast")
    cg.ctypes_names.add("create_string_buffer")
    cg.print_header()
    print("")
    print(inspect.cleandoc("""
        import ctypes
        from typing import Optional, Sequence

        from ..base_struct import BaseXrStructure
        from ..field_helper import *
        from ..enums import EnumBase, FlagBase, Result, StructureType
        from ..typedefs import *
        from ..version import Version
        from ..exception import check_result
        from ..functions import get_instance_proc_addr


        class timespec(Structure):
            _fields_ = [
                ("tv_sec", c_long),
                ("tv_nsec", c_long),
            ]


        class _HandleBase(Structure):
            pass


        VkInstance = POINTER(_HandleBase)
        VkDevice = POINTER(_HandleBase)
        VkImage = POINTER(_HandleBase)
        VkPhysicalDevice = POINTER(_HandleBase)
        PFN_vkVoidFunction = CFUNCTYPE(None)
        PFN_vkGetInstanceProcAddr = CFUNCTYPE(PFN_vkVoidFunction, VkInstance, c_char_p)


        class VkInstanceCreateInfo(Structure): 
            pass

    
        class VkAllocationCallbacks(Structure): 
            pass


        class VkDeviceCreateInfo(Structure): 
            pass
    """))
    print("\n")
    cg.print_items()
    cg.all_list.add("timespec")
    cg.print_all_list()


if __name__ == "__main__":
    main()
