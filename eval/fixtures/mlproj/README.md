# mlproj

Flow matching on small image datasets.

## Quick start

```sh
pip install -e .
python -m mlproj.train dataset=mnist model=mlp
sbatch scripts/train.sbatch dataset=mnist model=mlp
```

## Layout

| Path | What it is for |
| --- | --- |
| `conf/` | Hydra configs: one group each for dataset, model and objective. |
| `src/mlproj/` | Registry, datasets, models, objectives, training and evaluation. |
| `scripts/train.sbatch` | Cluster job that runs any configuration. |
| `runs/` | One folder per run with `metrics.csv` and checkpoints. |
