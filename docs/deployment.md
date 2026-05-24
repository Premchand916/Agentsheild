# Deployment Guide

AgentShield can be deployed locally or in containerized server environments.

## Local Setup

Launch development server locally:
```bash
uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340 --reload
```

## Docker Container Setup

Build the image:
```bash
docker build -t agentshield:latest -f docker/Dockerfile .
```

Run container:
```bash
docker run -p 8340:8340 agentshield:latest
```

## Docker Compose Setup

Run the full stack (AgentShield MCP + Langfuse + OPA):
```bash
docker-compose up -d
```
