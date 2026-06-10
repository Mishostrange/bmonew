from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os
import asyncio
from robot.core.config import FACES_DIR
from robot.core.event_bus import bus, Events

app = FastAPI()

# Mount the faces directory so the UI can fetch the images
if os.path.exists(FACES_DIR):
    app.mount("/faces", StaticFiles(directory=FACES_DIR), name="faces")

UI_DIR = os.path.join(os.path.dirname(__file__))

@app.get("/")
async def get():
    with open(os.path.join(UI_DIR, "index.html"), "r") as f:
        return HTMLResponse(f.read())

@app.get("/api/faces/{state}")
async def get_faces(state: str):
    """Returns a list of image filenames for a given state."""
    state_dir = os.path.join(FACES_DIR, state)
    if not os.path.exists(state_dir):
        return {"images": []}
    
    images = sorted([f for f in os.listdir(state_dir) if f.endswith(('.png', '.jpg', '.jpeg', '.gif'))])
    return {"images": images}

# Keep track of active websocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send initial state
        await websocket.send_json({"state": "idle"})
        while True:
            # Just keep connection alive, UI doesn't send much back
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Subscribe to UI state changes
async def handle_ui_state_change(data):
    # data expects {"state": "listening"}
    await manager.broadcast(data)

bus.subscribe(Events.UI_STATE_CHANGE, handle_ui_state_change)
