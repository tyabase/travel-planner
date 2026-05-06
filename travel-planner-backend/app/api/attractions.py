"""
景点相关API接口
提供景点搜索和景点详情查询功能
"""

import logging
from typing import Optional

from fastapi import APIRouter, Query, HTTPException

from app.models.attraction import Attraction, AttractionType, AttractionSearchResult
from app.services.baidu_map import baidu_map_service, BaiduMapError

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/search")
async def search_attractions(
    city: str = Query(..., description="城市名称"),
    keywords: str = Query(default="", description="搜索关键词"),
    types: str = Query(default="", description="景点类型"),
    page: int = Query(default=1, description="页码", ge=1),
    page_size: int = Query(default=20, description="每页数量", ge=1, le=20),
    latitude: Optional[float] = Query(default=None, description="中心点纬度（周边搜索用）"),
    longitude: Optional[float] = Query(default=None, description="中心点经度（周边搜索用）"),
    radius: int = Query(default=10000, description="搜索半径（米）", ge=100, le=50000),
):
    """
    搜索景点
    支持按城市、关键词、类型搜索景点，也支持周边搜索
    """
    try:
        logger.info(
            f"搜索景点: city={city}, keywords={keywords}, "
            f"types={types}, page={page}"
        )

        if latitude is not None and longitude is not None:
            # 周边搜索模式
            location = f"{latitude},{longitude}"
            data = await baidu_map_service.search_nearby(
                location=location,
                keywords=keywords if keywords else "景点",
                radius=radius,
                types=types,
            )
        else:
            # 城市搜索模式
            data = await baidu_map_service.search_poi(
                city=city,
                keywords=keywords if keywords else "景点",
                types=types,
                page_size=page_size,
                page_num=page - 1,
            )

        # 解析搜索结果
        raw_results = data.get("results", [])
        total = data.get("total", 0)

        attractions = []
        for item in raw_results:
            location = item.get("location", {})
            detail_info = item.get("detail_info", {})

            attraction = Attraction(
                id=item.get("uid", ""),
                name=item.get("name", ""),
                latitude=location.get("lat", 0),
                longitude=location.get("lng", 0),
                address=item.get("address", ""),
                type=_map_poi_type(item.get("detail_info", {}).get("type", "")),
                rating=detail_info.get("overall_rating", 4.0),
                popularity=min(100, detail_info.get("comment_num", 0) / 10),
                open_time=detail_info.get("open_time", "09:00-17:00"),
                ticket_price=_parse_ticket_price(detail_info.get("price", "")),
                description=detail_info.get("description", ""),
                tags=_parse_tags(detail_info.get("tag", "")),
                image_url=detail_info.get("image_url"),
                phone=detail_info.get("phone"),
            )
            attractions.append(attraction)

        result = AttractionSearchResult(
            total=total,
            page=page,
            page_size=page_size,
            items=attractions,
        )

        return {
            "success": True,
            "data": result.model_dump()
        }

    except BaiduMapError as e:
        logger.error(f"搜索景点失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索景点失败: {e.message}")
    except Exception as e:
        logger.error(f"搜索景点异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@router.get("/{attraction_id}")
async def get_attraction_detail(attraction_id: str):
    """
    获取景点详情
    根据景点UID获取详细信息
    """
    try:
        logger.info(f"获取景点详情: {attraction_id}")

        data = await baidu_map_service.get_place_detail(attraction_id)

        results = data.get("result", [])
        if not results:
            raise HTTPException(status_code=404, detail=f"景点不存在: {attraction_id}")

        detail = results[0]
        location = detail.get("location", {})
        detail_info = detail.get("detail_info", {})

        attraction = {
            "id": detail.get("uid", attraction_id),
            "name": detail.get("name", ""),
            "latitude": location.get("lat", 0),
            "longitude": location.get("lng", 0),
            "address": detail.get("address", ""),
            "type": _map_poi_type(detail_info.get("type", "")),
            "rating": detail_info.get("overall_rating", 4.0),
            "popularity": min(100, detail_info.get("comment_num", 0) / 10),
            "open_time": detail_info.get("open_time", "09:00-17:00"),
            "ticket_price": _parse_ticket_price(detail_info.get("price", "")),
            "description": detail_info.get("description", ""),
            "tags": _parse_tags(detail_info.get("tag", "")),
            "image_url": detail_info.get("detail_info", {}).get("image_url"),
            "phone": detail_info.get("detail_info", {}).get("phone"),
            "website": detail_info.get("detail_info", {}).get("url"),
            "navi_lng": detail_info.get("detail_info", {}).get("navi_lng"),
            "navi_lat": detail_info.get("detail_info", {}).get("navi_lat"),
        }

        return {
            "success": True,
            "data": attraction
        }

    except HTTPException:
        raise
    except BaiduMapError as e:
        logger.error(f"获取景点详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取景点详情失败: {e.message}")
    except Exception as e:
        logger.error(f"获取景点详情异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


def _map_poi_type(poi_type: str) -> AttractionType:
    """将百度地图POI类型映射到景点类型"""
    type_mapping = {
        "旅游景点": AttractionType.SCENIC,
        "风景名胜": AttractionType.SCENIC,
        "历史古迹": AttractionType.HISTORICAL,
        "博物馆": AttractionType.MUSEUM,
        "纪念馆": AttractionType.MUSEUM,
        "寺庙": AttractionType.TEMPLE,
        "教堂": AttractionType.TEMPLE,
        "公园": AttractionType.PARK,
        "游乐园": AttractionType.AMUSEMENT,
        "购物中心": AttractionType.SHOPPING,
        "美食街": AttractionType.FOOD_STREET,
        "美术馆": AttractionType.ART_GALLERY,
        "剧院": AttractionType.THEATER,
        "体育场馆": AttractionType.SPORTS,
    }

    for keyword, attr_type in type_mapping.items():
        if keyword in poi_type:
            return attr_type

    return AttractionType.OTHER


def _parse_ticket_price(price_str: str) -> float:
    """解析门票价格字符串"""
    if not price_str:
        return 0.0

    import re
    # 匹配数字（包括小数）
    numbers = re.findall(r'[\d.]+', price_str)
    if numbers:
        try:
            return float(numbers[0])
        except ValueError:
            return 0.0

    # 检查免费关键词
    if any(kw in price_str for kw in ["免费", "0元", "无需门票"]):
        return 0.0

    return 0.0


def _parse_tags(tag_str: str) -> list[str]:
    """解析标签字符串"""
    if not tag_str:
        return []

    # 百度地图标签通常用分号分隔
    tags = [t.strip() for t in tag_str.replace(";", ",").split(",")]
    return [t for t in tags if t]
