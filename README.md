# pyopenxr
### Unofficial Python bindings for the [OpenXR SDK](https://github.com/KhronosGroup/OpenXR-SDK) to access VR and AR devices

**pyopenxr** is a Python developer SDK for device tracking and rapid virtual reality prototyping using the headset-agnostic OpenXR API. It provides a clean, Pythonic interface to the OpenXR runtime, enabling cross-platform AR/VR development with minimal boilerplate.

![Build Status](https://github.com/cmbruns/pyopenxr/actions/workflows/python-package.yml/badge.svg)
[![Pages Doc Status](https://github.com/cmbruns/pyopenxr/actions/workflows/pages/pages-build-deployment/badge.svg)](https://github.com/cmbruns/pyopenxr/actions/workflows/pages/pages-build-deployment)
[![Documentation](https://img.shields.io/badge/docs-pyopenxr-blue)](https://cmbruns.github.io/pyopenxr/)
![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)

![hello_xr1](https://user-images.githubusercontent.com/2649705/172025969-5cf276bd-2a6c-42a2-852a-0605fe72a716.PNG)

---

## 🚀 Installation

```bash
pip install pyopenxr
```

## 🧪 Quick Start
```python
import xr

# Query the available VR/AR extensions
available = xr.enumerate_instance_extension_properties()

# Replace with whatever extensions are required for your application...
required = [xr.KHR_OPENGL_ENABLE_EXTENSION_NAME]
for prop in required:
    assert prop in available
```

Explore the complete working example 
[`hello_xr.py`](https://github.com/cmbruns/pyopenxr_examples/examples)
for a hands-on introduction.

## 🍎 macOS

The package includes a universal (arm64 and x86_64) OpenXR loader, but macOS has no OpenXR runtime of its own.
One that works is [MetalVR](https://github.com/metalsharp/MetalVR), on Apple silicon. Its release archive contains the
server (`metalvrd`) and a runtime for Windows programs only, so build the macOS runtime from the source of the
same version:

```bash
git clone --branch v0.4.0 https://github.com/metalsharp/MetalVR.git
git clone --branch release-1.1.65 https://github.com/KhronosGroup/OpenXR-SDK.git
cmake -S MetalVR -B MetalVR/build -DOPENXR_INCLUDE_DIR=$PWD/OpenXR-SDK/include
cmake --build MetalVR/build --target metalvr_openxr
export XR_RUNTIME_JSON=$PWD/MetalVR/build/runtime/metalvr_openxr.json
```

Start the server, here with a simulated headset, then run a program:

```bash
metalvrd --driver sim &
pip install "pyopenxr[metal]"
python examples/xr_examples/pink_world_metal.py
```

OpenXR has no OpenGL support on macOS, so the OpenGL examples and `xr.utils.gl` do not work there. Use Metal,
through `xr.utils.metal`.

## Pythonic naming conventions

| symbol      | Python example                       | C example                             |
| ----------- | ------------------------------------ | ------------------------------------- |
| function    | `xr.create_instance(...)`            | `xrCreateInstance(...)`               |
| constant    | `xr.MAX_SYSTEM_NAME_SIZE`            | `XR_MAX_SYSTEM_NAME_SIZE`             |
| struct name | `xr.ExtensionProperties`             | `XrExtensionProperties`               |
| type alias  | `xr.Version`                         | `XrVersion`                           |
| enum type   | `xr.FormFactor`                      | `xrFormFactor`                        |
| enum value  | `xr.FormFactor.HEAD_MOUNTED_DISPLAY` | `XR_FORM_FACTOR_HEAD_MOUNTED_DISPLAY` |
| handle      | `xr.Instance`                        | `XrInstance`                          |

## 📚 Documentation
Full API reference and guides are [available](https://cmbruns.github.io/pyopenxr/)

## 📦 License
This project is licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

Copyright © 2021 Christopher Bruns.
