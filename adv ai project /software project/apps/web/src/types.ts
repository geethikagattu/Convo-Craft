export type User = {
  id: string;
  name: string;
  handle: string;
  avatar: string;
  status: "online" | "away";
};

export type Room = {
  id: string;
  name: string;
  description: string;
  unread: number;
  accent: string;
};

export type Message = {
  id: string;
  roomId: string;
  sender: User;
  content: string;
  createdAt: string;
  status: "sent" | "delivered" | "read";
};
