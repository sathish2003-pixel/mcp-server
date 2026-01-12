import type { ChatRequest, ChatResponse, Message, Session, ToolDefinition, StreamChunk } from '../types';

// Use VITE_API_URL in production, relative path for local development
const API_BASE_URL = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api`
  : '/api';

class ApiService {
  private userId: string;

  constructor() {
    this.userId = this.getOrCreateUserId();
  }

  private getOrCreateUserId(): string {
    let userId = localStorage.getItem('userId');
    if (!userId) {
      userId = crypto.randomUUID();
      localStorage.setItem('userId', userId);
    }
    return userId;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      'X-User-ID': this.userId,
      ...options.headers,
    };

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(error.detail || `HTTP error ${response.status}`);
    }

    return response.json();
  }

  // Health check
  async healthCheck(): Promise<{ status: string; mcp_connected: boolean }> {
    return this.request('/health');
  }

  // Chat endpoints
  async sendMessage(request: ChatRequest & { model?: string }): Promise<ChatResponse> {
    return this.request('/chat/message', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async *sendMessageStream(request: ChatRequest & { model?: string }): AsyncGenerator<StreamChunk> {
    const url = `${API_BASE_URL}/chat/message/stream`;
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-User-ID': this.userId,
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`HTTP error ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error('No response body');

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            yield data;
          } catch {
            // Skip invalid JSON
          }
        }
      }
    }
  }

  async getChatHistory(sessionId: string): Promise<Message[]> {
    return this.request(`/chat/history/${sessionId}`);
  }

  async clearChatHistory(sessionId: string): Promise<void> {
    await this.request(`/chat/clear/${sessionId}`, { method: 'POST' });
  }

  // Session endpoints
  async createSession(): Promise<Session> {
    return this.request('/chat/session/new', { method: 'POST' });
  }

  async getSessions(): Promise<Session[]> {
    return this.request('/chat/sessions');
  }

  async getSession(sessionId: string): Promise<Session> {
    return this.request(`/chat/session/${sessionId}`);
  }

  async closeSession(sessionId: string): Promise<void> {
    await this.request(`/chat/session/${sessionId}`, { method: 'DELETE' });
  }

  // Tools endpoint
  async getTools(): Promise<ToolDefinition[]> {
    return this.request('/tools');
  }

  // Screenshot URL
  getScreenshotUrl(screenshotId: string): string {
    return `${API_BASE_URL}/screenshots/${screenshotId}`;
  }

  // WebSocket URL
  getWebSocketUrl(): string {
    if (import.meta.env.VITE_API_URL) {
      // Production: use backend URL
      const backendUrl = new URL(import.meta.env.VITE_API_URL);
      const protocol = backendUrl.protocol === 'https:' ? 'wss:' : 'ws:';
      return `${protocol}//${backendUrl.host}/api/ws/${this.userId}`;
    }
    // Local: use current host (nginx proxy)
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/api/ws/${this.userId}`;
  }

  // MCP Server management
  async getMCPServers(): Promise<any> {
    return this.request('/mcp/servers');
  }

  async enableMCPServer(serverId: string): Promise<{ status: string; server_id: string }> {
    return this.request(`/mcp/servers/${serverId}/enable`, { method: 'POST' });
  }

  async disableMCPServer(serverId: string): Promise<{ status: string; server_id: string }> {
    return this.request(`/mcp/servers/${serverId}/disable`, { method: 'POST' });
  }

  getUserId(): string {
    return this.userId;
  }
}

export const api = new ApiService();
