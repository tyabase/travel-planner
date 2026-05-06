"""
用户画像解析服务
根据用户输入的旅行请求推断用户画像，用于个性化推荐
"""

import logging
from typing import Optional

from app.models.user import (
    UserProfile,
    TravelRequest,
    AgeGroup,
    TravelStyle,
    BudgetLevel,
    FitnessLevel,
    CompanionInfo,
)

logger = logging.getLogger(__name__)

# 兴趣标签映射表：关键词 -> 标签
INTEREST_TAG_MAPPING = {
    # 历史文化类
    "历史": ["历史", "文化"],
    "古迹": ["历史", "文化"],
    "博物馆": ["历史", "文化", "艺术"],
    "文化": ["文化"],
    "遗产": ["历史", "文化"],
    "艺术": ["艺术", "文化"],
    "建筑": ["建筑", "文化"],
    "宗教": ["宗教", "文化"],

    # 自然风光类
    "自然": ["自然"],
    "山水": ["自然", "风景"],
    "风景": ["自然", "风景"],
    "海滩": ["自然", "休闲"],
    "海": ["自然", "休闲"],
    "山": ["自然", "户外"],
    "湖": ["自然", "休闲"],
    "公园": ["自然", "休闲"],

    # 美食类
    "美食": ["美食"],
    "小吃": ["美食"],
    "餐厅": ["美食"],
    "特产": ["美食", "购物"],

    # 购物类
    "购物": ["购物"],
    "商场": ["购物"],
    "市场": ["购物", "美食"],
    "特产": ["购物", "美食"],

    # 娱乐类
    "游乐园": ["娱乐"],
    "主题公园": ["娱乐"],
    "演出": ["娱乐", "艺术"],
    "夜生活": ["娱乐"],

    # 户外运动类
    "徒步": ["户外", "运动"],
    "登山": ["户外", "运动"],
    "骑行": ["户外", "运动"],
    "潜水": ["户外", "运动"],
    "滑雪": ["户外", "运动"],

    # 科技类
    "科技": ["科技"],
    "创新": ["科技"],
}

# 旅行风格关键词映射
STYLE_KEYWORD_MAPPING = {
    TravelStyle.RELAXED: ["休闲", "放松", "度假", "慢", "悠闲", "舒适"],
    TravelStyle.ADVENTUROUS: ["冒险", "探索", "刺激", "挑战", "极限"],
    TravelStyle.CULTURAL: ["文化", "历史", "古迹", "深度", "人文"],
    TravelStyle.FOODIE: ["美食", "小吃", "吃货", "品尝", "菜"],
    TravelStyle.PHOTOGRAPHY: ["摄影", "拍照", "风景", "日出", "日落"],
    TravelStyle.FAMILY: ["亲子", "家庭", "小孩", "儿童", "孩子"],
    TravelStyle.ROMANTIC: ["浪漫", "情侣", "蜜月", "约会"],
    TravelStyle.BACKPACKER: ["背包", "穷游", "自由行", "青旅"],
}

# 预算等级与日均消费的映射（元）
BUDGET_DAILY_MAPPING = {
    BudgetLevel.LOW: 200,
    BudgetLevel.MEDIUM: 500,
    BudgetLevel.HIGH: 1000,
    BudgetLevel.LUXURY: 2000,
}


