import torch
from torch.utils.data import DataLoader

from .registry import DATASETS, OBJECTIVES, build


@torch.no_grad()
def test_loss(cfg, model):
    data = build(DATASETS, cfg.dataset, train=False)
    loss_fn = build(OBJECTIVES, cfg.objective)
    losses = [loss_fn(model, x.flatten(1), torch.zeros(x.shape[0], 1)).item()
              for x, _ in DataLoader(data, batch_size=512)]
    return sum(losses) / len(losses)
