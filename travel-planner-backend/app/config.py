"""
配置管理模块
使用 pydantic-settings 从环境变量加载配置
"""

import os
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


class Settings(BaseSettings):
    """应用配置类，从环境变量读取配置项"""

    # 百度地图API配置
    BAIDU_MAP_AK: str = ""
    BAIDU_MAP_SK: str = ""

    # 应用配置
    APP_NAME: str = "旅行规划器后端"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS配置
    CORS_ORIGINS: list[str] = ["*"]

    # 缓存配置
    CACHE_TTL: int = 3600  # 缓存过期时间（秒）

    # 路径优化配置
    TSP_SIZE_LIMIT: int = 15  # Held-Karp算法适用的最大景点数
    OPTIMIZATION_TIMEOUT: int = 30  # 优化超时时间（秒）

    # 评分权重配置
    WEIGHT_INTEREST_MATCH: float = 0.4   # 兴趣匹配度权重
    WEIGHT_DISTANCE: float = 0.2         # 距离合理性权重
    WEIGHT_POPULARITY: float = 0.2       # 热度权重
    WEIGHT_COST_PERFORMANCE: float = 0.2 # 性价比权重

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    def validate_baidu_config(self) -> bool:
        """验证百度地图配置是否完整"""
        return bool(self.BAIDU_MAP_AK and self.BAIDU_MAP_SK)


# 全局配置实例
settings = Settings()
