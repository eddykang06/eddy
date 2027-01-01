import torch

from .registry import OBJECTIVES, register


@register(OBJECTIVES, "noise_robust_flow")
def noise_robust_flow(cfg):
    def loss(model, x, noise_level):
        t = torch.rand(x.shape[0], 1, device=x.device)
        eps = torch.randn_like(x)
        extra = (cfg.sigma_data ** 2 - noise_level ** 2).clamp(min=0).sqrt()
        xt = (1 - t) * x + t * (eps * extra)
        target = eps * extra - x
        return ((model(torch.cat([xt, t], 1)) - target) ** 2).mean()
    return loss
