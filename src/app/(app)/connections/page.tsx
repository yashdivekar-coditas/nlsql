"use client";

import React, { useState, useEffect } from "react";
import { useConnections } from "@/features/connections/hooks/useConnections";
import { ConnectionCard } from "@/components/shared/ConnectionCard";
import { ConnectionFormDialog } from "@/components/shared/ConnectionFormDialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { ConnectionResponse } from "@/lib/types";
import { Database, Plus, Search, HelpCircle } from "lucide-react";
import { useDebounce } from "@/hooks/useDebounce";

export default function ConnectionsPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const debouncedSearch = useDebounce(searchTerm, 300);
  const [typeFilter, setTypeFilter] = useState<"all" | "direct" | "indirect">("all");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [connectionToEdit, setConnectionToEdit] = useState<ConnectionResponse | null>(null);

  // Fetch connections with filters
  const { data: connections = [], isLoading, error } = useConnections({
    name_ilike: debouncedSearch || undefined,
    type_eq: typeFilter === "all" ? undefined : typeFilter,
  });

  const handleEdit = (conn: ConnectionResponse) => {
    setConnectionToEdit(conn);
    setDialogOpen(true);
  };

  const handleCreate = () => {
    setConnectionToEdit(null);
    setDialogOpen(true);
  };

  return (
    <div className="flex-1 flex flex-col px-4 md:px-8 py-8 md:py-12 space-y-8 max-w-7xl w-full mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-6">
        <div className="space-y-1.5">
          <h1 className="text-3xl md:text-4xl font-black tracking-tight text-foreground bg-gradient-to-r from-foreground to-foreground/80 bg-clip-text">
            Database Connections
          </h1>
          <p className="text-muted-foreground text-sm md:text-base max-w-2xl leading-relaxed">
            Configure direct database access routes or connect callback webhook targets to begin querying schema structures.
          </p>
        </div>
        <Button onClick={handleCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white font-semibold shadow-md hover:shadow-indigo-500/20 hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center gap-2 h-10 px-4 self-start sm:self-center cursor-pointer rounded-lg">
          <Plus className="h-4.5 w-4.5" />
          <span>New Connection</span>
        </Button>
      </div>

      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-4 bg-muted/30 dark:bg-zinc-950/20 border border-border/60 p-4 rounded-xl shadow-xs">
        <div className="relative flex-1 sm:max-w-xs">
          <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search connections..."
            className="pl-9 h-10 bg-background/50 border-border/80 focus-visible:ring-indigo-500/20 focus-visible:border-indigo-500 rounded-lg"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div className="w-full sm:w-[200px]">
          <Select
            value={typeFilter}
            onValueChange={(val: any) => setTypeFilter(val)}
          >
            <SelectTrigger className="h-10 bg-background/50 border-border/80 focus-visible:ring-indigo-500/20 focus-visible:border-indigo-500 rounded-lg">
              <SelectValue placeholder="All types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all" className="cursor-pointer">All Types</SelectItem>
              <SelectItem value="direct" className="cursor-pointer">Direct (Postgres)</SelectItem>
              <SelectItem value="indirect" className="cursor-pointer">Indirect (Callback)</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
          {[1, 2, 3].map((i) => (
            <div key={i} className="border border-border/80 bg-card/40 p-6 rounded-xl space-y-6 min-h-[220px] flex flex-col justify-between">
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <Skeleton className="h-7 w-[160px] rounded-md" />
                  <Skeleton className="h-5 w-[65px] rounded-full" />
                </div>
                <Skeleton className="h-4.5 w-[220px] rounded-md" />
              </div>
              <div className="flex justify-between items-center pt-4 border-t border-border/40">
                <Skeleton className="h-4 w-[90px] rounded-md" />
                <Skeleton className="h-8 w-[100px] rounded-lg" />
              </div>
            </div>
          ))}
        </div>
      ) : error ? (
        <div className="text-center py-16 text-destructive border border-dashed border-destructive/20 rounded-xl bg-destructive/5 font-medium">
          Failed to load database connections. Please check connection.
        </div>
      ) : connections.length === 0 ? (
        <div className="flex flex-col items-center justify-center border border-dashed border-border rounded-xl py-20 px-6 bg-muted/5 space-y-5 text-center max-w-2xl mx-auto w-full">
          <div className="p-4 bg-muted/40 rounded-full">
            <Database className="h-10 w-10 text-muted-foreground/80 stroke-[1.5]" />
          </div>
          <div className="space-y-2">
            <h3 className="text-xl font-bold tracking-tight">No Connections Found</h3>
            <p className="text-sm text-muted-foreground leading-relaxed max-w-sm">
              Setup your first direct PostgreSQL configuration or callback token webhook to start querying schema databases.
            </p>
          </div>
          <Button onClick={handleCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white font-semibold px-5 h-10 shadow-md hover:shadow-indigo-500/20 active:scale-95 transition-all cursor-pointer rounded-lg">
            Add Connection
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
          {connections.map((conn) => (
            <ConnectionCard
              key={conn.id}
              connection={conn}
              onEdit={handleEdit}
            />
          ))}
        </div>
      )}

      <ConnectionFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        connectionToEdit={connectionToEdit}
      />
    </div>
  );
}
