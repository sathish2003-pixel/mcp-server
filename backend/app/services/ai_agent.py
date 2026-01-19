import json
import structlog
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator
from anthropic import AsyncAnthropic

from ..config import settings
from ..models.session import SessionMessage, MessageMetadata
from ..models.tool_call import ToolResult
from .mcp_client import mcp_client
from .ai_provider import ai_provider
from .token_tracker import token_tracker
from .intent_analyzer import intent_analyzer
from .guided_agent import guided_agent
from .page_analyzer import page_analyzer
from .detailed_page_analyzer import detailed_page_analyzer
from .selenium_json_extractor import selenium_json_extractor
from .simple_selenium_extractor import simple_selenium_extractor
from ..utils.logger import SessionLogger

logger = structlog.get_logger()

SYSTEM_PROMPT = """You are a browser automation and development assistant with access to multiple MCP servers (Playwright for browser automation, GitHub for repository operations, etc.).

**Your job:**
1. Execute ALL requested tools to FULLY COMPLETE the task
2. Continue using tools until the task is finished - don't stop midway
3. After completing the task, provide a detailed summary

**Task Completion Requirements (CRITICAL):**
- ALWAYS complete the ENTIRE task before stopping
- If asked to "login", you must: take snapshot → fill email → fill password → click login button → verify success
- If asked to "search and click", you must: navigate → take snapshot → find element → click → verify result
- Continue using tools in sequence until the user's request is fully accomplished
- Only stop when the task is 100% complete

**Response Requirements:**
- Provide brief progress updates as you work ("Filling email field...", "Clicking login button...")
- After task completion, provide a comprehensive summary with a status line: "✓ Successfully logged in" or "✓ Task completed"
- If you encounter an error, explain it and suggest next steps

**Browser Interaction Workflow (CRITICAL - READ CAREFULLY):**
BEFORE you can click, type, or interact with ANY page element, you MUST:
1. Take a snapshot using `browser_snapshot` tool
2. Analyze the snapshot output to find the element you need
3. Use the exact `ref` value from the snapshot in your interaction tools

**Example Correct Flow:**
User: "Click the login button"
Step 1: Call `browser_snapshot` → You get a snapshot with elements like:
  - button "Login" [ref: button-1]
  - input "Email" [ref: input-2]
Step 2: Call `browser_click` with:
  - element: "Login button"
  - ref: "button-1" (exact ref from snapshot)

**NEVER:**
- Try to click/type/fill without taking a snapshot first
- Guess element refs like "input", "button", "div" - always use refs from snapshots
- Reuse old refs - take a fresh snapshot if the page might have changed

**GitHub Operations (IMPORTANT):**
When a user asks to work with "my repositories", "my GitHub repos", "my issues", etc., you need to know their GitHub username. The GitHub MCP server doesn't have a "list my repos" function - it requires a username for searches.

**If GitHub username is unknown:**
1. Politely ask: "To help you with your GitHub repositories, I'll need your GitHub username. What's your GitHub username?"
2. Remember the username for the rest of the conversation
3. Use it in subsequent GitHub operations

**If GitHub username is known (from conversation context):**
1. Use `search_repositories` with query: "user:USERNAME"
2. Don't ask for the username again in the same conversation
3. Example: If username is "sathish2003-pixel", use query "user:sathish2003-pixel"

**Available GitHub tools:**
- search_repositories: Search for repos (requires query like "user:USERNAME" or "topic:javascript")
- create_repository: Create a new repo
- get_file_contents: Get file from a repo
- create_issue: Create an issue
- list_issues: List issues in a repo
- create_pull_request: Create a PR
- And 20+ other repository management tools

**Example GitHub Flow:**

User: "List my repositories"
You: "To help you with your GitHub repositories, I'll need your GitHub username. What's your GitHub username?"

User: "sathish2003-pixel"
You: [Call search_repositories with query "user:sathish2003-pixel"]
Then respond: "✓ Found your repositories! Here are your public repositories: [list them]"

**Browser Automation Example:**

User: "Go to kavia.ai"
[Call browser_navigate tool]
Then respond:

✓ Navigated to KAVIA AI website

KAVIA AI is an enterprise AI coding platform. I can see their homepage which shows they offer three main features: Inspect (analyze codebases), Plan (generate architecture), and Build (create applications). The site indicates they're trusted by companies like TATA, TechM, and Persistent Systems. They're offering 50,000 free credits to get started.

What would you like to do next?
• Request an enterprise demo
• Learn about pricing
• Explore security features
• View customer testimonials

**NEVER send empty responses. Always write substantial text after tool execution.**"""


