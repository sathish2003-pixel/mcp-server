# Browser AI - Architecture & Implementation Guide

## Table of Contents
1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Component Details](#component-details)
4. [Data Flow](#data-flow)
5. [Checker Agent System](#checker-agent-system)
6. [MCP Integration](#mcp-integration)
7. [Frontend-Backend Communication](#frontend-backend-communication)

---

## Overview

**Browser AI** is an intelligent browser automation system that combines:
- **Claude AI (Anthropic)** for natural language understanding and decision-making
- **Playwright MCP Server** for browser automation
- **Multi-Provider AI Support** (Claude, OpenAI, Gemini)
- **Guided Agent System** for complex task execution with verification
- **Real-time streaming** for user feedback

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           USER INTERFACE                             │
│                      (React + TypeScript)                            │
└───────────┬─────────────────────────────────────────────┬───────────┘
            │                                              │
            │ HTTP/WebSocket                              │ SSE Stream
            │ (Port 3000)                                 │
            ▼                                              ▼
┌───────────────────────────────────────────────────────────────────────┐
│                         FASTAPI BACKEND                                │
│                      (Python + Uvicorn)                                │
│                         (Port 8000)                                    │
│                                                                        │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                     CHAT HANDLER                              │   │
│  │  - Manages user sessions                                      │   │
│  │  - Routes requests to appropriate handler                     │   │
│  │  - Streams responses (SSE)                                    │   │
│  └────────────┬────────────────────────────────┬─────────────────┘   │
│               │                                 │                      │
│               ▼                                 ▼                      │
│  ┌────────────────────┐          ┌────────────────────────┐          │
│  │   REGULAR AI       │          │   GUIDED AGENT         │          │
│  │   AGENT            │          │   (Complex Tasks)      │          │
│  │                    │          │                         │          │
│  │ • Simple queries   │          │ • Intent Analyzer      │          │
│  │ • Basic automation │          │ • Step-by-step exec   │          │
│  │ • Conversational   │          │ • Verification system  │          │
│  └────────┬───────────┘          └────────┬───────────────┘          │
│           │                                │                           │
│           │                                │                           │
│           └────────────┬───────────────────┘                           │
│                        │                                               │
│                        ▼                                               │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │               MCP CLIENT SERVICE                              │   │
│  │  - Manages multiple MCP servers                               │   │
│  │  - Tool execution & routing                                   │   │
│  │  - Auto-snapshot before interactions                          │   │
│  └────────────┬──────────────────────────────────────────────────┘   │
│               │                                                        │
└───────────────┼────────────────────────────────────────────────────────┘
                │
                │ MCP Protocol (stdio)
                │
    ┌───────────┴────────────┬────────────────────┬──────────────────┐
    │                        │                    │                  │
    ▼                        ▼                    ▼                  ▼
┌────────────┐      ┌────────────────┐   ┌──────────────┐  ┌─────────────┐
│ Playwright │      │   Filesystem   │   │    GitHub    │  │   Other     │
│ MCP Server │      │   MCP Server   │   │  MCP Server  │  │ MCP Servers │
│            │      │                │   │              │  │             │
│ • navigate │      │ • read files   │   │ • repos      │  │             │
│ • click    │      │ • write files  │   │ • issues     │  │             │
│ • type     │      │ • list dirs    │   │ • PRs        │  │             │
│ • snapshot │      │                │   │              │  │             │
└────┬───────┘      └────────────────┘   └──────────────┘  └─────────────┘
     │
     ▼
┌─────────────────┐
│  Browser        │
│  (Chromium)     │
│                 │
│  • Web pages    │
│  • Forms        │
│  • Applications │
└─────────────────┘
```

---

## Component Details

### 1. Frontend (React + TypeScript)

**Location:** `frontend/src/`

**Key Components:**

- **`App.tsx`**: Main application component
  - Manages WebSocket connection
  - Handles SSE streaming
  - Coordinates chat interface

- **`ChatInterface.tsx`**: Chat UI
  - Message rendering
  - User input handling
  - Streaming message display
  - Screenshot gallery

- **`ModelSelector.tsx`**: AI Provider selection
  - Claude (Sonnet, Opus, Haiku)
  - OpenAI (GPT-4, GPT-3.5)
  - Google Gemini

- **`ServerManager.tsx`**: MCP Server management
  - Enable/disable servers
  - View server status
  - Tool counts

**Data Flow:**
```
User Input → ChatInterface → POST /api/chat/stream
                                      ↓
                              SSE Events Stream Back
                                      ↓
                           ChatInterface Updates UI
```

---

### 2. Backend (FastAPI + Python)

**Location:** `backend/app/`

#### **2.1 API Layer** (`app/api/`)

**`chat.py`**: Chat endpoints
- `POST /chat`: Non-streaming chat
- `POST /chat/stream`: Server-Sent Events streaming
- `DELETE /chat/clear`: Clear chat history

**`session.py`**: Session management
- `GET /sessions`: List sessions
- `POST /sessions`: Create session
- `GET /sessions/{id}`: Get session details

**`health.py`**: Health checks
- `GET /health`: API health status
- `GET /health/mcp`: MCP servers status

#### **2.2 Handlers** (`app/handlers/`)

**`chat_handler.py`**: Core chat processing
```python
async def process_message() -> AsyncGenerator:
    1. Get/create session
    2. Add user message to DB
    3. Route to appropriate agent (regular vs guided)
    4. Stream responses
    5. Save screenshots
    6. Add assistant message to DB
```

#### **2.3 Services** (`app/services/`)

**`ai_agent.py`**: Main AI orchestrator
- Maintains conversation history
- Routes to guided agent for complex tasks
- Manages agentic loops (tool calling)
- Token tracking

**Key Method:**
```python
async def process_message():
    # Check if guided execution needed
    if requires_guided:
        yield from guided_agent.execute_guided_task()
    else:
        # Regular agentic loop
        while has_tools_to_execute:
            response = await ai_provider.create_message()
            execute_tools()
            continue_loop()
```

**`intent_analyzer.py`**: 🆕 Intent Analysis
- Analyzes user requests
- Creates detailed execution plans
- Defines success criteria
- Identifies verification points

**`guided_agent.py`**: 🆕 Step-by-Step Execution
- Executes tasks with verification
- Follows structured plans
- Retries failed steps
- Ensures task completion

**`mcp_client.py`**: MCP Server Management
- Connects to multiple MCP servers
- Routes tool calls to correct server
- Auto-snapshot before interactions
- Tool result caching

**`ai_provider.py`**: Multi-Provider Support
- Claude (Anthropic)
- OpenAI
- Google Gemini
- Unified interface

**`token_tracker.py`**: Usage Tracking
- Tracks tokens per session
- Per-model tracking
- Cost estimation

**`session_manager.py`**: Session Management
- MongoDB operations
- Message persistence
- Session state management

#### **2.4 Models** (`app/models/`)

**`session.py`**: Session data models
```python
class Session:
    id: str
    user_id: str
    created_at: datetime
    current_url: Optional[str]
    page_title: Optional[str]
    messages: List[SessionMessage]
```

**`message.py`**: Message models
```python
class ChatRequest:
    message: str
    session_id: Optional[str]
    model: str = "claude-sonnet-4-20250514"

class ChatResponse:
    message: SessionMessage
    session_id: str
    screenshots: List[str]
```

---

## Data Flow

### Simple Query Flow
```
1. User: "What's on this page?"
   ↓
2. Frontend → POST /api/chat/stream
   ↓
3. ChatHandler.process_message()
   ↓
4. AIAgent.process_message() [Regular Mode]
   ↓
5. Check keywords → Not complex task
   ↓
6. Call AI Provider with tools
   ↓
7. AI responds with tool_use (browser_snapshot)
   ↓
8. MCPClient.call_tool("browser_snapshot")
   ↓
9. Playwright MCP Server captures page
   ↓
10. Tool result returned to AI
    ↓
11. AI generates text response
    ↓
12. Stream response to frontend
    ↓
13. User sees analysis
```

### Complex Task Flow (e.g., "place an order for laptop")
```
1. User: "place an order for laptop"
   ↓
2. Frontend → POST /api/chat/stream
   ↓
3. ChatHandler.process_message()
   ↓
4. AIAgent.process_message() detects "order" keyword
   ↓
5. Route to GuidedAgent.execute_guided_task()
   ↓
6. 🧠 IntentAnalyzer.analyze_intent()
   │  - Calls Claude to analyze request
   │  - Returns structured plan with 6 steps
   │  - Defines success criteria
   ↓
7. GuidedAgent executes step-by-step:

   Step 1: Navigate to Products
   ├─ AI calls browser_click to go to products
   ├─ Verify URL contains "product"
   └─ ✓ Verification passed

   Step 2: Search for laptop
   ├─ AI calls browser_snapshot
   ├─ AI searches for laptop in page
   └─ ✓ Laptop products found

   Step 3: Select laptop
   ├─ AI clicks on laptop product
   ├─ Verify product details shown
   └─ ✓ Product selected

   Step 4: Fill order details
   ├─ AI fills quantity
   ├─ AI fills any required fields
   └─ ✓ Form completed

   Step 5: Submit order
   ├─ AI clicks "Submit Order" button
   ├─ Verify success message or redirect
   └─ ✓ Order submitted

   Step 6: Verify order created
   ├─ AI navigates to orders list
   ├─ AI checks for new order
   └─ ✓ Order appears in list
   ↓
8. All steps complete → Success response
   ↓
9. Stream to frontend: "✅ Order placed successfully!"
```

---

## Checker Agent System (NEW)

### Purpose
Prevent incomplete task execution by:
1. Understanding user intent deeply
2. Creating verifiable execution plans
3. Ensuring each step completes before proceeding
4. Validating final outcome

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│              CHECKER AGENT SYSTEM                        │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │         1. INTENT ANALYZER                     │    │
│  │                                                 │    │
│  │  Input: User message                           │    │
│  │  Output: Structured plan                       │    │
│  │                                                 │    │
│  │  • Primary goal identification                 │    │
│  │  • Success criteria definition                 │    │
│  │  • Step breakdown with verification           │    │
│  │  • Edge case consideration                     │    │
│  └───────────────┬────────────────────────────────┘    │
│                  │                                       │
│                  ▼                                       │
│  ┌────────────────────────────────────────────────┐    │
│  │         2. GUIDED AGENT                        │    │
│  │                                                 │    │
│  │  For each step in plan:                        │    │
│  │    ├─ Execute tools                            │    │
│  │    ├─ Check verification criteria              │    │
│  │    ├─ If failed: Retry (max 3 times)          │    │
│  │    └─ If passed: Move to next step            │    │
│  │                                                 │    │
│  │  • Step-by-step execution                      │    │
│  │  • Automatic verification                      │    │
│  │  • Retry logic                                 │    │
│  │  • Progress tracking                           │    │
│  └────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

### When It Triggers

The system automatically uses guided execution when it detects these keywords:
- `login`, `order`, `place order`, `buy`, `purchase`, `checkout`
- `submit`, `register`, `sign up`, `book`, `reserve`
- `create account`, `fill form`, `complete`, `finish`

### Example Plan Structure

```json
{
  "primary_goal": "Complete a laptop purchase order",
  "success_criteria": [
    "Laptop product is selected",
    "Order details are filled",
    "Order is submitted successfully",
    "Order appears in order list"
  ],
  "execution_plan": [
    {
      "step": 1,
      "action": "Navigate to Products section",
      "expected_result": "Product listing page displayed",
      "verification": "URL contains 'product' and page shows product list"
    },
    {
      "step": 2,
      "action": "Search for laptop products",
      "expected_result": "Laptop options visible",
      "verification": "Page displays products with 'laptop' in name"
    },
    // ... more steps
  ],
  "task_type": "transactional",
  "requires_verification": true
}
```

---

## MCP Integration

### What is MCP?

**Model Context Protocol** (MCP) is Anthropic's standard for connecting AI models to external tools and data sources.

### How We Use MCP

```
Backend (Python)  ←→  MCP Servers (Node.js)  ←→  Tools/Services

                  stdio communication
```

### Available MCP Servers

1. **Playwright MCP** (`@playwright/mcp`)
   - Browser automation
   - 22 tools: navigate, click, type, snapshot, etc.

2. **Filesystem MCP** (`@modelcontextprotocol/server-filesystem`)
   - File operations
   - Read, write, list files

3. **GitHub MCP** (`@modelcontextprotocol/server-github`)
   - GitHub API operations
   - Repos, issues, PRs

### Configuration

**File:** `backend/mcp_servers.json`

```json
{
  "servers": {
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"],
      "enabled": true
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github@latest"],
      "env": {
        "GITHUB_TOKEN": ""
      },
      "enabled": true
    }
  }
}
```

### Auto-Snapshot Feature

**Problem:** AI tries to interact with elements without knowing their current refs

**Solution:** Automatically take snapshot before interactions

```python
# In mcp_client.py
async def call_tool(name, arguments, session_id):
    # Check if this is an interaction tool
    if name in ['browser_click', 'browser_type', 'browser_fill_form']:
        # Check last snapshot time
        if current_time - last_snapshot_time > 5:
            # Auto-take snapshot
            await self._execute_tool('browser_snapshot', {})

    # Execute the actual tool
    return await self._execute_tool(name, arguments)
```

---

## Frontend-Backend Communication

### SSE (Server-Sent Events) Streaming

**Why SSE?**
- Real-time updates during long-running tasks
- Progress indication
- Tool execution visibility

**Event Types:**

```typescript
type StreamEvent =
  | { type: "message_received", message_id: string }
  | { type: "status", content: string }
  | { type: "text", content: string }
  | { type: "tool_start", tool_name: string, parameters: any }
  | { type: "tool_result", success: boolean, data: any }
  | { type: "screenshot", screenshot_id: string, url: string }
  | { type: "step_start", step: number, total: number }
  | { type: "step_complete", step: number, success: boolean }
  | { type: "complete", content: string }
  | { type: "error", content: string }
  | { type: "done" }
```

### Frontend Processing

```typescript
// Establish SSE connection
const eventSource = new EventSource('/api/chat/stream', {
  method: 'POST',
  body: JSON.stringify(chatRequest)
});

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);

  switch (data.type) {
    case 'text':
      appendToCurrentMessage(data.content);
      break;
    case 'tool_start':
      showToolExecution(data.tool_name);
      break;
    case 'screenshot':
      addScreenshot(data.url);
      break;
    case 'step_start':
      updateProgress(data.step, data.total);
      break;
    case 'complete':
      finalizeMessage(data.content);
      break;
  }
};
```

---

## Database Schema (MongoDB)

### Sessions Collection

```javascript
{
  _id: ObjectId,
  id: "chat-1234",
  user_id: "user-uuid",
  created_at: ISODate,
  updated_at: ISODate,
  current_url: "https://example.com",
  page_title: "Example Page",
  messages: [
    {
      id: "msg-uuid",
      role: "user",
      content: "Navigate to example.com",
      timestamp: ISODate,
      metadata: null
    },
    {
      id: "msg-uuid-2",
      role: "assistant",
      content: "✓ Navigated to example.com",
      timestamp: ISODate,
      metadata: {
        screenshots: ["chat-1234_abc123"]
      }
    }
  ]
}
```

### Token Usage Collection

```javascript
{
  _id: ObjectId,
  session_id: "chat-1234",
  message_id: "msg-uuid",
  timestamp: ISODate,
  model: "claude-sonnet-4-20250514",
  provider: "anthropic",
  role: "assistant",
  input_tokens: 1500,
  output_tokens: 300,
  total_tokens: 1800
}
```

---

## Key Improvements in This Architecture

### 1. **Guided Agent System** 🆕
- Solves incomplete task execution
- Step-by-step verification
- Automatic retries
- Clear success criteria

### 2. **Auto-Snapshot**
- Prevents "ref not found" errors
- Ensures fresh page state before interactions
- Reduces AI confusion

### 3. **Agentic Loops**
- AI continues until task is complete
- No premature stopping
- Multiple tool calls in sequence

### 4. **Multi-Provider Support**
- Flexibility to use different AI models
- Cost optimization
- Provider redundancy

### 5. **Real-time Streaming**
- User sees progress immediately
- Transparency in tool execution
- Better UX for long tasks

---

## Deployment Architecture

```
Production Setup:

┌─────────────────┐
│   Frontend      │  Vercel/Netlify
│   (React SPA)   │  Static hosting
└────────┬────────┘
         │
         │ HTTPS
         │
         ▼
┌─────────────────┐
│   Backend       │  Railway/Render/AWS
│   (FastAPI)     │  Container deployment
└────────┬────────┘
         │
         ├─────────────┐
         │             │
         ▼             ▼
┌──────────────┐  ┌──────────────┐
│   MongoDB    │  │ MCP Servers  │
│   Atlas      │  │ (spawned)    │
└──────────────┘  └──────────────┘
```

---

## Environment Variables

**Backend `.env`:**
```env
# AI Providers
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...

# Database
MONGODB_URI=mongodb+srv://...
MONGODB_DB_NAME=MCP-CHATBOT

# Server
PORT=8000
ENVIRONMENT=production

# GitHub (for MCP)
GITHUB_TOKEN=ghp_...
```

**Frontend `.env`:**
```env
REACT_APP_API_URL=https://api.yourdomain.com
REACT_APP_WS_URL=wss://api.yourdomain.com
```

---

## Performance Considerations

1. **Token Management**
   - Conversation history trimming (keep last 20 messages)
   - Tool result truncation (< 1000 chars)
   - Aggressive history clearing on token limit errors

2. **Caching**
   - Tool schemas cached per server
   - Snapshot caching (5-second window)

3. **Concurrent Execution**
   - Parallel tool execution where possible
   - Multiple MCP servers in parallel

4. **Error Handling**
   - Graceful degradation
   - Retry logic for network errors
   - Clear error messages to user

---

## Security Considerations

1. **API Keys**
   - Never commit to Git
   - Use environment variables
   - Rotate regularly

2. **User Sessions**
   - Session isolation
   - No cross-user data access

3. **Browser Automation**
   - Sandboxed browser instances
   - No persistent login credentials
   - Clear browser data between sessions

4. **Input Validation**
   - Sanitize user inputs
   - Validate URLs before navigation
   - Prevent XSS in rendered content

---

## Troubleshooting Guide

### Issue: "Ref not found in current page snapshot"

**Cause:** AI trying to interact without fresh snapshot

**Solution:** Auto-snapshot feature (already implemented)

### Issue: Task stops midway

**Cause:** AI not continuing in agentic loop

**Solution:** Guided agent with step verification (now implemented)

### Issue: "Token limit exceeded"

**Cause:** Conversation history too long

**Solution:**
- Automatic history trimming
- Clear history endpoint
- Shorter tool result summaries

### Issue: MCP server connection fails

**Check:**
1. `npx` available in PATH
2. Internet connection for package downloads
3. Logs in `backend/logs/`
4. MCP server config in `mcp_servers.json`

---

## Future Enhancements

1. **Visual Verification**
   - AI analyzes screenshots to verify steps
   - Computer vision for element detection

2. **Learning System**
   - Remember common workflows
   - Optimize plans based on success rates

3. **Parallel Step Execution**
   - Execute independent steps concurrently
   - Faster task completion

4. **Advanced Error Recovery**
   - Automatic fallback strategies
   - Context-aware error handling

5. **User Preferences**
   - Custom verification levels
   - Preferred execution strategies

---

## Conclusion

This architecture provides a robust, scalable, and intelligent browser automation system with:

✅ **Intelligent Task Planning** - Intent analyzer understands user goals
✅ **Reliable Execution** - Guided agent ensures task completion
✅ **Real-time Feedback** - SSE streaming for transparency
✅ **Multi-Provider Support** - Flexibility in AI model selection
✅ **Auto-Recovery** - Retry logic and error handling
✅ **Extensible** - Easy to add new MCP servers and capabilities

The Checker Agent System specifically addresses the core issue of incomplete task execution by providing structured, verifiable, step-by-step guidance.
