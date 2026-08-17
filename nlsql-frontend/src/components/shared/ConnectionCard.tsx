"use client";

import React from "react";
import Link from "next/link";
import { ConnectionResponse } from "@/lib/types";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useDeleteConnection } from "@/features/connections/hooks/useConnections";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  MoreVertical,
  MessageSquare,
  Edit2,
  Trash2,
  RefreshCw,
  Globe,
  Database,
  CheckCircle,
  AlertCircle,
  HelpCircle,
  Terminal
} from "lucide-react";
import { cn } from "@/lib/utils";

interface ConnectionCardProps {
  connection: ConnectionResponse;
  onEdit: (conn: ConnectionResponse) => void;
}

export function ConnectionCard({ connection, onEdit }: ConnectionCardProps) {
  const deleteMutation = useDeleteConnection();
  const queryClient = useQueryClient();

  // Query schema metadata status for this connection
  const { data: schemaMetadata, isLoading: schemaLoading } = useQuery({
    queryKey: ["schemaMetadata", connection.id],
    queryFn: () => apiClient.schemaMetadata.get(connection.id),
    retry: false,
  });

  const triggerIngestMutation = useMutation({
    mutationFn: () => apiClient.schemaMetadata.ingest(connection.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schemaMetadata", connection.id] });
    },
  });

  const handleDelete = async () => {
    if (confirm(`Are you sure you want to delete "${connection.name}"?`)) {
      try {
        await deleteMutation.mutateAsync(connection.id);
      } catch (err) {
        console.error("Delete connection failed", err);
      }
    }
  };

  const renderSchemaStatus = () => {
    if (schemaLoading) {
      return <Badge variant="secondary" className="animate-pulse py-0.5 px-2 text-xs">Loading Schema...</Badge>;
    }

    if (!schemaMetadata) {
      return (
        <Badge variant="outline" className="text-muted-foreground bg-muted/20 border-muted/50 py-0.5 px-2 text-xs flex items-center gap-1">
          <HelpCircle className="h-3 w-3" /> No Schema
        </Badge>
      );
    }

    switch (schemaMetadata.status) {
      case "ready":
        return (
          <Badge variant="outline" className="text-emerald-600 border-emerald-200 bg-emerald-50/50 dark:bg-emerald-950/20 dark:text-emerald-400 dark:border-emerald-900/50 py-0.5 px-2 text-xs flex items-center gap-1.5 font-medium">
            <CheckCircle className="h-3 w-3" /> Ready
          </Badge>
        );
      case "ingesting":
        return (
          <Badge variant="secondary" className="text-amber-600 border-amber-200 bg-amber-50/50 dark:bg-amber-950/20 dark:text-amber-400 dark:border-amber-900/50 animate-pulse py-0.5 px-2 text-xs flex items-center gap-1.5 font-medium">
            <RefreshCw className="h-3 w-3 animate-spin" /> Ingesting
          </Badge>
        );
      case "awaiting_verification":
        return (
          <Badge variant="outline" className="text-indigo-600 border-indigo-200 bg-indigo-50/50 dark:bg-indigo-950/20 dark:text-indigo-400 dark:border-indigo-900/50 py-0.5 px-2 text-xs flex items-center gap-1.5 font-medium">
            <AlertCircle className="h-3 w-3" /> Verify Schema
          </Badge>
        );
      case "failed":
        return (
          <Badge variant="destructive" className="py-0.5 px-2 text-xs flex items-center gap-1.5 font-medium">
            <AlertCircle className="h-3 w-3" /> Failed
          </Badge>
        );
      default:
        return <Badge variant="outline" className="py-0.5 px-2 text-xs">{schemaMetadata.status}</Badge>;
    }
  };

  return (
    <Card className="group relative border border-border bg-card/65 dark:bg-zinc-950/50 hover:bg-card hover:border-indigo-500/30 dark:hover:border-indigo-500/20 transition-all duration-300 hover:-translate-y-1.5 hover:shadow-xl dark:hover:shadow-indigo-950/10 flex flex-col justify-between min-h-[220px] rounded-xl overflow-hidden">
      {/* Light glow indicator border on top */}
      <div className={cn(
        "absolute top-0 left-0 w-full h-[3px] transition-all duration-300",
        connection.type === "direct" ? "bg-indigo-500/70" : "bg-emerald-500/70"
      )} />

      <CardHeader className="p-6 pb-3 flex flex-row items-start justify-between space-y-0 gap-4">
        <div className="space-y-1.5 flex-1 min-w-0">
          <CardTitle className="text-lg font-bold tracking-tight text-foreground truncate group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors" title={connection.name}>
            {connection.name}
          </CardTitle>
          <CardDescription className="text-sm text-muted-foreground flex items-center gap-1.5 min-w-0">
            {connection.type === "direct" ? (
              <div className="flex items-center gap-1.5 truncate max-w-full">
                <Database className="h-3.5 w-3.5 text-indigo-500 shrink-0" />
                <span className="font-mono text-xs truncate bg-indigo-500/5 dark:bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 px-1.5 py-0.5 rounded">
                  {connection.db_name}@{connection.host}
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-1.5 truncate max-w-full">
                <Globe className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
                <span className="font-mono text-xs truncate bg-emerald-500/5 dark:bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 px-1.5 py-0.5 rounded">
                  {connection.callback_url}
                </span>
              </div>
            )}
          </CardDescription>
        </div>
        
        <div className="flex items-center gap-2 shrink-0">
          <DropdownMenu>
            <DropdownMenuTrigger className="h-8 w-8 flex items-center justify-center rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer transition-colors border border-transparent hover:border-border">
              <MoreVertical className="h-4 w-4" />
              <span className="sr-only">Open menu</span>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
              <DropdownMenuItem onClick={() => onEdit(connection)} className="cursor-pointer">
                <Edit2 className="mr-2 h-4 w-4 text-muted-foreground group-hover:text-foreground" />
                <span>Edit Connection</span>
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => triggerIngestMutation.mutate()} disabled={triggerIngestMutation.isPending} className="cursor-pointer">
                <RefreshCw className={cn("mr-2 h-4 w-4 text-muted-foreground group-hover:text-foreground", triggerIngestMutation.isPending && "animate-spin")} />
                <span>Sync Schema</span>
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleDelete} className="text-destructive focus:text-destructive cursor-pointer">
                <Trash2 className="mr-2 h-4 w-4" />
                <span>Delete Connection</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      <CardContent className="px-6 py-2 text-sm flex-grow">
        <div className="flex items-center justify-between py-2 border-t border-border/40">
          <span className="text-xs font-medium text-muted-foreground">Schema Health:</span>
          {renderSchemaStatus()}
        </div>
      </CardContent>

      <CardFooter className="p-6 pt-3 border-t border-border/45 bg-muted/15 dark:bg-zinc-950/20 flex justify-between gap-3">
        <span className="text-[10px] text-muted-foreground/80 uppercase tracking-widest font-bold self-center">
          {connection.type} connection
        </span>
        <div className="flex gap-2">
          {schemaMetadata && schemaMetadata.status === "ready" && (
            <Link
              href={`/schema/${connection.id}`}
              className={cn(
                buttonVariants({ variant: "ghost", size: "sm" }),
                "h-8 text-xs font-medium flex items-center gap-1 hover:bg-indigo-500/5 dark:hover:bg-indigo-500/10 text-muted-foreground hover:text-indigo-600 dark:hover:text-indigo-400"
              )}
            >
              <Terminal className="h-3.5 w-3.5" />
              <span>Tables</span>
            </Link>
          )}
          <Link
            href={`/chat/${connection.id}`}
            className={cn(
              buttonVariants({ variant: "outline", size: "sm" }),
              "h-8 text-xs font-semibold flex items-center gap-1.5 border-indigo-500/20 hover:border-indigo-500 bg-transparent text-indigo-600 dark:text-indigo-400 hover:bg-indigo-600 hover:text-white dark:hover:bg-indigo-500 dark:hover:text-zinc-950 shadow-sm transition-all duration-300"
            )}
          >
            <MessageSquare className="h-3.5 w-3.5" />
            <span>Open Chat</span>
          </Link>
        </div>
      </CardFooter>
    </Card>
  );
}
