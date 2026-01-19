# Guided Agent Fixes - Multi-Model Support

## Issues Found

### Issue 1: GPT-4o Infinite Loop (chat-9086.log)
**Model:** gpt-4o
**Problem:** AI calls same tool repeatedly despite instructions not to
**Symptoms:**
- browser_navigate called 3 times (loop detected)
- browser_snapshot called 3 times (loop detected)
- browser_wait_for(5 seconds) called 3 times (loop detected)
- Claims "Task completed" but login never actually happened
- No browser_fill_form or browser_click calls

**Root Cause:** GPT-4o doesn't follow step-by-step instructions well and repeats tools unnecessarily.

---

### Issue 2: Claude Missing Response (chat-7091.log)
**Model:** claude-sonnet-4-20250514
**Problem:** Login task executes but no response shown in UI
**Symptoms:**
```
13:18:56 - browser_navigate → Success
13:19:00 - browser_snapshot → Success
13:19:04 - browser_snapshot → Success
13:19:11 - browser_snapshot → Success
13:19:23 - Message processing completed
```
- Tools executed successfully
- No "Assistant response" log line
- UI shows nothing to user
- No step completion logs
- Silent failure

**Root Causes:**
1. **Missing logging** - step_complete, step_retry, task_failed chunks not logged
2. **Too strict verification** - Required "yes" AND ("verification" OR "passed" OR "success")
3. **No visibility** - Couldn't see why verification failed

---

## Fixes Applied

### Fix 1: Improved Prompt for GPT Models (guided_agent.py)

**Before:**
```
**CRITICAL RULES:**
1. Execute the MINIMUM tools needed
2. After a tool succeeds, STOP
...
```

**After:**
```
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
1. Call browser_snapshot() - ONCE to see the form
2. Call browser_fill_form(fields) - ONCE with ALL fields
3. STOP and respond with text

For BUTTON CLICKING steps:
1. Call browser_snapshot() - ONCE to find the button
2. Call browser_click(element, ref) - ONCE
3. STOP and respond with text

**EXAMPLES OF CORRECT BEHAVIOR:**

GOOD ✅:
- browser_navigate(url) → [success] → browser_snapshot() → [success] → TEXT: "Verification: YES"

BAD ❌:
- browser_navigate(url) → browser_navigate(url) → browser_navigate(url) ← NEVER DO THIS
- browser_snapshot() → browser_snapshot() → browser_snapshot() ← NEVER DO THIS
```

**Result:** More explicit, visual instructions with concrete examples.

---

### Fix 2: Aggressive Loop Detection (guided_agent.py:248)

**Before:**
```python
if same_call_count >= 2:  # Break after 3 identical calls
```

**After:**
```python
if same_call_count >= 1:  # Break after 2 identical calls
```

**Result:** Faster loop detection - stops at 2nd repeated call instead of 3rd.

---

### Fix 3: Reduced Iterations for GPT (guided_agent.py:221)

**Before:**
```python
max_iterations = 5  # Same for all models
```

**After:**
```python
max_iterations = 3 if model.startswith("gpt") else 5
```

**Result:** GPT models get fewer iterations due to repetition tendency.

---

### Fix 4: Flexible Verification Logic (guided_agent.py:359-390)

**Before:**
```python
verification_passed = "yes" in text_response.lower() and (
    "verification" in text_response.lower() or
    "passed" in text_response.lower() or
    "success" in text_response.lower()
)
```
❌ Requires "yes" AND specific keywords
❌ Rejects "Successfully navigated to page"
❌ Rejects "Completed the navigation"

**After:**
```python
negative_indicators = ["failed", "error", "could not", "couldn't", "unable", "verification: no"]
positive_indicators = [
    "verification: yes", "verification passed", "success", "successfully",
    "completed", "done", "correct", "loaded"
]

has_negative = any(neg in text_lower for neg in negative_indicators)
has_positive = any(pos in text_lower for pos in positive_indicators)

verification_passed = has_positive and not has_negative
```
✅ Accepts "Successfully navigated"
✅ Accepts "Page loaded correctly"
✅ Accepts "Completed"
✅ Rejects "Failed to load"
✅ Rejects "Error occurred"

**Result:** Much more flexible - accepts natural language responses.

