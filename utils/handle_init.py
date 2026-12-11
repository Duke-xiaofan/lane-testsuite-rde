# coding=utf-8
"""配置读取模块。

统一负责读取项目根目录下的 ``config/config.yaml``：

- :func:`load_config`：读取 YAML 配置（文件不存在时返回空字典）。
- :func:`load_hai_sdk_config`：提取 SDK 凭据，环境变量优先于配置文件。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

# 项目根目录（lane-testsuite）
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
CONFIG_PATH = CONFIG_DIR / "config.yaml"

# SDK 凭据字段，对应环境变量 HAI_<KEY>
SDK_CREDENTIAL_KEYS = ("client_id", "client_secret", "tenant_id")


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """读取 YAML 配置。

    :param path: 配置文件路径，默认 ``config/config.yaml``。
    :return: 配置字典；文件不存在或内容为空时返回空字典。
    :raises ValueError: YAML 格式非法，或顶层内容不是字典。
    """
    config_path = Path(path) if path is not None else CONFIG_PATH
    try:
        with config_path.open(encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except FileNotFoundError:
        return {}
    except yaml.YAMLError as error:
        raise ValueError(f"Invalid configuration file: {config_path}") from error

    if config is None:
        return {}
    if not isinstance(config, dict):
        raise ValueError(f"Invalid configuration format: {config_path}")
    return config


def load_hai_sdk_config(config: dict[str, Any] | None = None) -> dict[str, str]:
    """提取 SDK 配置，环境变量 ``HAI_*`` 优先于配置文件。

    :param config: 已加载的配置字典；为 None 时自动读取配置文件。
    :return: 形如 ``{"hai_client_id": "...", ...}`` 的配置字典。
    :raises ValueError: ``hai_sdk`` 不是映射，或配置值不是字符串。
    """
    if config is None:
        config = load_config()

    sdk_config = config.get("hai_sdk") or {}
    if not isinstance(sdk_config, dict):
        raise ValueError("'hai_sdk' must be a mapping in the configuration.")

    values: dict[str, str] = {}
    for key in SDK_CREDENTIAL_KEYS:
        env_name = f"HAI_{key.upper()}"
        value = os.environ.get(env_name) or sdk_config.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"{env_name} must be a string.")
        values[f"hai_{key}"] = value.strip()
    return values

