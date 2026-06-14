# HIJJAWI OS — Personal AI Command Center

A personal AI-powered dashboard running on a Linux VPS. Orchestrates 15 specialized AI agents (Claude + Gemini) to manage life, businesses, and server infrastructure — all from one futuristic interface.

![HIJJAWI OS](https://img.shields.io/badge/HIJJAWI-OS-00e5ff?style=for-the-badge&labelColor=020810)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-Sonnet-orange?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Gemini-1.5-4285F4?style=for-the-badge&logo=google)

---

## What It Does

- **Talk to 15 AI agents** in real-time — each with a specialized role (business, code, security, fitness, markets, etc.)
- **Live server monitoring** — CPU, RAM, disk, all Docker containers, system services
- **Project management** — create and track projects with status, tech stack, and tasks
- **Task tracking** — persistent tasks linked to agents and projects
- **Zero API keys needed** — uses the existing `claude` and `gemini` CLI OAuth sessions on the server

---

## Stack

| Layer | Tech |
|-------|------|
| Backend | FastAPI (Python) + Uvicorn |
| AI (Claude agents) | `claude` CLI — streams via `--output-format stream-json` |
| AI (Gemini agents) | `gemini` CLI — streams via `--prompt` |
| Database | SQLite (tasks + projects) |
| Frontend | Vanilla HTML/CSS/JS — futuristic Orbitron/mono UI |
| Monitoring | `psutil` + Docker subprocess + systemctl |

---

## Agent Roster

### Claude Agents (Mind — precise reasoning)
| Agent | Role |
|-------|------|
| **HIJJAWI** | Prime Orchestrator — coordinates everything |
| **STEVE** | CTO — Vue 3, FastAPI, Docker, DevOps |
| **STARK** | Business Intelligence — SaaS metrics, strategy |
| **ULTRON** | Security — VPS hardening, Docker security |
| **ATHENA** | Life Strategy — OKRs, decision frameworks |
| **ORACLE** | n8n Workflows — WhatsApp/Meta API automation |

### Gemini Agents (Hand — fast research)
| Agent | Role |
|-------|------|
| **FRIDAY** | Daily Intel — briefings, news, priorities |
| **VERONICA** | Content + Comms — social media, copywriting |
| **VISION** | Research + OSINT — market research, analysis |
| **GECKO** | Markets + Capital — crypto, stocks, Forex |
| **HERCULES** | Fitness + Nutrition — workouts, nutrition plans |
| **PEPPER** | Personal EA — calendar, reflection, admin |
| **HULK** | Resilience — backups, disaster recovery |
| **HERALD** | Meetings — agendas, follow-ups, client comms |
| **JEROME** | Leisure + DJ — music, entertainment, travel |

---

## API Endpoints

```
GET  /              → serves the dashboard
POST /api/claude    → streams Claude response (SSE)
POST /api/gemini    → streams Gemini response (SSE)
GET  /api/system    → live CPU/RAM/disk/uptime metrics
GET  /api/services  → Docker containers + system services status
GET  /api/tasks     → list tasks
POST /api/tasks     → create task
PATCH /api/tasks/{id} → update task status
DELETE /api/tasks/{id} → delete task
GET  /api/projects  → list projects
POST /api/projects  → create project
PATCH /api/projects/{id} → update project
DELETE /api/projects/{id} → delete project
WS   /ws            → WebSocket for real-time events
```

---

## Setup

### Requirements
- Linux VPS
- Python 3.10+
- `claude` CLI authenticated (Claude Code)
- `gemini` CLI authenticated (Google Gemini CLI)

### Install

```bash
git clone https://github.com/mhiggawi/hijjawi-os.git
cd hijjawi-os
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

### Run

```bash
./start.sh
# Open http://YOUR_VPS_IP:8100
```

### Run as Systemd Service (24/7)

```bash
sudo cp hijjawi-os.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hijjawi-os
```

---

## Usage

Type commands in the command box using agent prefixes:

```
HIJJAWI: full system status report
FRIDAY: brief me on today's priorities
STEVE: why is disk 81% full? how to clean it
STARK: revenue strategy for Wosuol SaaS
ULTRON: harden VPS security
GECKO: Bitcoin technical analysis
ORACLE: design WhatsApp RSVP workflow for Wosuol
```

No prefix = uses the currently selected agent card.

---

## Dashboard Features

- **⬡ SYSTEMS** — full server infrastructure view (containers, services, alerts)
- **◈ PROJECTS** — create/manage projects with stack tags, status, colors
- **Agent cards** — click to switch active agent
- **Tasks panel** — add/complete tasks, link to projects
- **Live metrics** — real CPU/RAM/disk in left panel, updates every 6s
- **Services panel** — Docker + systemd status, updates every 30s

---

## Projects on This Server

Pre-seeded from Docker containers detected at startup:

- **Wosuol Platform** — Event management SaaS, WhatsApp automation via n8n (15 containers)
- **Wedding SaaS** — Wedding event platform (5 containers)
- **Purebuild** — Build automation platform (3 containers)
- **Hijjawi OS** — This dashboard

---

Built by Mohammad Hijjawi
