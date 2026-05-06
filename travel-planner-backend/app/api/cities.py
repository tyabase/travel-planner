"""
城市相关API接口
提供城市搜索和城市信息查询功能
"""

import logging
from typing import Optional

from fastapi import APIRouter, Query, HTTPException

from app.services.baidu_map import baidu_map_service, BaiduMapError

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/search")
async def search_cities(
    keyword: str = Query(..., description="城市搜索关键词"),
    limit: int = Query(default=10, description="返回数量限制", ge=1, le=50),
):
    """
    搜索城市
    根据关键词搜索匹配的城市列表
    """
    try:
        logger.info(f"搜索城市: keyword={keyword}, limit={limit}")

        # 使用百度地图API搜索城市
        data = await baidu_map_service.search_poi(
            city=keyword,
            keywords=keyword,
            page_size=min(limit, 20),
        )

        results = data.get("results", [])

        # 提取城市信息
        cities = []
        seen = set()

        for item in results:
            city_name = item.get("city", "")
            if city_name and city_name not in seen:
                seen.add(city_name)
                location = item.get("location", {})
                cities.append({
                    "name": city_name,
                    "address": item.get("address", ""),
                    "latitude": location.get("lat", 0),
                    "longitude": location.get("lng", 0),
                    "uid": item.get("uid", ""),
                })

        return {
            "success": True,
            "data": {
                "total": len(cities),
                "cities": cities[:limit],
            }
        }

    except BaiduMapError as e:
        logger.error(f"搜索城市失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索城市失败: {e.message}")
    except Exception as e:
        logger.error(f"搜索城市异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@router.get("/{city_name}/info")
async def get_city_info(city_name: str):
    """
    获取城市详细信息
    包括城市坐标、行政区划等基本信息
    """
    try:
        logger.info(f"获取城市信息: {city_name}")

        # 地理编码获取城市坐标
        geo_data = await baidu_map_service.geocode(address=city_name, city=city_name)

        # 搜索该城市的景点概览
        poi_data = await baidu_map_service.search_poi(
            city=city_name,
            keywords="景点",
            page_size=5,
        )

        attractions_preview = []
        for item in poi_data.get("results", [])[:5]:
            location = item.get("location", {})
            attractions_preview.append({
                "name": item.get("name", ""),
                "address": item.get("address", ""),
                "latitude": location.get("lat", 0),
                "longitude": location.get("lng", 0),
                "uid": item.get("uid", ""),
            })

        return {
            "success": True,
            "data": {
                "city_name": city_name,
                "latitude": geo_data.get("lat", 0),
                "longitude": geo_data.get("lng", 0),
                "confidence": geo_data.get("confidence", 0),
                "level": geo_data.get("level", ""),
                "attractions_preview": attractions_preview,
            }
        }

    except BaiduMapError as e:
        logger.error(f"获取城市信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取城市信息失败: {e.message}")
    except Exception as e:
        logger.error(f"获取城市信息异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")
