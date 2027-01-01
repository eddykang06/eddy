import torch.nn as nn

from .registry import MODELS, register


@register(MODELS, "mlp")
def mlp(cfg, image_size, channels):
    dim = image_size * image_size * channels
    layers, width = [], dim + 1
    for _ in range(cfg.layers):
        layers += [nn.Linear(width, cfg.hidden), nn.SiLU()]
        width = cfg.hidden
    return nn.Sequential(*layers, nn.Linear(width, dim))
