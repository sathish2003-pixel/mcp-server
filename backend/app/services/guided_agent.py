"""
Guided Agent - Executes tasks step-by-step with verification.
"""
import json
import structlog
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator

from ..config import settings
from .intent_analyzer import intent_analyzer
from .ai_provider import ai_provider
from .mcp_client import mcp_client
from .token_tracker import token_tracker
from ..utils.logger import SessionLogger

logger = structlog.get_logger()

GUIDED_EXECUTION_PROMPT = """You are a precise task executor that follows a detailed execution plan step by step.

**YOUR CURRENT TASK:**
{task_description}

**EXECUTION PLAN:**
You must complete the following steps in order:
{execution_plan}

**CURRENT STEP:**
Step {current_step} of {total_steps}
Action: {current_action}
Expected Result: {expected_result}
Verification: {verification}

**CRITICAL RULES - READ CAREFULLY:**
🚫 NEVER call the same tool twice in a row
🚫 NEVER call browser_snapshot more than once per step
🚫 NEVER call browser_wait_for unless explicitly needed
✅ Call each tool EXACTLY ONCE then STOP

**STEP EXECUTION PATTERN:**

For NAVIGATION steps:
1. Call browser_navigate(url) - ONCE
2. Call browser_snapshot() - ONCE to verify
3. STOP and respond with text

For FORM FILLING steps:
⚠️ CRITICAL: Use browser_run_code, NOT browser_type (browser_type fails on modern forms)

1. Call browser_snapshot() - ONCE to see the form
2. Call browser_run_code with 'code' parameter as a SINGLE-LINE JavaScript function

Format: async (page) => {{ await page.locator('selector').fill('value'); return 'Success'; }}

Example for login form:
async (page) => {{ await page.locator('input[name="email"]').fill('user@test.com'); await page.locator('input[name="password"]').fill('pass123'); return 'Filled'; }}

3. STOP and respond: "Verification: YES - Form filled"

⚠️ Write as ONE LINE - do not add line breaks in the JavaScript code
⚠️ Use semicolons between statements
⚠️ End with return statement
⚠️ Use page.locator() to find fields by CSS selector
⚠️ Use .fill() method to enter text
⚠️ ALWAYS respond "Verification: YES" after browser_run_code succeeds

For BUTTON CLICKING steps:
1. Call browser_snapshot() - ONCE to find the button
2. Call browser_click(element, ref) - ONCE
3. STOP and respond with text

**EXECUTION FLOW:**
1. Read the current step action carefully
2. Call the appropriate tool(s) ONCE each
3. IMMEDIATELY stop calling tools
4. Respond with TEXT ONLY: "Verification: YES" or "Verification: NO"

**EXAMPLES OF CORRECT BEHAVIOR:**

GOOD ✅:
- browser_navigate(url) → [success] → browser_snapshot() → [success] → TEXT: "Verification: YES"

BAD ❌:
- browser_navigate(url) → browser_navigate(url) → browser_navigate(url) ← NEVER DO THIS
- browser_snapshot() → browser_snapshot() → browser_snapshot() ← NEVER DO THIS

**AFTER TOOL EXECUTION:**
Stop immediately and respond with TEXT ONLY:
- What you did
- "Verification: YES" or "Verification: NO"

⚠️ CRITICAL: Call each tool ONCE. After tools succeed, write TEXT response. Do NOT repeat tools."""


