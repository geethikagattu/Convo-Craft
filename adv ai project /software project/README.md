# Convo-Craft

Convo-Craft is a modern real-time team communication workspace built to demonstrate production-oriented full-stack engineering.

## Features

- Real-time rooms with Socket.IO
- Live typing indicators and presence counts
- REST APIs for rooms and messages
- Responsive desktop and mobile workspace
- Zod request validation and rate limiting
- Helmet security headers and CORS controls
- Redis adapter support for horizontal Socket.IO scaling
- PostgreSQL-ready infrastructure with Docker Compose
- Health endpoint and graceful local fallback behavior

## Run locally

Requirements: Node.js 24+.

```bash
npm install
npm run dev
```

- Web app: http://localhost:5173
- API: http://localhost:4000
- Health: http://localhost:4000/health

The API includes an in-memory development store, so the project works without infrastructure dependencies. Redis and PostgreSQL can be started with Docker when available:

```bash
docker compose up --build
```

## Architecture

The monorepo separates a React 19 + Vite client from a typed Express 5 + Socket.IO API. The API exposes REST resources and real-time events from the same service boundary. Redis supports multi-instance Socket.IO fan-out, and PostgreSQL is provided through the deployment configuration for durable data storage. This structure allows the API to be containerized and scaled independently behind a load balancer.

## Main events

| Event | Direction | Purpose |
| --- | --- | --- |
| `room:join` | Client -> server | Join a room |
| `message:new` | Server -> room | Broadcast a message |
| `typing:update` | Bidirectional | Typing state |
| `presence:update` | Server -> room | Live member count |

## Validation

```bash
npm test
npm run build
```
