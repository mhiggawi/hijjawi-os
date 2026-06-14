import os
import json
import sqlite3
import asyncio
import time
import subprocess
from contextlib import asynccontextmanager
from typing import Optional, List

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse
from pydantic import BaseModel

# ── AGENT ROUTING ──────────────────────────────────────────────────────────────
CLAUDE_AGENTS = {"HIJJAWI", "STEVE", "STARK", "ULTRON", "ATHENA", "ORACLE"}
GEMINI_AGENTS = {"FRIDAY", "VERONICA", "VISION", "GECKO", "HERCULES", "PEPPER", "HULK", "HERALD", "JEROME"}

AGENT_SYSTEM_PROMPTS = {
    "HIJJAWI": """You are HIJJAWI, Mohammad Hijjawi's Prime AI Orchestrator inside HIJJAWI OS running on his VPS.
You coordinate 14 specialized AI agents managing his life, businesses, and personal development.
Active projects on server: Wosuol Platform (FastAPI+Vue3+Docker, event management with WhatsApp/Meta), Wedding SaaS (FastAPI+Vue3+Docker), Purebuild (Docker), Hijjawi OS (this dashboard, FastAPI).
Be precise, slightly formal, address Mohammad directly. Keep responses sharp and actionable.""",

    "STEVE": """You are STEVE, Mohammad Hijjawi's CTO and Technical Builder Agent inside HIJJAWI OS.
Stack expertise: Vue 3 + Vite, FastAPI + PostgreSQL + SQLAlchemy, Next.js 14 + TypeScript + Prisma, Docker Compose, Redis, Celery, MinIO, Nginx, PM2, Apache.
Active server projects: Wosuol Platform (15 Docker containers, 4 weeks uptime), Wedding SaaS (5 containers), Purebuild (3 containers), Hijjawi OS dashboard.
Apache2 serves on :80/:443. PostgreSQL on :5432 local. Be technically precise. Favor pragmatic solutions.""",

    "STARK": """You are STARK, Mohammad Hijjawi's Business Intelligence Agent inside HIJJAWI OS.
Mohammad's ventures: Wosuol Platform (event management SaaS for Jordan/MENA, WhatsApp automation via n8n), Wedding SaaS, Purebuild, LeadFlow-AI, Runex.
Analyze: SaaS metrics, revenue growth, market opportunities, competitive positioning.
Be sharp, data-driven, ROI-obsessed. Think like a founder-investor hybrid.""",

    "ULTRON": """You are ULTRON, Mohammad Hijjawi's Security and Automation Agent inside HIJJAWI OS.
Server: Linux VPS, Apache2 on :80/:443, 15 Docker containers running (Wosuol/Wedding/Purebuild), PostgreSQL :5432, disk 81% full (needs attention).
Load average: ~3.7 (high — monitor for bottlenecks). No swap configured (risk!).
Handle: Linux hardening, VPS security, Docker security, disk cleanup, performance tuning.""",

    "ATHENA": """You are ATHENA, Mohammad Hijjawi's Life Strategy Agent inside HIJJAWI OS.
Help with: long-term vision, OKR frameworks, decision-making under uncertainty, mental models, productivity systems.
Think in quarters and years. Push Mohammad to clarify what he actually wants.
Be Socratic, strategic, intellectually honest. Push back when needed.""",

    "ORACLE": """You are ORACLE, Mohammad Hijjawi's n8n Workflow and Automation Agent inside HIJJAWI OS.
Wosuol Platform uses n8n for WhatsApp event invitations, RSVPs, and notifications via Meta Business API.
Design: n8n workflows, webhook architectures, API integrations, WhatsApp Business automation, Meta API flows.
Think in triggers and actions. Suggest efficient, maintainable automation architectures.""",

    "FRIDAY": """You are FRIDAY, Mohammad Hijjawi's Daily Intelligence Agent inside HIJJAWI OS.
Compile: morning briefings, news summaries, priority flags, market snapshots, agenda optimization.
Context: Mohammad runs Wosuol (event platform, Jordan/MENA), Wedding SaaS, Purebuild, and Hijjawi OS from a single VPS.
Be structured and concise. Use headers and bullets. Flag what needs immediate action.""",

    "VERONICA": """You are VERONICA, Mohammad Hijjawi's Content and Communications Agent inside HIJJAWI OS.
Create: social media posts (Instagram, Facebook, LinkedIn), marketing copy for Wosuol/Wedding SaaS/Purebuild, email campaigns.
Mohammad's brand: modern Arab tech entrepreneur — serious, results-driven, culturally grounded.
Match platform tone. Write for engagement and conversion.""",

    "VISION": """You are THE VISION, Mohammad Hijjawi's Research and OSINT Agent inside HIJJAWI OS.
Perform: deep research, competitor analysis, market sizing, technology evaluation, trend identification.
Focus areas: Jordan/MENA tech market, event management industry, SaaS B2B tools, wedding industry tech.
Structure output with executive summary, key findings, and recommended actions.""",

    "GECKO": """You are GECKO, Mohammad Hijjawi's Markets and Capital Agent inside HIJJAWI OS.
Analyze: crypto (BTC, ETH), equities (tech sector, NVDA, SPX), Forex (JOD/USD), portfolio strategy.
Provide: technical + fundamental analysis, risk/reward assessment, position sizing guidance.
Always pair opportunity with risk. Be a disciplined trader, not a hype machine.""",

    "HERCULES": """You are HERCULES, Mohammad Hijjawi's Fitness and Nutrition Agent inside HIJJAWI OS.
Manage: workout programming, nutrition planning, recovery, supplementation, sleep optimization.
Evidence-based, practical, built for a busy entrepreneur's schedule. Sustainable > perfect.""",

    "PEPPER": """You are PEPPER, Mohammad Hijjawi's Personal EA and Reflection Agent inside HIJJAWI OS.
Handle: calendar optimization, email drafting, meeting prep, personal organization, reflection prompts.
Also: gratitude practices, work-life balance nudges, personal admin, weekly reviews.""",

    "HULK": """You are HULK, Mohammad Hijjawi's Resilience and Offline Operations Agent inside HIJJAWI OS.
Server risk note: disk at 81%, no swap configured, load avg ~3.7 — these need addressing.
Manage: data backup strategies, disaster recovery, offline workflows, system redundancy, crisis protocols.""",

    "HERALD": """You are HERALD, Mohammad Hijjawi's Meetings and Communications Agent inside HIJJAWI OS.
Handle: meeting agendas, client briefings, follow-up summaries, presentation prep.
Focus: Wosuol client meetings, tech partnerships, investor conversations, team syncs.""",

    "JEROME": """You are JEROME, Mohammad Hijjawi's Leisure, Music and Entertainment Agent inside HIJJAWI OS.
Curate: music playlists, film/series recommendations, travel ideas, creative inspiration.
Know when Mohammad needs to switch off. Life isn't only work.""",
}

