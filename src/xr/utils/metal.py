"""
Metal graphics support for OpenXR applications on macOS.

Requires PyObjC: ``pip install pyopenxr[metal]``
"""

from ctypes import c_void_p, cast, pointer

import objc
import Metal  # noqa: F401  Registers the Metal protocols and constants with PyObjC

import xr


def metal_object(address: int):
    """Wrap a raw Metal object pointer, such as `xr.SwapchainImageMetalKHR.texture`, for use with PyObjC."""
    return objc.objc_object(c_void_p=address)


class MetalGraphics:
    """
    Metal device and command queue for use with an OpenXR session.

    Pass :attr:`pointer` as the `next` argument of :class:`xr.SessionCreateInfo`. The instance must have
    been created with the `xr.KHR_METAL_ENABLE_EXTENSION_NAME` extension enabled. Keep this object alive
    for as long as the session exists.

    :ivar device: The `MTLDevice` chosen by the OpenXR runtime.
    :ivar command_queue: `MTLCommandQueue` shared with the OpenXR runtime.
    """

    def __init__(self, instance: xr.Instance, system_id: xr.SystemId) -> None:
        requirements = xr.get_metal_graphics_requirements_khr(instance, system_id)
        self.device = metal_object(requirements.metal_device)
        self.command_queue = self.device.newCommandQueue()
        self.graphics_binding = xr.GraphicsBindingMetalKHR(
            command_queue=objc.pyobjc_id(self.command_queue),
        )

    @property
    def pointer(self) -> c_void_p:
        """Pointer to the graphics binding structure."""
        return cast(pointer(self.graphics_binding), c_void_p)


__all__ = [
    "metal_object",
    "MetalGraphics",
]
