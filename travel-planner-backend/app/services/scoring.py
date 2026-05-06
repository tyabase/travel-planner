"""
景点评分筛选服务
根据用户画像对景点进行综合评分和排序
评分维度：兴趣匹配度(40%) + 距离合理性(20%) + 热度(20%) + 性价比(20%)
"""

import logging
import math
from typing import Optional

from app.config import settings
from app.models.attraction import Attraction, AttractionScore, ScoreDetail
from app.models.user import UserProfile, BudgetLevel, FitnessLevel

logger = logging.getLogger(__name__)


class AttractionScorer:
    """景点评分器
    根据用户画像对景点进行多维度评分，生成综合排序
    """

    def __init__(self):
        """初始化评分器，从配置读取权重"""
        self.weight_interest = settings.WEIGHT_INTEREST_MATCH
        self.weight_distance = settings.WEIGHT_DISTANCE
        self.weight_popularity = settings.WEIGHT_POPULARITY
        self.weight_cost = settings.WEIGHT_COST_PERFORMANCE

        # 验证权重总和为1
        total = self.weight_interest + self.weight_distance + self.weight_popularity + self.weight_cost
        if abs(total - 1.0) > 0.01:
            logger.warning(f"评分权重总和为 {total:.2f}，应为1.0，已自动归一化")
            self.weight_interest /= total
            self.weight_distance /= total
            self.weight_popularity /= total
            self.weight_cost /= total

    def score_attractions(
        self,
        attractions: list[Attraction],
        user_profile: UserProfile,
        center_lat: float = 0.0,
        center_lng: float = 0.0
    ) -> list[AttractionScore]:
        """
        对景点列表进行综合评分
        Args:
            attractions: 景点列表
            user_profile: 用户画像
            center_lat: 中心点纬度（用于距离合理性计算）
            center_lng: 中心点经度
        Returns:
            按综合得分降序排列的景点评分列表
        """
        if not attractions:
            logger.warning("景点列表为空，无法评分")
            return []

        logger.info(f"开始对 {len(attractions)} 个景点进行评分")

        scored_attractions = []
        for attraction in attractions:
            score_detail = self._calculate_score_detail(
                attraction, user_profile, center_lat, center_lng
            )

            # 计算加权综合得分
            total_score = (
                score_detail.interest_match * self.weight_interest
                + score_detail.distance_reasonability * self.weight_distance
                + score_detail.popularity_score * self.weight_popularity
                + score_detail.cost_performance * self.weight_cost
            )

            attraction_score = AttractionScore(
                attraction=attraction,
                total_score=round(total_score, 2),
                score_detail=score_detail,
                rank=0  # 排名在排序后设置
            )
            scored_attractions.append(attraction_score)

        # 按综合得分降序排序
        scored_attractions.sort(key=lambda x: x.total_score, reverse=True)

        # 设置排名
        for i, scored in enumerate(scored_attractions):
            scored.rank = i + 1

        logger.info(
            f"评分完成，最高分: {scored_attractions[0].total_score:.1f}, "
            f"最低分: {scored_attractions[-1].total_score:.1f}"
        )

        return scored_attractions

    def _calculate_score_detail(
        self,
        attraction: Attraction,
        user_profile: UserProfile,
        center_lat: float,
        center_lng: float
    ) -> ScoreDetail:
        """
        计算单个景点的各维度得分
        Args:
            attraction: 景点信息
            user_profile: 用户画像
            center_lat: 中心点纬度
            center_lng: 中心点经度
        Returns:
            各维度得分明细
        """
        return ScoreDetail(
            interest_match=self._calc_interest_match(attraction, user_profile),
            distance_reasonability=self._calc_distance_reasonability(
                attraction, center_lat, center_lng
            ),
            popularity_score=self._calc_popularity_score(attraction),
            cost_performance=self._calc_cost_performance(attraction, user_profile),
        )

    def _calc_interest_match(
        self,
        attraction: Attraction,
        user_profile: UserProfile
    ) -> float:
        """
        计算兴趣匹配度得分（0-100）
        基于景点标签与用户兴趣标签的重叠度
        """
        if not user_profile.interest_tags and not attraction.tags:
            return 50.0  # 无标签时返回中等分数

        if not user_profile.interest_tags:
            return 60.0  # 用户无偏好时给予中等偏上分数

        if not attraction.tags:
            return 30.0  # 景点无标签时给予较低分数

        # 计算标签重叠度
        user_tags = set(tag.lower() for tag in user_profile.interest_tags)
        attraction_tags = set(tag.lower() for tag in attraction.tags)

        # 直接匹配
        overlap = user_tags & attraction_tags
        if overlap:
            # 匹配比例
            match_ratio = len(overlap) / len(user_tags)
            return min(100.0, 60.0 + match_ratio * 40.0)

        # 语义关联匹配（简单实现）
        semantic_matches = self._semantic_match(user_tags, attraction_tags)
        if semantic_matches > 0:
            return min(100.0, 50.0 + semantic_matches * 15.0)

        return 25.0  # 无匹配

    def _semantic_match(self, user_tags: set, attraction_tags: set) -> int:
        """
        语义关联匹配
        检查标签之间的语义关联关系
        """
        # 语义关联映射
        semantic_groups = [
            {"历史", "文化", "古迹", "遗产", "博物馆", "建筑"},
            {"自然", "风景", "山水", "公园", "湖", "山"},
            {"美食", "小吃", "餐厅", "特产", "市场"},
            {"购物", "商场", "特产", "市场"},
            {"娱乐", "游乐园", "主题公园", "演出", "夜生活"},
            {"户外", "运动", "徒步", "登山", "骑行"},
            {"艺术", "文化", "博物馆", "摄影", "建筑"},
            {"宗教", "文化", "历史", "建筑"},
        ]

        match_count = 0
        for group in semantic_groups:
            user_in_group = user_tags & group
            attr_in_group = attraction_tags & group
            if user_in_group and attr_in_group:
                match_count += 1

        return match_count

    def _calc_distance_reasonability(
        self,
        attraction: Attraction,
        center_lat: float,
        center_lng: float
    ) -> float:
        """
        计算距离合理性得分（0-100）
        距离中心点越近得分越高
        """
        if center_lat == 0 and center_lng == 0:
            return 60.0  # 无中心点时返回中等分数

        # 使用Haversine公式计算距离
        distance_km = self._haversine_distance(
            center_lat, center_lng,
            attraction.latitude, attraction.longitude
        )

        # 距离评分函数：5km以内满分，50km以上低分
        if distance_km <= 5:
            return 100.0
        elif distance_km <= 15:
            return 85.0
        elif distance_km <= 30:
            return 70.0
        elif distance_km <= 50:
            return 50.0
        else:
            return max(20.0, 50.0 - (distance_km - 50) * 0.5)

    def _calc_popularity_score(self, attraction: Attraction) -> float:
        """
        计算热度得分（0-100）
        综合考虑景点评分和热度值
        """
        # 评分得分（归一化到0-100）
        rating_score = (attraction.rating / 5.0) * 100.0

        # 热度得分（已经是0-100）
        popularity_score = attraction.popularity

        # 综合热度得分：评分和热度各占50%
        combined = rating_score * 0.5 + popularity_score * 0.5

        return round(combined, 2)

    def _calc_cost_performance(
        self,
        attraction: Attraction,
        user_profile: UserProfile
    ) -> float:
        """
        计算性价比得分（0-100）
        根据门票价格和用户预算等级评估性价比
        """
        ticket_price = attraction.ticket_price

        # 免费景点性价比最高
        if ticket_price == 0:
            return 95.0

        # 根据预算等级确定价格敏感度
        budget_sensitivity = {
            BudgetLevel.LOW: 100,      # 经济型，对价格最敏感
            BudgetLevel.MEDIUM: 200,   # 舒适型
            BudgetLevel.HIGH: 500,     # 高端型
            BudgetLevel.LUXURY: 1000,  # 奢华型，对价格最不敏感
        }

        threshold = budget_sensitivity.get(user_profile.budget_level, 200)

        # 性价比计算：价格越低性价比越高
        if ticket_price <= threshold * 0.1:
            return 90.0
        elif ticket_price <= threshold * 0.3:
            return 75.0
        elif ticket_price <= threshold * 0.5:
            return 60.0
        elif ticket_price <= threshold:
            return 45.0
        else:
            return max(15.0, 45.0 - (ticket_price - threshold) / threshold * 30)

    def filter_by_score(
        self,
        scored_attractions: list[AttractionScore],
        min_score: float = 50.0,
        max_count: int = 50
    ) -> list[AttractionScore]:
        """
        根据分数筛选景点
        Args:
            scored_attractions: 已评分的景点列表
            min_score: 最低分数阈值
            max_count: 最大返回数量
        Returns:
            筛选后的景点列表
        """
        filtered = [
            sa for sa in scored_attractions
            if sa.total_score >= min_score
        ]

        return filtered[:max_count]

    @staticmethod
    def _haversine_distance(
        lat1: float, lng1: float,
        lat2: float, lng2: float
    ) -> float:
        """
        使用Haversine公式计算两点之间的距离（公里）
        """
        R = 6371.0  # 地球半径（公里）

        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(dlng / 2) ** 2
        )

        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c

        return distance


# 全局服务实例
attraction_scorer = AttractionScorer()
