"use client";

import React, { useEffect, useRef } from "react";
import { ChatMessage, MessageProps } from "./ChatMessage";
import { ScrollArea } from "@/components/ui/scroll-area";
import { MessageSquare } from "lucide-react";

interface ChatThreadProps {
  messages: MessageProps[];
  inFlightMessage?: MessageProps | null;
  onOpenApproval: (id: string, sql: string, question: string) => void;
}

export function ChatThread({
  messages,
  inFlightMessage,
  onOpenApproval,
}: ChatThreadProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Smooth scroll to bottom when messages or in-flight status changes
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, inFlightMessage]);

  if (messages.length === 0 && !inFlightMessage) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center p-8 text-muted-foreground bg-muted/5 select-none">
        <MessageSquare className="h-10 w-10 text-muted-foreground/50 mb-3 stroke-[1.5]" />
        <h3 className="text-base font-semibold tracking-tight text-foreground">Start a Conversation</h3>
        <p className="text-xs text-muted-foreground max-w-sm mt-1">
          Ask questions in natural language to query tables, join schemas, and summarize database records.
        </p>
      </div>
    );
  }

  return (
    <ScrollArea className="flex-1 w-full bg-background">
      <div className="flex flex-col min-h-full">
        {messages.map((msg, idx) => (
          <ChatMessage
            key={idx}
            role={msg.role}
            content={msg.content}
            sql={msg.sql}
            result={msg.result}
            status={msg.status}
            retryCount={msg.retryCount}
            onOpenApproval={
              msg.status === "awaiting_approval" && msg.result?.job_id
                ? () => onOpenApproval(msg.result.job_id, msg.sql || "", msg.result.question || "")
                : undefined
            }
          />
        ))}

        {inFlightMessage && (
          <ChatMessage
            role={inFlightMessage.role}
            content={inFlightMessage.content}
            sql={inFlightMessage.sql}
            result={inFlightMessage.result}
            status={inFlightMessage.status}
            retryCount={inFlightMessage.retryCount}
          />
        )}
        <div ref={bottomRef} />
      </div>
    </ScrollArea>
  );
}
