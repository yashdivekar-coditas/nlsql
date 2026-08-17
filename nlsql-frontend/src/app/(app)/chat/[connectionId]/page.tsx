"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useConnection } from "@/features/connections/hooks/useConnections";
import { useSessions, useSession, useCreateSession } from "@/features/sessions/hooks/useSessions";
import { useAskQuestion, useQueryJob } from "@/features/query/hooks/useQueryJob";
import { SessionSidebar } from "@/components/shared/SessionSidebar";
import { ChatThread } from "@/components/shared/ChatThread";
import { ChatInput } from "@/components/shared/ChatInput";
import { ApprovalDialog } from "@/components/shared/ApprovalDialog";
import { MessageProps } from "@/components/shared/ChatMessage";
import { Loader2, ArrowLeft, Terminal, AlertCircle } from "lucide-react";
import Link from "next/link";
import { Button, buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export default function ChatPage() {
  const params = useParams();
  const router = useRouter();
  const connectionId = params.connectionId as string;

  const { data: connection, isLoading: connLoading } = useConnection(connectionId);
  const { data: sessions = [], isLoading: sessionsLoading } = useSessions({
    connection_id_eq: connectionId,
  });

  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

  // Load the active session details
  const { data: sessionDetails, isLoading: sessionDetailsLoading } = useSession(
    activeSessionId || undefined
  );

  const createSessionMutation = useCreateSession();
  const askQuestionMutation = useAskQuestion();

  // Local thread state to store the active session's enriched history (which gets updated in-session)
  const [localMessages, setLocalMessages] = useState<MessageProps[]>([]);

  // Polling state for active running jobs
  const [runningJobId, setRunningJobId] = useState<string | null>(null);
  const { data: runningJob } = useQueryJob(runningJobId || undefined);

  // Approval dialog state
  const [approvalOpen, setApprovalOpen] = useState(false);
  const [approvalJobId, setApprovalJobId] = useState<string | null>(null);
  const [approvalSql, setApprovalSql] = useState<string | null>(null);
  const [approvalQuestion, setApprovalQuestion] = useState<string | null>(null);

  // Automatically select the first session when loaded if none is active
  useEffect(() => {
    if (!sessionsLoading && sessions.length > 0 && !activeSessionId) {
      setActiveSessionId(sessions[0].id);
    }
  }, [sessions, sessionsLoading, activeSessionId]);

  // Load session conversation history into local thread
  useEffect(() => {
    if (sessionDetails) {
      const history = sessionDetails.conversation_history_json || [];
      const formatted: MessageProps[] = [];
      
      history.forEach((turn) => {
        formatted.push({
          role: "user",
          content: turn.question,
        });
        formatted.push({
          role: "assistant",
          content: turn.answer_summary || "No summarization provided.",
          // Since history doesn't contain rich SQL/results, these will be hidden for historic turns.
          // Enriched SQL and results will be visible for newly executed queries in-session.
        });
      });
      setLocalMessages(formatted);
    } else {
      setLocalMessages([]);
    }
  }, [sessionDetails]);

  // Handle active running job updates
  useEffect(() => {
    if (runningJob) {
      if (runningJob.status === "completed" || runningJob.status === "success") {
        // Appending the finished turn
        setLocalMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: runningJob.final_response || "Query executed successfully.",
            sql: runningJob.generated_sql,
            result: runningJob.execution_result_json,
            status: "completed",
            retryCount: runningJob.retry_count,
          },
        ]);
        setRunningJobId(null);
      } else if (runningJob.status === "failed") {
        setLocalMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: runningJob.final_response || "An error occurred during query execution.",
            sql: runningJob.generated_sql,
            result: runningJob.execution_result_json,
            status: "failed",
            retryCount: runningJob.retry_count,
          },
        ]);
        setRunningJobId(null);
      } else if (runningJob.status === "awaiting_approval") {
        // Open approval modal
        setApprovalJobId(runningJob.id);
        setApprovalSql(runningJob.generated_sql);
        setApprovalQuestion(runningJob.natural_language_question);
        setApprovalOpen(true);
        setRunningJobId(null);
      }
    }
  }, [runningJob]);

  const handleAskQuestion = async (question: string) => {
    let sessionId = activeSessionId;

    // Create session if it doesn't exist
    if (!sessionId) {
      try {
        const newSession = await createSessionMutation.mutateAsync({
          connection_id: connectionId,
          name: `Chat Session ${sessions.length + 1}`,
        });
        sessionId = newSession.id;
        setActiveSessionId(sessionId);
      } catch (err) {
        console.error("Create session failed before asking question", err);
        return;
      }
    }

    if (!sessionId) return;

    // Add user message locally
    setLocalMessages((prev) => [...prev, { role: "user", content: question }]);

    try {
      // Trigger query agent
      const job = await askQuestionMutation.mutateAsync({
        session_id: sessionId,
        natural_language_question: question,
      });

      // Set running job ID to start polling
      setRunningJobId(job.id);
    } catch (err: any) {
      console.error(err);
      setLocalMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err.message || "Failed to submit request.",
          status: "failed",
        },
      ]);
    }
  };

  const handleOpenApproval = (id: string, sql: string, question: string) => {
    setApprovalJobId(id);
    setApprovalSql(sql);
    setApprovalQuestion(question);
    setApprovalOpen(true);
  };

  if (connLoading || sessionsLoading) {
    return (
      <div className="flex-1 flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!connection) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-6 space-y-4">
        <AlertCircle className="h-10 w-10 text-destructive" />
        <h2 className="text-lg font-semibold">Connection Not Found</h2>
        <Link
          href="/connections"
          className={cn(buttonVariants({ variant: "outline" }), "flex items-center")}
        >
          <ArrowLeft className="h-4 w-4 mr-2" /> Back to Connections
        </Link>
      </div>
    );
  }

  // Define status details for input loader helper
  const isAgentWorking = !!runningJobId;
  const agentStatusText = runningJob ? runningJob.status : isAgentWorking ? "submitting" : null;

  // Mock message to display while agent is working
  const inFlightMessage: MessageProps | null = isAgentWorking
    ? {
        role: "assistant",
        content: "",
        status: runningJob?.status || "pending",
        retryCount: runningJob?.retry_count || 0,
      }
    : null;

  return (
    <div className="flex-1 flex overflow-hidden min-h-0 bg-background">
      {/* Sidebar */}
      <SessionSidebar
        connectionId={connectionId}
        activeSessionId={activeSessionId}
        onSelectSession={setActiveSessionId}
      />

      {/* Chat workspace */}
      <div className="flex-1 flex flex-col min-h-0 bg-background">
        {/* Connection Header */}
        <div className="px-6 py-3 border-b border-border bg-card/50 flex items-center justify-between shrink-0">
          <div>
            <h2 className="text-sm font-semibold tracking-tight text-foreground">{connection.name}</h2>
            <p className="text-[10px] text-muted-foreground uppercase tracking-wider font-medium">
              {connection.type} mode {connection.host ? `· ${connection.db_name}@${connection.host}` : ""}
            </p>
          </div>
          <Link
            href={`/schema/${connectionId}`}
            className={cn(buttonVariants({ variant: "ghost", size: "sm" }), "h-8 text-xs flex items-center gap-1")}
          >
            <Terminal className="h-3.5 w-3.5 text-indigo-500" />
            <span>View Introspected Schema</span>
          </Link>
        </div>

        {/* Messages */}
        <ChatThread
          messages={localMessages}
          inFlightMessage={inFlightMessage}
          onOpenApproval={handleOpenApproval}
        />

        {/* Input */}
        <ChatInput
          onSubmit={handleAskQuestion}
          disabled={isAgentWorking}
          statusText={agentStatusText}
        />
      </div>

      <ApprovalDialog
        open={approvalOpen}
        onOpenChange={setApprovalOpen}
        queryJobId={approvalJobId}
        sql={approvalSql}
        question={approvalQuestion}
      />
    </div>
  );
}
