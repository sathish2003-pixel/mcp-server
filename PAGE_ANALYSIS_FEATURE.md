# Page Analysis Feature

## Overview

The Page Analysis feature allows users to extract structured JSON information about any web page using natural language commands. The AI automatically uses Playwright MCP server tools to analyze the page and return comprehensive data.

---

## How to Use

### Trigger Keywords

Ask the AI using any of these phrases:
- "analyze page"
- "analyze this page"
- "get full info about this page"
- "give details about page elements"
- "what can I do on this page"
- "page analysis"
- "extract page elements"

### Example Requests

```
User: "analyze this page"
User: "get full info about the page"
User: "what can I do on this page"
User: "give me details about all elements on the page"
```

---

## What You Get Back

### Summary View

The AI provides a human-readable summary with:
- Page title and URL
- Statistics (total elements, interactive elements, forms)
- List of available actions the user can perform
- Total possible actions count

### Full JSON Response

Complete structured JSON matching the `schema.json` format:

```json
{
  "flowId": "page-analysis-abc123",
  "name": "Page Analysis: Example Page",
  "description": "Automated analysis of https://example.com",
  "startUrl": "https://example.com",
  "analyzedAt": "2026-01-18T10:30:00.000Z",
  "pageInfo": {
    "url": "https://example.com",
    "title": "Example Page",
    "totalElements": 150,
    "interactiveElementsCount": 45,
    "formsCount": 2
  },
  "elements": {
    "interactive": [
      {
        "tagName": "button",
        "type": "button",
        "id": "login-btn",
        "classes": ["btn", "btn-primary"],
        "text": "Login",
        "coordinates": {"x": 326, "y": 287},
        "visible": true,
        "interactive": true
      },
      {
        "tagName": "input",
        "type": "email",
        "id": "email",
        "name": "email",
        "placeholder": "Enter your email",
        "coordinates": {"x": 326, "y": 200},
        "visible": true,
        "interactive": true
      }
    ],
    "forms": [
      {
        "id": "login-form",
        "action": "/login",
        "method": "POST",
        "fields": [
          {
            "type": "email",
            "name": "email",
            "id": "email",
            "required": true
          },
          {
            "type": "password",
            "name": "password",
            "id": "password",
            "required": true
          }
        ]
      }
    ],
    "snapshot": ["... accessibility tree lines ..."]
  },
  "actions": [
    {
      "stepId": 1,
      "actionType": "navigate",
      "description": "Navigate to https://example.com",
      "params": {"url": "https://example.com"}
    },
    {
      "stepId": 2,
      "actionType": "click",
      "description": "Click button: Login",
      "params": {
        "elementId": "login-btn",
        "selectors": {
          "css": "#login-btn",
          "text": "Login"
        },
        "timeout": 5000
      }
    },
    {
      "stepId": 3,
      "actionType": "type",
      "description": "Enter text in: Enter your email",
      "params": {
        "elementId": "email",
        "selectors": {
          "css": "#email",
          "text": "Enter your email"
        },
        "value": "<user_input>"
      }
    }
  ],
  "userCanDo": [
    "Click 12 buttons/links on the page",
    "Enter text in 8 input fields",
    "Navigate to different pages",
    "Capture screenshots"
  ],
  "return": {
    "format": "json",
    "fields": ["url", "title", "elements", "actions"],
    "outputs": []
  }
}
```

---

## How It Works (Technical)

### 1. Keyword Detection
When you send a message, `ai_agent.py` checks if it contains page analysis keywords (lines 226-234).

### 2. Page Analyzer Execution
If detected, it calls `page_analyzer.analyze_page()` which:

**Step 1:** Get accessibility snapshot
```python
snapshot_result = await mcp_client.call_tool(
    "browser_snapshot",
    {},
    session_id=session_id
)
```

**Step 2:** Execute JavaScript to extract elements
```python
evaluate_result = await mcp_client.call_tool(
    "browser_evaluate",
    {"function": js_extract_script},
    session_id=session_id
)
```

The JavaScript extracts:
- All interactive elements (buttons, links, inputs, etc.)
- Element properties (id, classes, text, coordinates, visibility)
- Form details (action, method, fields)
- Page metadata (URL, title)

**Step 3:** Format into schema.json structure
- Builds actions list for each element
- Generates user capability descriptions
- Returns complete JSON matching schema format

### 3. Response Formatting
The AI agent formats the result as:
- Human-readable summary
- Complete JSON in code block
- Session logging for debugging

