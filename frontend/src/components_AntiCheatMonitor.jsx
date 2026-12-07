import { useCallback, useEffect, useRef } from "react";
import api from "./services/api";

const EVENT_TYPES = new Set([
  "tab_hidden",
  "window_blur",
  "fullscreen_exit",
  "marker_missing",
  "copy_attempt",
]);

const makeEventId = () => {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `evt-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
};

const getDeviceType = () => (
  window.matchMedia?.("(pointer: coarse)").matches || navigator.maxTouchPoints > 0
    ? "mobile"
    : "desktop"
);

export default function AntiCheatMonitor({ attemptId, active }) {
  const queueRef = useRef([]);
  const flushingRef = useRef(false);
  const missingReportedRef = useRef(new Set());
  const hadFullscreenRef = useRef(false);
  const queueKey = `math-ai-monitoring-${attemptId}`;

  const persistQueue = useCallback(() => {
    try {
      localStorage.setItem(queueKey, JSON.stringify(queueRef.current));
    } catch {
      // Storage may be disabled or full; in-memory retry remains available.
    }
  }, [queueKey]);

  const flush = useCallback(async () => {
    if (!attemptId || flushingRef.current || queueRef.current.length === 0) return;
    flushingRef.current = true;
    try {
      const batch = queueRef.current.slice(0, 20);
      await api.post(`/attempts/${attemptId}/events`, { events: batch });
      const sentIds = new Set(batch.map((event) => event.event_id));
      queueRef.current = queueRef.current.filter((event) => !sentIds.has(event.event_id));
      persistQueue();
    } catch {
      // Keep events locally and retry on the next interval/visibility change.
    } finally {
      flushingRef.current = false;
    }
  }, [attemptId, persistQueue]);

  const record = useCallback((eventType, details = {}) => {
    if (!active || !EVENT_TYPES.has(eventType)) return;
    queueRef.current.push({
      event_id: makeEventId(),
      event_type: eventType,
      client_timestamp: new Date().toISOString(),
      details: { ...details, device_type: getDeviceType() },
    });
    persistQueue();
    void flush();
  }, [active, flush, persistQueue]);

  useEffect(() => {
    if (!active || !attemptId) return undefined;

    try {
      const stored = JSON.parse(localStorage.getItem(queueKey) || "[]");
      if (Array.isArray(stored)) {
        queueRef.current = stored.filter((event) => event && EVENT_TYPES.has(event.event_type));
      }
    } catch {
      queueRef.current = [];
    }

    const onVisibilityChange = () => {
      if (document.visibilityState === "hidden") {
        record("tab_hidden", { source: "visibilitychange" });
        void flush();
      }
    };
    const onBlur = () => record("window_blur", { source: "window" });
    const onFullscreenChange = () => {
      if (!document.fullscreenElement && hadFullscreenRef.current) {
        hadFullscreenRef.current = false;
        record("fullscreen_exit", { source: "fullscreenchange" });
      } else if (document.fullscreenElement) {
        hadFullscreenRef.current = true;
      }
    };
    const onCopy = (event) => {
      const selectionNode = window.getSelection()?.anchorNode;
      const target = event.target instanceof HTMLElement
        ? event.target
        : selectionNode?.nodeType === Node.ELEMENT_NODE
          ? selectionNode
          : selectionNode?.parentElement;
      const questionCard = target?.closest?.(".exam-question-card");
      if (questionCard) {
        if (target.closest("input, textarea, [contenteditable='true']")) return;
        event.preventDefault();
        record("copy_attempt", { source: "copy-event" });
      }
    };
    const onContextMenu = (event) => {
      const target = event.target;
      if (target instanceof HTMLElement && target.closest(".exam-question-card")
        && !target.closest("input, textarea, [contenteditable='true']")) {
        event.preventDefault();
      }
    };

    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("blur", onBlur);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    document.addEventListener("copy", onCopy, true);
    document.addEventListener("contextmenu", onContextMenu, true);

    const observer = new MutationObserver(() => {
      ["top-left", "top-right", "bottom-left", "bottom-right"].forEach((marker) => {
        const exists = document.querySelector(`[data-monitor-marker="${marker}"]`);
        if (!exists && !missingReportedRef.current.has(marker)) {
          missingReportedRef.current.add(marker);
          record("marker_missing", { marker });
        }
      });
    });
    observer.observe(document.body, { childList: true, subtree: true });

    const retryTimer = window.setInterval(() => { void flush(); }, 4000);
    const hadFullscreenRefCurrent = Boolean(document.fullscreenElement);
    hadFullscreenRef.current = hadFullscreenRefCurrent;

    void flush();
    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("blur", onBlur);
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      document.removeEventListener("copy", onCopy, true);
      document.removeEventListener("contextmenu", onContextMenu, true);
      observer.disconnect();
      window.clearInterval(retryTimer);
      void flush();
    };
  }, [active, attemptId, flush, queueKey, record]);

  if (!active) return null;

  return (
    <div aria-hidden="true" className="anti-cheat-markers">
      {["top-left", "top-right", "bottom-left", "bottom-right"].map((marker) => (
        <span key={marker} data-monitor-marker={marker} className={`anti-cheat-marker ${marker}`} />
      ))}
    </div>
  );
}