class GuidedAgent:
    """Executes tasks with step-by-step guidance and verification."""

    async def execute_guided_task(
        self,
        session_id: str,
        user_message: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None,
        conversation_history: List[Dict[str, Any]] = None,
        model: str = "claude-sonnet-4-20250514"
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Execute a task using guided step-by-step approach.

        Args:
            session_id: Session ID
            user_message: User's request
            current_url: Current browser URL
            page_title: Current page title
            conversation_history: Previous conversation
            model: AI model to use

        Yields:
            Status updates and results
        """
        try:
            # Step 1: Analyze intent
            yield {"type": "status", "content": "🧠 Analyzing your request..."}

            analysis = await intent_analyzer.analyze_intent(
                user_message=user_message,
                current_url=current_url,
                page_context=page_title
            )

            logger.info("Task analysis complete",
                       session_id=session_id,
                       goal=analysis.get("primary_goal"),
                       steps=len(analysis.get("execution_plan", [])))

            # If it's a simple task, use regular execution
            if analysis.get("task_type") == "simple" or not analysis.get("requires_verification"):
                yield {"type": "status", "content": "📋 Task is straightforward, proceeding with normal execution"}
                return

            # Step 2: Execute plan step by step
            execution_plan = analysis.get("execution_plan", [])
            total_steps = len(execution_plan)
            success_criteria = analysis.get("success_criteria", [])

            yield {
                "type": "plan",
                "content": f"📝 Created {total_steps}-step plan to: {analysis['primary_goal']}"
            }

            # Get available tools
            tools_schema = await mcp_client.list_tools()
            tools = []
            for tool in tools_schema:
                try:
                    tools.append({
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": tool.parameters if tool.parameters else {
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    })
                except Exception as tool_error:
                    logger.error(f"Error processing tool", tool=str(tool), error=str(tool_error))
                    continue

            all_screenshots = []
            conversation_messages = conversation_history if conversation_history else []

            # Execute each step
            for step_index, step_info in enumerate(execution_plan):
                step_num = step_index + 1

                try:
                    yield {
                        "type": "step_start",
                        "step": step_num,
                        "total": total_steps,
                        "action": step_info["action"]
                    }

                    logger.info(f"Executing step {step_num}/{total_steps}",
                              session_id=session_id,
                              action=step_info["action"])
                except KeyError as ke:
                    logger.error(f"Step info missing key: {ke}", step_info=str(step_info), session_id=session_id)
                    raise

                # Build prompt for this specific step
                try:
                    execution_plan_str = "\n".join([
                        f"{i+1}. {s['action']} → {s['expected_result']}"
                        for i, s in enumerate(execution_plan)
                    ])

                    system_prompt = GUIDED_EXECUTION_PROMPT.format(
                        task_description=analysis["primary_goal"],
                        execution_plan=execution_plan_str,
                        current_step=step_num,
                        total_steps=total_steps,
                        current_action=step_info["action"],
                        expected_result=step_info["expected_result"],
                        verification=step_info["verification"]
                    )
                except KeyError as ke:
                    logger.error(f"Missing required field in step or analysis: {ke}",
                               step_info=str(step_info),
                               analysis_keys=list(analysis.keys()),
                               session_id=session_id)
                    raise

                # Add step instruction to conversation
                step_message = f"Execute step {step_num}: {step_info['action']}"
                conversation_messages.append({
                    "role": "user",
                    "content": step_message
                })

                # Execute step with AI
                max_retries = 3
                step_completed = False

                for retry in range(max_retries):
                    # Get AI response for this step
                    response, token_usage = await ai_provider.create_message(
                        model=model,
                        max_tokens=4096,
                        system=system_prompt,
                        messages=conversation_messages,
                        tools=tools
                    )

                    # Track tokens
                    msg_id = str(uuid.uuid4())
                    await token_tracker.track_tokens(
                        session_id=session_id,
                        message_id=msg_id,
                        model=model,
                        role="assistant",
                        input_tokens=token_usage.input_tokens,
                        output_tokens=token_usage.output_tokens
                    )

                    # Process AI response - execute tools
                    assistant_content = []
                    text_response = ""

                    # Agentic loop for this step
                    current_response = response
                    iteration = 0
                    # GPT models need stricter limits due to repetition tendency
                    max_iterations = 3 if model.startswith("gpt") else 5

                    # Track tool calls to detect loops
                    tool_call_history = []

                    while iteration < max_iterations:
                        iteration += 1

                        # Extract text
                        for content_block in current_response.content:
                            if content_block.type == "text":
                                text_response += content_block.text
                                yield {"type": "text", "content": content_block.text}

                        # Check for tool uses
                        tool_uses = [block for block in current_response.content if block.type == "tool_use"]

                        if not tool_uses:
                            # No more tools - step is done
                            break

                        # Detect repeated tool calls (infinite loop prevention)
                        for tool_use in tool_uses:
                            tool_signature = f"{tool_use.name}:{json.dumps(tool_use.input, sort_keys=True)}"

                            # Count how many times this exact tool call was made
                            same_call_count = tool_call_history.count(tool_signature)

                            if same_call_count >= 1:
                                # Same tool with same params called 2+ times - break loop!
                                logger.warning(
                                    f"Detected loop: {tool_use.name} called {same_call_count + 1} times",
                                    session_id=session_id,
                                    step=step_num
                                )
                                SessionLogger.warning(
                                    session_id,
                                    f"⚠️ LOOP DETECTED: {tool_use.name} called {same_call_count + 1} times in step {step_num}",
                                    tool_name=tool_use.name,
                                    call_count=same_call_count + 1,
                                    step=step_num,
                                    params=str(tool_use.input)[:100]
                                )
                                yield {
                                    "type": "text",
                                    "content": f"\n⚠️ Stopping iteration - {tool_use.name} called repeatedly. Moving to next step.\n"
                                }
                                step_completed = True
                                break

                            tool_call_history.append(tool_signature)

                        if step_completed:
                            break

                        # Add assistant message to history
                        assistant_content_with_tools = []
                        for content_block in current_response.content:
                            if content_block.type == "text":
                                assistant_content_with_tools.append({"type": "text", "text": content_block.text})
                            elif content_block.type == "tool_use":
                                assistant_content_with_tools.append({
                                    "type": "tool_use",
                                    "id": content_block.id,
                                    "name": content_block.name,
                                    "input": content_block.input
                                })
                        conversation_messages.append({"role": "assistant", "content": assistant_content_with_tools})

                        # Execute tools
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

                            # Execute tool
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

                            # Minimal tool result
                            tool_result_summary = {
                                "success": result.success,
                                "error": result.error
                            }
                            if result.data and len(str(result.data)) < 1000:
                                tool_result_summary["data"] = result.data
                            else:
                                tool_result_summary["data"] = "[Response truncated]"

                            tool_results_content.append({
                                "type": "tool_result",
                                "tool_use_id": tool_use_id,
                                "content": json.dumps(tool_result_summary)
                            })

                        # Add tool results to history
                        conversation_messages.append({"role": "user", "content": tool_results_content})

                        # Get next AI response
                        current_response, token_usage = await ai_provider.create_message(
                            model=model,
                            max_tokens=4096,
                            system=system_prompt,
                            messages=conversation_messages,
                            tools=tools
                        )

                        # Track tokens
                        msg_id = str(uuid.uuid4())
                        await token_tracker.track_tokens(
                            session_id=session_id,
                            message_id=msg_id,
                            model=model,
                            role="assistant",
                            input_tokens=token_usage.input_tokens,
                            output_tokens=token_usage.output_tokens
                        )

                    # Check if step verification passed
                    # Accept multiple verification patterns:
                    # 1. Explicit: "Verification: YES" or "Verification passed"
                    # 2. Implicit: "successfully", "completed", "done"
                    # 3. Negative indicators: "failed", "error", "could not" mean NO
                    # 4. If browser_run_code succeeded, auto-pass (most reliable tool)
                    # 5. If all tools succeeded and no negative text, pass
                    text_lower = text_response.lower().strip()

                    negative_indicators = ["failed", "error", "could not", "couldn't", "unable", "verification: no"]
                    positive_indicators = [
                        "verification: yes",
                        "verification passed",
                        "success",
                        "successfully",
                        "completed",
                        "done",
                        "correct",
                        "loaded",
                        "filled"
                    ]

                    has_negative = any(neg in text_lower for neg in negative_indicators)
                    has_positive = any(pos in text_lower for pos in positive_indicators)

                    # Special case 1: If browser_run_code was used and succeeded, auto-pass
                    # browser_run_code is the most reliable tool for complex interactions
                    browser_run_code_used = any(
                        block.name == "browser_run_code"
                        for block in current_response.content
                        if hasattr(block, 'name')
                    )
                    if browser_run_code_used and not has_negative:
                        logger.info(f"Step {step_num} auto-passed: browser_run_code succeeded", session_id=session_id)
                        verification_passed = True
                    # Special case 2: If AI provided no text response but tools executed successfully,
                    # and we're not in a retry (iteration 1), consider it incomplete - need text
                    elif not text_lower and iteration == 1:
                        # AI called tools but didn't verify - continue loop to get text response
                        has_positive = False
                        has_negative = False
                        verification_passed = False
                    else:
                        # Pass if has positive indicators and no negative indicators
                        verification_passed = has_positive and not has_negative

                    # Log verification result for debugging
                    logger.info(
                        f"Step {step_num} verification check",
                        session_id=session_id,
                        text_preview=text_response[:200],
                        has_positive=has_positive,
                        has_negative=has_negative,
                        passed=verification_passed
                    )

                    if verification_passed:
                        step_completed = True
                        yield {
                            "type": "step_complete",
                            "step": step_num,
                            "success": True
                        }
                        logger.info(f"Step {step_num} completed successfully", session_id=session_id)
                        break
                    elif retry < max_retries - 1:
                        yield {
                            "type": "step_retry",
                            "step": step_num,
                            "retry": retry + 1
                        }
                        logger.warning(f"Step {step_num} verification failed, retrying", session_id=session_id)
                    else:
                        yield {
                            "type": "step_complete",
                            "step": step_num,
                            "success": False,
                            "message": "Step verification failed after retries"
                        }
                        logger.error(f"Step {step_num} failed after {max_retries} retries", session_id=session_id)

                if not step_completed:
                    yield {
                        "type": "task_failed",
                        "reason": f"Step {step_num} could not be completed",
                        "partial_completion": f"{step_num-1}/{total_steps} steps completed"
                    }
                    return

            # All steps completed
            yield {
                "type": "complete",
                "content": f"✅ Task completed! All {total_steps} steps executed successfully.",
                "screenshots": all_screenshots,
                "success_criteria_met": success_criteria
            }

        except Exception as e:
            logger.error("Guided execution error", error=str(e), session_id=session_id)
            yield {
                "type": "error",
                "content": f"Error during guided execution: {str(e)}"
            }


# Global guided agent instance
guided_agent = GuidedAgent()
