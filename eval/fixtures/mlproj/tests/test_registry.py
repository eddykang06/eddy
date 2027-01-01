from mlproj import datasets, models, objectives  # noqa: F401
from mlproj.registry import DATASETS, MODELS, OBJECTIVES


def test_every_config_name_is_registered():
    assert "mnist" in DATASETS
    assert "mlp" in MODELS
    assert "noise_robust_flow" in OBJECTIVES