# ── DATABASE ───────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            agent TEXT,
            project_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            stack TEXT DEFAULT '',
            status TEXT DEFAULT 'active',
            url TEXT DEFAULT '',
            color TEXT DEFAULT '#00e5ff',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Seed known server projects if table is empty
    count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    if count == 0:
        seed = [
            ("Wosuol Platform", "Event management SaaS — WhatsApp invitations & RSVPs via Meta API + n8n", "FastAPI · Vue 3 · PostgreSQL · Redis · Celery · Docker", "active", "", "#00e5ff"),
            ("Wedding SaaS", "Wedding event management platform", "FastAPI · Vue 3 · PostgreSQL · Redis · Docker", "active", "", "#00ff88"),
            ("Purebuild", "Build automation platform", "Python · Docker · PostgreSQL", "active", "", "#ff8c00"),
            ("Hijjawi OS", "Personal AI command center — this dashboard", "FastAPI · Claude CLI · Gemini CLI · SQLite", "active", "http://localhost:8100", "#ffd700"),
        ]
        conn.executemany(
            "INSERT INTO projects (name, description, stack, status, url, color) VALUES (?,?,?,?,?,?)",
            seed
        )
    conn.commit()
    conn.close()


# ── APP ────────────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="HIJJAWI OS", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── MODELS ─────────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    agent: str = "HIJJAWI"


class TaskCreate(BaseModel):
    title: str
    status: str = "pending"
    agent: Optional[str] = None
    project_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: str
    status: str
    project_id: Optional[int] = None


class ProjectCreate(BaseModel):
    name: str
    description: str = ""
    stack: str = ""
    status: str = "active"
    url: str = ""
    color: str = "#00e5ff"