class UserProfileAnalyzer:
    """用户画像分析器
    根据用户输入的旅行请求，推断和构建用户画像
    """

    def analyze_profile(self, travel_request: TravelRequest) -> UserProfile:
        """
        分析用户画像
        Args:
            travel_request: 旅行请求
        Returns:
            用户画像
        """
        # 如果用户已提供画像，直接使用并补充缺失字段
        if travel_request.user_profile:
            profile = travel_request.user_profile.model_copy(deep=True)
            logger.info("使用用户提供的画像")
        else:
            profile = UserProfile()
            logger.info("创建默认用户画像")

        # 根据特殊需求推断画像
        self._infer_from_special_needs(profile, travel_request.special_needs)

        # 根据必去景点推断兴趣
        self._infer_from_must_visit(profile, travel_request.must_visit)

        # 根据预算推断预算等级
        if travel_request.daily_budget:
            profile.budget_level = self._infer_budget_level(travel_request.daily_budget)

        # 根据天数和景点数量推断节奏偏好
        self._infer_pace_preference(profile, travel_request.days)

        # 确保同行人信息存在
        if profile.companion is None:
            profile.companion = CompanionInfo()

        logger.info(
            f"用户画像分析完成: 风格={profile.travel_styles}, "
            f"预算={profile.budget_level.value}, 体力={profile.fitness_level.value}, "
            f"兴趣={profile.interest_tags}"
        )

        return profile

    def _infer_from_special_needs(
        self,
        profile: UserProfile,
        special_needs: list[str]
    ) -> None:
        """根据特殊需求推断画像特征"""
        needs_text = " ".join(special_needs).lower()

        # 无障碍需求 -> 降低体力要求
        if any(kw in needs_text for kw in ["无障碍", "轮椅", "行动不便"]):
            profile.fitness_level = FitnessLevel.LOW
            profile.companion.has_disabled = True
            profile.pace_preference = min(profile.pace_preference, 0.3)

        # 儿童相关 -> 亲子游风格
        if any(kw in needs_text for kw in ["儿童", "婴儿", "推车", "亲子"]):
            profile.travel_styles.append(TravelStyle.FAMILY)
            profile.companion.has_children = True
            profile.fitness_level = FitnessLevel.MEDIUM

        # 老人相关 -> 降低节奏
        if any(kw in needs_text for kw in ["老人", "老年", "长辈"]):
            profile.companion.has_elderly = True
            profile.fitness_level = FitnessLevel.LOW
            profile.pace_preference = min(profile.pace_preference, 0.3)
            profile.rest_frequency = "high"

        # 素食 -> 美食偏好调整
        if "素食" in needs_text:
            profile.dining_preference = "special"

        # 去重旅行风格
        profile.travel_styles = list(set(profile.travel_styles))

    def _infer_from_must_visit(
        self,
        profile: UserProfile,
        must_visit: list[str]
    ) -> None:
        """根据必去景点推断兴趣标签"""
        for place in must_visit:
            for keyword, tags in INTEREST_TAG_MAPPING.items():
                if keyword in place:
                    for tag in tags:
                        if tag not in profile.interest_tags:
                            profile.interest_tags.append(tag)

        # 如果没有推断出任何兴趣标签，添加默认标签
        if not profile.interest_tags:
            profile.interest_tags = ["综合"]

    def _infer_budget_level(self, daily_budget: float) -> BudgetLevel:
        """根据每日预算推断预算等级"""
        if daily_budget < 200:
            return BudgetLevel.LOW
        elif daily_budget < 500:
            return BudgetLevel.MEDIUM
        elif daily_budget < 1000:
            return BudgetLevel.HIGH
        else:
            return BudgetLevel.LUXURY

    def _infer_pace_preference(self, profile: UserProfile, days: int) -> None:
        """根据天数推断节奏偏好
        短途旅行（1-2天）通常节奏较紧凑
        长途旅行（5天以上）通常节奏较悠闲
        """
        if days <= 2:
            profile.pace_preference = max(profile.pace_preference, 0.7)
        elif days >= 5:
            profile.pace_preference = min(profile.pace_preference, 0.5)

    def infer_styles_from_text(self, text: str) -> list[TravelStyle]:
        """从自由文本推断旅行风格"""
        styles = set()
        text_lower = text.lower()

        for style, keywords in STYLE_KEYWORD_MAPPING.items():
            for keyword in keywords:
                if keyword in text_lower:
                    styles.add(style)
                    break

        return list(styles) if styles else [TravelStyle.RELAXED]

    def infer_interests_from_text(self, text: str) -> list[str]:
        """从自由文本推断兴趣标签"""
        interests = set()

        for keyword, tags in INTEREST_TAG_MAPPING.items():
            if keyword in text:
                interests.update(tags)

        return list(interests) if interests else ["综合"]


# 全局服务实例
user_profile_analyzer = UserProfileAnalyzer()
