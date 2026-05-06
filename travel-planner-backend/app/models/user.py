"""
用户相关数据模型
包含用户画像和旅行请求模型
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class AgeGroup(str, Enum):
    """年龄段枚举"""
    CHILD = "child"           # 儿童 (0-12)
    TEENAGER = "teenager"     # 青少年 (13-17)
    YOUNG = "young"           # 青年 (18-35)
    MIDDLE = "middle"         # 中年 (36-55)
    SENIOR = "senior"         # 老年 (55+)


class TravelStyle(str, Enum):
    """旅行风格枚举"""
    RELAXED = "relaxed"       # 休闲度假
    ADVENTUROUS = "adventurous"  # 冒险探索
    CULTURAL = "cultural"     # 文化深度游
    FOODIE = "foodie"         # 美食之旅
    PHOTOGRAPHY = "photography"  # 摄影之旅
    FAMILY = "family"         # 亲子游
    ROMANTIC = "romantic"     # 浪漫之旅
    BACKPACKER = "backpacker" # 背包客


class BudgetLevel(str, Enum):
    """预算等级枚举"""
    LOW = "low"               # 经济型 (日均 < 200元)
    MEDIUM = "medium"         # 舒适型 (日均 200-500元)
    HIGH = "high"             # 高端型 (日均 500-1000元)
    LUXURY = "luxury"         # 奢华型 (日均 > 1000元)


class FitnessLevel(str, Enum):
    """体力等级枚举"""
    LOW = "low"               # 低体力 (偏好短途、少步行)
    MEDIUM = "medium"         # 中等体力
    HIGH = "high"             # 高体力 (偏好户外、徒步)


class CompanionInfo(BaseModel):
    """同行人信息"""
    count: int = Field(default=1, description="同行人数", ge=1, le=20)
    has_children: bool = Field(default=False, description="是否有儿童同行")
    has_elderly: bool = Field(default=False, description="是否有老人同行")
    has_disabled: bool = Field(default=False, description="是否有行动不便者")
    child_ages: list[int] = Field(default_factory=list, description="儿童年龄列表")

    class Config:
        json_schema_extra = {
            "example": {
                "count": 3,
                "has_children": True,
                "has_elderly": False,
                "has_disabled": False,
                "child_ages": [5, 8]
            }
        }


class UserProfile(BaseModel):
    """用户画像模型
    根据用户输入推断出的用户特征，用于个性化推荐和行程规划
    """
    age_group: AgeGroup = Field(default=AgeGroup.YOUNG, description="年龄段")
    travel_styles: list[TravelStyle] = Field(
        default_factory=lambda: [TravelStyle.RELAXED],
        description="旅行风格偏好列表（可多选）"
    )
    budget_level: BudgetLevel = Field(default=BudgetLevel.MEDIUM, description="预算等级")
    fitness_level: FitnessLevel = Field(default=FitnessLevel.MEDIUM, description="体力等级")
    interest_tags: list[str] = Field(
        default_factory=list,
        description="兴趣标签列表，如：历史、自然、美食、购物、艺术、科技、运动、宗教等"
    )
    companion: Optional[CompanionInfo] = Field(default=None, description="同行人信息")
    pace_preference: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="行程节奏偏好，0=悠闲慢游，1=紧凑高效"
    )
    dining_preference: str = Field(
        default="balanced",
        description="用餐偏好：local=当地特色，fast=快捷简餐，balanced=均衡搭配"
    )
    rest_frequency: str = Field(
        default="normal",
        description="休息频率：low=少休息，normal=正常，high=多休息"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "age_group": "young",
                "travel_styles": ["cultural", "foodie"],
                "budget_level": "medium",
                "fitness_level": "medium",
                "interest_tags": ["历史", "美食", "艺术"],
                "companion": {
                    "count": 2,
                    "has_children": False,
                    "has_elderly": False
                },
                "pace_preference": 0.6,
                "dining_preference": "local",
                "rest_frequency": "normal"
            }
        }


class TravelRequest(BaseModel):
    """旅行请求模型
    用户提交的旅行规划请求，是整个规划流程的入口参数
    """
    city: str = Field(..., description="目标城市名称", min_length=1)
    city_code: Optional[str] = Field(default=None, description="城市编码（百度地图）")
    start_date: str = Field(..., description="出发日期，格式：YYYY-MM-DD")
    days: int = Field(..., description="旅行天数", ge=1, le=30)
    daily_budget: Optional[float] = Field(default=None, description="每日预算（元），不填则根据预算等级自动估算")
    special_needs: list[str] = Field(
        default_factory=list,
        description="特殊需求列表，如：无障碍通道、素食餐厅、婴儿车友好等"
    )
    user_profile: Optional[UserProfile] = Field(default=None, description="用户画像，不填则使用默认值")
    start_location: Optional[str] = Field(default=None, description="出发地点（酒店/车站等）")
    must_visit: list[str] = Field(
        default_factory=list,
        description="必去景点名称列表"
    )
    avoid_types: list[str] = Field(
        default_factory=list,
        description="要避开的景点类型列表"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "city": "北京",
                "start_date": "2024-05-01",
                "days": 3,
                "daily_budget": 500,
                "special_needs": ["无障碍通道"],
                "user_profile": {
                    "age_group": "young",
                    "travel_styles": ["cultural", "foodie"],
                    "budget_level": "medium",
                    "interest_tags": ["历史", "美食"]
                },
                "start_location": "北京南站",
                "must_visit": ["故宫", "长城"],
                "avoid_types": ["游乐园"]
            }
        }