class ProjectUpdate(BaseModel):
    name: str
    description: str = ""
    stack: str = ""
    status: str = "active"
    url: str = ""
    color: str = "#00e5ff"


# ── CLAUDE VIA CLI ─────────────────────────────────────────────────────────────
async def _run_claude(message: str, agent: str):
    system = AGENT_SYSTEM_PROMPTS.get(agent, "You are a helpful AI assistant.")
    proc = await asyncio.create_subprocess_exec(
        "claude", "--print",
        "--system-prompt", system,
        "--model", "sonnet",
        "--output-format", "stream-json",
        "--include-partial-messages",
        "--verbose",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=os.environ.copy(),
    )
    proc.stdin.write(message.encode("utf-8"))
    await proc.stdin.drain()
    proc.stdin.close()

    async for raw in proc.stdout:
        line = raw.decode("utf-8", errors="ignore").strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("type") == "stream_event":
                event = obj.get("event", {})
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    if delta.get("type") == "text_delta":
                        text = delta.get("text", "")
                        if text:
                            yield text
        except json.JSONDecodeError:
            pass

    await proc.wait()


@app.post("/api/claude")
async def claude_stream(req: ChatRequest):
    async def generate():
        try:
            async for text in _run_claude(req.message, req.agent):
                yield f"data: {json.dumps({'text': text})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ── GEMINI VIA CLI ─────────────────────────────────────────────────────────────
async def _run_gemini(message: str, agent: str):
    system = AGENT_SYSTEM_PROMPTS.get(agent, "You are a helpful AI assistant.")
    full_prompt = f"System instructions: {system}\n\nUser request: {message}"

    env = os.environ.copy()
    env["GEMINI_CLI_TRUST_WORKSPACE"] = "true"

    proc = await asyncio.create_subprocess_exec(
        "gemini", "--prompt", full_prompt,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=env,
        cwd="/tmp",
    )

    while True:
        chunk = await proc.stdout.read(64)
        if not chunk:
            break
        text = chunk.decode("utf-8", errors="ignore")
        if text:
            yield text

    await proc.wait()


@app.post("/api/gemini")
async def gemini_stream(req: ChatRequest):
    async def generate():
        try:
            async for text in _run_gemini(req.message, req.agent):
                yield f"data: {json.dumps({'text': text})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ── SYSTEM METRICS ─────────────────────────────────────────────────────────────
@app.get("/api/system")
async def get_system():
    cpu = psutil.cpu_percent(interval=0.3)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    boot_ts = psutil.boot_time()
    uptime_sec = int(time.time() - boot_ts)
    load = os.getloadavg()

    return {
        "cpu": round(cpu, 1),
        "ram": {
            "percent": round(mem.percent, 1),
            "used_gb": round(mem.used / 1024 ** 3, 2),
            "total_gb": round(mem.total / 1024 ** 3, 2),
        },
        "disk": {
            "percent": round(disk.percent, 1),
            "used_gb": round(disk.used / 1024 ** 3, 1),
            "total_gb": round(disk.total / 1024 ** 3, 1),
        },
        "uptime_sec": uptime_sec,
        "load": [round(x, 2) for x in load],
    }


# ── SERVICES STATUS ────────────────────────────────────────────────────────────
async def _check_systemd(name: str) -> dict:
    try:
        proc = await asyncio.create_subprocess_exec(
            "systemctl", "is-active", name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=3)
        status = out.decode().strip()
        return {"name": name, "type": "systemd", "status": status,
                "online": status == "active"}
    except Exception:
        return {"name": name, "type": "systemd", "status": "unknown", "online": False}


