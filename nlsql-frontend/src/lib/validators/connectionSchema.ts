import { z } from "zod";

export const llmProviderSchema = z.enum([
  "openai",
  "gemini",
  "anthropic",
  "groq",
  "openrouter",
  "lmstudio",
]);

export const llmAgentConfigSchema = z.object({
  provider: llmProviderSchema,
  model: z.string().min(1, "Model name is required"),
  api_key: z.string().nullable().optional(),
});

export const connectionFormSchema = z.object({
  name: z.string().min(1, "Connection name is required"),
  type: z.enum(["direct", "indirect"]),
  host: z.string().optional(),
  port: z.coerce.number().int().positive("Port must be a positive integer").optional().default(5432),
  db_name: z.string().optional(),
  username: z.string().optional(),
  password: z.string().optional(),
  callback_url: z.string().optional(),
  auth_token: z.string().optional().nullable(),
  llm: llmAgentConfigSchema.optional().nullable(),
}).superRefine((data, ctx) => {
  if (data.type === "direct") {
    if (!data.host) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Host is required for direct connection",
        path: ["host"],
      });
    }
    if (!data.db_name) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Database name is required for direct connection",
        path: ["db_name"],
      });
    }
    if (!data.username) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Username is required for direct connection",
        path: ["username"],
      });
    }
  } else {
    if (!data.callback_url) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Callback URL is required for indirect connection",
        path: ["callback_url"],
      });
    } else {
      try {
        new URL(data.callback_url);
      } catch {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: "Must be a valid URL",
          path: ["callback_url"],
        });
      }
    }
  }
});

export type ConnectionFormValues = z.infer<typeof connectionFormSchema>;
