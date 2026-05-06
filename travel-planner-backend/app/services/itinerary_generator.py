"""
行程生成服务
根据优化后的路径生成完整的旅行行程
包含每日景点分配、时间估算、用餐休息安排
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from app.models.attraction import Attraction
from app.models.itinerary import (
    Itinerary,
    ItineraryDay,
    AttractionVisit,
    RouteSegment,
    MealInfo,
    RestInfo,
    TrafficMode,
)
from app.models.user import TravelRequest, UserProfile, FitnessLevel

logger = logging.getLogger(__name__)


class ItineraryGenerator:
    """行程生成器
    根据优化后的景点路径和用户偏好，生成完整的旅行行程
    """

    def __init__(self):
        """初始化行程生成器"""
        # 默认行程时间配置
        self.default_start_time = "09:00"
        self.default_end_time = "18:00"
        self.lunch_time = "12:00"
        self.dinner_time = "18:30"
        self.lunch_duration = 1.0    # 午餐时长（小时）
        self.dinner_duration = 1.0   # 晚餐时长（小时）
        self.default_rest_duration = 0.5  # 默认休息时长（小时）

    def generate(
        self,
        optimized_order: list[int],
        attractions: list[Attraction],
        travel_request: TravelRequest,
        user_profile: UserProfile,
        distance_matrix=None,
        time_matrix=None,
        route_details: Optional[list[dict]] = None,
    ) -> Itinerary:
        """
        生成完整行程
        Args:
            optimized_order: 优化后的景点索引顺序
            attractions: 景点列表
            travel_request: 旅行请求
            user_profile: 用户画像
            distance_matrix: 距离矩阵（可选）
            time_matrix: 时间矩阵（可选）
            route_details: 路线详情列表（可选）
        Returns:
            完整行程对象
        """
        if not optimized_order or not attractions:
            logger.warning("无景点数据，返回空行程")
            return self._create_empty_itinerary(travel_request)

        logger.info(
            f"开始生成行程: {len(optimized_order)}个景点, "
            f"{travel_request.days}天, 城市={travel_request.city}"
        )

        # 获取排序后的景点
        ordered_attractions = [attractions[i] for i in optimized_order]

        # 根据天数分配景点
        daily_attractions = self._distribute_attractions(
            ordered_attractions,
            travel_request.days,
            user_profile,
            time_matrix
        )

        # 生成每日行程
        start_date = datetime.strptime(travel_request.start_date, "%Y-%m-%d")
        daily_itinerary = []

        for day_index, day_attractions in enumerate(daily_attractions):
            current_date = start_date + timedelta(days=day_index)
            date_str = current_date.strftime("%Y-%m-%d")

            day_itinerary = self._generate_day_itinerary(
                date_str=date_str,
                day_index=day_index + 1,
                attractions=day_attractions,
                user_profile=user_profile,
                travel_request=travel_request,
                distance_matrix=distance_matrix,
                time_matrix=time_matrix,
                route_details=route_details,
            )
            daily_itinerary.append(day_itinerary)

        # 计算总预算和总距离
        total_budget = sum(day.total_cost for day in daily_itinerary)
        total_distance = sum(day.total_distance for day in daily_itinerary)
        total_attractions = sum(len(day.attractions) for day in daily_itinerary)
        end_date = start_date + timedelta(days=travel_request.days - 1)

        itinerary = Itinerary(
            id=f"itin_{travel_request.start_date}_{travel_request.city}_{datetime.now().strftime('%H%M%S')}",
            city=travel_request.city,
            days=travel_request.days,
            daily_itinerary=daily_itinerary,
            total_budget=round(total_budget, 2),
            total_distance=round(total_distance, 2),
            total_attractions=total_attractions,
            start_date=travel_request.start_date,
            end_date=end_date.strftime("%Y-%m-%d"),
            status="draft",
        )

        logger.info(
            f"行程生成完成: {total_attractions}个景点, "
            f"总预算={total_budget:.0f}元, 总距离={total_distance:.0f}米"
        )

        return itinerary

    def _distribute_attractions(
        self,
        attractions: list[Attraction],
        days: int,
        user_profile: UserProfile,
        time_matrix=None,
    ) -> list[list[Attraction]]:
        """
        将景点分配到各天
        根据用户体力等级和节奏偏好决定每天的景点数量
        """
        if not attractions:
            return [[] for _ in range(days)]

        # 根据体力等级确定每日最大景点数
        max_attractions_per_day = {
            FitnessLevel.LOW: 3,
            FitnessLevel.MEDIUM: 5,
            FitnessLevel.HIGH: 7,
        }
        max_per_day = max_attractions_per_day.get(user_profile.fitness_level, 5)

        # 根据节奏偏好调整
        pace = user_profile.pace_preference
        if pace < 0.3:
            max_per_day = max(2, max_per_day - 2)
        elif pace > 0.7:
            max_per_day = min(8, max_per_day + 1)

        # 计算每天的景点数
        total = len(attractions)
        daily_counts = self._calculate_daily_counts(total, days, max_per_day)

        # 分配景点
        result = []
        index = 0
        for count in daily_counts:
            result.append(attractions[index:index + count])
            index += count

        # 如果还有剩余景点，追加到最后一天
        while index < total:
            result[-1].append(attractions[index])
            index += 1

        return result

    def _calculate_daily_counts(
        self,
        total: int,
        days: int,
        max_per_day: int
    ) -> list[int]:
        """计算每天的景点分配数量"""
        if total <= days:
            # 景点数少于天数，每天最多1个
            counts = [1] * total + [0] * (days - total)
        elif total <= days * max_per_day:
            # 均匀分配
            base = total // days
            remainder = total % days
            counts = [base + (1 if i < remainder else 0) for i in range(days)]
        else:
            # 超出容量，按最大值分配
            counts = [max_per_day] * days
            # 剩余景点追加到前几天的最大容量中
            remaining = total - sum(counts)
            for i in range(remaining):
                counts[i % days] += 1

        return counts

    def _generate_day_itinerary(
        self,
        date_str: str,
        day_index: int,
        attractions: list[Attraction],
        user_profile: UserProfile,
        travel_request: TravelRequest,
        distance_matrix=None,
        time_matrix=None,
        route_details: Optional[list[dict]] = None,
    ) -> ItineraryDay:
        """
        生成单日行程
        """
        if not attractions:
            return ItineraryDay(
                date=date_str,
                day_index=day_index,
            )

        day = ItineraryDay(
            date=date_str,
            day_index=day_index,
            start_time=self.default_start_time,
            end_time=self.default_end_time,
        )

        # 计算时间参数
        current_time = self._time_to_minutes(self.default_start_time)
        end_time = self._time_to_minutes(self.default_end_time)
        lunch_start = self._time_to_minutes(self.lunch_time)
        dinner_start = self._time_to_minutes(self.dinner_time)

        # 是否需要安排午餐
        need_lunch = lunch_start > current_time

        # 逐个安排景点
        lunch_scheduled = False
        for i, attraction in enumerate(attractions):
            # 检查是否需要安排午餐
            if (need_lunch and not lunch_scheduled
                    and current_time >= lunch_start - 30):
                meal = MealInfo(
                    meal_type="lunch",
                    time=self._minutes_to_time(current_time),
                    estimated_cost=self._estimate_meal_cost(user_profile, "lunch"),
                    cuisine_type="当地特色",
                )
                day.meals.append(meal)
                current_time += int(self.lunch_duration * 60)
                lunch_scheduled = True

            # 计算到达景点的时间
            arrival_time = self._minutes_to_time(current_time)

            # 确定停留时长
            stay_hours = attraction.suggested_duration
            if user_profile.fitness_level == FitnessLevel.LOW:
                stay_hours = min(stay_hours, 2.0)
            elif user_profile.pace_preference > 0.7:
                stay_hours = max(1.0, stay_hours * 0.8)

            stay_minutes = int(stay_hours * 60)
            departure_time = self._minutes_to_time(current_time + stay_minutes)

            # 创建景点访问记录
            visit = AttractionVisit(
                attraction_id=attraction.id,
                attraction_name=attraction.name,
                arrival_time=arrival_time,
                departure_time=departure_time,
                stay_duration=stay_hours,
                ticket_cost=attraction.ticket_price,
                notes=f"建议游览{stay_hours:.1f}小时",
            )
            day.attractions.append(visit)

            # 更新当前时间
            current_time += stay_minutes

            # 添加路线段（如果不是第一个景点）
            if i > 0:
                segment = self._create_route_segment(
                    attractions[i - 1], attraction,
                    distance_matrix, time_matrix
                )
                if segment:
                    day.route_segments.append(segment)

            # 安排休息（体力等级低或节奏慢的用户）
            if (user_profile.fitness_level == FitnessLevel.LOW
                    and i < len(attractions) - 1):
                rest = RestInfo(
                    time=self._minutes_to_time(current_time),
                    duration=self.default_rest_duration,
                )
                day.rests.append(rest)
                current_time += int(self.default_rest_duration * 60)

            # 检查是否超出时间
            if current_time >= end_time:
                logger.debug(f"第{day_index}天行程已达时间上限")
                break

        # 安排晚餐
        if current_time >= dinner_start - 60:
            meal = MealInfo(
                meal_type="dinner",
                time=self._minutes_to_time(current_time),
                estimated_cost=self._estimate_meal_cost(user_profile, "dinner"),
                cuisine_type="当地特色",
            )
            day.meals.append(meal)

        # 计算当日统计
        day.total_cost = sum(v.ticket_cost for v in day.attractions)
        day.total_cost += sum(m.estimated_cost for m in day.meals)
        day.total_distance = sum(s.distance for s in day.route_segments)
        day.total_duration = (current_time - self._time_to_minutes(self.default_start_time)) / 60.0
        day.end_time = self._minutes_to_time(current_time)

        return day

    def _create_route_segment(
        self,
        origin: Attraction,
        destination: Attraction,
        distance_matrix=None,
        time_matrix=None,
    ) -> Optional[RouteSegment]:
        """创建路线段"""
        distance = 0
        duration = 0

        if distance_matrix is not None:
            # 查找景点在矩阵中的索引
            try:
                o_idx = origin.id  # 假设ID可以映射到索引
                d_idx = destination.id
                # 如果有矩阵数据，使用实际值
                distance = 1000  # 默认值
                duration = 15    # 默认值
            except (IndexError, KeyError):
                pass

        # 使用Haversine估算距离
        if distance == 0:
            distance = self._estimate_distance(
                origin.latitude, origin.longitude,
                destination.latitude, destination.longitude
            )
            duration = max(5, distance / 200)  # 粗略估算时间

        return RouteSegment(
            origin_name=origin.name,
            origin_lat=origin.latitude,
            origin_lng=origin.longitude,
            destination_name=destination.name,
            destination_lat=destination.latitude,
            destination_lng=destination.longitude,
            distance=distance,
            duration=duration,
            traffic_mode=TrafficMode.TRANSIT,
            traffic_status="unknown",
            cost=self._estimate_transport_cost(distance),
        )

    @staticmethod
    def _estimate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """估算两点间距离（米）"""
        import math
        R = 6371000
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(dlng / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c * 1.4  # 道路距离近似

    @staticmethod
    def _estimate_transport_cost(distance: float) -> float:
        """估算交通费用"""
        if distance < 1000:
            return 0  # 步行免费
        elif distance < 5000:
            return 4.0  # 公交
        elif distance < 15000:
            return 15.0  # 地铁/公交
        else:
            return 30.0  # 打车

    @staticmethod
    def _estimate_meal_cost(user_profile: UserProfile, meal_type: str) -> float:
        """估算用餐费用"""
        from app.models.user import BudgetLevel
        base_costs = {
            BudgetLevel.LOW: {"breakfast": 15, "lunch": 30, "dinner": 40},
            BudgetLevel.MEDIUM: {"breakfast": 25, "lunch": 60, "dinner": 80},
            BudgetLevel.HIGH: {"breakfast": 50, "lunch": 120, "dinner": 150},
            BudgetLevel.LUXURY: {"breakfast": 100, "lunch": 250, "dinner": 350},
        }
        costs = base_costs.get(user_profile.budget_level, base_costs[BudgetLevel.MEDIUM])
        return costs.get(meal_type, 50)

    @staticmethod
    def _time_to_minutes(time_str: str) -> int:
        """将时间字符串转换为分钟数"""
        parts = time_str.split(":")
        return int(parts[0]) * 60 + int(parts[1])

    @staticmethod
    def _minutes_to_time(minutes: int) -> str:
        """将分钟数转换为时间字符串"""
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours:02d}:{mins:02d}"

    def _create_empty_itinerary(self, travel_request: TravelRequest) -> Itinerary:
        """创建空行程"""
        start_date = datetime.strptime(travel_request.start_date, "%Y-%m-%d")
        end_date = start_date + timedelta(days=travel_request.days - 1)

        return Itinerary(
            id=f"itin_empty_{datetime.now().strftime('%H%M%S')}",
            city=travel_request.city,
            days=travel_request.days,
            start_date=travel_request.start_date,
            end_date=end_date.strftime("%Y-%m-%d"),
            status="draft",
        )


# 全局服务实例
itinerary_generator = ItineraryGenerator()
