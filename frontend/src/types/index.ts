export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  metadata?: MessageMetadata;
}

export interface MessageMetadata {
  tool_calls?: string[];
  screenshots?: string[];
  error?: boolean;
  execution_time_ms?: number;
}

export interface Session {
  id: string;
  created_at: string;
  last_activity_at: string;
  current_url?: string;
  page_title?: string;
  status: 'active' | 'inactive' | 'closed';
  message_count: number;
}

export interface ToolCall {
  id: string;
  tool_name: string;
  parameters: Record<string, unknown>;
  status: 'pending' | 'running' | 'completed' | 'failed';
  result?: unknown;
  error?: string;
  execution_time_ms?: number;
}

export interface ToolDefinition {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
}

export interface ChatRequest {
  message: string;
  session_id?: string;
}

export interface ChatResponse {
  message: Message;
  session_id: string;
  screenshots: string[];
}

// WebSocket event types
export type WSEventType =
  | 'message_received'
  | 'typing_indicator'
  | 'status'
  | 'text'
  | 'tool_start'
  | 'tool_result'
  | 'screenshot'
  | 'message'
  | 'error'
  | 'done'
  | 'session_created'
  | 'pong';

export interface WSEvent {
  type: WSEventType;
  [key: string]: unknown;
}

export interface StreamChunk {
  type: string;
  content?: string;
  tool_name?: string;
  parameters?: Record<string, unknown>;
  success?: boolean;
  data?: unknown;
  error?: string;
  execution_time_ms?: number;
  screenshot_id?: string;
  url?: string;
  message?: Message;
  session_id?: string;
}
