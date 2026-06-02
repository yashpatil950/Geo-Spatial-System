import { useEffect, useRef } from "react";
import { WS_BASE } from "../api/client";
import { useAppStore } from "../store/useAppStore";
import type { LiveEvent } from "../types";

export function useEventStream() {
  const pushLive = useAppStore((s) => s.pushLive);
  const setWsConnected = useAppStore((s) => s.setWsConnected);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;
    let backoffMs = 1500;
    let timer: number | undefined;

    const connect = () => {
      const url = `${WS_BASE}/api/streaming/ws`;
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => {
        backoffMs = 1500;
        setWsConnected(true);
      };
      ws.onmessage = (msg) => {
        try {
          const parsed = JSON.parse(msg.data);
          if (parsed?.type === "event" && parsed.payload) {
            pushLive(parsed.payload as LiveEvent);
          }
        } catch {
          /* ignore malformed frames */
        }
      };
      ws.onclose = () => {
        setWsConnected(false);
        if (cancelled) return;
        timer = window.setTimeout(connect, backoffMs);
        backoffMs = Math.min(backoffMs * 1.5, 10_000);
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
      wsRef.current?.close();
    };
  }, [pushLive, setWsConnected]);
}
