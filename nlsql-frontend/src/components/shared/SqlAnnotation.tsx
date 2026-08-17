"use client";

import React, { useState } from "react";
import { Button } from "@/components/ui/button";
import { Copy, Check, Terminal } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

interface SqlAnnotationProps {
  sql: string;
}

export function SqlAnnotation({ sql }: SqlAnnotationProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy text", err);
    }
  };

  return (
    <div className="rounded-lg border border-border bg-muted/50 dark:bg-zinc-950 overflow-hidden font-mono text-xs">
      <div className="flex items-center justify-between px-4 py-1.5 border-b border-border bg-muted/80 dark:bg-zinc-900/50">
        <div className="flex items-center gap-1.5 text-muted-foreground font-semibold">
          <Terminal className="h-3.5 w-3.5" />
          <span>GENERATED SQL</span>
        </div>
        <Tooltip>
          <TooltipTrigger onClick={handleCopy} className="h-7 w-7 flex items-center justify-center text-muted-foreground hover:text-foreground cursor-pointer rounded-lg hover:bg-muted outline-none">
            {copied ? (
              <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
            ) : (
              <Copy className="h-3.5 w-3.5" />
            )}
            <span className="sr-only">Copy SQL</span>
          </TooltipTrigger>
          <TooltipContent side="left">
            <p className="text-xs">{copied ? "Copied!" : "Copy SQL"}</p>
          </TooltipContent>
        </Tooltip>
      </div>
      <div className="p-4 overflow-x-auto max-h-[250px] leading-relaxed select-all">
        <pre className="text-indigo-600 dark:text-indigo-300 whitespace-pre-wrap">{sql}</pre>
      </div>
    </div>
  );
}
