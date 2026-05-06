"""
距离矩阵构建服务
调用百度地图API批量获取景点之间的距离和时间矩阵
"""

import logging
from typing import Optional

import numpy as np

from app.models.attraction import Attraction
from app.services.baidu_map import baidu_map_service, BaiduMapError

logger = logging.getLogger(__name__)


class DistanceMatrixBuilder:
    """距离矩阵构建器
    批量调用百度地图距离矩阵API，构建景点间的距离和时间矩阵
    """

    def __init__(self):
        """初始化距离矩阵构建器"""
        # 百度地图距离矩阵API每次最多支持20x20
        self.batch_size = 20

    async def build_matrix(
        self,
        attractions: list[Attraction],
        mode: str = "driving"
    ) -> dict:
        """
        构建距离矩阵和时间矩阵
        Args:
            attractions: 景点列表
            mode: 交通方式 (driving/walking)
        Returns:
            包含距离矩阵和时间矩阵的字典
            {
                "distance_matrix": np.ndarray,  # 距离矩阵（米）
                "time_matrix": np.ndarray,       # 时间矩阵（秒）
                "attraction_ids": list[str],     # 景点ID列表（矩阵行列对应）
                "attraction_names": list[str],   # 景点名称列表
            }
        """
        if not attractions:
            logger.warning("景点列表为空，无法构建距离矩阵")
            return {
                "distance_matrix": np.array([]),
                "time_matrix": np.array([]),
                "attraction_ids": [],
                "attraction_names": [],
            }

        n = len(attractions)
        logger.info(f"开始构建距离矩阵，景点数量: {n}, 交通方式: {mode}")

        # 提取坐标
        coordinates = [
            f"{attr.latitude},{attr.longitude}"
            for attr in attractions
        ]
        attraction_ids = [attr.id for attr in attractions]
        attraction_names = [attr.name for attr in attractions]

        # 初始化矩阵
        distance_matrix = np.zeros((n, n), dtype=np.float64)
        time_matrix = np.zeros((n, n), dtype=np.float64)

        # 分批请求距离矩阵API
        try:
            if n <= self.batch_size:
                # 单次请求
                dist_mat, time_mat = await self._fetch_distance_matrix(
                    coordinates, coordinates, mode
                )
                distance_matrix = dist_mat[:n, :n]
                time_matrix = time_mat[:n, :n]
            else:
                # 分批请求
                distance_matrix, time_matrix = await self._build_matrix_in_batches(
                    coordinates, n, mode
                )

            # 对角线设为0（自身到自身）
            np.fill_diagonal(distance_matrix, 0)
            np.fill_diagonal(time_matrix, 0)

            # 处理无效值（API未返回的距离/时间）
            distance_matrix = np.where(distance_matrix == 0, np.inf, distance_matrix)
            time_matrix = np.where(time_matrix == 0, np.inf, time_matrix)
            np.fill_diagonal(distance_matrix, 0)
            np.fill_diagonal(time_matrix, 0)

            logger.info(f"距离矩阵构建完成，大小: {n}x{n}")
            logger.debug(
                f"距离范围: {np.min(distance_matrix[np.isfinite(distance_matrix)]):.0f}"
                f" - {np.max(distance_matrix[np.isfinite(distance_matrix)]):.0f} 米"
            )

        except BaiduMapError as e:
            logger.error(f"构建距离矩阵失败: {e}")
            # 降级处理：使用Haversine公式估算距离
            logger.warning("降级使用Haversine距离估算")
            distance_matrix = self._fallback_haversine_matrix(attractions)
            time_matrix = self._estimate_time_matrix(distance_matrix, mode)

        return {
            "distance_matrix": distance_matrix,
            "time_matrix": time_matrix,
            "attraction_ids": attraction_ids,
            "attraction_names": attraction_names,
        }

    async def _fetch_distance_matrix(
        self,
        origins: list[str],
        destinations: list[str],
        mode: str
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        调用百度地图API获取距离矩阵
        Returns:
            (距离矩阵, 时间矩阵)
        """
        data = await baidu_map_service.get_distance_matrix(origins, destinations, mode)

        result = data.get("result", [])
        n_origins = len(origins)
        n_dests = len(destinations)

        distance_matrix = np.zeros((n_origins, n_dests), dtype=np.float64)
        time_matrix = np.zeros((n_origins, n_dests), dtype=np.float64)

        for i, row in enumerate(result):
            if i >= n_origins:
                break
            elements = row.get("elements", [])
            for j, elem in enumerate(elements):
                if j >= n_dests:
                    break
                distance_matrix[i][j] = elem.get("distance", {}).get("value", 0)
                time_matrix[i][j] = elem.get("duration", {}).get("value", 0)

        return distance_matrix, time_matrix

    async def _build_matrix_in_batches(
        self,
        coordinates: list[str],
        n: int,
        mode: str
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        分批构建距离矩阵
        当景点数量超过API限制时，分批请求
        """
        distance_matrix = np.zeros((n, n), dtype=np.float64)
        time_matrix = np.zeros((n, n), dtype=np.float64)

        for i in range(0, n, self.batch_size):
            i_end = min(i + self.batch_size, n)
            batch_origins = coordinates[i:i_end]

            for j in range(0, n, self.batch_size):
                j_end = min(j + self.batch_size, n)
                batch_dests = coordinates[j:j_end]

                try:
                    dist_mat, time_mat = await self._fetch_distance_matrix(
                        batch_origins, batch_dests, mode
                    )
                    distance_matrix[i:i_end, j:j_end] = dist_mat[:i_end - i, :j_end - j]
                    time_matrix[i:i_end, j:j_end] = time_mat[:i_end - i, :j_end - j]
                except BaiduMapError as e:
                    logger.error(f"分批获取距离矩阵失败 [{i}:{i_end} x {j}:{j_end}]: {e}")
                    # 该批次使用估算值
                    continue

        return distance_matrix, time_matrix

    @staticmethod
    def _fallback_haversine_matrix(attractions: list[Attraction]) -> np.ndarray:
        """
        降级方案：使用Haversine公式计算直线距离矩阵
        """
        import math

        n = len(attractions)
        matrix = np.zeros((n, n), dtype=np.float64)

        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                lat1, lng1 = attractions[i].latitude, attractions[i].longitude
                lat2, lng2 = attractions[j].latitude, attractions[j].longitude

                # Haversine公式
                R = 6371000  # 地球半径（米）
                dlat = math.radians(lat2 - lat1)
                dlng = math.radians(lng2 - lng1)
                a = (
                    math.sin(dlat / 2) ** 2
                    + math.cos(math.radians(lat1))
                    * math.cos(math.radians(lat2))
                    * math.sin(dlng / 2) ** 2
                )
                c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
                matrix[i][j] = R * c * 1.4  # 直线距离 * 1.4 近似道路距离

        return matrix

    @staticmethod
    def _estimate_time_matrix(
        distance_matrix: np.ndarray,
        mode: str
    ) -> np.ndarray:
        """
        根据距离矩阵估算时间矩阵
        """
        # 不同交通方式的平均速度（米/秒）
        avg_speeds = {
            "driving": 10.0,    # 市区驾车约36km/h
            "walking": 1.2,     # 步行约4.3km/h
            "transit": 6.0,     # 公交约21.6km/h
            "cycling": 4.0,     # 骑行约14.4km/h
        }

        speed = avg_speeds.get(mode, 8.0)

        # 时间 = 距离 / 速度
        time_matrix = np.where(
            np.isinf(distance_matrix),
            np.inf,
            distance_matrix / speed
        )

        return time_matrix


# 全局服务实例
distance_matrix_builder = DistanceMatrixBuilder()
