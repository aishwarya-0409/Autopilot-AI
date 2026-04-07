# AutoPilot AI — Autonomous Workflow Agent System

## Overview

**AutoPilot AI** is an intelligent system that converts natural language instructions into automated workflows.  
Users can describe what they want in plain language, and the system understands, plans, and executes tasks automatically without manual setup.

## Problem

Most automation tools require manual configuration and technical knowledge.  
They are rigid, time-consuming, and often cannot understand human intent directly.

## Solution

AutoPilot AI introduces an AI-first automation approach:

- Understands user instructions in plain language
- Automatically creates workflows
- Executes tasks based on triggers
- Runs independently without repeated input

## Key Features

- Natural Language -> Workflow Conversion
- Intelligent Task Planning
- Time-based and Event-based Triggers
- Automated Execution
- Workflow Monitoring and Logs

## How It Works

1. User provides an instruction in natural language.
2. The system interprets the intent.
3. A workflow is created automatically.
4. The workflow is scheduled or triggered.
5. Tasks are executed without manual intervention.

## Example

**Input**  
`Send me my pending tasks every day at 9 PM`

**System Behavior**

- Creates a daily trigger
- Fetches pending tasks
- Sends them automatically

## Use Cases

- Personal productivity automation
- Smart reminders and scheduling
- Automated reporting
- Workflow management

## Project Vision

Build systems that do not only execute commands, but understand intent and act autonomously to reduce manual effort and increase efficiency.

## Tech Stack

- **Core Language:** Python
- **Backend:** FastAPI, SQLAlchemy
- **AI Layer:** OpenAI API (with deterministic fallback parser for local development)
- **Workflow Execution:** Celery
- **Message Broker:** Redis
- **Scheduler:** Celery Beat
- **Database:** PostgreSQL
- **Frontend:** React (Vite)
- **Containerization:** Docker Compose

## Quick Start

1. Copy the environment file:
   - `copy backend\.env.example backend\.env` (Windows)
   - `cp backend/.env.example backend/.env` (Linux/macOS)
2. Start all services:
   - `docker compose up --build`
3. Access backend API docs:
   - [http://localhost:8000/docs](http://localhost:8000/docs)
4. Access frontend dashboard:
   - [http://localhost:5173](http://localhost:5173)

## API Flow (Current MVP)

1. `POST /api/v1/parse-intent` with a natural-language instruction.
2. `POST /api/v1/workflows` with parsed workflow data.
3. Celery Beat checks schedules every minute.
4. Due workflows are queued and executed by Celery Worker.
5. Execution logs are available through `GET /api/v1/logs`.

## Author

**Aishwarya Rangu**  

