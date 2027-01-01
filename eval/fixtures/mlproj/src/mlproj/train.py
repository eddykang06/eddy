import csv
import time
from pathlib import Path

import hydra
import torch
from torch.utils.data import DataLoader

from .registry import DATASETS, MODELS, OBJECTIVES, build


@hydra.main(config_path="../../conf", config_name="config", version_base=None)
def main(cfg):
    torch.manual_seed(cfg.seed)
    data = build(DATASETS, cfg.dataset, train=True)
    model = build(MODELS, cfg.model, image_size=cfg.dataset.image_size, channels=cfg.dataset.channels)
    loss_fn = build(OBJECTIVES, cfg.objective)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.optim.lr, weight_decay=cfg.optim.weight_decay)
    run_dir = Path("runs") / time.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    loader = DataLoader(data, batch_size=cfg.batch_size, shuffle=True)
    with open(run_dir / "metrics.csv", "w", newline="") as f:
        log = csv.writer(f)
        log.writerow(["step", "train_loss"])
        step = 0
        while step < cfg.steps:
            for x, _ in loader:
                x = x.flatten(1)
                loss = loss_fn(model, x, torch.zeros(x.shape[0], 1))
                opt.zero_grad()
                loss.backward()
                opt.step()
                step += 1
                if step % 100 == 0:
                    log.writerow([step, f"{loss.item():.4f}"])
                if step == cfg.steps:
                    break
    torch.save(model.state_dict(), run_dir / "model.pt")


if __name__ == "__main__":
    main()
