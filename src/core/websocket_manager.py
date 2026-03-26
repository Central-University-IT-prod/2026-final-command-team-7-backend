from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.connections: dict[int, dict[str, list[WebSocket]]] = {}

    async def connect(self, chat_id: int, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if chat_id not in self.connections:
            self.connections[chat_id] = {}
        if user_id not in self.connections[chat_id]:
            self.connections[chat_id][user_id] = []
        self.connections[chat_id][user_id].append(websocket)

    def disconnect(self, chat_id: int, user_id: str, websocket: WebSocket | None = None):
        if chat_id in self.connections:
            user_connections = self.connections[chat_id].get(user_id)
            if user_connections is None:
                return

            if websocket is None:
                self.connections[chat_id].pop(user_id, None)
            else:
                self.connections[chat_id][user_id] = [
                    ws for ws in user_connections if ws is not websocket
                ]
                if not self.connections[chat_id][user_id]:
                    self.connections[chat_id].pop(user_id, None)

            if not self.connections[chat_id]:
                self.connections.pop(chat_id, None)

    async def broadcast(self, chat_id: int, payload: dict):
        if chat_id not in self.connections:
            return

        dead_connections: list[tuple[str, WebSocket]] = []

        for user_id, sockets in self.connections[chat_id].items():
            for websocket in sockets:
                try:
                    await websocket.send_json(payload)
                except Exception:
                    dead_connections.append((user_id, websocket))

        for user_id, websocket in dead_connections:
            self.disconnect(chat_id, user_id, websocket)


manager = ConnectionManager()