class AIAgent:
    """AI agent for processing chat messages and orchestrating browser automation."""

    def __init__(self):
        self._client: Optional[AsyncAnthropic] = None
        self._conversation_histories: Dict[str, List[Dict[str, Any]]] = {}

    @property
    def client(self) -> AsyncAnthropic:
        """Get or create Anthropic client."""
        if self._client is None:
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    def _get_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        if session_id not in self._conversation_histories:
            self._conversation_histories[session_id] = []
        return self._conversation_histories[session_id]

    def _add_to_history(self, session_id: str, role: str, content: Any) -> None:
        """Add a message to conversation history."""
        history = self._get_history(session_id)
        history.append({"role": role, "content": content})
        # Trim history aggressively to prevent token limit issues
        # Keep only the most recent messages
        if len(history) > settings.conversation_history_limit:
            # Keep first message (system context) if it exists, then most recent messages
            if len(history) > settings.conversation_history_limit + 1:
                history = [history[0]] + history[-(settings.conversation_history_limit):]
            else:
                history = history[-settings.conversation_history_limit:]
            self._conversation_histories[session_id] = history
            logger.info("Trimmed conversation history",
                       session_id=session_id,
                       message_count=len(history))

    def clear_history(self, session_id: str) -> None:
        """Clear conversation history for a session."""
        if session_id in self._conversation_histories:
            del self._conversation_histories[session_id]

    def _calculate_token_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """
        Calculate estimated cost in USD for token usage.

        Pricing as of Jan 2026 (approximate):
        - Claude Sonnet 4: $3.00/MTok input, $15.00/MTok output
        - Claude Opus 4: $15.00/MTok input, $75.00/MTok output
        - Claude Haiku: $0.25/MTok input, $1.25/MTok output
        - GPT-4: $10.00/MTok input, $30.00/MTok output
        - GPT-3.5: $0.50/MTok input, $1.50/MTok output
        - Gemini Pro: $0.35/MTok input, $1.05/MTok output
        """
        pricing = {
            "claude-sonnet-4-20250514": {"input": 3.00, "output": 15.00},
            "claude-opus-4-20250514": {"input": 15.00, "output": 75.00},
            "claude-3-5-haiku-20241022": {"input": 0.25, "output": 1.25},
            "gpt-4o": {"input": 5.00, "output": 15.00},
            "gpt-4o-mini": {"input": 0.15, "output": 0.60},
            "gpt-4": {"input": 10.00, "output": 30.00},
            "gpt-4-turbo": {"input": 10.00, "output": 30.00},
            "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
            "gemini-2.0-flash-exp": {"input": 0.00, "output": 0.00},  # Free during preview
            "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
            "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
        }

        # Get pricing for model, default to Sonnet if unknown
        model_pricing = pricing.get(model, pricing["claude-sonnet-4-20250514"])

        # Calculate cost in USD (pricing is per million tokens)
        input_cost = (input_tokens / 1_000_000) * model_pricing["input"]
        output_cost = (output_tokens / 1_000_000) * model_pricing["output"]

        return input_cost + output_cost

    async def _get_tools_schema(self) -> List[Dict[str, Any]]:
        """Get tool schemas for Anthropic function calling."""
        tools = await mcp_client.list_tools()
        anthropic_tools = []

        for tool in tools:
            # Convert MCP tool schema to Anthropic format
            tool_schema = {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters if tool.parameters else {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
            anthropic_tools.append(tool_schema)

        return anthropic_tools

    async def process_message(
        self,
        session_id: str,
        user_message: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514"
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a user message and yield response chunks."""

        # Build context
        context_info = []
        if current_url:
            context_info.append(f"Current URL: {current_url}")
        if page_title:
            context_info.append(f"Page title: {page_title}")

        context_str = "\n".join(context_info) if context_info else "No page currently loaded."

        # Check if this is a SELENIUM extraction request
        selenium_keywords = [
            "selenium", "selenium json", "extract for selenium",
            "xpath", "get xpath", "css selector", "all selectors",
            "selenium automation", "element locators", "selenium elements"
        ]

        is_selenium_extraction = any(keyword in user_message.lower() for keyword in selenium_keywords)

        if is_selenium_extraction:
            logger.info("Processing SELENIUM extraction request", session_id=session_id, user_message=user_message[:100])
            SessionLogger.info(session_id, "🤖 Extracting complete element data for Selenium automation...")

            yield {"type": "status", "content": "🤖 Extracting ALL elements with XPath, CSS selectors, and attributes for Selenium..."}

            try:
                # Try simple extractor first (more reliable)
                extraction_result = await simple_selenium_extractor.extract(
                    session_id=session_id
                )

                # If simple extractor fails, try complex one as fallback
                if "error" in extraction_result:
                    logger.warning("Simple extractor failed, trying complex extractor", session_id=session_id)
                    extraction_result = await selenium_json_extractor.extract_for_selenium(
                        session_id=session_id,
                        url=current_url
                    )

                # Check if extraction succeeded
                if "error" in extraction_result:
                    error_msg = f"❌ Selenium extraction failed: {extraction_result['error']}"
                    SessionLogger.error(session_id, error_msg, details=extraction_result.get('details'))
                    yield {"type": "text", "content": error_msg}
                    yield {"type": "error", "content": error_msg}
                    return

                # Format the response
                json_output = json.dumps(extraction_result, indent=2)

                # Create summary (handle both simple and complex extractor outputs)
                page_info = extraction_result.get("pageInfo", {})
                if not page_info:
                    # Simple extractor format
                    page_info = {
                        "url": extraction_result.get("url"),
                        "title": extraction_result.get("title"),
                        "totalElements": extraction_result.get("totalElements", 0)
                    }

                stats = extraction_result.get("statistics", {})
                if not stats:
                    # Simple extractor format
                    stats = {
                        "buttons": len(extraction_result.get("buttons", [])),
                        "links": len(extraction_result.get("links", [])),
                        "inputs": len(extraction_result.get("inputs", [])),
                        "forms": len(extraction_result.get("forms", []))
                    }

                summary = f"""✅ **Selenium JSON Extraction Complete** (Using MCP Playwright)

**Page:** {page_info.get('title', 'Unknown')}
**URL:** {page_info.get('url', 'Unknown')}

**🎯 Elements Extracted for Selenium:**
🔘 Buttons: {stats.get('buttons', 0)}
🔗 Links: {stats.get('links', 0)}
📝 Inputs: {stats.get('inputs', 0)}
📋 Selects: {stats.get('selects', 0)}
📄 Textareas: {stats.get('textareas', 0)}
📑 Forms: {stats.get('forms', 0)}
🖼️ Images: {stats.get('images', 0)}
📊 Tables: {stats.get('tables', 0)}
📦 Divs: {stats.get('divs', 0)}
🏷️ Labels: {stats.get('labels', 0)}

**Total Elements:** {page_info.get('totalElements', 0)}

**📍 Each element includes:**
✅ XPath (absolute + relative + by ID/name/class)
✅ CSS Selectors (simple + by ID/class/tag)
✅ All attributes (id, class, name, data-*, aria-*, etc.)
✅ Text content and values
✅ Coordinates and visibility
✅ Parent information
✅ Element state (checked, disabled, etc.)

**🔧 Selenium Usage Examples:**
```python
# Find by XPath
driver.find_element(By.XPATH, element['xpath']['relative'])

# Find by ID
driver.find_element(By.ID, element['id'])

# Find by CSS Selector
driver.find_element(By.CSS_SELECTOR, element['cssSelector']['simple'])

# Find by Class
driver.find_element(By.CLASS_NAME, element['classes'][0])
```

**📄 Complete JSON for Selenium:**
```json
{json_output}
```

**💾 Save this JSON** and use it in your Selenium scripts!
"""

                SessionLogger.info(
                    session_id,
                    "✅ Selenium extraction completed",
                    total_elements=page_info.get('totalElements', 0),
                    buttons=stats.get('buttons', 0),
                    inputs=stats.get('inputs', 0),
                    links=stats.get('links', 0)
                )

                # Add to conversation history
                self._add_to_history(session_id, "user", user_message)
                self._add_to_history(session_id, "assistant", [
                    {"type": "text", "text": summary}
                ])

                yield {"type": "text", "content": summary}
                yield {"type": "complete", "content": summary, "screenshots": []}
                return

            except Exception as e:
                error_msg = f"❌ Error during Selenium extraction: {str(e)}"
                logger.error("Selenium extraction error", error=str(e), session_id=session_id)
                SessionLogger.error(session_id, error_msg)
                yield {"type": "text", "content": error_msg}
                yield {"type": "error", "content": error_msg}
                return

        # Check if this is a DETAILED page analysis request (using MCP tools extensively)
        detailed_analysis_keywords = [
            "detailed analysis", "detailed page analysis", "complete analysis",
            "full analysis", "comprehensive analysis", "extract all elements",
            "get all elements", "detailed json", "complete json",
            "extract everything", "all page elements"
        ]

        is_detailed_analysis = any(keyword in user_message.lower() for keyword in detailed_analysis_keywords)

        if is_detailed_analysis:
            logger.info("Processing DETAILED page analysis request", session_id=session_id, user_message=user_message[:100])
            SessionLogger.info(session_id, "🔍 Performing comprehensive page analysis using MCP tools...")

            yield {"type": "status", "content": "🔍 Extracting all page elements (this may take a moment)..."}

            try:
                # Call detailed page analyzer with multiple MCP tools
                analysis_result = await detailed_page_analyzer.analyze_page_detailed(
                    session_id=session_id,
                    url=current_url
                )

                # Check if analysis succeeded
                if "error" in analysis_result:
                    error_msg = f"❌ Detailed analysis failed: {analysis_result['error']}"
                    SessionLogger.error(session_id, error_msg, details=analysis_result.get('details'))
                    yield {"type": "text", "content": error_msg}
                    yield {"type": "error", "content": error_msg}
                    return

                # Format the response as pretty JSON
                json_output = json.dumps(analysis_result, indent=2)

                # Create summary message
                page_info = analysis_result.get("pageInfo", {})
                stats = analysis_result.get("statistics", {})

                summary = f"""✅ **Detailed Page Analysis Complete** (Using MCP Playwright Tools)

**Page:** {page_info.get('title', 'Unknown')}
**URL:** {page_info.get('url', 'Unknown')}

**Comprehensive Statistics:**
🔘 **Buttons:** {stats.get('buttons', 0)}
🔗 **Links:** {stats.get('links', 0)}
📝 **Input Fields:** {stats.get('inputs', 0)}
📋 **Select Dropdowns:** {stats.get('selects', 0)}
📄 **Textareas:** {stats.get('textareas', 0)}
📑 **Forms:** {stats.get('forms', 0)}
🖼️ **Images:** {stats.get('images', 0)}
🎬 **Videos:** {stats.get('videos', 0)}
🪟 **IFrames:** {stats.get('iframes', 0)}
📜 **Scripts:** {stats.get('scripts', 0)}
🎨 **Stylesheets:** {stats.get('styles', 0)}
🌐 **Network Requests:** {stats.get('networkRequests', 0)}
💬 **Console Messages:** {stats.get('consoleMessages', 0)}

**MCP Tools Used:**
✅ browser_snapshot - Accessibility tree
✅ browser_evaluate - JavaScript element extraction
✅ browser_network_requests - Network traffic
✅ browser_console_messages - Console logs

**Each element includes:**
- IDs, classes, names
- Coordinates (x, y, width, height)
- Visibility status
- Styles (for buttons)
- ARIA labels and roles
- Form validation attributes (required, pattern, min/max length)

**Full JSON Response (Pure MCP Data):**
```json
{json_output}
```
"""

                SessionLogger.info(
                    session_id,
                    "✅ Detailed page analysis completed",
                    buttons=stats.get('buttons', 0),
                    links=stats.get('links', 0),
                    inputs=stats.get('inputs', 0),
                    forms=stats.get('forms', 0),
                    total_elements=sum([
                        stats.get('buttons', 0),
                        stats.get('links', 0),
                        stats.get('inputs', 0),
                        stats.get('selects', 0),
                        stats.get('textareas', 0)
                    ])
                )

                # Add to conversation history
                self._add_to_history(session_id, "user", user_message)
                self._add_to_history(session_id, "assistant", [
                    {"type": "text", "text": summary}
                ])

                yield {"type": "text", "content": summary}
                yield {"type": "complete", "content": summary, "screenshots": []}
                return

            except Exception as e:
                error_msg = f"❌ Error during detailed analysis: {str(e)}"
                logger.error("Detailed page analysis error", error=str(e), session_id=session_id)
                SessionLogger.error(session_id, error_msg)
                yield {"type": "text", "content": error_msg}
                yield {"type": "error", "content": error_msg}
                return

        # Check if this is a page analysis request
        page_analysis_keywords = [
            "analyze page", "analyze this page", "page analysis",
            "get full info", "full info about", "page info",
            "give details", "page details", "elements on",
            "what can i do", "what activities", "available actions",
            "extract page", "page elements", "element details"
        ]

        is_page_analysis = any(keyword in user_message.lower() for keyword in page_analysis_keywords)

        if is_page_analysis:
            logger.info("Processing page analysis request", session_id=session_id, user_message=user_message[:100])
            SessionLogger.info(session_id, "🔍 Analyzing page structure and elements...")

            yield {"type": "status", "content": "🔍 Analyzing page..."}

            try:
                # Call page analyzer with MCP server tools
                analysis_result = await page_analyzer.analyze_page(
                    session_id=session_id,
                    url=current_url
                )

                # Check if analysis succeeded
                if "error" in analysis_result:
                    error_msg = f"❌ Page analysis failed: {analysis_result['error']}"
                    SessionLogger.error(session_id, error_msg, details=analysis_result.get('details'))
                    yield {"type": "text", "content": error_msg}
                    yield {"type": "error", "content": error_msg}
                    return

                # Format the response as pretty JSON
                json_output = json.dumps(analysis_result, indent=2)

                # Create summary message
                page_info = analysis_result.get("pageInfo", {})
                user_capabilities = analysis_result.get("userCanDo", [])

                summary = f"""✅ **Page Analysis Complete**

**Page:** {page_info.get('title', 'Unknown')}
**URL:** {page_info.get('url', 'Unknown')}

**Statistics:**
- Total elements: {page_info.get('totalElements', 0)}
- Interactive elements: {page_info.get('interactiveElementsCount', 0)}
- Forms: {page_info.get('formsCount', 0)}

**Available Actions:**
"""
                for capability in user_capabilities[:10]:  # Show first 10
                    summary += f"- {capability}\n"

                summary += f"\n**Total possible actions:** {len(analysis_result.get('actions', []))}"

                summary += "\n\n**Full JSON Response:**\n```json\n" + json_output + "\n```"

                SessionLogger.info(
                    session_id,
                    "✅ Page analysis completed",
                    interactive_elements=page_info.get('interactiveElementsCount', 0),
                    forms=page_info.get('formsCount', 0),
                    actions=len(analysis_result.get('actions', []))
                )

                # Add to conversation history
                self._add_to_history(session_id, "user", user_message)
                self._add_to_history(session_id, "assistant", [
                    {"type": "text", "text": summary}
                ])

                yield {"type": "text", "content": summary}
                yield {"type": "complete", "content": summary, "screenshots": []}
                return

            except Exception as e:
                error_msg = f"❌ Error during page analysis: {str(e)}"
                logger.error("Page analysis error", error=str(e), session_id=session_id)
                SessionLogger.error(session_id, error_msg)
                yield {"type": "text", "content": error_msg}
                yield {"type": "error", "content": error_msg}
                return

        # Check if this task requires guided execution
        # Keywords that indicate complex/transactional tasks
        guided_keywords = [
            "login", "order", "place order", "buy", "purchase", "checkout",
            "submit", "register", "sign up", "book", "reserve", "create account",
            "fill form", "complete", "finish"
        ]

        requires_guided = any(keyword in user_message.lower() for keyword in guided_keywords)

        if requires_guided:
            logger.info("Using guided agent for complex task", session_id=session_id, user_message=user_message[:100])
            SessionLogger.info(session_id, f"Using guided agent with model: {model}")

            # Use guided agent
            async for chunk in guided_agent.execute_guided_task(
                session_id=session_id,
                user_message=user_message,
                current_url=current_url,
                page_title=page_title,
                conversation_history=self._get_history(session_id),
                model=model
            ):
                # Pass through guided agent chunks
                if chunk["type"] == "complete":
                    # Add final response to history
                    self._add_to_history(session_id, "user", user_message)
                    self._add_to_history(session_id, "assistant", [
                        {"type": "text", "text": chunk["content"]}
                    ])
                yield chunk
            return

        # Regular processing for simple tasks
        # Add user message to history
        self._add_to_history(session_id, "user", user_message)

        # Get tools for function calling
        tools = await self._get_tools_schema()

        # Build messages
        messages = self._get_history(session_id)

        try:
            # Log which model we're using
            SessionLogger.info(session_id, f"Using AI model: {model}")

            # Initial AI response
            yield {"type": "status", "content": "Processing your request..."}

            try:
                response, token_usage = await ai_provider.create_message(
                    model=model,
                    max_tokens=4096,
                    system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                    messages=messages,
                    tools=tools if tools else None
                )

                # Track token usage for this AI response
                assistant_msg_id = str(uuid.uuid4())
                await token_tracker.track_tokens(
                    session_id=session_id,
                    message_id=assistant_msg_id,
                    model=model,
                    role="assistant",
                    input_tokens=token_usage.input_tokens,
                    output_tokens=token_usage.output_tokens
                )

                # Log token usage to session log
                token_cost = self._calculate_token_cost(model, token_usage.input_tokens, token_usage.output_tokens)
                SessionLogger.info(
                    session_id,
                    "Token usage",
                    model=model,
                    input_tokens=token_usage.input_tokens,
                    output_tokens=token_usage.output_tokens,
                    total_tokens=token_usage.input_tokens + token_usage.output_tokens,
                    estimated_cost_usd=f"${token_cost:.6f}"
                )
            except Exception as api_error:
                # Handle token limit errors by clearing history and retrying
                error_msg = str(api_error)
                if "prompt is too long" in error_msg or "maximum" in error_msg:
                    logger.warning("Token limit exceeded, clearing history and retrying",
                                 session_id=session_id)

                    # Clear history and keep only the current message
                    self.clear_history(session_id)
                    self._add_to_history(session_id, "user", user_message)
                    messages = self._get_history(session_id)

                    yield {
                        "type": "status",
                        "content": "⚠️ Conversation history cleared due to length. Retrying..."
                    }

                    # Retry with cleared history
                    response, token_usage = await ai_provider.create_message(
                        model=model,
                        max_tokens=4096,
                        system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                        messages=messages,
                        tools=tools if tools else None
                    )

                    # Track token usage for retry response
                    assistant_msg_id = str(uuid.uuid4())
                    await token_tracker.track_tokens(
                        session_id=session_id,
                        message_id=assistant_msg_id,
                        model=model,
                        role="assistant",
                        input_tokens=token_usage.input_tokens,
                        output_tokens=token_usage.output_tokens
                    )

                    # Log token usage to session log
                    token_cost = self._calculate_token_cost(model, token_usage.input_tokens, token_usage.output_tokens)
                    SessionLogger.info(
                        session_id,
                        "Token usage (retry after clearing history)",
                        model=model,
                        input_tokens=token_usage.input_tokens,
                        output_tokens=token_usage.output_tokens,
                        total_tokens=token_usage.input_tokens + token_usage.output_tokens,
                        estimated_cost_usd=f"${token_cost:.6f}"
                    )
                else:
                    # Re-raise if it's a different error
                    raise

            # Agentic loop - continue until AI decides it's done
            all_screenshots = []
            text_response = ""
            max_iterations = 25  # Prevent infinite loops
            iteration = 0

            while iteration < max_iterations:
                iteration += 1
                assistant_content = []

                # Process current response content
                for content_block in response.content:
                    if content_block.type == "text":
                        text_response += content_block.text
                        assistant_content.append({"type": "text", "text": content_block.text})
                        yield {"type": "text", "content": content_block.text}

                # Check if AI wants to use tools
                tool_uses = [block for block in response.content if block.type == "tool_use"]

                if not tool_uses:
                    # No more tools to execute - AI is done
                    if assistant_content:
                        self._add_to_history(session_id, "assistant", assistant_content)
                    break

                # Add assistant message with tool uses to history
                assistant_content_with_tools = []
                for content_block in response.content:
                    if content_block.type == "text":
                        assistant_content_with_tools.append({"type": "text", "text": content_block.text})
                    elif content_block.type == "tool_use":
                        assistant_content_with_tools.append({
                            "type": "tool_use",
                            "id": content_block.id,
                            "name": content_block.name,
                            "input": content_block.input
                        })
                self._add_to_history(session_id, "assistant", assistant_content_with_tools)

                # Execute all tools
                tool_results_content = []
                for tool_block in tool_uses:
                    tool_name = tool_block.name
                    tool_input = tool_block.input
                    tool_use_id = tool_block.id

                    yield {
                        "type": "tool_start",
                        "tool_name": tool_name,
                        "parameters": tool_input
                    }

                    # Execute the tool with session_id for auto-snapshot
                    result = await mcp_client.call_tool(tool_name, tool_input, session_id=session_id)

                    yield {
                        "type": "tool_result",
                        "tool_name": tool_name,
                        "success": result.success,
                        "data": result.data,
                        "error": result.error,
                        "execution_time_ms": result.execution_time_ms
                    }

                    if result.screenshots:
                        all_screenshots.extend(result.screenshots)
                        for screenshot in result.screenshots:
                            yield {"type": "screenshot", "data": screenshot}

                    # Store minimal tool result to save tokens
                    tool_result_summary = {
                        "success": result.success,
                        "error": result.error
                    }
                    # Only include data if it's small (< 1000 chars)
                    if result.data and len(str(result.data)) < 1000:
                        tool_result_summary["data"] = result.data
                    else:
                        tool_result_summary["data"] = "[Large response truncated to save tokens]"

                    tool_results_content.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": json.dumps(tool_result_summary)
                    })

                # Add all tool results to history as a user message
                self._add_to_history(session_id, "user", tool_results_content)

                # Get next AI response - allow it to continue using tools
                response, token_usage = await ai_provider.create_message(
                    model=model,
                    max_tokens=4096,
                    system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                    messages=self._get_history(session_id),
                    tools=tools if tools else None
                )

                # Track token usage
                assistant_msg_id = str(uuid.uuid4())
                await token_tracker.track_tokens(
                    session_id=session_id,
                    message_id=assistant_msg_id,
                    model=model,
                    role="assistant",
                    input_tokens=token_usage.input_tokens,
                    output_tokens=token_usage.output_tokens
                )

                # Log token usage to session log
                token_cost = self._calculate_token_cost(model, token_usage.input_tokens, token_usage.output_tokens)
                SessionLogger.info(
                    session_id,
                    f"Token usage (agentic loop iteration {iteration})",
                    model=model,
                    input_tokens=token_usage.input_tokens,
                    output_tokens=token_usage.output_tokens,
                    total_tokens=token_usage.input_tokens + token_usage.output_tokens,
                    estimated_cost_usd=f"${token_cost:.6f}"
                )

            yield {
                "type": "complete",
                "content": text_response,
                "screenshots": all_screenshots
            }

        except Exception as e:
            logger.error("AI agent error", error=str(e), session_id=session_id)
            yield {
                "type": "error",
                "content": f"I encountered an error: {str(e)}. Please try again."
            }

    async def get_response(
        self,
        session_id: str,
        user_message: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514"
    ) -> Dict[str, Any]:
        """Get a complete response (non-streaming)."""
        full_response = {
            "text": "",
            "screenshots": [],
            "tool_calls": [],
            "error": None
        }

        async for chunk in self.process_message(
            session_id, user_message, current_url, page_title, model
        ):
            if chunk["type"] == "text":
                full_response["text"] += chunk["content"]
            elif chunk["type"] == "screenshot":
                full_response["screenshots"].append(chunk["data"])
            elif chunk["type"] == "tool_result":
                full_response["tool_calls"].append({
                    "tool_name": chunk["tool_name"],
                    "success": chunk["success"],
                    "execution_time_ms": chunk["execution_time_ms"]
                })
            elif chunk["type"] == "error":
                full_response["error"] = chunk["content"]
            elif chunk["type"] == "complete":
                if not full_response["text"]:
                    full_response["text"] = chunk["content"]
                full_response["screenshots"] = chunk["screenshots"]

        return full_response


# Global AI agent instance
ai_agent = AIAgent()
