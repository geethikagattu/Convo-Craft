import type { Message, Room, User } from "./types.js";

export const demoUsers: User[] = [
  { id: "u1", name: "Avery Morgan", handle: "@avery", avatar: "AM", status: "online" },
  { id: "u2", name: "Maya Chen", handle: "@maya", avatar: "MC", status: "online" },
  { id: "u3", name: "Theo Brooks", handle: "@theo", avatar: "TB", status: "away" },
  { id: "u4", name: "Nora Williams", handle: "@nora", avatar: "NW", status: "online" }
];

export const rooms: Room[] = [
  { id: "general", name: "general", description: "Team-wide updates and conversations", unread: 0, accent: "#6c63ff" },
  { id: "product", name: "product-lab", description: "Roadmap, research, and releases", unread: 3, accent: "#20b486" },
  { id: "design", name: "design-studio", description: "Critiques and craft", unread: 1, accent: "#f29d49" },
  { id: "random", name: "random", description: "Ideas, links, and off-topic fun", unread: 0, accent: "#ec6f91" }
];

export const messages: Message[] = [
  {
    id: "m1", roomId: "general", sender: demoUsers[1],
    content: "Morning everyone! The real-time infrastructure is ready for testing.",
    createdAt: "2026-12-25T08:42:00.000Z", status: "read"
  },
  {
    id: "m2", roomId: "general", sender: demoUsers[2],
    content: "Nice! I’ll verify the presence flow and typing indicators.",
    createdAt: "2026-12-25T08:44:00.000Z", status: "read"
  },
  {
    id: "m3", roomId: "general", sender: demoUsers[3],
    content: "The new workspace feels incredibly fast.",
    createdAt: "2026-12-25T08:47:00.000Z", status: "delivered"
  }
];
