# Railway Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a minimal Railway Flask app that serves the Sales Copilot panels and refreshes Airtable-derived JSON.

**Architecture:** Flask protects dashboard routes with Basic Auth, serves static HTML/CSS/JSON, and exposes a protected POST `/refresh`. APScheduler runs the same refresh periodically using the existing data scripts.

**Tech Stack:** Python, Flask, APScheduler, pyairtable, pytest, Railway.

---

### Task 1: Web App Contract

**Files:**
- Create: `tests/test_app.py`
- Create: `app.py`

- [x] Write failing tests for `/health`, auth redirects, protected panel routes, data files, and `/refresh`.
- [x] Run tests and verify import failure before implementation.
- [x] Implement minimal Flask app with app factory, Basic Auth, static routes, and refresh orchestration.
- [x] Run tests and verify pass.

### Task 2: Assets And Data Scripts

**Files:**
- Create: `web/theme.css`
- Create: `web/panel_hoy.html`
- Create: `web/panel_metricas.html`
- Create: `scripts/panel_hoy_datos.py`
- Create: `scripts/panel_metricas_datos.py`

- [x] Copy existing reviewed panel assets.
- [x] Change browser fetch paths to `/data/*.json`.
- [x] Copy Airtable scripts and keep output rooted at repo `data/`.

### Task 3: Deploy Files And Docs

**Files:**
- Create: `requirements.txt`
- Create: `Procfile`
- Create: `railway.json`
- Create: `.gitignore`
- Create: `README.md`

- [x] Add Railway start command and runtime dependencies.
- [x] Document environment variables and deploy flow.
- [x] Verify tests and app startup.
