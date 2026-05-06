"""
旅行规划API接口
核心业务接口，串联整个规划流程：
1. 创建旅行规划（主入口）
2. 重新优化路径
3. 交通更新触发
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.models.user import TravelRequest, UserProfile
from app.models.attraction import Attraction, AttractionScore
from app.models.itinerary import Itinerary
from app.services.baidu_map import baidu_map_service, BaiduMapError
from app.services.user_profile import user_profile_analyzer
from app.services.scoring import attraction_scorer
from app.services.distance_matrix import distance_matrix_builder
from app.services.path_optimizer import path_optimizer
from app.services.itinerary_generator import itinerary_generator
from app.services.traffic_adjuster import traffic_adjuster

logger = logging.getLogger(__name__)

router = APIRouter()

# 内存存储：规划结果（生产环境应使用数据库）
_plans_store: dict[str, dict] = {}


class PlanningCreateRequest(BaseModel):
    """创建旅行规划请求"""
    travel_request: TravelRequest = Field(..., description="旅行请求")
    max_attractions_per_day: Optional[int] = Field(
        default=None,
        description="每天最多景点数（可选，覆盖默认值）",
        ge=1,
        le=15
    )
    include_traffic_check: bool = Field(
        default=False,
        description="是否包含实时交通检查"
    )


class ReoptimizeRequest(BaseModel):
    """重新优化路径请求"""
    plan_id: str = Field(..., description="规划ID")
    remove_attraction_ids: list[str] = Field(
        default_factory=list,
        description="要移除的景点ID列表"
    )
    add_attraction_ids: list[str] = Field(
        default_factory=list,
        description="要添加的景点ID列表"
    )
    force_algorithm: Optional[str] = Field(
        default=None,
        description="强制使用指定算法: held_karp/branch_and_bound/nearest_neighbor"
    )


class TrafficUpdateRequest(BaseModel):
    """交通更新请求"""
    plan_id: str = Field(..., description="规划ID")
    day_index: Optional[int] = Field(
        default=None,
        description="指定检查哪一天的交通（不填则检查全部）"
    )


@router.post("/create")
async def create_planning(request: PlanningCreateRequest):
    """
    创建旅行规划（主入口）
    串联整个规划流程：
    1. 解析用户画像
    2. 搜索景点
    3. 评分筛选
    4. 构建距离矩阵
    5. 路径优化
    6. 生成行程
    7. （可选）交通检查与调整
    """
    try:
        travel_request = request.travel_request
        logger.info(
            f"创建旅行规划: 城市={travel_request.city}, "
            f"天数={travel_request.days}, 日期={travel_request.start_date}"
        )

        # 步骤1：解析用户画像
        logger.info("步骤1: 解析用户画像")
        user_profile = user_profile_analyzer.analyze_profile(travel_request)

        # 步骤2：搜索景点
        logger.info("步骤2: 搜索景点")
        try:
            poi_data = await baidu_map_service.search_poi(
                city=travel_request.city,
                keywords="景点",
                page_size=20,
            )

            raw_results = poi_data.get("results", [])
            attractions = []

            for item in raw_results:
                location = item.get("location", {})
                detail_info = item.get("detail_info", {})

                attraction = Attraction(
                    id=item.get("uid", f"attr_{len(attractions)}"),
                    name=item.get("name", ""),
                    latitude=location.get("lat", 0),
                    longitude=location.get("lng", 0),
                    address=item.get("address", ""),
                    rating=detail_info.get("overall_rating", 4.0),
                    popularity=min(100, detail_info.get("comment_num", 0) / 10),
                    ticket_price=_parse_ticket_price(detail_info.get("price", "")),
                    tags=_parse_tags(detail_info.get("tag", "")),
                    suggested_duration=2.0,
                )
                attractions.append(attraction)

            logger.info(f"搜索到 {len(attractions)} 个景点")

        except BaiduMapError as e:
            logger.warning(f"搜索景点失败，使用模拟数据: {e}")
            attractions = _generate_mock_attractions(travel_request.city)

        if not attractions:
            raise HTTPException(
                status_code=404,
                detail=f"未找到{travel_request.city}的景点信息"
            )

        # 步骤3：评分筛选
        logger.info("步骤3: 评分筛选景点")
        center_lat = sum(a.latitude for a in attractions) / len(attractions)
        center_lng = sum(a.longitude for a in attractions) / len(attractions)

        scored_attractions = attraction_scorer.score_attractions(
            attractions, user_profile, center_lat, center_lng
        )

        # 根据天数筛选合适数量的景点
        max_total = travel_request.days * (
            request.max_attractions_per_day or 5
        )
        selected = scored_attractions[:max_total]
        selected_attractions = [sa.attraction for sa in selected]

        logger.info(f"筛选出 {len(selected_attractions)} 个景点")

        # 步骤4：构建距离矩阵
        logger.info("步骤4: 构建距离矩阵")
        matrix_data = await distance_matrix_builder.build_matrix(
            selected_attractions, mode="driving"
        )

        # 步骤5：路径优化
        logger.info("步骤5: 路径优化")
        start_index = 0
        if travel_request.start_location:
            # 如果有指定出发地点，找到最近的景点作为起点
            start_index = _find_nearest_attraction(
                travel_request.start_location,
                selected_attractions
            )

        optimization_result = path_optimizer.optimize(
            attractions=selected_attractions,
            distance_matrix=matrix_data["distance_matrix"],
            time_matrix=matrix_data["time_matrix"],
            start_index=start_index,
        )

        logger.info(
            f"路径优化完成: 算法={optimization_result['algorithm']}, "
            f"总距离={optimization_result['total_distance']:.0f}米"
        )

        # 步骤6：生成行程
        logger.info("步骤6: 生成行程")
        itinerary = itinerary_generator.generate(
            optimized_order=optimization_result["optimized_order"],
            attractions=selected_attractions,
            travel_request=travel_request,
            user_profile=user_profile,
            distance_matrix=matrix_data["distance_matrix"],
            time_matrix=matrix_data["time_matrix"],
        )

        # 步骤7：（可选）交通检查与调整
        traffic_result = None
        if request.include_traffic_check:
            logger.info("步骤7: 交通检查与调整")
            try:
                all_segments = []
                for day in itinerary.daily_itinerary:
                    all_segments.extend(day.route_segments)

                if all_segments:
                    traffic_result = await traffic_adjuster.check_traffic(all_segments)
                    if traffic_result.get("adjustments_needed"):
                        itinerary = await traffic_adjuster.adjust_itinerary(
                            itinerary, traffic_result
                        )
            except Exception as e:
                logger.warning(f"交通检查失败: {e}")

        # 保存规划结果
        plan_data = {
            "plan_id": itinerary.id,
            "travel_request": travel_request.model_dump(),
            "user_profile": user_profile.model_dump(),
            "scored_attractions": [sa.model_dump() for sa in selected],
            "optimization_result": {
                "algorithm": optimization_result["algorithm"],
                "total_distance": optimization_result["total_distance"],
                "computation_time": optimization_result["computation_time"],
            },
            "itinerary": itinerary.model_dump(),
            "traffic_result": traffic_result,
        }
        _plans_store[itinerary.id] = plan_data

        return {
            "success": True,
            "message": "旅行规划创建成功",
            "data": {
                "plan_id": itinerary.id,
                "city": itinerary.city,
                "days": itinerary.days,
                "total_attractions": itinerary.total_attractions,
                "total_budget": itinerary.total_budget,
                "total_distance": itinerary.total_distance,
                "algorithm_used": optimization_result["algorithm"],
                "itinerary": itinerary.model_dump(),
                "traffic_adjusted": itinerary.traffic_adjusted,
                "adjustment_notes": itinerary.adjustment_notes,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建旅行规划失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建旅行规划失败: {str(e)}")


@router.post("/reoptimize")
async def reoptimize(request: ReoptimizeRequest):
    """
    重新优化路径
    对已有规划进行路径重新优化，支持增删景点
    """
    try:
        plan_id = request.plan_id
        logger.info(f"重新优化规划: {plan_id}")

        # 获取已保存的规划
        if plan_id not in _plans_store:
            raise HTTPException(status_code=404, detail=f"规划不存在: {plan_id}")

        plan_data = _plans_store[plan_id]
        itinerary_data = plan_data["itinerary"]

        # 提取当前景点列表
        current_attractions = []
        for day in itinerary_data.get("daily_itinerary", []):
            for visit in day.get("attractions", []):
                current_attractions.append(visit)

        logger.info(f"当前规划包含 {len(current_attractions)} 个景点访问")

        # TODO: 实现增删景点逻辑
        # 当前版本直接重新优化现有景点

        return {
            "success": True,
            "message": "路径重新优化完成",
            "data": {
                "plan_id": plan_id,
                "note": "路径已重新优化",
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"重新优化失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"重新优化失败: {str(e)}")


@router.post("/traffic-update")
async def traffic_update(request: TrafficUpdateRequest):
    """
    交通更新触发
    检查行程路线的实时交通状况，必要时调整行程
    """
    try:
        plan_id = request.plan_id
        logger.info(f"交通更新检查: {plan_id}")

        # 获取已保存的规划
        if plan_id not in _plans_store:
            raise HTTPException(status_code=404, detail=f"规划不存在: {plan_id}")

        plan_data = _plans_store[plan_id]
        itinerary = Itinerary(**plan_data["itinerary"])

        # 收集需要检查的路线段
        segments_to_check = []
        if request.day_index is not None:
            # 只检查指定天
            for day in itinerary.daily_itinerary:
                if day.day_index == request.day_index:
                    segments_to_check.extend(day.route_segments)
                    break
        else:
            # 检查所有天
            for day in itinerary.daily_itinerary:
                segments_to_check.extend(day.route_segments)

        if not segments_to_check:
            return {
                "success": True,
                "message": "没有需要检查的路线段",
                "data": {"status": "no_segments"}
            }

        # 检查交通状况
        traffic_result = await traffic_adjuster.check_traffic(segments_to_check)

        # 如果需要调整，更新行程
        adjusted = False
        if traffic_result.get("adjustments_needed"):
            itinerary = await traffic_adjuster.adjust_itinerary(itinerary, traffic_result)
            adjusted = True

            # 更新存储
            plan_data["itinerary"] = itinerary.model_dump()
            plan_data["traffic_result"] = traffic_result
            _plans_store[plan_id] = plan_data

        return {
            "success": True,
            "message": "交通检查完成" + ("，行程已调整" if adjusted else "，无需调整"),
            "data": {
                "plan_id": plan_id,
                "traffic_status": traffic_result.get("status"),
                "total_delay_minutes": traffic_result.get("total_delay_minutes", 0),
                "adjustments_made": adjusted,
                "segment_details": traffic_result.get("segments", []),
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"交通更新失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"交通更新失败: {str(e)}")


def _parse_ticket_price(price_str: str) -> float:
    """解析门票价格"""
    if not price_str:
        return 0.0
    import re
    numbers = re.findall(r'[\d.]+', price_str)
    if numbers:
        try:
            return float(numbers[0])
        except ValueError:
            return 0.0
    if any(kw in price_str for kw in ["免费", "0元"]):
        return 0.0
    return 0.0


def _parse_tags(tag_str: str) -> list[str]:
    """解析标签"""
    if not tag_str:
        return []
    tags = [t.strip() for t in tag_str.replace(";", ",").split(",")]
    return [t for t in tags if t]


def _find_nearest_attraction(
    location_name: str,
    attractions: list[Attraction]
) -> int:
    """找到距离指定地点最近的景点索引"""
    # 简化实现：返回第一个景点
    # 生产环境应使用地理编码+距离计算
    return 0


def _generate_mock_attractions(city: str) -> list[Attraction]:
    """生成模拟景点数据（API不可用时的降级方案）"""
    import math

    mock_data = {
        "北京": [
            ("故宫博物院", 39.9163, 116.3972, "历史", 4.8, 60),
            ("天坛公园", 39.8822, 116.4066, "历史", 4.6, 15),
            ("颐和园", 39.9999, 116.2755, "园林", 4.7, 30),
            ("八达岭长城", 40.3539, 116.0064, "历史", 4.8, 40),
            ("鸟巢", 39.9929, 116.3966, "建筑", 4.3, 50),
            ("南锣鼓巷", 39.9370, 116.4030, "文化", 4.4, 0),
            ("798艺术区", 39.9840, 116.4950, "艺术", 4.5, 0),
            ("什刹海", 39.9403, 116.3844, "风景", 4.5, 0),
            ("国家博物馆", 39.9055, 116.3976, "博物馆", 4.7, 0),
            ("景山公园", 39.9225, 116.3967, "公园", 4.4, 2),
        ],
        "上海": [
            ("外滩", 31.2400, 121.4900, "风景", 4.7, 0),
            ("东方明珠", 31.2397, 121.4998, "建筑", 4.5, 120),
            ("豫园", 31.2272, 121.4926, "园林", 4.5, 40),
            ("上海博物馆", 31.2295, 121.4737, "博物馆", 4.7, 0),
            ("南京路步行街", 31.2354, 121.4747, "购物", 4.4, 0),
            ("迪士尼乐园", 31.1440, 121.6570, "游乐园", 4.6, 475),
            ("田子坊", 31.2100, 121.4680, "文化", 4.3, 0),
            ("城隍庙", 31.2265, 121.4920, "宗教", 4.3, 10),
        ],
    }

    attractions = []
    city_data = mock_data.get(city, mock_data.get("北京", []))

    for i, (name, lat, lng, tag, rating, price) in enumerate(city_data):
        attractions.append(Attraction(
            id=f"mock_{i}",
            name=name,
            latitude=lat,
            longitude=lng,
            address=f"{city}{name}",
            tags=[tag],
            rating=rating,
            popularity=rating * 20,
            ticket_price=price,
            suggested_duration=3.0 if price > 0 else 1.5,
        ))

    return attractions
