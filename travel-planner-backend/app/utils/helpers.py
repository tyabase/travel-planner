"""
工具函数模块
提供通用的辅助函数
"""

import math
import logging
import re
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


def haversine_distance(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float
) -> float:
    """
    使用Haversine公式计算两个经纬度坐标之间的距离（米）

    Args:
        lat1: 第一个点的纬度
        lng1: 第一个点的经度
        lat2: 第二个点的纬度
        lng2: 第二个点的经度

    Returns:
        两点之间的距离（米）
    """
    R = 6371000  # 地球平均半径（米）

    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def estimate_road_distance(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
    factor: float = 1.4
) -> float:
    """
    估算道路距离（基于直线距离乘以系数）

    Args:
        lat1: 起点纬度
        lng1: 起点经度
        lat2: 终点纬度
        lng2: 终点经度
        factor: 道路系数（默认1.4，即道路距离约为直线距离的1.4倍）

    Returns:
        估算的道路距离（米）
    """
    straight_distance = haversine_distance(lat1, lng1, lat2, lng2)
    return straight_distance * factor


def format_distance(meters: float) -> str:
    """
    格式化距离显示

    Args:
        meters: 距离（米）

    Returns:
        格式化的距离字符串
    """
    if meters < 1000:
        return f"{meters:.0f}米"
    else:
        return f"{meters / 1000:.1f}公里"


def format_duration(minutes: float) -> str:
    """
    格式化时间显示

    Args:
        minutes: 时间（分钟）

    Returns:
        格式化的时间字符串
    """
    if minutes < 60:
        return f"{minutes:.0f}分钟"
    else:
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        if mins == 0:
            return f"{hours}小时"
        return f"{hours}小时{mins}分钟"


def format_cost(yuan: float) -> str:
    """
    格式化费用显示

    Args:
        yuan: 金额（元）

    Returns:
        格式化的费用字符串
    """
    if yuan == 0:
        return "免费"
    elif yuan < 1:
        return f"{yuan * 10:.0f}角"
    else:
        return f"{yuan:.0f}元"


def time_str_to_minutes(time_str: str) -> int:
    """
    将时间字符串转换为分钟数

    Args:
        time_str: 时间字符串，格式 "HH:MM"

    Returns:
        从午夜开始的分钟数
    """
    try:
        parts = time_str.split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        logger.warning(f"无效的时间格式: {time_str}")
        return 0


def minutes_to_time_str(minutes: int) -> str:
    """
    将分钟数转换为时间字符串

    Args:
        minutes: 从午夜开始的分钟数

    Returns:
        时间字符串 "HH:MM"
    """
    hours = (minutes // 60) % 24
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def add_minutes_to_time(time_str: str, add_minutes: float) -> str:
    """
    在时间字符串上增加分钟数

    Args:
        time_str: 原始时间 "HH:MM"
        add_minutes: 要增加的分钟数

    Returns:
        新的时间字符串 "HH:MM"
    """
    current = time_str_to_minutes(time_str)
    new_minutes = current + int(add_minutes)
    return minutes_to_time_str(new_minutes)


def parse_date(date_str: str) -> Optional[datetime]:
    """
    解析日期字符串

    Args:
        date_str: 日期字符串，支持 "YYYY-MM-DD" 格式

    Returns:
        datetime对象，解析失败返回None
    """
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        logger.warning(f"无效的日期格式: {date_str}")
        return None


def generate_plan_id(city: str, date_str: str) -> str:
    """
    生成规划ID

    Args:
        city: 城市名称
        date_str: 日期字符串

    Returns:
        规划ID
    """
    timestamp = datetime.now().strftime("%H%M%S")
    # 移除城市名中的特殊字符
    safe_city = re.sub(r'[^\w\u4e00-\u9fff]', '', city)
    return f"plan_{safe_city}_{date_str}_{timestamp}"


def validate_date_range(start_date: str, days: int) -> bool:
    """
    验证日期范围是否有效

    Args:
        start_date: 开始日期 "YYYY-MM-DD"
        days: 天数

    Returns:
        日期是否有效
    """
    start = parse_date(start_date)
    if start is None:
        return False

    if days < 1 or days > 30:
        return False

    return True


def calculate_daily_budget(
    total_budget: Optional[float],
    days: int,
    budget_level: str = "medium"
) -> float:
    """
    计算每日预算

    Args:
        total_budget: 总预算（元），为None时根据预算等级估算
        days: 天数
        budget_level: 预算等级

    Returns:
        每日预算（元）
    """
    if total_budget and total_budget > 0:
        return round(total_budget / days, 2)

    # 根据预算等级估算
    level_budgets = {
        "low": 200,
        "medium": 500,
        "high": 1000,
        "luxury": 2000,
    }

    return level_budgets.get(budget_level, 500)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    截断文本

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    安全除法，避免除零错误

    Args:
        numerator: 分子
        denominator: 分母
        default: 除零时的默认值

    Returns:
        除法结果
    """
    if denominator == 0 or math.isinf(denominator):
        return default
    return numerator / denominator
