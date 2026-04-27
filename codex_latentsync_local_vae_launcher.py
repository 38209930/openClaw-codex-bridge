import os
import runpy

from diffusers import AutoencoderKL

_original_from_pretrained = AutoencoderKL.from_pretrained
_local_vae = os.environ.get("LATENTSYNC_LOCAL_VAE", "/mnt/d/aiwork/LatentSync/checkpoints/sd-vae-ft-mse")


def _from_pretrained(cls, pretrained_model_name_or_path, *args, **kwargs):
    if pretrained_model_name_or_path == "stabilityai/sd-vae-ft-mse":
        pretrained_model_name_or_path = _local_vae
        kwargs.setdefault("local_files_only", True)
        print(f"Using local VAE: {pretrained_model_name_or_path}")
    return _original_from_pretrained(pretrained_model_name_or_path, *args, **kwargs)


AutoencoderKL.from_pretrained = classmethod(_from_pretrained)
runpy.run_module("scripts.inference", run_name="__main__")
