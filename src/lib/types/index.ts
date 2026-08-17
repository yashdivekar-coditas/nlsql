export type LLMProvider = "openai" | "gemini" | "anthropic" | "groq" | "openrouter" | "lmstudio";

export interface LLMAgentConfig {
  provider: LLMProvider;
  model: string;
  api_key?: string | null;
}

export interface ConnectionCreateDirect {
  name: string;
  type: "direct";
  host: string;
  port: number;
  db_name: string;
  username: string;
  password?: string;
  db_password?: string; // alias
  llm?: LLMAgentConfig | null;
  generator?: LLMAgentConfig | null;
  validator?: LLMAgentConfig | null;
  summarizer?: LLMAgentConfig | null;
}

export interface ConnectionCreateIndirect {
  name: string;
  type: "indirect";
  callback_url: string;
  auth_token?: string | null;
  llm?: LLMAgentConfig | null;
  generator?: LLMAgentConfig | null;
  validator?: LLMAgentConfig | null;
  summarizer?: LLMAgentConfig | null;
}

export type ConnectionCreate = ConnectionCreateDirect | ConnectionCreateIndirect;

export interface ConnectionResponse {
  id: string;
  name: string;
  type: "direct" | "indirect";
  host: string | null;
  port: number | null;
  db_name: string | null;
  username: string | null;
  callback_url: string | null;
  has_password: boolean;

  llm_provider: LLMProvider | null;
  has_llm_api_key: boolean;

  generator_provider: LLMProvider | null;
  generator_model: string | null;
  has_generator_api_key: boolean;

  validator_provider: LLMProvider | null;
  validator_model: string | null;
  has_validator_api_key: boolean;

  summarizer_provider: LLMProvider | null;
  summarizer_model: string | null;
  has_summarizer_api_key: boolean;
}

export interface SessionConfigOverrides {
  generator_model?: string | null;
  validator_model?: string | null;
  summarizer_model?: string | null;
  retry_context_verbosity?: "full" | "summarized" | null;
}

export interface SessionCreate {
  name?: string | null;
  connection_id: string;
  config_overrides?: SessionConfigOverrides | null;
}

export interface SessionUpdate {
  name?: string | null;
  config_overrides?: SessionConfigOverrides | null;
}

export interface SessionResponse {
  id: string;
  name: string | null;
  connection_id: string;
  conversation_history_json: Array<{
    question: string;
    answer_summary: string | null;
  }>;
  config_overrides_json: SessionConfigOverrides | null;
}

export interface QueryJobCreate {
  session_id: string;
  natural_language_question: string;
}

export interface QueryJobResponse {
  id: string;
  session_id: string;
  natural_language_question: string;
  generated_sql: string | null;
  execution_result_json: Record<string, any> | null;
  final_response: string | null;
  status: "pending" | "generating" | "validating" | "executing" | "summarizing" | "completed" | "failed" | "awaiting_approval" | "success" | "rejected";
  retry_count: number;
}

export interface SchemaMetadataResponse {
  id: string;
  connection_id: string;
  status: "ingesting" | "awaiting_verification" | "ready" | "failed";
  tables_json: Record<string, any>;
  enrichment_json: Record<string, any> | null;
  profiling_json: Record<string, any> | null;
  relationship_graph_json: Record<string, any> | null;
  drift_checksum: string;
  error_message: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}
