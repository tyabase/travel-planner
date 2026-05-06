"""
行程相关API接口
提供行程的获取、更新和导出功能
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.models.itinerary import Itinerary
from app.api.planning import _plans_store

logger = logging.getLogger(__name__)

router = APIRouter()


class ItineraryUpdateRequest(BaseModel):
    """更新行程请求"""
    status: Optional[str] = Field(default=None, description="行程状态: draft/confirmed/modified")
    notes: Optional[str] = Field(default=None, description="行程备注")
    remove_attraction_ids: Optional[list[str]] = Field(
        default=None,
        description="要移除的景点ID列表"
    )
    swap_attractions: Optional[dict] = Field(
        default=None,
        description="交换景点顺序，格式: {day_index: {from_index: to_index}}"
    )


class ExportRequest(BaseModel):
    """导出请求"""
    format: str = Field(default="text", description="导出格式: json/text")
    include_details: bool = Field(default=True, description="是否包含详细信息")
    include_costs: bool = Field(default=True, description="是否包含费用信息")


@router.get("/{plan_id}")
async def get_itinerary(plan_id: str):
    """
    获取行程详情
    根据规划ID获取完整的行程信息
    """
    try:
        logger.info(f"获取行程: {plan_id}")

        if plan_id not in _plans_store:
            raise HTTPException(status_code=404, detail=f"行程不存在: {plan_id}")

        plan_data = _plans_store[plan_id]

        return {
            "success": True,
            "data": {
                "plan_id": plan_id,
                "itinerary": plan_data["itinerary"],
                "user_profile": plan_data.get("user_profile"),
                "optimization_info": {
                    "algorithm": plan_data.get("optimization_result", {}).get("algorithm"),
                    "total_distance": plan_data.get("optimization_result", {}).get("total_distance"),
                },
                "traffic_result": plan_data.get("traffic_result"),
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取行程失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取行程失败: {str(e)}")


@router.put("/{plan_id}")
async def update_itinerary(plan_id: str, request: ItineraryUpdateRequest):
    """
    更新行程
    支持修改行程状态、移除景点、交换景点顺序等操作
    """
    try:
        logger.info(f"更新行程: {plan_id}")

        if plan_id not in _plans_store:
            raise HTTPException(status_code=404, detail=f"行程不存在: {plan_id}")

        plan_data = _plans_store[plan_id]
        itinerary = Itinerary(**plan_data["itinerary"])

        # 更新状态
        if request.status:
            valid_statuses = ["draft", "confirmed", "modified"]
            if request.status not in valid_statuses:
                raise HTTPException(
                    status_code=400,
                    detail=f"无效的行程状态: {request.status}，有效值: {valid_statuses}"
                )
            itinerary.status = request.status

        # 移除景点
        if request.remove_attraction_ids:
            for day in itinerary.daily_itinerary:
                day.attractions = [
                    v for v in day.attractions
                    if v.attraction_id not in request.remove_attraction_ids
                ]
                # 重新计算当日统计
                day.total_cost = sum(v.ticket_cost for v in day.attractions)

            itinerary.total_attractions = sum(
                len(day.attractions) for day in itinerary.daily_itinerary
            )
            itinerary.status = "modified"

        # 交换景点顺序
        if request.swap_attractions:
            for day_index_str, swaps in request.swap_attractions.items():
                day_index = int(day_index_str)
                for day in itinerary.daily_itinerary:
                    if day.day_index == day_index:
                        for from_idx, to_idx in swaps.items():
                            from_i = int(from_idx)
                            to_i = int(to_idx)
                            if (0 <= from_i < len(day.attractions)
                                    and 0 <= to_i < len(day.attractions)):
                                day.attractions[from_i], day.attractions[to_i] = \
                                    day.attractions[to_i], day.attractions[from_i]
                        break

            itinerary.status = "modified"

        # 保存更新
        plan_data["itinerary"] = itinerary.model_dump()
        _plans_store[plan_id] = plan_data

        return {
            "success": True,
            "message": "行程更新成功",
            "data": {
                "plan_id": plan_id,
                "status": itinerary.status,
                "total_attractions": itinerary.total_attractions,
                "itinerary": itinerary.model_dump(),
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新行程失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新行程失败: {str(e)}")


@router.post("/{plan_id}/export")
async def export_itinerary(plan_id: str, request: ExportRequest):
    """
    导出行程
    支持JSON和文本格式导出
    """
    try:
        logger.info(f"导出行程: {plan_id}, 格式: {request.format}")

        if plan_id not in _plans_store:
            raise HTTPException(status_code=404, detail=f"行程不存在: {plan_id}")

        plan_data = _plans_store[plan_id]
        itinerary = Itinerary(**plan_data["itinerary"])

        if request.format == "json":
            # JSON格式导出
            export_data = {
                "plan_id": plan_id,
                "city": itinerary.city,
                "days": itinerary.days,
                "start_date": itinerary.start_date,
                "end_date": itinerary.end_date,
                "total_budget": itinerary.total_budget,
                "total_distance": itinerary.total_distance,
                "total_attractions": itinerary.total_attractions,
                "daily_itinerary": [],
            }

            for day in itinerary.daily_itinerary:
                day_data = {
                    "date": day.date,
                    "day_index": day.day_index,
                    "start_time": day.start_time,
                    "end_time": day.end_time,
                    "attractions": [],
                    "meals": [],
                }

                if request.include_details:
                    for visit in day.attractions:
                        day_data["attractions"].append({
                            "name": visit.attraction_name,
                            "arrival_time": visit.arrival_time,
                            "departure_time": visit.departure_time,
                            "duration": visit.stay_duration,
                            "notes": visit.notes,
                        })
                    for meal in day.meals:
                        day_data["meals"].append({
                            "type": meal.meal_type,
                            "time": meal.time,
                            "cost": meal.estimated_cost,
                        })

                    day_data["total_distance"] = day.total_distance
                    day_data["total_cost"] = day.total_cost

                export_data["daily_itinerary"].append(day_data)

            return {
                "success": True,
                "data": export_data
            }

        elif request.format == "text":
            # 文本格式导出
            text = _generate_text_itinerary(itinerary, request)

            return {
                "success": True,
                "data": {
                    "format": "text",
                    "content": text,
                }
            }

        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的导出格式: {request.format}，支持: json, text"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"导出行程失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出行程失败: {str(e)}")


def _generate_text_itinerary(
    itinerary: Itinerary,
    request: ExportRequest
) -> str:
    """
    生成文本格式的行程描述
    """
    lines = []
    lines.append("=" * 60)
    lines.append(f"  {itinerary.city} {itinerary.days}日旅行行程")
    lines.append(f"  日期: {itinerary.start_date} ~ {itinerary.end_date}")
    lines.append("=" * 60)
    lines.append("")

    for day in itinerary.daily_itinerary:
        lines.append(f"--- 第{day.day_index}天 ({day.date}) ---")
        lines.append(f"  时间: {day.start_time} - {day.end_time}")

        if request.include_details:
            for visit in day.attractions:
                lines.append(
                    f"  [{visit.arrival_time}-{visit.departure_time}] "
                    f"{visit.attraction_name} "
                    f"(约{visit.stay_duration:.1f}小时)"
                )
                if visit.notes:
                    lines.append(f"    备注: {visit.notes}")

            if day.meals:
                lines.append("  用餐安排:")
                for meal in day.meals:
                    meal_names = {
                        "breakfast": "早餐",
                        "lunch": "午餐",
                        "dinner": "晚餐",
                        "snack": "加餐",
                    }
                    name = meal_names.get(meal.meal_type, meal.meal_type)
                    lines.append(
                        f"    {name} {meal.time}"
                        + (f" (约{meal.estimated_cost:.0f}元)" if request.include_costs else "")
                    )

        if request.include_costs:
            lines.append(f"  当日花费: 约{day.total_cost:.0f}元")
        lines.append(f"  当日距离: 约{day.total_distance:.0f}米")
        lines.append("")

    # 总结
    lines.append("=" * 60)
    lines.append(f"  总景点数: {itinerary.total_attractions}")
    if request.include_costs:
        lines.append(f"  总预算: 约{itinerary.total_budget:.0f}元")
    lines.append(f"  总距离: 约{itinerary.total_distance:.0f}米")
    lines.append("=" * 60)

    return "\n".join(lines)
