import importlib

import torch

print("torch", torch.__version__)
print("cuda", torch.version.cuda)
available = torch.cuda.is_available()
print("available", available)
if available:
    print("device", torch.cuda.get_device_name(0))
    print("capability", torch.cuda.get_device_capability(0))

importlib.import_module("scripts.inference")
print("LATENTSYNC_READY")
