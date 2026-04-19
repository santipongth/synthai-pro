"use client";

import { useEffect, useRef, useState } from "react";

interface StreamEvent {
  generation_id: string;
  status: string;
  progress: number;
  message: string;
  error?: string;
}

interface UseGenerationStreamOptions {
  generationId: string | null;
  enabled?: boolean;
  onComplete?: (event: StreamEvent) => void;
  onError?: (event: StreamEvent) => void;
}

export function useGenerationStream({
  generationId,
  enabled = true,
  onComplete,
  onError,
}: UseGenerationStreamOptions) {
  const [event, setEvent] = useState<StreamEvent | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!generationId || !enabled) return;

    const token = localStorage.getItem("synthai-access-token");
    if (!token) return;

    const baseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const url = `${baseUrl}/generate/jobs/${generationId}/stream`;

    setIsStreaming(true);

    // EventSource doesn't support custom headers natively, so we use a workaround
    // For production, use a query param for auth or a middleware approach
    const es = new EventSource(`${url}?token=${encodeURIComponent(token)}`);
    eventSourceRef.current = es;

    es.onmessage = (e) => {
      try {
        const data: StreamEvent = JSON.parse(e.data);
        setEvent(data);

        if (data.status === "completed") {
          setIsStreaming(false);
          es.close();
          onComplete?.(data);
        } else if (data.status === "failed" || data.error) {
          setIsStreaming(false);
          es.close();
          onError?.(data);
        }
      } catch (err) {
        console.error("SSE parse error:", err);
      }
    };

    es.onerror = () => {
      setIsStreaming(false);
      es.close();
    };

    return () => {
      es.close();
      setIsStreaming(false);
    };
  }, [generationId, enabled]);

  return { event, isStreaming };
}
