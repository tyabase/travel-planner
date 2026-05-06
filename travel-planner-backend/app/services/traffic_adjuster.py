"""
实时交通调整服务
根据实时路况信息动态调整行程安排
"""

import logging
from typing import Optional

from app.models.itinerary import Itinerary, ItineraryDay, RouteSegment
from app.services.baidu_map import baidu_map_service, BaiduMapError

logger = logging.getLogger(__name__)


class TrafficAdjuster:
    """交通调整器
    监控实时路况，当检测到严重拥堵时触发行程调整
    """

    # 路况等级阈值
    CONGESTION_THRESHOLD = 0.7    # 拥堵阈值
    SLOW_THRESHOLD = 0.5          # 缓行阈值
    TIME_BUFFER_MINUTES = 30      # 时间缓冲（分钟）
    DETOUR_FACTOR = 1.5           # 绕路系数

    def __init__(self):
        """初始化交通调整器"""
        self._traffic_cache: dict[str, dict] = {}

    async def check_traffic(
        self,
        route_segments: list[RouteSegment]
    ) -> dict:
        """
        检查路线段的实时交通状况
        Args:
            route_segments: 路线段列表
        Returns:
            交通检查结果
            {
                "status": "normal" | "slow" | "congested",
                "segments": [
                    {
                        "index": int,
                        "origin": str,
                        "destination": str,
                        "congestion_level": float,
                        "estimated_delay": float,
                        "suggestion": str,
                    }
                ],
                "adjustments_needed": bool,
                "total_delay_minutes": float,
            }
        """
        if not route_segments:
            return {
                "status": "normal",
                "segments": [],
                "adjustments_needed": False,
                "total_delay_minutes": 0,
            }

        logger.info(f"开始检查 {len(route_segments)} 个路线段的交通状况")

        results = []
        total_delay = 0.0
        has_congestion = False

        for i, segment in enumerate(route_segments):
            segment_result = await self._check_segment_traffic(i, segment)
            results.append(segment_result)

            if segment_result["congestion_level"] >= self.CONGESTION_THRESHOLD:
                has_congestion = True

            total_delay += segment_result["estimated_delay"]

        # 确定整体状态
        if has_congestion:
            status = "congested"
        elif total_delay > self.TIME_BUFFER_MINUTES:
            status = "slow"
        else:
            status = "normal"

        traffic_result = {
            "status": status,
            "segments": results,
            "adjustments_needed": has_congestion or total_delay > self.TIME_BUFFER_MINUTES,
            "total_delay_minutes": round(total_delay, 1),
        }

        logger.info(
            f"交通检查完成: 状态={status}, "
            f"总延误={total_delay:.1f}分钟, "
            f"需要调整={traffic_result['adjustments_needed']}"
        )

        return traffic_result

    async def _check_segment_traffic(
        self,
        index: int,
        segment: RouteSegment
    ) -> dict:
        """
        检查单个路线段的交通状况
        """
        congestion_level = 0.0
        estimated_delay = 0.0
        suggestion = "路况正常"

        try:
            # 尝试获取实时路况
            # 使用起点和终点之间的路线信息
            road_info = f"{segment.origin_name}到{segment.destination_name}"

            traffic_data = await baidu_map_service.get_realtime_traffic(
                road_name=segment.origin_name,
                city=""
            )

            # 解析路况数据
            evaluation = traffic_data.get("evaluation", {})
            congestion_level = evaluation.get("congestion", 0.5)

            # 根据拥堵等级计算延误时间
            if congestion_level >= self.CONGESTION_THRESHOLD:
                # 严重拥堵：预计延误为正常时间的50%-100%
                delay_ratio = 0.5 + (congestion_level - self.CONGESTION_THRESHOLD) * 1.0
                estimated_delay = segment.duration * delay_ratio
                suggestion = "严重拥堵，建议绕行或更换交通方式"
            elif congestion_level >= self.SLOW_THRESHOLD:
                # 缓行：预计延误为正常时间的20%-50%
                delay_ratio = 0.2 + (congestion_level - self.SLOW_THRESHOLD) * 0.6
                estimated_delay = segment.duration * delay_ratio
                suggestion = "道路缓行，建议预留额外时间"
            else:
                suggestion = "路况良好"

        except BaiduMapError as e:
            logger.warning(f"获取路况数据失败: {e}")
            congestion_level = 0.3  # 默认假设轻微拥堵
            suggestion = "路况数据暂不可用，建议预留缓冲时间"
        except Exception as e:
            logger.error(f"检查路线段交通异常: {e}")
            suggestion = "检查失败，请手动确认路况"

        return {
            "index": index,
            "origin": segment.origin_name,
            "destination": segment.destination_name,
            "congestion_level": round(congestion_level, 2),
            "estimated_delay": round(estimated_delay, 1),
            "suggestion": suggestion,
            "original_duration": segment.duration,
            "adjusted_duration": round(segment.duration + estimated_delay, 1),
        }

    async def adjust_itinerary(
        self,
        itinerary: Itinerary,
        traffic_data: dict
    ) -> Itinerary:
        """
        根据交通数据调整行程
        Args:
            itinerary: 原始行程
            traffic_data: 交通检查结果
        Returns:
            调整后的行程
        """
        if not traffic_data.get("adjustments_needed", False):
            logger.info("无需调整行程")
            return itinerary

        logger.info("开始根据交通数据调整行程")

        adjusted_itinerary = itinerary.model_copy(deep=True)
        adjustment_notes = []

        segments_info = traffic_data.get("segments", [])

        for day in adjusted_itinerary.daily_itinerary:
            for segment_info in segments_info:
                idx = segment_info["index"]
                if idx >= len(day.route_segments):
                    continue

                segment = day.route_segments[idx]
                congestion = segment_info["congestion_level"]
                delay = segment_info["estimated_delay"]
                suggestion = segment_info["suggestion"]

                # 更新路线段信息
                segment.traffic_status = (
                    "congested" if congestion >= self.CONGESTION_THRESHOLD
                    else "slow" if congestion >= self.SLOW_THRESHOLD
                    else "smooth"
                )

                # 调整预计时间
                segment.duration = segment_info.get("adjusted_duration", segment.duration)

                # 根据拥堵程度生成调整建议
                if congestion >= self.CONGESTION_THRESHOLD:
                    note = self._generate_congestion_adjustment(
                        day, segment, idx, delay
                    )
                    adjustment_notes.append(note)

                    # 调整后续景点时间
                    self._shift_subsequent_times(day, idx, delay)

        adjusted_itinerary.traffic_adjusted = True
        adjusted_itinerary.adjustment_notes = adjustment_notes

        logger.info(f"行程调整完成，共 {len(adjustment_notes)} 项调整")

        return adjusted_itinerary

    def _generate_congestion_adjustment(
        self,
        day: ItineraryDay,
        segment: RouteSegment,
        segment_index: int,
        delay_minutes: float
    ) -> str:
        """
        生成拥堵调整建议
        """
        suggestions = []

        # 建议1：缩短当前景点停留时间
        if segment_index < len(day.attractions):
            current_attraction = day.attractions[segment_index]
            if current_attraction.stay_duration > 1.5:
                reduction = min(delay_minutes / 60, current_attraction.stay_duration - 0.5)
                reduction = max(0, reduction)  # 确保不低于最小停留时长
                current_attraction.stay_duration -= reduction
                suggestions.append(
                    f"建议缩短「{current_attraction.attraction_name}」"
                    f"游览时间{reduction:.1f}小时"
                )

        # 建议2：更换交通方式
        if segment.traffic_mode.value == "transit":
            suggestions.append(
                f"建议「{segment.origin_name}」到「{segment.destination_name}」"
                f"改为打车或骑行以避开拥堵"
            )

        # 建议3：调整行程顺序
        if delay_minutes > 30:
            suggestions.append(
                f"「{segment.origin_name}」到「{segment.destination_name}」"
                f"预计延误{delay_minutes:.0f}分钟，建议调整游览顺序"
            )

        return "; ".join(suggestions) if suggestions else f"路况拥堵，预计延误{delay_minutes:.0f}分钟"

    def _shift_subsequent_times(
        self,
        day: ItineraryDay,
        segment_index: int,
        delay_minutes: float
    ) -> None:
        """
        延后后续景点的时间安排
        """
        if segment_index + 1 >= len(day.attractions):
            return

        for i in range(segment_index + 1, len(day.attractions)):
            visit = day.attractions[i]
            if visit.arrival_time and visit.departure_time:
                try:
                    arrival = self._time_str_to_minutes(visit.arrival_time)
                    departure = self._time_str_to_minutes(visit.departure_time)

                    visit.arrival_time = self._minutes_to_time_str(
                        arrival + int(delay_minutes)
                    )
                    visit.departure_time = self._minutes_to_time_str(
                        departure + int(delay_minutes)
                    )
                except (ValueError, IndexError):
                    pass

        # 更新当天结束时间
        if day.attractions:
            last_visit = day.attractions[-1]
            if last_visit.departure_time:
                try:
                    end_minutes = self._time_str_to_minutes(last_visit.departure_time)
                    day.end_time = self._minutes_to_time_str(end_minutes)
                except (ValueError, IndexError):
                    pass

    @staticmethod
    def _time_str_to_minutes(time_str: str) -> int:
        """时间字符串转分钟数"""
        parts = time_str.split(":")
        return int(parts[0]) * 60 + int(parts[1])

    @staticmethod
    def _minutes_to_time_str(minutes: int) -> str:
        """分钟数转时间字符串"""
        hours = (minutes // 60) % 24
        mins = minutes % 60
        return f"{hours:02d}:{mins:02d}"


# 全局服务实例
traffic_adjuster = TrafficAdjuster()
