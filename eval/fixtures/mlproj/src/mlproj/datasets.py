import torch
from torchvision import datasets, transforms

from .registry import DATASETS, register


@register(DATASETS, "mnist")
def mnist(cfg, train=True):
    tf = transforms.Compose([transforms.ToTensor(), transforms.Normalize((0.5,), (0.5,))])
    return datasets.MNIST(cfg.root, train=train, download=True, transform=tf)
