"""
百度地图API集成服务
封装百度地图Web服务API的调用，提供POI搜索、路线规划、距离矩阵等功能
百度地图API文档：https://lbsyun.baidu.com/
"""

import hashlib
import logging
import time
from typing import Optional
from urllib.parse import urlencode

import httpx
from cachetools import TTLCache

from app.config import settings

logger = logging.getLogger(__name__)

# 百度地图API基础URL
BAIDU_MAP_BASE_URL = "https://api.map.baidu.com"

# API缓存：减少重复请求
_api_cache = TTLCache(maxsize=500, ttl=settings.CACHE_TTL)


class BaiduMapError(Exception):
    """百度地图API调用异常"""
    def __init__(self, message: str, status_code: int = 0):
        self.message = message
        self.status_code = status_code
        super().__init__(f"百度地图API错误 [{status_code}]: {message}")


class BaiduMapService:
    """百度地图API服务类
    封装所有百度地图Web服务API调用，包含缓存、重试和错误处理
    """

    def __init__(self):
        """初始化百度地图服务"""
        self.ak = settings.BAIDU_MAP_AK
        self.sk = settings.BAIDU_MAP_SK
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info("百度地图服务初始化完成")

    async def close(self):
        """关闭HTTP客户端"""
        await self.client.aclose()

    def _generate_sn(self, query_params: dict) -> str:
        """
        生成百度地图API的SN签名（安全校验）
        参考文档：https://lbsyun.baidu.com/index.php?title=webapi/appendix
        """
        if not self.sk:
            return ""

        # 对query参数按key排序拼接
        sorted_params = sorted(query_params.items())
        query_str = urlencode(sorted_params)

        # 拼接请求路径和查询字符串
        raw_str = f"/{query_str}{self.sk}"
        # URL编码
        encoded_str = urlencode([("", raw_str)])[1:]
        # MD5加密
        sn = hashlib.md5(encoded_str.encode("utf-8")).hexdigest()
        return sn

    async def _request(
        self,
        path: str,
        params: dict,
        use_cache: bool = True
    ) -> dict:
        """
        通用请求方法
        Args:
            path: API路径（如 /place/v2/search）
            params: 请求参数
            use_cache: 是否使用缓存
        Returns:
            API响应JSON数据
        Raises:
            BaiduMapError: API调用失败
        """
        # 添加AK
        params["ak"] = self.ak

        # 生成SN签名
        sn = self._generate_sn(params)
        if sn:
            params["sn"] = sn

        # 缓存检查
        cache_key = f"{path}:{urlencode(sorted(params.items()))}"
        if use_cache and cache_key in _api_cache:
            logger.debug(f"命中缓存: {path}")
            return _api_cache[cache_key]

        # 构建完整URL
        url = f"{BAIDU_MAP_BASE_URL}{path}"

        try:
            logger.debug(f"请求百度地图API: {path}, 参数: {list(params.keys())}")
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            # 检查API返回状态
            if data.get("status") != 0:
                error_msg = data.get("message", "未知错误")
                logger.error(f"百度地图API返回错误: status={data.get('status')}, msg={error_msg}")
                raise BaiduMapError(error_msg, data.get("status", -1))

            # 写入缓存
            if use_cache:
                _api_cache[cache_key] = data

            return data

        except httpx.TimeoutException:
            logger.error(f"百度地图API请求超时: {path}")
            raise BaiduMapError("请求超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            logger.error(f"百度地图API HTTP错误: {e.response.status_code}")
            raise BaiduMapError(f"HTTP错误: {e.response.status_code}")
        except BaiduMapError:
            raise
        except Exception as e:
            logger.error(f"百度地图API请求异常: {e}")
            raise BaiduMapError(f"请求异常: {str(e)}")

    async def search_poi(
        self,
        city: str,
        keywords: str = "",
        types: str = "",
        page_size: int = 20,
        page_num: int = 0
    ) -> dict:
        """
        搜索POI（兴趣点）
        Args:
            city: 城市名称
            keywords: 搜索关键词
            types: POI类型编码，参考百度地图POI分类
            page_size: 每页数量（最大20）
            page_num: 页码（从0开始）
        Returns:
            POI搜索结果
        """
        params = {
            "query": keywords,
            "region": city,
            "city_limit": "true",
            "output": "json",
            "page_size": min(page_size, 20),
            "page_num": page_num,
            "scope": "2",  # 返回详细信息
        }

        if types:
            params["tag"] = types

        data = await self._request("/place/v2/search", params)
        return data

    async def search_nearby(
        self,
        location: str,
        keywords: str = "",
        radius: int = 1000,
        types: str = ""
    ) -> dict:
        """
        周边搜索POI
        Args:
            location: 中心点坐标，格式：纬度,经度
            keywords: 搜索关键词
            radius: 搜索半径（米）
            types: POI类型编码
        Returns:
            周边搜索结果
        """
        params = {
            "query": keywords,
            "location": location,
            "radius": radius,
            "output": "json",
            "scope": "2",
        }

        if types:
            params["tag"] = types

        data = await self._request("/place/v2/search", params)
        return data

    async def get_route(
        self,
        origin: str,
        destination: str,
        mode: str = "transit",
        city: str = ""
    ) -> dict:
        """
        获取路线规划
        Args:
            origin: 起点坐标，格式：纬度,经度
            destination: 终点坐标，格式：纬度,经度
            mode: 交通方式 (driving/transit/walking/riding)
            city: 城市名称（公共交通需要）
        Returns:
            路线规划结果
        """
        params = {
            "origin": origin,
            "destination": destination,
            "output": "json",
        }

        if mode == "driving":
            data = await self._request("/direction/v2/driving", params)
        elif mode == "transit":
            params["city"] = city
            data = await self._request("/direction/v2/transit", params)
        elif mode == "walking":
            data = await self._request("/direction/v2/walking", params)
        elif mode == "riding":
            data = await self._request("/direction/v2/riding", params)
        else:
            raise BaiduMapError(f"不支持的交通方式: {mode}")

        return data

    async def get_distance_matrix(
        self,
        origins: list[str],
        destinations: list[str],
        mode: str = "driving"
    ) -> dict:
        """
        获取距离矩阵
        Args:
            origins: 起点坐标列表，格式：["纬度,经度", ...]
            destinations: 终点坐标列表，格式：["纬度,经度", ...]
            mode: 交通方式 (driving/walking)
        Returns:
            距离矩阵结果
        """
        params = {
            "origins": "|".join(origins),
            "destinations": "|".join(destinations),
            "output": "json",
        }

        if mode == "driving":
            data = await self._request("/routematrix/v2/driving", params)
        elif mode == "walking":
            data = await self._request("/routematrix/v2/walking", params)
        else:
            raise BaiduMapError(f"距离矩阵不支持交通方式: {mode}")

        return data

    async def get_realtime_traffic(self, road_name: str, city: str = "") -> dict:
        """
        获取实时路况信息
        Args:
            road_name: 道路名称
            city: 城市名称
        Returns:
            实时路况数据
        """
        # 使用百度地图路况评估API
        params = {
            "road_name": road_name,
            "output": "json",
        }

        if city:
            params["city"] = city

        try:
            data = await self._request("/traffic/v1/road", params, use_cache=False)
            return data
        except BaiduMapError:
            # 路况API可能不可用，返回默认数据
            logger.warning(f"获取路况失败，返回默认数据: {road_name}")
            return {
                "status": 0,
                "road_name": road_name,
                "evaluation": {"congestion": 0.5, "status": "unknown"},
                "message": "路况数据暂不可用"
            }

    async def geocode(self, address: str, city: str = "") -> dict:
        """
        地理编码：将地址转换为坐标
        Args:
            address: 详细地址
            city: 城市名称（提高精度）
        Returns:
            地理编码结果，包含经纬度
        """
        params = {
            "address": address,
            "output": "json",
        }

        if city:
            params["city"] = city

        data = await self._request("/geocoding/v3/", params)

        if data.get("result"):
            location = data["result"].get("location", {})
            return {
                "lat": location.get("lat", 0),
                "lng": location.get("lng", 0),
                "precise": data["result"].get("precise", 0),
                "confidence": data["result"].get("confidence", 0),
                "level": data["result"].get("level", ""),
            }

        raise BaiduMapError(f"地理编码失败: {address}")

    async def reverse_geocode(self, lat: float, lng: float) -> dict:
        """
        逆地理编码：将坐标转换为地址
        Args:
            lat: 纬度
            lng: 经度
        Returns:
            逆地理编码结果，包含地址信息
        """
        params = {
            "location": f"{lat},{lng}",
            "output": "json",
            "coordtype": "wgs84ll",  # 坐标类型
            "extensions_road": "true",
            "extensions_poi": "true",
        }

        data = await self._request("/reverse_geocoding/v3/", params)

        if data.get("result"):
            return data["result"]

        raise BaiduMapError(f"逆地理编码失败: {lat},{lng}")

    async def get_place_detail(self, uid: str) -> dict:
        """
        获取POI详情
        Args:
            uid: POI的唯一标识
        Returns:
            POI详细信息
        """
        params = {
            "uid": uid,
            "output": "json",
            "scope": "2",
        }

        data = await self._request("/place/v2/detail", params)
        return data

    async def get_suggestion(self, query: str, city: str = "", region: str = "") -> dict:
        """
        获取输入提示（自动补全）
        Args:
            query: 输入关键词
            city: 限定城市
            region: 限定区域
        Returns:
            输入提示结果
        """
        params = {
            "query": query,
            "output": "json",
        }

        if city:
            params["city"] = city
        if region:
            params["region"] = region

        data = await self._request("/place/v2/suggestion", params)
        return data


# 全局服务实例
baidu_map_service = BaiduMapService()
