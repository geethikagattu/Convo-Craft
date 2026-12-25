import express from "express";
import cors from "cors";
import helmet from "helmet";
import rateLimit from "express-rate-limit";
import jwt from "jsonwebtoken";
import { createServer } from "node:http";
import { Server } from "socket.io";
import { createAdapter } from "@socket.io/redis-adapter";
import { createClient } from "redis";
import { z } from "zod";
import { demoUsers, messages, rooms } from "./store.js";
import type { Message, User } from "./types.js";

const app = express();
const httpServer = createServer(app);
const io = new Server(httpServer, {
  cors: { origin: process.env.CLIENT_ORIGIN ?? "http://localhost:5173", credentials: true }
});

const port = Number(process.env.PORT ?? 4000);
const jwtSecret = process.env.JWT_SECRET ?? "development-secret";

app.use(helmet({ crossOriginResourcePolicy: false }));
app.use(cors({ origin: process.env.CLIENT_ORIGIN ?? "http://localhost:5173", credentials: true }));
app.use(express.json({ limit: "100kb" }));
app.use("/api", rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: "draft-7", legacyHeaders: false }));

app.get("/health", (_req, res) => {
  res.json({ status: "ok", uptime: process.uptime(), timestamp: new Date().toISOString() });
});

app.post("/api/auth/demo", (req, res) => {
  const schema = z.object({ name: z.string().trim().min(2).max(40).optional() });
  const parsed = schema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: "Invalid profile" });

  const name = parsed.data.name ?? "Guest Explorer";
  const user: User = {
    id: crypto.randomUUID(),
    name,
    handle: `@${name.toLowerCase().replace(/[^a-z0-9]+/g, "") || "guest"}`,
    avatar: name.split(/\s+/).map(part => part[0]).join("").slice(0, 2).toUpperCase(),
    status: "online"
  };
  const token = jwt.sign({ sub: user.id, name: user.name }, jwtSecret, { expiresIn: "12h" });
  res.json({ token, user });
});

app.get("/api/rooms", (_req, res) => res.json({ rooms }));

app.get("/api/rooms/:roomId/messages", (req, res) => {
  const room = rooms.find(item => item.id === req.params.roomId);
  if (!room) return res.status(404).json({ error: "Room not found" });
  res.json({ messages: messages.filter(message => message.roomId === room.id) });
});

app.post("/api/rooms/:roomId/messages", (req, res) => {
  const room = rooms.find(item => item.id === req.params.roomId);
  const schema = z.object({ content: z.string().trim().min(1).max(2000), user: z.object({
    id: z.string(), name: z.string(), handle: z.string(), avatar: z.string(), status: z.enum(["online", "away"])
  }) });
  const parsed = schema.safeParse(req.body);
  if (!room) return res.status(404).json({ error: "Room not found" });
  if (!parsed.success) return res.status(400).json({ error: "Invalid message" });

  const message: Message = {
    id: crypto.randomUUID(),
    roomId: room.id,
    sender: parsed.data.user,
    content: parsed.data.content,
    createdAt: new Date().toISOString(),
    status: "sent"
  };
  messages.push(message);
  io.to(room.id).emit("message:new", message);
  res.status(201).json({ message });
});

const roomMembers = new Map<string, number>();

io.on("connection", socket => {
  socket.on("room:join", (roomId: string) => {
    if (!rooms.some(room => room.id === roomId)) return;
    socket.join(roomId);
    socket.data.roomId = roomId;
    roomMembers.set(roomId, (roomMembers.get(roomId) ?? 0) + 1);
    io.to(roomId).emit("presence:update", { roomId, count: roomMembers.get(roomId) });
  });

  socket.on("typing:update", ({ roomId, user, isTyping }: { roomId: string; user: User; isTyping: boolean }) => {
    if (rooms.some(room => room.id === roomId)) {
      socket.to(roomId).emit("typing:update", { roomId, user, isTyping });
    }
  });

  socket.on("disconnect", () => {
    const roomId = socket.data.roomId as string | undefined;
    if (!roomId) return;
    const nextCount = Math.max((roomMembers.get(roomId) ?? 1) - 1, 0);
    roomMembers.set(roomId, nextCount);
    io.to(roomId).emit("presence:update", { roomId, count: nextCount });
  });
});

async function configureRedis() {
  if (!process.env.REDIS_URL) return;
  try {
    const pubClient = createClient({ url: process.env.REDIS_URL });
    const subClient = pubClient.duplicate();
    await Promise.all([pubClient.connect(), subClient.connect()]);
    io.adapter(createAdapter(pubClient, subClient));
    console.log("Redis adapter connected");
  } catch (error) {
    console.warn("Redis unavailable; using the in-process adapter", (error as Error).message);
  }
}

configureRedis().finally(() => {
  httpServer.listen(port, () => {
    console.log(`Convo-Craft API listening on http://localhost:${port}`);
  });
});
