from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

from app.config import settings
from app.core.websocket import ws_manager as websocket_manager
from app.core.exceptions import (
    QMMMException,
)
from app.api.v1 import api_router
from app.db.session import engine
from app.db.base import Base

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("初始化数据库...")
    Base.metadata.create_all(bind=engine)
    logger.info("数据库初始化完成")
    
    logger.info("启动QM/MM模拟平台服务...")
    yield
    logger.info("服务关闭，清理资源...")
    await websocket_manager.disconnect_all()


app = FastAPI(
    title="QM/MM混合模拟与酶催化反应机理解析平台",
    description="量子力学/分子力学混合模拟平台，支持酶催化反应机理研究",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(QMMMException)
async def qmmm_exception_handler(request, exc: QMMMException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "error_code": f"QMMM_{exc.status_code}",
            "data": None,
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "error_code": f"HTTP_{exc.status_code}",
            "data": None,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "服务器内部错误",
            "error_code": "INTERNAL_ERROR",
            "data": None,
        },
    )


app.include_router(api_router, prefix=settings.API_V1_STR)


@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await websocket_manager.connect(websocket, task_id)
    try:
        while True:
            data = await websocket.receive_json()
            await websocket_manager.handle_message(task_id, data)
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket, task_id)
        logger.info(f"WebSocket断开连接: task_id={task_id}")


@app.get("/health")
async def health_check():
    return {
        "success": True,
        "message": "服务正常运行",
        "data": {
            "status": "healthy",
            "version": "1.0.0",
        },
    }


@app.get("/")
async def root():
    return {
        "success": True,
        "message": "QM/MM混合模拟与酶催化反应机理解析平台 API",
        "data": {
            "version": "1.0.0",
            "docs": "/docs",
            "api_prefix": settings.API_V1_STR,
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
