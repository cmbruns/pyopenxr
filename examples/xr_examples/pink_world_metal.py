"""
pyopenxr example program pink_world_metal.py
This example renders a solid pink field to each eye, using Metal on macOS.

Requires PyObjC: pip install pyopenxr[metal]
"""

from ctypes import pointer

import Metal
import xr
from xr.utils import SessionStateManager, SwapchainSet, XrEventDispatcher
from xr.utils.metal import MetalGraphics, metal_object

VIEW_TYPE = xr.ViewConfigurationType.PRIMARY_STEREO


def clear_texture(command_queue, texture, color):
    render_pass = Metal.MTLRenderPassDescriptor.renderPassDescriptor()
    attachment = render_pass.colorAttachments().objectAtIndexedSubscript_(0)
    attachment.setTexture_(texture)
    attachment.setLoadAction_(Metal.MTLLoadActionClear)
    attachment.setStoreAction_(Metal.MTLStoreActionStore)
    attachment.setClearColor_(Metal.MTLClearColorMake(*color))
    commands = command_queue.commandBuffer()
    commands.renderCommandEncoderWithDescriptor_(render_pass).endEncoding()
    commands.commit()


def render_view(graphics, swapchain_info, view):
    """Draw one eye, and return its part of the projection layer."""
    swapchain = swapchain_info.swapchain
    index = xr.acquire_swapchain_image(swapchain, xr.SwapchainImageAcquireInfo())
    xr.wait_swapchain_image(swapchain, xr.SwapchainImageWaitInfo(timeout=xr.INFINITE_DURATION))
    texture = metal_object(swapchain_info.images[index].texture)
    clear_texture(graphics.command_queue, texture, (1, 0.7, 0.7, 1))  # pink
    xr.release_swapchain_image(swapchain, xr.SwapchainImageReleaseInfo())
    return xr.CompositionLayerProjectionView(
        pose=view.pose,
        fov=view.fov,
        sub_image=xr.SwapchainSubImage(
            swapchain=swapchain,
            image_rect=xr.Rect2Di(extent=xr.Extent2Di(*swapchain_info.size)),
        ),
    )


def render_layers(graphics, session, space, swapchains, frame_state):
    view_state, views = xr.locate_views(session, xr.ViewLocateInfo(
        view_configuration_type=VIEW_TYPE,
        display_time=frame_state.predicted_display_time,
        space=space,
    ))
    flags = xr.ViewStateFlags(view_state.view_state_flags)
    if not (flags & xr.ViewStateFlags.ORIENTATION_VALID_BIT and flags & xr.ViewStateFlags.POSITION_VALID_BIT):
        return []
    projection_views = [render_view(graphics, s, v) for s, v in zip(swapchains.views, views)]
    return [pointer(xr.CompositionLayerProjection(space=space, views=projection_views))]


def main(frame_count=500):
    with xr.create_instance(xr.InstanceCreateInfo(
        # A graphics extension is mandatory (without a headless extension)
        enabled_extension_names=[xr.KHR_METAL_ENABLE_EXTENSION_NAME],
    )) as instance:
        system_id = xr.get_system(instance)
        graphics = MetalGraphics(instance, system_id)
        with (
            xr.create_session(instance, xr.SessionCreateInfo(
                system_id=system_id, next=graphics.pointer)) as session,
            xr.create_reference_space(session, xr.ReferenceSpaceCreateInfo(
                reference_space_type=xr.ReferenceSpaceType.LOCAL)) as space,
            SwapchainSet(
                instance=instance,
                system_id=system_id,
                session=session,
                color_texture_format=Metal.MTLPixelFormatBGRA8Unorm_sRGB,
                swapchain_image_type=xr.SwapchainImageMetalKHR,
            ) as swapchains,
            SessionStateManager(instance, session, VIEW_TYPE) as state_manager,
        ):
            events = XrEventDispatcher(instance)
            events.subscribe(state_manager.handle_xr_event)
            frames_rendered = 0
            while frames_rendered < frame_count:  # Don't run forever
                events.poll()
                try:
                    frame_state = state_manager.begin_frame()
                except SessionStateManager.ExitRenderLoop:
                    break
                if frame_state is None:
                    continue
                layers = []
                if frame_state.should_render:
                    layers = render_layers(graphics, session, space, swapchains, frame_state)
                xr.end_frame(session, xr.FrameEndInfo(
                    display_time=frame_state.predicted_display_time,
                    environment_blend_mode=xr.EnvironmentBlendMode.OPAQUE,
                    layers=layers,
                ))
                frames_rendered += len(layers)
            print(f"{frames_rendered} frames rendered")


if __name__ == "__main__":
    main()
