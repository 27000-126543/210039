from typing import Dict, Set
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.global_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket, task_id: str = None):
        await websocket.accept()
        if task_id:
            if task_id not in self.active_connections:
                self.active_connections[task_id] = set()
            self.active_connections[task_id].add(websocket)
        else:
            self.global_connections.add(websocket)

    def disconnect(self, websocket: WebSocket, task_id: str = None):
        if task_id and task_id in self.active_connections:
            self.active_connections[task_id].discard(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]
        else:
            self.global_connections.discard(websocket)

    async def send_to_task(self, task_id: str, message: dict):
        if task_id in self.active_connections:
            for connection in list(self.active_connections[task_id]):
                try:
                    await connection.send_text(json.dumps(message, ensure_ascii=False))
                except Exception as e:
                    logger.error(f"WebSocket发送失败: {e}")
                    self.disconnect(connection, task_id)

    async def broadcast(self, message: dict):
        for connection in list(self.global_connections):
            try:
                await connection.send_text(json.dumps(message, ensure_ascii=False))
            except Exception as e:
                logger.error(f"WebSocket广播失败: {e}")
                self.disconnect(connection)

    async def send_status_update(self, task_id: str, status: str, progress: int = None, message: str = None):
        await self.send_to_task(
            task_id,
            {
                "type": "status_update",
                "task_id": str(task_id),
                "status": status,
                "progress": progress,
                "message": message,
                "timestamp": None,
            },
        )

    async def send_computation_log(self, task_id: str, log_data: dict):
        await self.send_to_task(
            task_id,
            {
                "type": "computation_log",
                "task_id": str(task_id),
                "data": log_data,
            },
        )

    async def send_adjustment_notification(self, task_id: str, adjustment: dict):
        await self.send_to_task(
            task_id,
            {
                "type": "adjustment",
                "task_id": str(task_id),
                "adjustment": adjustment,
            },
        )

    async def send_notification(self, user_id: str, notification: dict):
        notification_message = {
            "type": "notification",
            "user_id": user_id,
            "data": notification,
        }
        await self.broadcast(notification_message)

    async def handle_message(self, task_id: str, data: dict):
        message_type = data.get("type")
        if message_type == "ping":
            await self.send_to_task(task_id, {"type": "pong", "timestamp": None})

    async def disconnect_all(self):
        for connections in self.active_connections.values():
            for conn in list(connections):
                try:
                    await conn.close()
                except:
                    pass
        for conn in list(self.global_connections):
            try:
                await conn.close()
            except:
                pass
        self.active_connections.clear()
        self.global_connections.clear()


ws_manager = WebSocketManager()
