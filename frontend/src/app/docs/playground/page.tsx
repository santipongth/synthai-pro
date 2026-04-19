"use client";

import { useEffect, useRef } from "react";
import { MainLayout } from "@/components/layout/MainLayout";

export default function APIPlaygroundPage() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Dynamically load Scalar API reference
    if (!containerRef.current) return;

    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

    containerRef.current.innerHTML = `
      <div id="scalar-container" style="height: calc(100vh - 120px);">
        <scalar-api-reference
          theme="purple"
          spec-url="${apiUrl}/api/openapi.json"
          default-http-client='{"targetKey": "python", "clientKey": "python3"}'
        ></scalar-api-reference>
      </div>
    `;

    // Load Scalar CDN script
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/@scalar/api-reference";
    script.async = true;
    document.body.appendChild(script);

    return () => {
      document.body.removeChild(script);
    };
  }, []);

  return (
    <MainLayout
      title="API Playground"
      subtitle="ทดสอบ API แบบ interactive"
    >
      <div ref={containerRef} className="w-full" />
    </MainLayout>
  );
}
