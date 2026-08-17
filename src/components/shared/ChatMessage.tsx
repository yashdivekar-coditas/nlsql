"use client";

import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import { SqlAnnotation } from "./SqlAnnotation";
import { ResultAnnotation } from "./ResultAnnotation";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { ChevronDown, ChevronUp, Database, AlertCircle, Bot, User } from "lucide-react";

export interface MessageProps {
  role: "user" | "assistant";
  content: string;
  sql?: string | null;
  result?: any | null;
  status?: string;
  retryCount?: number;
  onOpenApproval?: () => void;
}

export function ChatMessage({
  role,
  content,
  sql,
  result,
  status,
  retryCount = 0,
  onOpenApproval,
}: MessageProps) {
  const [isOpen, setIsOpen] = useState(false);
  const isUser = role === "user";

  const hasSql = !!sql;
  const hasResult = !!result;

  return (
    <div className={`flex w-full gap-4 p-4 ${isUser ? "bg-muted/15" : "bg-card"}`}>
      <Avatar className="h-8 w-8 shrink-0 select-none">
        <AvatarFallback
          className={
            isUser
              ? "bg-muted text-foreground"
              : "bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300"
          }
        >
          {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
        </AvatarFallback>
      </Avatar>

      <div className="flex-1 space-y-3 min-w-0">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            {isUser ? "User" : "Copilot"}
          </span>
          {!isUser && retryCount > 0 && (
            <Badge variant="outline" className="text-[10px] text-muted-foreground py-0">
              Retries: {retryCount}
            </Badge>
          )}
        </div>

        {/* Content Bubble */}
        <div className="text-sm leading-relaxed prose prose-indigo dark:prose-invert max-w-none text-foreground break-words">
          {content ? (
            <ReactMarkdown>{content}</ReactMarkdown>
          ) : status === "generating" || status === "executing" || status === "validating" ? (
            <span className="text-muted-foreground italic flex items-center gap-1.5 animate-pulse">
              Agent is working...
            </span>
          ) : (
            <span className="text-muted-foreground italic">No response returned.</span>
          )}
        </div>

        {/* Safety Gate Alert */}
        {!isUser && status === "awaiting_approval" && (
          <Alert variant="default" className="border-amber-300 dark:border-amber-900 bg-amber-50/50 dark:bg-amber-950/20 max-w-lg">
            <AlertCircle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            <AlertDescription className="text-xs text-amber-800 dark:text-amber-300 flex items-center justify-between gap-4">
              <span>This query is suspended awaiting human security validation.</span>
              {onOpenApproval && (
                <Button size="sm" variant="outline" onClick={onOpenApproval} className="h-7 border-amber-300 dark:border-amber-800 text-amber-800 dark:text-amber-300 bg-transparent hover:bg-amber-100 dark:hover:bg-amber-900/50">
                  Review Query
                </Button>
              )}
            </AlertDescription>
          </Alert>
        )}

        {/* Error Alert */}
        {!isUser && status === "failed" && (
          <Alert variant="destructive" className="max-w-lg">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription className="text-xs">
              Agent pipeline failed to run or query encountered syntax errors.
            </AlertDescription>
          </Alert>
        )}

        {/* SQL & Result Annotations (Collapsible) */}
        {!isUser && (hasSql || hasResult) && (
          <Collapsible open={isOpen} onOpenChange={setIsOpen} className="space-y-2 pt-1 max-w-3xl">
            <CollapsibleTrigger className="h-8 px-2 text-xs text-indigo-600 dark:text-indigo-400 hover:text-indigo-700 dark:hover:text-indigo-300 flex items-center gap-1 bg-indigo-50/30 dark:bg-indigo-950/15 rounded-md cursor-pointer outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-indigo-500">
              {isOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              <span>{isOpen ? "Hide query & results" : "View query & results"}</span>
            </CollapsibleTrigger>
            <CollapsibleContent className="space-y-4 pt-2">
              {sql && <SqlAnnotation sql={sql} />}
              {result && <ResultAnnotation result={result} />}
            </CollapsibleContent>
          </Collapsible>
        )}
      </div>
    </div>
  );
}