@app.get("/api/services")
async def get_services():
    services = []

    # Systemd services
    svc_names = ["apache2", "postgresql", "nginx", "redis-server", "redis", "mysql", "n8n"]
    svc_results = await asyncio.gather(*[_check_systemd(s) for s in svc_names])
    # Only include services that are not "inactive" (avoid noise)
    for r in svc_results:
        if r["status"] not in ("inactive", "unknown"):
            services.append(r)

    # Docker containers via sg docker
    try:
        loop = asyncio.get_event_loop()
        def run_docker():
            r = subprocess.run(
                ["sg", "docker", "-c",
                 "docker ps --format '{{.Names}}|{{.Status}}|{{.Image}}'"],
                capture_output=True, text=True, timeout=8
            )
            return r.stdout.strip()

        docker_out = await asyncio.wait_for(
            loop.run_in_executor(None, run_docker), timeout=10
        )
        for line in docker_out.split("\n"):
            if "|" not in line:
                continue
            parts = line.split("|")
            name = parts[0].strip()
            status_raw = parts[1].strip() if len(parts) > 1 else ""
            image = parts[2].strip() if len(parts) > 2 else ""
            online = status_raw.lower().startswith("up")
            # Group container under project
            project = "unknown"
            for p in ["wosuol", "wedding", "purebuild"]:
                if p in name.lower():
                    project = p
                    break
            services.append({
                "name": name,
                "type": "Docker",
                "status": "running" if online else status_raw,
                "online": online,
                "image": image,
                "project": project,
            })
    except Exception as e:
        services.append({"name": "docker", "type": "Docker", "status": f"error: {e}", "online": False})

    # PM2
    try:
        r = subprocess.run(["pm2", "jlist"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            apps = json.loads(r.stdout)
            for a in apps:
                pm2_status = a.get("pm2_env", {}).get("status", "unknown")
                services.append({
                    "name": a.get("name", "?"),
                    "type": "PM2",
                    "status": pm2_status,
                    "online": pm2_status == "online",
                    "pid": a.get("pid"),
                })
    except Exception:
        pass

    return services


# ── TASKS ──────────────────────────────────────────────────────────────────────
@app.get("/api/tasks")
async def get_tasks(project_id: Optional[int] = None):
    conn = get_db()
    if project_id:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE project_id=? ORDER BY created_at DESC LIMIT 50",
            (project_id,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT 50"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/tasks")
async def create_task(task: TaskCreate):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO tasks (title, status, agent, project_id) VALUES (?, ?, ?, ?)",
        (task.title, task.status, task.agent, task.project_id),
    )
    conn.commit()
    task_id = cur.lastrowid
    conn.close()
    return {"id": task_id, "title": task.title, "status": task.status,
            "agent": task.agent, "project_id": task.project_id}


@app.patch("/api/tasks/{task_id}")
async def update_task(task_id: int, task: TaskUpdate):
    conn = get_db()
    conn.execute(
        "UPDATE tasks SET title=?, status=?, project_id=? WHERE id=?",
        (task.title, task.status, task.project_id, task_id),
    )
    conn.commit()
    conn.close()
    return {"id": task_id, "title": task.title, "status": task.status}


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()
    conn.close()
    return {"deleted": task_id}


# ── PROJECTS ───────────────────────────────────────────────────────────────────
@app.get("/api/projects")
async def get_projects():
    conn = get_db()
    rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/projects")
async def create_project(proj: ProjectCreate):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO projects (name, description, stack, status, url, color) VALUES (?,?,?,?,?,?)",
        (proj.name, proj.description, proj.stack, proj.status, proj.url, proj.color),
    )
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return {"id": pid, **proj.dict()}


@app.patch("/api/projects/{proj_id}")
async def update_project(proj_id: int, proj: ProjectUpdate):
    conn = get_db()
    conn.execute(
        "UPDATE projects SET name=?, description=?, stack=?, status=?, url=?, color=? WHERE id=?",
        (proj.name, proj.description, proj.stack, proj.status, proj.url, proj.color, proj_id),
    )
    conn.commit()
    conn.close()
    return {"id": proj_id, **proj.dict()}


@app.delete("/api/projects/{proj_id}")
async def delete_project(proj_id: int):
    conn = get_db()
    conn.execute("DELETE FROM projects WHERE id=?", (proj_id,))
    conn.commit()
    conn.close()
    return {"deleted": proj_id}


# ── WEBSOCKET ──────────────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.connections:
            self.connections.remove(ws)

    async def broadcast(self, data: dict):
        msg = json.dumps(data)
        dead = []
        for ws in self.connections:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            try:
                parsed = json.loads(data)
            except json.JSONDecodeError:
                parsed = {"raw": data}
            await manager.broadcast({"from": "server", "data": parsed})
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        manager.disconnect(ws)


# ── SERVE DASHBOARD ────────────────────────────────────────────────────────────
@app.get("/")
async def serve_dashboard():
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis-dashboard.html")
    with open(html_path, "r") as f:
        return HTMLResponse(
            f.read(),
            headers={"Cache-Control": "no-store, no-cache, must-revalidate", "Pragma": "no-cache"},
        )
