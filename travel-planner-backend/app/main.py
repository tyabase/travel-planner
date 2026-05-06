"""
FastAPI 应用入口
包含CORS中间件配置和路由注册
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.api import cities, attractions, planning, itinerary

# 配置日志
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("旅行规划器后端启动中...")
    logger.info(f"应用名称: {settings.APP_NAME}")
    logger.info(f"版本: {settings.APP_VERSION}")

    # 检查百度地图配置
    if not settings.validate_baidu_config():
        logger.warning("百度地图API密钥未配置，地图相关功能将不可用")

    yield

    logger.info("旅行规划器后端已关闭")


# 创建FastAPI应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="智能旅行规划后端服务 - 基于百度地图API的旅行路线优化系统",
    lifespan=lifespan,
)


# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常捕获"""
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "服务器内部错误，请稍后重试",
            "detail": str(exc) if settings.DEBUG else None
        }
    )


# 注册路由
app.include_router(cities.router, prefix="/api/cities", tags=["城市管理"])
app.include_router(attractions.router, prefix="/api/attractions", tags=["景点管理"])
app.include_router(planning.router, prefix="/api/planning", tags=["旅行规划"])
app.include_router(itinerary.router, prefix="/api/itinerary", tags=["行程管理"])


@app.get("/", tags=["健康检查"])
async def root():
    """根路径 - 健康检查"""
    return {
        "success": True,
        "message": "旅行规划器后端服务运行中",
        "version": settings.APP_VERSION
    }


@app.get("/health", tags=["健康检查"])
async def health_check():
    """健康检查接口"""
    baidu_configured = settings.validate_baidu_config()
    return {
        "status": "healthy" if baidu_configured else "degraded",
        "baidu_map_configured": baidu_configured,
        "version": settings.APP_VERSION
    }
