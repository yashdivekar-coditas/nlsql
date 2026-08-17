"use client";

import React, { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { useSchemaMetadata, useTriggerIngest } from "@/features/schema/hooks/useSchemaMetadata";
import { useConnection } from "@/features/connections/hooks/useConnections";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table as TableIcon,
  Columns,
  Link as LinkIcon,
  RefreshCw,
  Loader2,
  CheckCircle,
  AlertCircle,
  ArrowRight
} from "lucide-react";
import Link from "next/link";

export default function SchemaPage() {
  const params = useParams();
  const connectionId = params.connectionId as string;

  const { data: connection } = useConnection(connectionId);
  const { data: schema, isLoading, error } = useSchemaMetadata(connectionId);
  const triggerIngest = useTriggerIngest(connectionId);

  const [selectedTable, setSelectedTable] = useState<string | null>(null);

  // Auto-select first table once schema is ready
  useEffect(() => {
    if (schema?.status === "ready" && schema.tables_json) {
      const tableNames = Object.keys(schema.tables_json);
      if (tableNames.length > 0 && !selectedTable) {
        setSelectedTable(tableNames[0]);
      }
    }
  }, [schema, selectedTable]);

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const renderIngestState = () => {
    const status = schema?.status || "none";
    
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-6 text-center max-w-md mx-auto space-y-4">
        <AlertCircle className="h-12 w-12 text-amber-500 stroke-[1.5]" />
        <div className="space-y-1">
          <h3 className="text-lg font-semibold tracking-tight">Schema Not Ready</h3>
          <p className="text-sm text-muted-foreground">
            Current status: <strong className="capitalize">{status}</strong>. Introspection metadata is required before you can query this database.
          </p>
        </div>
        <Button
          onClick={() => triggerIngest.mutate()}
          disabled={triggerIngest.isPending}
          className="bg-indigo-600 hover:bg-indigo-700 text-white"
        >
          {triggerIngest.isPending ? (
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="mr-2 h-4 w-4" />
          )}
          Trigger Ingestion Scan
        </Button>
      </div>
    );
  };

  if (error || !schema || schema.status !== "ready") {
    return renderIngestState();
  }

  const tables = schema.tables_json || {};
  const enrichment = schema.enrichment_json || {};
  const profiling = schema.profiling_json || {};
  const relations = schema.relationship_graph_json || {};
  const tableNames = Object.keys(tables);

  const selectedTableInfo = selectedTable ? tables[selectedTable] : null;
  const selectedTableEnrichment = selectedTable ? enrichment[selectedTable] : null;
  const selectedTableRelations = selectedTable ? relations[selectedTable] || [] : [];

  return (
    <div className="flex-1 flex overflow-hidden min-h-0 bg-background">
      {/* Tables sidebar */}
      <aside className="w-[260px] border-r border-border bg-card flex flex-col h-full shrink-0">
        <div className="p-4 border-b border-border flex items-center justify-between">
          <h3 className="text-sm font-semibold tracking-tight flex items-center gap-1.5">
            <TableIcon className="h-4 w-4 text-indigo-500" />
            <span>Tables ({tableNames.length})</span>
          </h3>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => triggerIngest.mutate()}
            disabled={triggerIngest.isPending}
            className="h-8 w-8 text-muted-foreground"
            title="Re-sync Schema"
          >
            <RefreshCw className={`h-4 w-4 ${triggerIngest.isPending ? "animate-spin" : ""}`} />
          </Button>
        </div>
        <ScrollArea className="flex-1">
          <div className="p-2 space-y-1">
            {tableNames.map((name) => {
              const active = name === selectedTable;
              return (
                <button
                  key={name}
                  onClick={() => setSelectedTable(name)}
                  className={`w-full text-left px-3 py-2 rounded-md transition-colors text-xs font-mono truncate ${
                    active
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 font-semibold"
                      : "hover:bg-muted text-foreground"
                  }`}
                >
                  {name}
                </button>
              );
            })}
          </div>
        </ScrollArea>
      </aside>

      {/* Details pane */}
      <div className="flex-1 flex flex-col overflow-y-auto p-6 min-w-0">
        {selectedTable && selectedTableInfo ? (
          <div className="space-y-6 max-w-5xl">
            {/* Header info */}
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                <h2 className="text-2xl font-semibold tracking-tight font-mono text-foreground">{selectedTable}</h2>
                <Badge variant="outline" className="text-[10px] text-emerald-600 bg-emerald-50 dark:bg-emerald-950/20 border-emerald-200">
                  ready
                </Badge>
              </div>
              <p className="text-sm text-muted-foreground leading-relaxed">
                {selectedTableEnrichment?.description || "No semantic description added for this table."}
              </p>
            </div>

            {/* Columns Table */}
            <Card className="border border-border shadow-none">
              <CardHeader className="py-4 border-b border-border bg-muted/20">
                <CardTitle className="text-sm font-semibold flex items-center gap-1.5">
                  <Columns className="h-4 w-4 text-indigo-500" />
                  <span>Columns ({selectedTableInfo.columns?.length || 0})</span>
                </CardTitle>
                <CardDescription className="text-xs">
                  Introspected database columns and semantic layer profiling values.
                </CardDescription>
              </CardHeader>
              <CardContent className="p-0">
                <Table className="text-xs font-sans">
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-[180px] font-semibold">Column</TableHead>
                      <TableHead className="w-[100px] font-semibold">Type</TableHead>
                      <TableHead className="font-semibold">Description</TableHead>
                      <TableHead className="w-[200px] font-semibold">Sample Profiling Values</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {selectedTableInfo.columns?.map((col: any) => {
                      const colDesc = selectedTableEnrichment?.columns?.[col.name] || "No description.";
                      const sampleVals = profiling[selectedTable]?.[col.name] || [];
                      
                      return (
                        <TableRow key={col.name}>
                          <TableCell className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">{col.name}</TableCell>
                          <TableCell className="font-mono text-muted-foreground">{col.type}</TableCell>
                          <TableCell className="text-muted-foreground">{colDesc}</TableCell>
                          <TableCell>
                            {sampleVals.length > 0 ? (
                              <div className="flex flex-wrap gap-1">
                                {sampleVals.map((val: string, i: number) => (
                                  <Badge key={i} variant="secondary" className="text-[10px] py-0 px-1 font-mono font-normal">
                                    {val}
                                  </Badge>
                                ))}
                              </div>
                            ) : (
                              <span className="text-muted-foreground/35 italic">No samples profile</span>
                            )}
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>

            {/* Foreign Key Relationships */}
            {selectedTableRelations.length > 0 && (
              <Card className="border border-border shadow-none">
                <CardHeader className="py-4 border-b border-border bg-muted/20">
                  <CardTitle className="text-sm font-semibold flex items-center gap-1.5">
                    <LinkIcon className="h-4 w-4 text-indigo-500" />
                    <span>Relationships / Foreign Key Joins</span>
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-4 space-y-3 font-mono text-xs">
                  {selectedTableRelations.map((rel: any, idx: number) => (
                    <div key={idx} className="flex items-center gap-2 text-foreground bg-muted/40 p-2.5 rounded-lg border border-border">
                      <span className="font-semibold text-indigo-600 dark:text-indigo-400">{rel.from_columns.join(", ")}</span>
                      <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" />
                      <span className="font-semibold text-emerald-600 dark:text-emerald-400">{rel.to_table}({rel.to_columns.join(", ")})</span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-muted-foreground bg-muted/5 rounded-lg border border-dashed border-border select-none">
            <TableIcon className="h-10 w-10 text-muted-foreground/50 mb-3 stroke-[1.5]" />
            <h3 className="text-sm font-semibold tracking-tight text-foreground">Select a Table</h3>
            <p className="text-xs text-muted-foreground max-w-sm mt-1">
              Select a table from the sidebar explorer to examine its semantic descriptions, sample profiles, and foreign key relations.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
