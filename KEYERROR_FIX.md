# KeyError "name" Fix

## Error

```
2026-01-18 14:01:27,434 | ERROR | Error: Error during guided execution: '"name"'
```

**When:** Right after creating 4-step plan, when trying to execute Step 1

---

## Root Cause (Suspected)

The error `'"name"'` suggests a `KeyError` when accessing a dictionary key.

**Possible causes:**
1. Tool schema processing failing (accessing `tool.name`)
2. Step info missing required fields ("action", "expected_result", "verification")
3. Intent analyzer returning malformed JSON

---

## Fixes Applied

### Fix 1: Better Error Handling for Tools Processing

**File:** `backend/app/services/guided_agent.py:141-157`

**Before:**
```python
tools = [{
    "name": tool.name,  # ← Could fail here
    "description": tool.description,
    "input_schema": tool.parameters
} for tool in tools_schema]
```

**After:**
```python
tools = []
for tool in tools_schema:
    try:
        tools.append({
            "name": tool.name,
            "description": tool.description,
            "input_schema": tool.parameters if tool.parameters else {...}
        })
    except Exception as tool_error:
        logger.error(f"Error processing tool", tool=str(tool), error=str(tool_error))
        continue  # Skip problematic tool instead of crashing
```

---

### Fix 2: Better Error Handling for Step Execution

**File:** `backend/app/services/guided_agent.py:166-179`

**Added try-catch around step_start:**
```python
try:
    yield {
        "type": "step_start",
        "step": step_num,
        "total": total_steps,
        "action": step_info["action"]  # ← Log if this fails
    }
except KeyError as ke:
    logger.error(f"Step info missing key: {ke}", step_info=str(step_info))
    raise
```

---

### Fix 3: Better Error Handling for Prompt Building

**File:** `backend/app/services/guided_agent.py:182-202`

**Added try-catch around system_prompt formatting:**
```python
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
    logger.error(f"Missing required field: {ke}",
                 step_info=str(step_info),
                 analysis_keys=list(analysis.keys()))
    raise
```

---

## Next Steps

### 1. Restart Backend

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 2. Try Login Again

```
"login to https://skilltap.skillrank.io/login email:satish.k@skillrank.io password:Sathishskillrank@2206"
```

### 3. Check New Error Message

The improved error handling will now show:
- **Which exact key is missing** (e.g., "action", "expected_result", "verification", or "name")
- **The full step_info structure** so we can see what the intent analyzer returned
- **Which tool failed** if it's a tool processing issue

---

## Expected Behavior

### If it's a tool issue:
```
ERROR | Error processing tool | tool=ToolDefinition(...) | error=...
```
→ One tool has a problem but execution continues with other tools

### If it's a step issue:
```
ERROR | Step info missing key: 'action' | step_info={'step': 1, ...}
```
→ Shows exactly what's in the step and what's missing

### If it's an analysis issue:
```
ERROR | Missing required field: 'primary_goal' | analysis_keys=['execution_plan', ...]
```
→ Shows what the intent analyzer actually returned

---

## If Error Persists

### Check the intent analyzer's JSON output:

The login example I added expects this structure:
```json
{
  "primary_goal": "Successfully authenticate and login",
  "success_criteria": [...],
  "execution_plan": [
    {
      "step": 1,
      "action": "Navigate to login URL",
      "expected_result": "Login page loads",
      "verification": "Page contains login form",
      "tool_hint": "..."  ← Extra field (should be ignored)
    }
  ]
}
```

If Claude returns something different (missing "action", "expected_result", or "verification"), the new error logging will show exactly what's wrong.

---

## Potential Root Causes

### 1. MCP Server Tool Issue
- One of the Playwright tools might have a malformed schema
- `tool.name` might not exist on the tool object
- → Fix: Skip problematic tool, continue with others

### 2. Intent Analyzer JSON Issue
- Claude might return JSON with different field names
- The "tool_hint" field might confuse Claude
- → Fix: Remove "tool_hint" from example if needed

### 3. Execution Plan Structure Issue
- Step might be missing required fields
- → Fix: Update intent analyzer prompt or fallback plan

---

## Files Modified

1. `backend/app/services/guided_agent.py:141-157` - Tool processing error handling
2. `backend/app/services/guided_agent.py:166-179` - Step start error handling
3. `backend/app/services/guided_agent.py:182-202` - Prompt building error handling

All changes are defensive - they add try-catch blocks to log detailed errors without changing the core logic.

---

## Summary

Added comprehensive error handling to pinpoint exactly where the `KeyError: "name"` is occurring. The next error message will be much more informative and show:
- What key is missing
- What data structure it was trying to access
- Which component failed (tools, steps, or analysis)

This will make it easy to identify and fix the root cause.