---

## Use Cases

### 1. Automation Planning
Get all interactive elements to plan automation scripts:
```
User: "analyze this page"
→ Returns all buttons, inputs, links with selectors
→ Use this to build automation workflows
```

### 2. Testing & QA
Identify all forms and required fields:
```
User: "get full info about this page"
→ Returns form structures with field requirements
→ Use for test case generation
```

### 3. Accessibility Auditing
See all elements with ARIA labels and roles:
```
User: "give details about page elements"
→ Returns element properties including ariaLabel
→ Use for accessibility compliance
```

### 4. Web Scraping
Extract structured data about page elements:
```
User: "what can I do on this page"
→ Returns all available actions
→ Use for scraping strategy
```

---

## Files Involved

1. **`backend/app/services/page_analyzer.py`**
   - Main page analysis logic
   - Uses MCP server tools (browser_snapshot, browser_evaluate)
   - Formats output to schema.json structure

2. **`backend/app/services/ai_agent.py`**
   - Lines 15: Import page_analyzer
   - Lines 225-307: Page analysis detection and execution
   - Keyword detection and response formatting

3. **`schema.json`**
   - Defines expected JSON structure
   - Used as template for page analysis output

---

## Example Session

### Request
```
User: Navigate to https://skilltap.skillrank.io/login
AI: ✅ Navigated to login page

User: analyze this page
```

### Response
```
🔍 Analyzing page...

✅ **Page Analysis Complete**

**Page:** SkillTap - Login
**URL:** https://skilltap.skillrank.io/login

**Statistics:**
- Total elements: 87
- Interactive elements: 15
- Forms: 1

**Available Actions:**
- Click 5 buttons/links on the page
- Enter text in 2 input fields
- Navigate to different pages
- Capture screenshots

**Total possible actions:** 9

**Full JSON Response:**
```json
{
  "flowId": "page-analysis-abc12345",
  "name": "Page Analysis: SkillTap - Login",
  ...
}
```
```

---

## Error Handling

### No Page Loaded
```
User: "analyze this page"
AI: ❌ Page analysis failed: No page currently loaded
```

### JavaScript Evaluation Failed
Falls back to accessibility snapshot only:
```
⚠️ JavaScript evaluation failed, using snapshot only
```

### MCP Server Error
```
❌ Page analysis failed: Failed to get page snapshot
Details: Browser not connected
```

---

## Limitations

1. **Only analyzes current page** - Must navigate to page first
2. **Interactive elements only** - Focuses on buttons, links, inputs (not all DOM elements)
3. **Limited to first 20 elements** - Full list truncated in `elements.interactive` to save tokens
4. **Snapshot size limited** - Raw snapshot limited to first 50 lines
5. **Requires active browser session** - MCP server must be connected

---

## Next Steps

### Save Analysis Results
The JSON can be stored in a database or file for later use:
```python
# Example: Save to file
with open(f"analysis_{session_id}.json", "w") as f:
    json.dump(analysis_result, f, indent=2)
```

### Use Analysis for Automation
Parse the `actions` array to build automation scripts:
```python
# Example: Generate test script
for action in analysis_result["actions"]:
    if action["actionType"] == "type":
        print(f"Fill field: {action['params']['elementId']}")
```

### Integrate with Crawler
Use the analysis output to feed into the crawler system defined in schema.json.

---

## Troubleshooting

### Analysis Returns Empty Elements
- **Cause:** Page uses dynamic rendering (React/Vue)
- **Solution:** Wait for page to fully load before analysis
- **Fix:** Add wait step before requesting analysis

### Wrong Element Coordinates
- **Cause:** Page has scrolled or resized
- **Solution:** Take fresh snapshot before analysis
- **Fix:** Page analyzer automatically takes fresh snapshot

### Form Fields Missing
- **Cause:** Fields hidden or dynamically loaded
- **Solution:** Trigger form visibility first
- **Fix:** Interact with page to show form, then analyze

---

## Summary

**What:** Extract structured JSON about web pages using natural language
**How:** Say "analyze this page" or similar trigger phrases
**Output:** Schema-compliant JSON with elements, actions, and capabilities
**Uses:** Automation planning, testing, accessibility auditing, web scraping
**Tools:** Playwright MCP server (browser_snapshot, browser_evaluate)
**Integration:** Fully integrated in ai_agent.py, automatically triggered by keywords