---

### Fix 5: Comprehensive Logging (chat_handler.py:124-169)

**Added logging for missing chunk types:**

```python
elif chunk["type"] == "status":
    SessionLogger.info(session.id, f"Status: {chunk.get('content')}")

elif chunk["type"] == "plan":
    SessionLogger.info(session.id, f"Plan: {chunk.get('content')}")

elif chunk["type"] == "step_start":
    SessionLogger.info(
        session.id,
        f"Step {chunk.get('step')}/{chunk.get('total')} started: {chunk.get('action')}"
    )

elif chunk["type"] == "step_complete":
    SessionLogger.info(
        session.id,
        f"Step {chunk.get('step')} completed: {'✅ Success' if chunk.get('success') else '❌ Failed'}",
        message=chunk.get('message', '')
    )

elif chunk["type"] == "step_retry":
    SessionLogger.warning(
        session.id,
        f"Step {chunk.get('step')} retry {chunk.get('retry')}"
    )

elif chunk["type"] == "task_failed":
    SessionLogger.error(
        session.id,
        f"Task failed: {chunk.get('reason')}",
        partial_completion=chunk.get('partial_completion', '')
    )

elif chunk["type"] == "text":
    text_preview = chunk.get('content', '')[:100]
    SessionLogger.info(session.id, f"AI: {text_preview}...")
```

**Result:** Complete visibility into guided execution flow.

---

### Fix 6: Verification Logging (guided_agent.py:392-400)

**Added:**
```python
logger.info(
    f"Step {step_num} verification check",
    session_id=session_id,
    text_preview=text_response[:200],
    has_positive=has_positive,
    has_negative=has_negative,
    passed=verification_passed
)
```

**Result:** Can see exactly why verification passes or fails.

---

## Expected Log Output After Fixes

### GPT-4o Login (Should work better now):
```
13:12:13 | INFO | Processing user message | selected_model=gpt-4o
13:12:13 | INFO | Using guided agent with model: gpt-4o
13:12:15 | INFO | Status: 🧠 Analyzing your request...
13:12:20 | INFO | Plan: 📝 Created 3-step plan to: Log in to the website

13:12:25 | INFO | Step 1/3 started: Navigate to login page
13:12:26 | INFO | Tool started: browser_navigate | parameters={'url': '...'}
13:12:27 | INFO | Tool completed: browser_navigate | success=True
13:12:28 | INFO | Tool started: browser_snapshot
13:12:29 | INFO | Tool completed: browser_snapshot | success=True
13:12:30 | INFO | AI: Successfully navigated to the login page. The page has loaded correctly.
13:12:30 | INFO | Step 1 completed: ✅ Success

13:12:35 | INFO | Step 2/3 started: Fill in login credentials
13:12:36 | INFO | Tool started: browser_snapshot
13:12:37 | INFO | Tool completed: browser_snapshot | success=True
13:12:38 | INFO | Tool started: browser_fill_form | parameters={'fields': [...]}
13:12:39 | INFO | Tool completed: browser_fill_form | success=True
13:12:40 | INFO | AI: Successfully filled in the username and password fields.
13:12:40 | INFO | Step 2 completed: ✅ Success

13:12:45 | INFO | Step 3/3 started: Click login button
13:12:46 | INFO | Tool started: browser_click | parameters={'element': 'Login button'}
13:12:47 | INFO | Tool completed: browser_click | success=True
13:12:48 | INFO | Tool started: browser_snapshot
13:12:49 | INFO | Tool completed: browser_snapshot | success=True
13:12:50 | INFO | AI: Successfully clicked the login button. User is now logged in.
13:12:50 | INFO | Step 3 completed: ✅ Success

13:12:51 | INFO | Assistant response: ✅ Task completed! All 3 steps executed successfully.
13:12:51 | INFO | Message processing completed
```

