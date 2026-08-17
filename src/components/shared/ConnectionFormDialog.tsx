"use client";

import React, { useEffect, useState } from "react";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { connectionFormSchema, ConnectionFormValues } from "@/lib/validators/connectionSchema";
import { useCreateConnection, useUpdateConnection } from "@/features/connections/hooks/useConnections";
import { ConnectionResponse } from "@/lib/types";
import { Loader2 } from "lucide-react";

interface ConnectionFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  connectionToEdit?: ConnectionResponse | null;
}

export function ConnectionFormDialog({
  open,
  onOpenChange,
  connectionToEdit,
}: ConnectionFormDialogProps) {
  const [activeTab, setActiveTab] = useState<"direct" | "indirect">("direct");
  const createMutation = useCreateConnection();
  const updateMutation = useUpdateConnection(connectionToEdit?.id || "");

  const isEditing = !!connectionToEdit;

  const {
    register,
    handleSubmit,
    control,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm<ConnectionFormValues>({
    resolver: zodResolver(connectionFormSchema) as any,
    defaultValues: {
      name: "",
      type: "direct",
      host: "",
      port: 5432,
      db_name: "",
      username: "",
      password: "",
      callback_url: "",
      auth_token: "",
      llm: {
        provider: "openai",
        model: "gpt-4o-mini",
        api_key: "",
      },
    },
  });

  // Watch type field to sync tabs
  const typeValue = watch("type");

  useEffect(() => {
    if (connectionToEdit) {
      setActiveTab(connectionToEdit.type);
      reset({
        name: connectionToEdit.name,
        type: connectionToEdit.type,
        host: connectionToEdit.host || "",
        port: connectionToEdit.port || 5432,
        db_name: connectionToEdit.db_name || "",
        username: connectionToEdit.username || "",
        password: "",
        callback_url: connectionToEdit.callback_url || "",
        auth_token: "",
        llm: {
          provider: connectionToEdit.llm_provider || "openai",
          model: "gpt-4o-mini",
          api_key: "",
        },
      });
    } else {
      reset({
        name: "",
        type: activeTab,
        host: "",
        port: 5432,
        db_name: "",
        username: "",
        password: "",
        callback_url: "",
        auth_token: "",
        llm: {
          provider: "openai",
          model: "gpt-4o-mini",
          api_key: "",
        },
      });
    }
  }, [connectionToEdit, activeTab, reset, open]);

  const onSubmit = async (values: ConnectionFormValues) => {
    try {
      const payload: any = {
        name: values.name,
        type: values.type,
      };

      if (values.llm && values.llm.model) {
        payload.llm = {
          provider: values.llm.provider,
          model: values.llm.model,
          api_key: values.llm.api_key || null,
        };
      }

      if (values.type === "direct") {
        payload.host = values.host;
        payload.port = values.port;
        payload.db_name = values.db_name;
        payload.username = values.username;
        if (values.password) {
          payload.password = values.password;
        }
      } else {
        payload.callback_url = values.callback_url;
        if (values.auth_token) {
          payload.auth_token = values.auth_token;
        }
      }

      if (isEditing) {
        // Strip empty fields for patching
        const patchPayload: any = {};
        if (payload.name) patchPayload.name = payload.name;
        if (payload.llm) patchPayload.llm = payload.llm;
        
        if (payload.type === "direct") {
          if (payload.host) patchPayload.host = payload.host;
          if (payload.port) patchPayload.port = payload.port;
          if (payload.db_name) patchPayload.db_name = payload.db_name;
          if (payload.username) patchPayload.username = payload.username;
          if (payload.password) patchPayload.password = payload.password;
        } else {
          if (payload.callback_url) patchPayload.callback_url = payload.callback_url;
          if (payload.auth_token) patchPayload.auth_token = payload.auth_token;
        }

        await updateMutation.mutateAsync(patchPayload);
      } else {
        await createMutation.mutateAsync(payload);
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error("Connection submit error:", error);
    }
  };

  const handleTabChange = (val: string) => {
    const type = val as "direct" | "indirect";
    setActiveTab(type);
    setValue("type", type);
  };

  const loading = createMutation.isPending || updateMutation.isPending;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{isEditing ? "Edit Connection" : "Add Connection"}</DialogTitle>
          <DialogDescription>
            {isEditing
              ? "Modify your connection details below."
              : "Register a new database connection or webhook callback."}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4 pt-2">
          <div className="space-y-2">
            <Label htmlFor="name">Connection Name</Label>
            <Input
              id="name"
              placeholder="e.g. Production Analytics"
              disabled={loading}
              {...register("name")}
            />
            {errors.name && (
              <p className="text-xs text-destructive">{errors.name.message}</p>
            )}
          </div>

          <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full">
            {!isEditing && (
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="direct">Direct (Postgres)</TabsTrigger>
                <TabsTrigger value="indirect">Indirect (Callback)</TabsTrigger>
              </TabsList>
            )}

            <TabsContent value="direct" className="space-y-4 pt-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="host">Host</Label>
                  <Input
                    id="host"
                    placeholder="localhost"
                    disabled={loading}
                    {...register("host")}
                  />
                  {errors.host && (
                    <p className="text-xs text-destructive">{errors.host.message}</p>
                  )}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="port">Port</Label>
                  <Input
                    id="port"
                    type="number"
                    placeholder="5432"
                    disabled={loading}
                    {...register("port")}
                  />
                  {errors.port && (
                    <p className="text-xs text-destructive">{errors.port.message}</p>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="db_name">Database Name</Label>
                <Input
                  id="db_name"
                  placeholder="analytics_db"
                  disabled={loading}
                  {...register("db_name")}
                />
                {errors.db_name && (
                  <p className="text-xs text-destructive">{errors.db_name.message}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="username">Username</Label>
                  <Input
                    id="username"
                    placeholder="postgres"
                    disabled={loading}
                    {...register("username")}
                  />
                  {errors.username && (
                    <p className="text-xs text-destructive">{errors.username.message}</p>
                  )}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="password">Password</Label>
                  <Input
                    id="password"
                    type="password"
                    placeholder={isEditing ? "••••••••" : ""}
                    disabled={loading}
                    {...register("password")}
                  />
                  {errors.password && (
                    <p className="text-xs text-destructive">{errors.password.message}</p>
                  )}
                </div>
              </div>
            </TabsContent>

            <TabsContent value="indirect" className="space-y-4 pt-4">
              <div className="space-y-2">
                <Label htmlFor="callback_url">Callback Webhook URL</Label>
                <Input
                  id="callback_url"
                  placeholder="https://api.mycompany.com/nlsql/callback"
                  disabled={loading}
                  {...register("callback_url")}
                />
                {errors.callback_url && (
                  <p className="text-xs text-destructive">{errors.callback_url.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="auth_token">Authorization Token (Optional)</Label>
                <Input
                  id="auth_token"
                  type="password"
                  placeholder={isEditing ? "••••••••" : ""}
                  disabled={loading}
                  {...register("auth_token")}
                />
              </div>
            </TabsContent>
          </Tabs>

          <Separator className="my-4" />

          {/* LLM Section */}
          <div className="space-y-4">
            <h4 className="text-sm font-medium tracking-tight">Agent LLM Config</h4>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>LLM Provider</Label>
                <Controller
                  name="llm.provider"
                  control={control}
                  render={({ field }) => (
                    <Select
                      disabled={loading}
                      onValueChange={field.onChange}
                      value={field.value || "openai"}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select LLM Provider" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="openai">OpenAI</SelectItem>
                        <SelectItem value="gemini">Gemini</SelectItem>
                        <SelectItem value="anthropic">Anthropic</SelectItem>
                        <SelectItem value="groq">Groq</SelectItem>
                        <SelectItem value="openrouter">OpenRouter</SelectItem>
                        <SelectItem value="lmstudio">LM Studio</SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="llm_model">Model Name</Label>
                <Input
                  id="llm_model"
                  placeholder="gpt-4o-mini"
                  disabled={loading}
                  {...register("llm.model")}
                />
                {errors.llm?.model && (
                  <p className="text-xs text-destructive">{errors.llm.model.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="llm_api_key">API Key (Optional / Environment default)</Label>
              <Input
                id="llm_api_key"
                type="password"
                placeholder={connectionToEdit?.has_llm_api_key ? "••••••••" : "sk-..."}
                disabled={loading}
                {...register("llm.api_key")}
              />
            </div>
          </div>

          <DialogFooter className="pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={loading}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={loading} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {isEditing ? "Save Changes" : "Create Connection"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
