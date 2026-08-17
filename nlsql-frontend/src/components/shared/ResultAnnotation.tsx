"use client";

import React from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScrollArea } from "@/components/ui/scroll-area";
import { AlertCircle, Sheet } from "lucide-react";

interface ResultAnnotationProps {
  result: {
    columns: string[];
    rows: Array<Record<string, any>>;
    row_count: number;
    truncated: boolean;
    error: string | null;
  };
}

export function ResultAnnotation({ result }: ResultAnnotationProps) {
  if (result.error) {
    return (
      <div className="flex items-center gap-2 p-3 text-destructive bg-destructive/10 border border-destructive/20 rounded-lg text-xs">
        <AlertCircle className="h-4 w-4 shrink-0" />
        <span>Query Execution Error: {result.error}</span>
      </div>
    );
  }

  const columns = result.columns || [];
  const rows = result.rows || [];

  if (rows.length === 0) {
    return (
      <div className="p-4 text-center border border-border bg-muted/30 rounded-lg text-xs text-muted-foreground">
        Query executed successfully, but returned 0 rows.
      </div>
    );
  }

  return (
    <div className="space-y-2 border border-border rounded-lg bg-card overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 border-b border-border bg-muted/50 text-xs font-semibold text-muted-foreground">
        <div className="flex items-center gap-1.5">
          <Sheet className="h-3.5 w-3.5" />
          <span>QUERY RESULTS ({result.row_count} rows)</span>
        </div>
        {result.truncated && (
          <span className="text-[10px] text-amber-600 bg-amber-50 dark:bg-amber-950/20 dark:text-amber-400 px-1.5 py-0.5 rounded border border-amber-200/50">
            Truncated to top 100 rows
          </span>
        )}
      </div>

      <ScrollArea className="max-h-[300px] w-full overflow-auto">
        <Table className="text-xs">
          <TableHeader>
            <TableRow>
              {columns.map((col) => (
                <TableHead key={col} className="h-8 font-mono font-semibold uppercase text-muted-foreground whitespace-nowrap bg-muted/20">
                  {col}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((row, idx) => (
              <TableRow key={idx}>
                {columns.map((col) => {
                  const val = row[col];
                  return (
                    <TableCell key={col} className="font-mono whitespace-nowrap max-w-[200px] truncate" title={String(val)}>
                      {val === null || val === undefined ? (
                        <span className="text-muted-foreground/45 italic">null</span>
                      ) : typeof val === "boolean" ? (
                        val ? "true" : "false"
                      ) : typeof val === "object" ? (
                        JSON.stringify(val)
                      ) : (
                        String(val)
                      )}
                    </TableCell>
                  );
                })}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </ScrollArea>
    </div>
  );
}
