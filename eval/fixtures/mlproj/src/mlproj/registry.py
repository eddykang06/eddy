DATASETS, MODELS, OBJECTIVES = {}, {}, {}


def register(table, name):
    def add(fn):
        table[name] = fn
        return fn
    return add


def build(table, cfg, **kwargs):
    return table[cfg.name](cfg, **kwargs)