### Claude Login (Should work now):
```
13:18:36 | INFO | Processing user message | selected_model=claude-sonnet-4-20250514
13:18:36 | INFO | Using guided agent with model: claude-sonnet-4-20250514
13:18:38 | INFO | Status: 🧠 Analyzing your request...
13:18:45 | INFO | Plan: 📝 Created 3-step plan to: Log in to the website

13:18:50 | INFO | Step 1/3 started: Navigate to login page
13:18:52 | INFO | Tool started: browser_navigate
13:18:54 | INFO | Tool completed: browser_navigate | success=True
13:18:55 | INFO | Tool started: browser_snapshot
13:18:56 | INFO | Tool completed: browser_snapshot | success=True
13:18:58 | INFO | AI: I've navigated to the login page successfully. The page is loaded.
13:18:58 | INFO | Step 1 completed: ✅ Success

13:19:05 | INFO | Step 2/3 started: Enter credentials
13:19:06 | INFO | Tool started: browser_fill_form
13:19:07 | INFO | Tool completed: browser_fill_form | success=True
13:19:08 | INFO | AI: Credentials entered successfully.
13:19:08 | INFO | Step 2 completed: ✅ Success

13:19:15 | INFO | Step 3/3 started: Submit login
13:19:16 | INFO | Tool started: browser_click
13:19:17 | INFO | Tool completed: browser_click | success=True
13:19:18 | INFO | AI: Login completed successfully.
13:19:18 | INFO | Step 3 completed: ✅ Success

13:19:20 | INFO | Assistant response: ✅ Task completed! All 3 steps executed successfully.
13:19:20 | INFO | Message processing completed
```

---

## Files Modified

1. **backend/app/services/guided_agent.py**
   - Lines 18-76: Enhanced prompt with explicit patterns
   - Line 221: Reduced iterations for GPT models
   - Line 248: Aggressive loop detection (2 calls instead of 3)
   - Lines 359-390: Flexible verification logic
   - Lines 392-400: Verification logging

2. **backend/app/handlers/chat_handler.py**
   - Lines 124-169: Added logging for all chunk types

---

## Testing Recommendations

### Test 1: GPT-4o Login
1. Select GPT-4o model
2. Send: "https://example.com/login login with user@test.com password123"
3. Check log should show:
   - ✅ Each tool called only once per step
   - ✅ No loop detection warnings (or at most 1-2 if GPT still misbehaves)
   - ✅ browser_fill_form and browser_click actually called
   - ✅ Final "Task completed" message
   - ✅ Response appears in UI

### Test 2: Claude Login
1. Select Claude Sonnet 4
2. Send same login request
3. Check log should show:
   - ✅ Step 1/3, 2/3, 3/3 progress
   - ✅ Each step completed: ✅ Success
   - ✅ AI text responses after each step
   - ✅ Final "Task completed" message
   - ✅ Response appears in UI

### Test 3: Verification Flexibility
Claude might say any of these - all should pass:
- ✅ "Successfully navigated to the page"
- ✅ "Page loaded correctly"
- ✅ "Navigation completed"
- ✅ "Done"

And these should fail:
- ❌ "Failed to load the page"
- ❌ "Error: could not find login form"
- ❌ "Unable to navigate"

---

## Summary

**Before Fixes:**
- GPT-4o: Infinite loops, doesn't actually perform login
- Claude: Executes tools but UI shows nothing (silent failure)
- No visibility into what went wrong

**After Fixes:**
- GPT-4o: Stricter limits, better prompting, faster loop detection
- Claude: Flexible verification accepts natural responses
- Complete logging visibility for debugging
- Both models should work for login tasks

**Key Improvements:**
1. 🔁 Loop detection now breaks at 2 calls instead of 3
2. 📝 Enhanced prompts with visual examples
3. ✅ Flexible verification accepts natural language
4. 📊 Comprehensive logging for all execution stages
5. 🎯 Model-specific tuning (GPT gets 3 iterations, Claude gets 5)

---

## If Issues Persist

### GPT-4o still repeating tools?
- Check log for "⚠️ LOOP DETECTED" warnings
- Verify loop detection is triggering after 2 calls
- Consider using Claude instead for complex tasks

### Claude still not responding?
- Check log for "Step X completed: ❌ Failed"
- Look at verification logging to see what text was evaluated
- Check if text has positive indicators ("success", "completed", etc.)

### Login still not working?
- Verify browser_fill_form is being called with correct fields
- Verify browser_click is being called on login button
- Check tool result logs for errors
- May need to adjust the execution plan in intent_analyzer.py
