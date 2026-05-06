"""
景点相关数据模型
包含景点基础信息和评分模型
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class AttractionType(str, Enum):
    """景点类型枚举"""
    SCENIC = "scenic"           # 自然风光
    HISTORICAL = "historical"   # 历史古迹
    MUSEUM = "museum"           # 博物馆
    TEMPLE = "temple"           # 宗教场所
    PARK = "park"               # 公园
    AMUSEMENT = "amusement"     # 游乐园
    SHOPPING = "shopping"       # 购物区
    FOOD_STREET = "food_street" # 美食街
    ART_GALLERY = "art_gallery" # 艺术馆
    THEATER = "theater"         # 剧院/演出
    SPORTS = "sports"           # 体育场馆
    OTHER = "other"             # 其他


class Attraction(BaseModel):
    """景点基础信息模型"""
    id: str = Field(..., description="景点唯一标识")
    name: str = Field(..., description="景点名称")
    latitude: float = Field(..., description="纬度", ge=-90, le=90)
    longitude: float = Field(..., description="经度", ge=-180, le=180)
    address: str = Field(default="", description="详细地址")
    type: AttractionType = Field(default=AttractionType.OTHER, description="景点类型")
    rating: float = Field(default=4.0, description="评分（1-5）", ge=1.0, le=5.0)
    popularity: float = Field(default=50.0, description="热度值（0-100）", ge=0, le=100)
    open_time: str = Field(default="09:00-17:00", description="开放时间")
    close_time: str = Field(default="17:00", description="闭馆时间")
    ticket_price: float = Field(default=0.0, description="门票价格（元）", ge=0)
    description: str = Field(default="", description="景点描述")
    tags: list[str] = Field(default_factory=list, description="标签列表")
    suggested_duration: float = Field(default=2.0, description="建议游览时长（小时）", ge=0.5)
    image_url: Optional[str] = Field(default=None, description="景点图片URL")
    phone: Optional[str] = Field(default=None, description="联系电话")
    website: Optional[str] = Field(default=None, description="官方网站")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "attr_001",
                "name": "故宫博物院",
                "latitude": 39.9163,
                "longitude": 116.3972,
                "address": "北京市东城区景山前街4号",
                "type": "historical",
                "rating": 4.8,
                "popularity": 95.0,
                "open_time": "08:30",
                "close_time": "17:00",
                "ticket_price": 60.0,
                "description": "中国明清两代的皇家宫殿，世界上现存规模最大的宫殿型建筑群",
                "tags": ["历史", "建筑", "世界遗产", "博物馆"],
                "suggested_duration": 4.0
            }
        }


class ScoreDetail(BaseModel):
    """评分维度明细"""
    interest_match: float = Field(default=0.0, description="兴趣匹配度得分（0-100）")
    distance_reasonability: float = Field(default=0.0, description="距离合理性得分（0-100）")
    popularity_score: float = Field(default=0.0, description="热度得分（0-100）")
    cost_performance: float = Field(default=0.0, description="性价比得分（0-100）")


class AttractionScore(BaseModel):
    """景点评分模型
    包含景点信息和综合评分，以及各维度的得分明细
    """
    attraction: Attraction = Field(..., description="景点信息")
    total_score: float = Field(default=0.0, description="综合得分（0-100）", ge=0, le=100)
    score_detail: ScoreDetail = Field(default_factory=ScoreDetail, description="各维度得分明细")
    rank: int = Field(default=0, description="排名")

    class Config:
        json_schema_extra = {
            "example": {
                "attraction": {
                    "id": "attr_001",
                    "name": "故宫博物院",
                    "rating": 4.8
                },
                "total_score": 85.5,
                "score_detail": {
                    "interest_match": 90.0,
                    "distance_reasonability": 75.0,
                    "popularity_score": 95.0,
                    "cost_performance": 80.0
                },
                "rank": 1
            }
        }


class AttractionSearchResult(BaseModel):
    """景点搜索结果"""
    total: int = Field(default=0, description="总数量")
    page: int = Field(default=1, description="当前页码")
    page_size: int = Field(default=20, description="每页数量")
    items: list[Attraction] = Field(default_factory=list, description="景点列表")
