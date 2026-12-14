"use client";

import React, { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Bot, Send, ShieldAlert } from "lucide-react";
import { api } from "@/lib/api";
import type { DisasterType } from "@/types/api";

interface ChatTurn {
  role: "user" | "assistant";
  content: string;
  mode?: string;
  emergency_escalated?: boolean;
  sources?: string[];
}

export default function AssistantPage() {
  const [locationId, setLocationId] = useState("IND-OD-PURI");
  const [disasterType, setDisasterType] = useState<DisasterType>("flood");
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      role: "assistant",
      content:
        "Hello. Ask me about historical disaster patterns for your selected district, how the Risk Index differs from probability, dataset limitations, or verified NDMA preparedness steps.",
      mode: "system_welcome",
      sources: ["data/references/platform_methodology.md"],
    },
  ]);

  const { data: locations = [] } = useQuery({
    queryKey: ["chat-locs"],
    queryFn: () => api.getLocations(),
  });

  const chatMutation = useMutation({
    mutationFn: (msg: string) =>
      api.chatAssistant({
        message: msg,
        location_id: locationId || undefined,
        disaster_type: disasterType,
      }),
    onSuccess: (res) => {
      setTurns((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          mode: res.mode,
          emergency_escalated: res.emergency_escalated,
          sources: res.sources,
        },
      ]);
    },
  });

  const submitMessage = (msgText: string) => {
    const trimmed = msgText.trim();
    if (!trimmed || chatMutation.isPending) return;
    setTurns((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    chatMutation.mutate(trimmed);
  };

  return (
    <div className="flex h-[calc(100vh-11rem)] flex-col gap-3 sm:h-[calc(100vh-10rem)]">
      {/* Context Bar */}
      <div className="surface-card flex flex-wrap items-center gap-2.5 p-3">
        <div className="flex items-center gap-1.5 text-xs font-bold text-[var(--text-primary)]">
          <Bot className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
          <span>Context:</span>
        </div>
        <select
          aria-label="Assistant location context"
          value={locationId}
          onChange={(e) => setLocationId(e.target.value)}
          className="min-h-[38px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-xs"
        >
          {locations.map((l) => (
            <option key={l.location_id} value={l.location_id}>
              {l.location_name} ({l.state})
            </option>
          ))}
        </select>
        <select
          aria-label="Assistant hazard context"
          value={disasterType}
          onChange={(e) => setDisasterType(e.target.value as DisasterType)}
          className="min-h-[38px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-xs"
        >
          <option value="flood">Flood</option>
          <option value="cyclone">Cyclone</option>
          <option value="heatwave">Heatwave</option>
          <option value="landslide">Landslide</option>
        </select>

        <div className="flex flex-wrap gap-1.5">
          {[
            "What should a hospital prepare before a flood?",
            "Does a 80/100 Risk Index mean 80% probability?",
            "What should I do during the eye of a cyclone?",
          ].map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => submitMessage(prompt)}
              className="rounded-full border border-[var(--border-hairline)] bg-[var(--bg-subtle)] px-2.5 py-1 text-[11px] font-medium hover:border-[#0B4F8A]"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>

      {/* Chat Transcript */}
      <div className="surface-card flex-1 space-y-3 overflow-y-auto p-4">
        {turns.map((turn, idx) => (
          <div
            key={idx}
            className={`max-w-3xl rounded-xl p-3.5 text-xs leading-relaxed sm:text-sm ${
              turn.role === "user"
                ? "ml-auto bg-[#0B4F8A] text-white"
                : turn.emergency_escalated
                ? "border-2 border-red-400 bg-red-50 text-red-950"
                : "border border-[var(--border-hairline)] bg-[var(--bg-subtle)] text-[var(--text-primary)]"
            }`}
          >
            {turn.emergency_escalated && (
              <div className="mb-1.5 flex items-center gap-1.5 font-bold text-red-800">
                <ShieldAlert className="h-4 w-4" /> Immediate Emergency Triage Notice
              </div>
            )}
            <div className="whitespace-pre-line">{turn.content}</div>
            {turn.sources && turn.sources.length > 0 && (
              <div className="mt-2.5 border-t border-slate-300/60 pt-2 text-[11px] opacity-85">
                <span className="font-semibold">Attributed Sources ({turn.mode}): </span>
                {turn.sources.join(" · ")}
              </div>
            )}
          </div>
        ))}
        {chatMutation.isPending && (
          <div className="max-w-md rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3 text-xs text-[var(--text-secondary)]">
            Retrieving grounded reference guidance and backend telemetry...
          </div>
        )}
      </div>

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitMessage(input);
        }}
        className="surface-card flex items-center gap-2 p-2.5"
      >
        <input
          type="text"
          aria-label="Ask preparedness or methodology question"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about flood readiness, cyclone eye safety, SHAP factors, or data gaps..."
          className="min-h-[44px] flex-1 bg-transparent px-2 text-sm focus:outline-none"
        />
        <button
          type="submit"
          disabled={chatMutation.isPending || !input.trim()}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg bg-[#0B4F8A] px-4 text-xs font-semibold text-white hover:bg-[#093E6D] disabled:opacity-50"
        >
          <Send className="h-4 w-4" aria-hidden="true" />
          <span>Send</span>
        </button>
      </form>
    </div>
  );
}
