"""YAML config loader that deep-merges over dataclass defaults."""
import copy
from dataclasses import fields, is_dataclass
from pathlib import Path

import yaml

from .schema import AppConfig


def merge_dicts(base, override):
    if not isinstance(override, dict):
        return override
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge_dicts(out[k], v)
        else:
            out[k] = v
    return out


def config_to_dict(cfg):
    if is_dataclass(cfg) and not isinstance(cfg, type):
        return {f.name: config_to_dict(getattr(cfg, f.name)) for f in fields(cfg)}
    if isinstance(cfg, tuple):
        return list(cfg)
    return cfg


def build_dataclass(cls, data):
    if data is None:
        return cls()
    if not is_dataclass(cls):
        return data
    kwargs = {}
    for f in fields(cls):
        if f.name not in data:
            continue
        val = data[f.name]
        if is_dataclass(f.type) and isinstance(val, dict):
            kwargs[f.name] = build_dataclass(f.type, val)
        else:
            kwargs[f.name] = val
    return cls(**kwargs)


def load_config(path=None, scenario_overrides=None):
    """Build an AppConfig from optional YAML file and scenario dict."""
    base_dict = config_to_dict(AppConfig())
    if path is not None:
        p = Path(path)
        if p.exists():
            with open(p) as fp:
                user = yaml.safe_load(fp) or {}
            base_dict = merge_dicts(base_dict, user)
    if scenario_overrides:
        base_dict = merge_dicts(base_dict, scenario_overrides)
    return build_dataclass(AppConfig, base_dict)