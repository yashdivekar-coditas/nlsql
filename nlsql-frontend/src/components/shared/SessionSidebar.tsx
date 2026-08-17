"use client";

import React from "react";
import { useSessions, useCreateSession, useDeleteSession } from "@/features/sessions/hooks/useSessions";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { MessageSquare, Plus, Trash2, Loader2 } from "lucide-react";

interface SessionSidebarProps {
  connectionId: string;
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
}

export function SessionSidebar({
  connectionId,
  activeSessionId,
  onSelectSession,
}: SessionSidebarProps) {
  const { data: sessions = [], isLoading } = useSessions({ connection_id_eq: connectionId });
  const createMutation = useCreateSession();
  const deleteMutation = useDeleteSession(connectionId);

  const handleCreateSession = async () => {
    try {
      const newSession = await createMutation.mutateAsync({
        connection_id: connectionId,
        name: `Chat Session ${sessions.length + 1}`,
      });
      onSelectSession(newSession.id);
    } catch (err) {
      console.error("Create session failed", err);
    }
  };

  const handleDeleteSession = async (e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    if (confirm("Are you sure you want to delete this conversation?")) {
      try {
        await deleteMutation.mutateAsync(sessionId);
        if (activeSessionId === sessionId) {
          // Find another session to select
          const remaining = sessions.filter((s) => s.id !== sessionId);
          if (remaining.length > 0) {
            onSelectSession(remaining[0].id);
          } else {
            // No sessions left
            onSelectSession("");
          }
        }
      } catch (err) {
        console.error("Delete session failed", err);
      }
    }
  };

  return (
    <aside className="w-[280px] border-r border-border bg-card flex flex-col h-full shrink-0">
      <div className="p-4 border-b border-border">
        <Button
          onClick={handleCreateSession}
          disabled={createMutation.isPending}
          className="w-full bg-indigo-600 hover:bg-indigo-700 text-white flex items-center justify-center gap-2"
        >
          {createMutation.isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Plus className="h-4 w-4" />
          )}
          <span>New Chat</span>
        </Button>
      </div>

      <ScrollArea className="flex-1">
        <div className="p-2 space-y-1">
          {isLoading ? (
            <div className="space-y-2 p-3">
              <div className="h-9 w-full bg-muted animate-pulse rounded-md" />
              <div className="h-9 w-full bg-muted animate-pulse rounded-md" />
              <div className="h-9 w-full bg-muted animate-pulse rounded-md" />
            </div>
          ) : sessions.length === 0 ? (
            <div className="text-center py-8 text-xs text-muted-foreground">
              No chat history yet. Click 'New Chat' to start.
            </div>
          ) : (
            sessions.map((session) => {
              const active = session.id === activeSessionId;
              return (
                <div
                  key={session.id}
                  onClick={() => onSelectSession(session.id)}
                  className={`group flex items-center justify-between px-3 py-2.5 rounded-md cursor-pointer transition-colors text-sm ${
                    active
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 font-medium"
                      : "hover:bg-muted text-foreground"
                  }`}
                >
                  <div className="flex items-center gap-2 min-w-0 pr-2">
                    <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <span className="truncate">{session.name || "Untitled Chat"}</span>
                  </div>
                  
                  <Button
                    variant="ghost"
                    size="icon"
                    disabled={deleteMutation.isPending}
                    className="opacity-0 group-hover:opacity-100 h-6 w-6 text-muted-foreground hover:text-destructive shrink-0 transition-opacity"
                    onClick={(e) => handleDeleteSession(e, session.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              );
            })
          )}
        </div>
      </ScrollArea>
    </aside>
  );
}
