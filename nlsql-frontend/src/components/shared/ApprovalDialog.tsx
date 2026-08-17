"use client";

import React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { useApproveQuery } from "@/features/query/hooks/useQueryJob";
import { ShieldAlert, Check, X, Loader2 } from "lucide-react";

interface ApprovalDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  queryJobId: string | null;
  sql: string | null;
  question: string | null;
}

export function ApprovalDialog({
  open,
  onOpenChange,
  queryJobId,
  sql,
  question,
}: ApprovalDialogProps) {
  const approveMutation = useApproveQuery();

  const handleResolve = async (approved: boolean) => {
    if (!queryJobId) return;
    try {
      await approveMutation.mutateAsync({ id: queryJobId, approved });
      onOpenChange(false);
    } catch (err) {
      console.error("Failed resolving approval", err);
    }
  };

  const loading = approveMutation.isPending;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[550px] border-amber-300 dark:border-amber-900 border-2">
        <DialogHeader className="flex flex-row items-center gap-3 space-y-0">
          <div className="h-10 w-10 bg-amber-50 dark:bg-amber-950/40 rounded-full flex items-center justify-center text-amber-600 dark:text-amber-400 shrink-0">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div className="space-y-1">
            <DialogTitle className="text-lg font-semibold tracking-tight">
              Human-in-the-Loop Validation Required
            </DialogTitle>
            <DialogDescription>
              A non-SELECT query or potentially ambiguous statement was flagged for safety review.
            </DialogDescription>
          </div>
        </DialogHeader>

        <div className="space-y-4 py-2 text-sm">
          {question && (
            <div className="space-y-1 bg-muted/30 p-3 rounded-lg border border-border">
              <span className="text-xs font-semibold text-muted-foreground uppercase">NL Question</span>
              <p className="text-foreground">{question}</p>
            </div>
          )}

          {sql && (
            <div className="space-y-1">
              <span className="text-xs font-semibold text-muted-foreground uppercase">Generated SQL</span>
              <pre className="p-3 bg-zinc-950 text-indigo-300 dark:text-indigo-300 rounded-lg overflow-x-auto font-mono text-xs max-h-[180px] whitespace-pre-wrap select-all">
                {sql}
              </pre>
            </div>
          )}
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button
            type="button"
            variant="outline"
            disabled={loading}
            onClick={() => handleResolve(false)}
            className="text-destructive border-destructive/20 hover:bg-destructive/10"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <X className="h-4 w-4 mr-1" />}
            Reject Execution
          </Button>
          <Button
            type="button"
            disabled={loading}
            onClick={() => handleResolve(true)}
            className="bg-indigo-600 hover:bg-indigo-700 text-white"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Check className="h-4 w-4 mr-1" />}
            Approve & Execute
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
