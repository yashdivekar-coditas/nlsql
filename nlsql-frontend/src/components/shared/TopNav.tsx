"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useParams } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { ThemeToggle } from "./ThemeToggle";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Database, LogOut, MessageSquare, Table, User } from "lucide-react";

export function TopNav() {
  const { logout } = useAuth();
  const pathname = usePathname();
  const params = useParams();
  
  const connectionId = params?.connectionId as string | undefined;

  const isActive = (path: string) => {
    return pathname.startsWith(path);
  };

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="flex h-14 items-center justify-between px-6">
        <div className="flex items-center gap-6">
          <Link href="/connections" className="flex items-center space-x-2">
            <Database className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <span className="font-semibold tracking-tight text-foreground">Analytics Copilot</span>
          </Link>
          
          <nav className="flex items-center space-x-4 lg:space-x-6 text-sm font-medium">
            <Link
              href="/connections"
              className={`transition-colors hover:text-indigo-600 dark:hover:text-indigo-400 ${
                pathname === "/connections" ? "text-indigo-600 dark:text-indigo-400 font-semibold" : "text-muted-foreground"
              }`}
            >
              Connections
            </Link>

            {connectionId && (
              <>
                <Link
                  href={`/chat/${connectionId}`}
                  className={`flex items-center gap-1.5 transition-colors hover:text-indigo-600 dark:hover:text-indigo-400 ${
                    pathname.startsWith(`/chat/${connectionId}`) ? "text-indigo-600 dark:text-indigo-400 font-semibold" : "text-muted-foreground"
                  }`}
                >
                  <MessageSquare className="h-4 w-4" />
                  Chat
                </Link>
                <Link
                  href={`/schema/${connectionId}`}
                  className={`flex items-center gap-1.5 transition-colors hover:text-indigo-600 dark:hover:text-indigo-400 ${
                    pathname.startsWith(`/schema/${connectionId}`) ? "text-indigo-600 dark:text-indigo-400 font-semibold" : "text-muted-foreground"
                  }`}
                >
                  <Table className="h-4 w-4" />
                  Schema Browser
                </Link>
              </>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-4">
          <ThemeToggle />
          
          <DropdownMenu>
            <DropdownMenuTrigger
              render={
                <button className="relative h-8 w-8 rounded-full flex items-center justify-center outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer" />
              }
            >
              <Avatar className="h-8 w-8">
                <AvatarFallback className="bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">
                  AC
                </AvatarFallback>
              </Avatar>
            </DropdownMenuTrigger>
            <DropdownMenuContent className="w-56" align="end">
              <div className="font-normal px-2.5 py-2">
                <div className="flex flex-col space-y-1">
                  <p className="text-sm font-medium leading-none">User Session</p>
                  <p className="text-xs leading-none text-muted-foreground">
                    Connected to Analytics Backend
                  </p>
                </div>
              </div>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={logout} className="text-destructive focus:text-destructive cursor-pointer">
                <LogOut className="mr-2 h-4 w-4" />
                <span>Log out</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  );
}
