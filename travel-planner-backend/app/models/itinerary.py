"""
行程相关数据模型
包含行程日、路线段和完整行程模型
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TrafficMode(str, Enum):
    """交通方式枚举"""
    WALKING = "walking"       # 步行
    DRIVING = "driving"       # 驾车
    TRANSIT = "transit"       # 公共交通
    CYCLING = "cycling"       # 骑行
    TAXI = "taxi"             # 打车


class RouteSegment(BaseModel):
    """路线段模型
    描述两个地点之间的交通路线信息
    """
    origin_name: str = Field(..., description="起点名称")
    origin_lat: float = Field(..., description="起点纬度")
    origin_lng: float = Field(..., description="起点经度")
    destination_name: str = Field(..., description="终点名称")
    destination_lat: float = Field(..., description="终点纬度")
    destination_lng: float = Field(..., description="终点经度")
    distance: float = Field(default=0.0, description="距离（米）", ge=0)
    duration: float = Field(default=0.0, description="预计时间（分钟）", ge=0)
    traffic_mode: TrafficMode = Field(default=TrafficMode.TRANSIT, description="交通方式")
    polyline: list[dict[str, float]] = Field(
        default_factory=list,
        description="路线坐标点列表 [{lat, lng}, ...]"
    )
    traffic_status: str = Field(default="unknown", description="路况状态：smooth/slow/congested/unknown")
    cost: float = Field(default=0.0, description="预估交通费用（元）", ge=0)
    description: str = Field(default="", description="路线描述")

    class Config:
        json_schema_extra = {
            "example": {
                "origin_name": "故宫博物院",
                "origin_lat": 39.9163,
                "origin_lng": 116.3972,
                "destination_name": "天坛公园",
                "destination_lat": 39.8822,
                "destination_lng": 116.4066,
                "distance": 5200,
                "duration": 25,
                "traffic_mode": "transit",
                "traffic_status": "smooth",
                "cost": 4.0
            }
        }


class AttractionVisit(BaseModel):
    """景点访问信息"""
    attraction_id: str = Field(..., description="景点ID")
    attraction_name: str = Field(..., description="景点名称")
    arrival_time: str = Field(default="", description="到达时间 HH:MM")
    departure_time: str = Field(default="", description="离开时间 HH:MM")
    stay_duration: float = Field(default=2.0, description="停留时长（小时）", ge=0.5)
    ticket_cost: float = Field(default=0.0, description="门票费用（元）", ge=0)
    notes: str = Field(default="", description="备注")


class MealInfo(BaseModel):
    """用餐信息"""
    meal_type: str = Field(..., description="用餐类型：breakfast/lunch/dinner/snack")
    time: str = Field(default="12:00", description="用餐时间 HH:MM")
    restaurant_name: Optional[str] = Field(default=None, description="推荐餐厅名称")
    estimated_cost: float = Field(default=50.0, description="预估费用（元）", ge=0)
    cuisine_type: Optional[str] = Field(default=None, description="菜系类型")


class RestInfo(BaseModel):
    """休息信息"""
    time: str = Field(default="15:00", description="休息时间 HH:MM")
    duration: float = Field(default=0.5, description="休息时长（小时）", ge=0.25)
    location: Optional[str] = Field(default=None, description="休息地点")


class ItineraryDay(BaseModel):
    """单日行程模型"""
    date: str = Field(..., description="日期，格式：YYYY-MM-DD")
    day_index: int = Field(..., description="第几天（从1开始）", ge=1)
    attractions: list[AttractionVisit] = Field(default_factory=list, description="景点访问列表")
    route_segments: list[RouteSegment] = Field(default_factory=list, description="路线段列表")
    meals: list[MealInfo] = Field(default_factory=list, description="用餐安排")
    rests: list[RestInfo] = Field(default_factory=list, description="休息安排")
    total_distance: float = Field(default=0.0, description="总距离（米）", ge=0)
    total_duration: float = Field(default=0.0, description="总时间（小时）", ge=0)
    total_cost: float = Field(default=0.0, description="总花费（元）", ge=0)
    start_time: str = Field(default="09:00", description="出发时间")
    end_time: str = Field(default="18:00", description="结束时间")
    notes: str = Field(default="", description="当日备注")

    class Config:
        json_schema_extra = {
            "example": {
                "date": "2024-05-01",
                "day_index": 1,
                "attractions": [
                    {
                        "attraction_id": "attr_001",
                        "attraction_name": "故宫博物院",
                        "arrival_time": "09:00",
                        "departure_time": "12:00",
                        "stay_duration": 3.0,
                        "ticket_cost": 60.0
                    }
                ],
                "total_distance": 8500,
                "total_duration": 8.0,
                "total_cost": 200.0
            }
        }


class Itinerary(BaseModel):
    """完整行程模型"""
    id: str = Field(default="", description="行程唯一标识")
    city: str = Field(..., description="城市名称")
    days: int = Field(..., description="总天数", ge=1)
    daily_itinerary: list[ItineraryDay] = Field(default_factory=list, description="每日行程列表")
    total_budget: float = Field(default=0.0, description="总预算（元）", ge=0)
    total_distance: float = Field(default=0.0, description="总距离（米）", ge=0)
    total_attractions: int = Field(default=0, description="总景点数")
    start_date: str = Field(default="", description="开始日期")
    end_date: str = Field(default="", description="结束日期")
    status: str = Field(default="draft", description="行程状态：draft/confirmed/modified")
    traffic_adjusted: bool = Field(default=False, description="是否已进行交通调整")
    adjustment_notes: list[str] = Field(default_factory=list, description="调整说明")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "itin_20240501_001",
                "city": "北京",
                "days": 3,
                "total_budget": 1500.0,
                "total_distance": 25000,
                "total_attractions": 12,
                "start_date": "2024-05-01",
                "end_date": "2024-05-03",
                "status": "draft"
            }
        }


class ItineraryExport(BaseModel):
    """行程导出模型"""
    format: str = Field(default="json", description="导出格式：json/text/image")
    itinerary: Itinerary = Field(..., description="行程数据")
    summary: str = Field(default="", description="行程摘要文本")
