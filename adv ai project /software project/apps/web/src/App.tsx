import { useEffect, useMemo, useRef, useState } from "react";
import { io, Socket } from "socket.io-client";
import {
  Bell, ChevronDown, Hash, Headphones, Inbox, Menu, Mic, MoreHorizontal,
  Plus, Search, Send, Settings, Smile, Sparkles, Users, Video
} from "lucide-react";
import type { Message, Room, User } from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "";

const fallbackRooms: Room[] = [
  { id: "general", name: "general", description: "Team-wide updates and conversations", unread: 0, accent: "#6c63ff" },
  { id: "product", name: "product-lab", description: "Roadmap, research, and releases", unread: 3, accent: "#20b486" },
  { id: "design", name: "design-studio", description: "Critiques and craft", unread: 1, accent: "#f29d49" },
  { id: "random", name: "random", description: "Ideas, links, and off-topic fun", unread: 0, accent: "#ec6f91" }
];

export default function App() {
  const [rooms, setRooms] = useState<Room[]>(fallbackRooms);
  const [roomId, setRoomId] = useState("general");
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [typing, setTyping] = useState<{ name: string }[]>([]);
  const [presence, setPresence] = useState(12);
  const [connected, setConnected] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [socket, setSocket] = useState<Socket>();
  const [user, setUser] = useState<User>({
    id: "u1", name: "Avery Morgan", handle: "@avery", avatar: "AM", status: "online"
  });
  const bottomRef = useRef<HTMLDivElement>(null);

  const activeRoom = useMemo(() => rooms.find(room => room.id === roomId) ?? rooms[0], [rooms, roomId]);

  useEffect(() => {
    fetch(`${API_URL}/api/rooms`).then(r => r.json()).then(data => data.rooms && setRooms(data.rooms)).catch(() => {});
  }, []);

  useEffect(() => {
    fetch(`${API_URL}/api/rooms/${roomId}/messages`)
      .then(r => r.json()).then(data => data.messages && setMessages(data.messages)).catch(() => {});

    const nextSocket = io(API_URL, { transports: ["websocket", "polling"] });
    setSocket(nextSocket);
    nextSocket.on("connect", () => {
      setConnected(true);
      nextSocket.emit("room:join", roomId);
    });
    nextSocket.on("disconnect", () => setConnected(false));
    nextSocket.on("message:new", (message: Message) => {
      if (message.roomId === roomId) setMessages(current => [...current, message]);
    });
    nextSocket.on("presence:update", ({ roomId: updateRoom, count }: { roomId: string; count: number }) => {
      if (updateRoom === roomId) setPresence(count);
    });
    nextSocket.on("typing:update", ({ user: typingUser, isTyping }: { user: User; isTyping: boolean }) => {
      setTyping(current => {
        if (isTyping && !current.some(item => item.name === typingUser.name)) return [...current, { name: typingUser.name }];
        if (!isTyping) return current.filter(item => item.name !== typingUser.name);
        return current;
      });
    });
    return () => { nextSocket.disconnect(); };
  }, [roomId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function switchRoom(id: string) {
    setRoomId(id);
    setMessages([]);
    setSidebarOpen(false);
  }

  function updateDraft(value: string) {
    setDraft(value);
    socket?.emit("typing:update", { roomId, user, isTyping: value.length > 0 });
  }

  async function sendMessage(event: React.FormEvent) {
    event.preventDefault();
    const content = draft.trim();
    if (!content) return;
    setDraft("");
    socket?.emit("typing:update", { roomId, user, isTyping: false });
    try {
      const response = await fetch(`${API_URL}/api/rooms/${roomId}/messages`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, user })
      });
      if (response.ok) {
        const data = await response.json();
        setMessages(current => [...current, data.message]);
      }
    } catch {
      setDraft(content);
    }
  }

  function formatTime(value: string) {
    return new Intl.DateTimeFormat("en", { hour: "numeric", minute: "2-digit" }).format(new Date(value));
  }

  return (
    <main className="app-shell">
      <aside className="rail" aria-label="Workspace navigation">
        <button className="brand-mark" aria-label="Convo-Craft home"><Sparkles size={20} /></button>
        <nav>
          <button className="rail-button active" aria-label="Messages"><Inbox size={19} /></button>
          <button className="rail-button" aria-label="People"><Users size={19} /></button>
          <button className="rail-button" aria-label="Notifications"><Bell size={19} /></button>
        </nav>
        <button className="rail-button rail-bottom" aria-label="Settings"><Settings size={19} /></button>
      </aside>

      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <header className="workspace-header">
          <button className="workspace-name">Northstar <ChevronDown size={15} /></button>
          <button className="icon-button" aria-label="Create"><Plus size={18} /></button>
        </header>
        <button className="search"><Search size={15} /><span>Search</span><kbd>⌘ K</kbd></button>

        <div className="sidebar-section">
          <div className="section-label"><span>Channels</span><Plus size={14} /></div>
          {rooms.map(room => (
            <button key={room.id} className={`room-row ${room.id === roomId ? "active" : ""}`} onClick={() => switchRoom(room.id)}>
              <span className="room-symbol"><Hash size={15} /></span>
              <span>{room.name}</span>
              {room.unread > 0 && <b>{room.unread}</b>}
            </button>
          ))}
        </div>

        <div className="sidebar-section direct">
          <div className="section-label"><span>Direct messages</span><Plus size={14} /></div>
          {["Maya Chen", "Theo Brooks", "Nora Williams"].map((name, index) => (
            <button className="person-row" key={name}>
              <span className="mini-avatar">{name.split(" ").map(part => part[0]).join("")}<i className={index === 1 ? "away" : ""} /></span>
              <span>{name}</span>
            </button>
          ))}
        </div>

        <div className="profile-card">
          <span className="profile-avatar">{user.avatar}<i /></span>
          <div><strong>{user.name}</strong><small>{connected ? "Available" : "Reconnecting"}</small></div>
          <Mic size={16} /><Headphones size={16} />
        </div>
      </aside>

      {sidebarOpen && <button className="backdrop" aria-label="Close menu" onClick={() => setSidebarOpen(false)} />}

      <section className="conversation">
        <header className="chat-header">
          <button className="mobile-menu" aria-label="Open menu" onClick={() => setSidebarOpen(true)}><Menu size={20} /></button>
          <div className="chat-title">
            <span className="hash-badge"><Hash size={18} /></span>
            <div><h1>{activeRoom.name}</h1><p>{activeRoom.description}</p></div>
          </div>
          <div className="chat-actions">
            <span className="presence"><span className="pulse" /> {presence} online</span>
            <button className="icon-button" aria-label="Start video"><Video size={18} /></button>
            <button className="icon-button" aria-label="More options"><MoreHorizontal size={19} /></button>
          </div>
        </header>

        <div className="messages" aria-live="polite">
          <div className="channel-intro">
            <span className="channel-icon"><Hash size={26} /></span>
            <h2>Welcome to #{activeRoom.name}</h2>
            <p>{activeRoom.description}</p>
          </div>
          {messages.map((message, index) => {
            const previous = messages[index - 1];
            const grouped = previous?.sender.id === message.sender.id;
            return (
              <article className={`message ${grouped ? "grouped" : ""}`} key={message.id}>
                {!grouped && <span className="message-avatar">{message.sender.avatar}</span>}
                <div className="message-body">
                  {!grouped && <div className="message-meta"><strong>{message.sender.name}</strong><time>{formatTime(message.createdAt)}</time></div>}
                  <p>{message.content}</p>
                </div>
              </article>
            );
          })}
          {typing.length > 0 && <div className="typing"><span /><span /><span /> {typing.map(item => item.name).join(", ")} is typing</div>}
          <div ref={bottomRef} />
        </div>

        <form className="composer" onSubmit={sendMessage}>
          <button type="button" className="composer-plus" aria-label="Add attachment"><Plus size={18} /></button>
          <input value={draft} onChange={event => updateDraft(event.target.value)} placeholder={`Message #${activeRoom.name}`} aria-label="Message" />
          <button type="button" className="composer-icon" aria-label="Emoji"><Smile size={18} /></button>
          <button className="send-button" type="submit" disabled={!draft.trim()} aria-label="Send message"><Send size={17} /></button>
        </form>
      </section>
    </main>
  );
}
