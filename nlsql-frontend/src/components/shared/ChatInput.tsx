"use client";

import React, { useRef, useState } from "react";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { ArrowUp, Loader2 } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

interface ChatInputProps {
  onSubmit: (question: string) => void;
  disabled: boolean;
  statusText?: string | null;
}

export function ChatInput({ onSubmit, disabled, statusText }: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!value.trim() || disabled) return;
    onSubmit(value.trim());
    setValue("");
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <form onSubmit={handleSubmit} className="relative p-4 bg-background border-t border-border flex flex-col gap-2 shrink-0">
      <div className="relative flex items-center bg-muted/40 rounded-xl border border-border focus-within:border-indigo-500/50 focus-within:ring-1 focus-within:ring-indigo-500/20 overflow-hidden pr-12">
        <Textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your data... (Cmd+Enter to send)"
          disabled={disabled}
          className="min-h-0 resize-none py-3.5 pl-4 pr-12 bg-transparent border-0 ring-0 focus-visible:ring-0 focus-visible:ring-offset-0 text-sm leading-relaxed max-h-[160px] w-full"
        />

        <div className="absolute right-3 bottom-2.5">
          <Tooltip>
            <TooltipTrigger
              type="submit"
              disabled={!value.trim() || disabled}
              className="h-8 w-8 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-all flex items-center justify-center cursor-pointer disabled:opacity-50 disabled:pointer-events-none outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              {disabled ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <ArrowUp className="h-4 w-4" />
              )}
              <span className="sr-only">Send Message</span>
            </TooltipTrigger>
            <TooltipContent side="top">
              <p className="text-xs">Send Question</p>
            </TooltipContent>
          </Tooltip>
        </div>
      </div>

      {statusText && (
        <p className="text-[10px] text-muted-foreground pl-1.5 flex items-center gap-1.5 animate-pulse">
          <Loader2 className="h-3 w-3 animate-spin text-indigo-500" />
          <span>Agent state: <strong className="capitalize">{statusText}</strong>...</span>
        </p>
      )}
    </form>
  );
}
