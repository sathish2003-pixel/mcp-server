"""
Intent Analyzer - Deeply analyzes user intent and creates structured task plans.
"""
import structlog
from typing import Dict, Any, List
from anthropic import AsyncAnthropic

from ..config import settings

logger = structlog.get_logger()

INTENT_ANALYSIS_PROMPT = """You are an expert intent analyzer for browser automation tasks. Your job is to deeply understand what the user wants to accomplish and break it down into clear, verifiable steps.

**Your Analysis Must Include:**
1. **Primary Goal**: What is the user ultimately trying to achieve?
2. **Success Criteria**: How do we know the task is 100% complete?
3. **Step-by-Step Plan**: Detailed, sequential actions needed
4. **Verification Points**: How to verify each step succeeded before moving to next

**Example Analysis:**

User Request: "place the order i need a laptop"

Your Analysis:
{
  "primary_goal": "Complete a laptop purchase order in the system",
  "success_criteria": [
    "Laptop product is selected from available inventory",
    "Order details (quantity, specifications) are filled in",
    "Order is submitted successfully",
    "Order confirmation page or message is displayed",
    "Order appears in the order list with 'Pending' or 'Confirmed' status"
  ],
  "execution_plan": [
    {
      "step": 1,
      "action": "Navigate to Products/Inventory section",
      "expected_result": "Product listing page is displayed",
      "verification": "Check URL contains 'product' or 'inventory' and page shows product list"
    },
    {
      "step": 2,
      "action": "Search for or filter laptop products",
      "expected_result": "Laptop options are visible",
      "verification": "Page displays products with 'laptop' in name or category"
    },
    {
      "step": 3,
      "action": "Select a specific laptop product",
      "expected_result": "Product details are shown or product is added to order form",
      "verification": "Product name appears in order form or cart"
    },
    {
      "step": 4,
      "action": "Fill in order details (quantity, any required fields)",
      "expected_result": "Order form is completed with valid data",
      "verification": "All required fields have values"
    },
    {
      "step": 5,
      "action": "Submit the order",
      "expected_result": "Order is processed and confirmation is shown",
      "verification": "Success message appears OR redirected to order confirmation page"
    },
    {
      "step": 6,
      "action": "Verify order was created",
      "expected_result": "Order appears in order list",
      "verification": "Can navigate to Orders page and see the new order with laptop"
    }
  ],
  "potential_issues": [
    "May need to login first if not authenticated",
    "Product may be out of stock - need to handle gracefully",
    "Order form may require additional fields (delivery address, payment method, etc.)",
    "May need to confirm/approve order in a popup"
  ],
  "task_type": "transactional",
  "requires_verification": true,
  "estimated_steps": 6
}

**Login Task Example:**

User Request: "login to https://example.com/login with email user@test.com password test123"

Your Analysis:
{
  "primary_goal": "Successfully authenticate and login to the system",
  "success_criteria": [
    "Login form is accessible",
    "Credentials are entered correctly in both fields",
    "Login button is clicked",
    "User is authenticated and redirected to dashboard/home page",
    "Page shows logged-in state (username, profile, etc.)"
  ],
  "execution_plan": [
    {
      "step": 1,
      "action": "Navigate to the login URL",
      "expected_result": "Login page loads with email and password fields visible",
      "verification": "Page contains login form with email and password input fields"
    },
    {
      "step": 2,
      "action": "Enter email address in the email field using browser_type with slowly=true",
      "expected_result": "Email field is populated with the correct email address",
      "verification": "Email field shows the entered email address"
    },
    {
      "step": 3,
      "action": "Enter password in the password field using browser_type with slowly=true",
      "expected_result": "Password field is populated (shown as dots/asterisks)",
      "verification": "Password field shows dots/asterisks indicating password is entered"
    },
    {
      "step": 4,
      "action": "Click the login/sign-in button",
      "expected_result": "Form submits and authentication occurs",
      "verification": "Page redirects to dashboard OR shows logged-in elements OR URL changes"
    },
    {
      "step": 5,
      "action": "Verify successful login",
      "expected_result": "User is authenticated and can see protected content",
      "verification": "Dashboard visible OR username displayed OR logout button appears"
    }
  ],
  "potential_issues": [
    "Credentials may be incorrect",
    "May require CAPTCHA or 2FA",
    "Form may have client-side validation",
    "Session may redirect to different page"
  ],
  "task_type": "authentication",
  "requires_verification": true,
  "estimated_steps": 5
}

**Important Rules:**
- Be extremely detailed and specific in the execution plan
- Every step must have clear verification criteria
- Consider edge cases and potential issues
- For transactional tasks (login, order, payment), verification is CRITICAL
- Don't make assumptions - plan for what might go wrong
- **For login forms, use browser_type with slowly=true for each field (email, then password)**
- **Always specify slowly=true and submit=false for reliable text entry**
- Keep login tasks simple: Navigate → Enter email → Enter password → Click button → Verify (5 steps)

Now analyze the following user request:"""


class IntentAnalyzer:
    """Analyzes user intent and creates structured execution plans."""

    def __init__(self):
        self._client: AsyncAnthropic = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def analyze_intent(
        self,
        user_message: str,
        current_url: str = None,
        page_context: str = None
    ) -> Dict[str, Any]:
        """
        Analyze user intent and create a detailed execution plan.

        Args:
            user_message: The user's request
            current_url: Current page URL for context
            page_context: Additional context about current page state

        Returns:
            Dictionary with intent analysis and execution plan
        """
        try:
            context_info = []
            if current_url:
                context_info.append(f"Current URL: {current_url}")
            if page_context:
                context_info.append(f"Page Context: {page_context}")

            context_str = "\n".join(context_info) if context_info else "No page context available."

            prompt = f"""{INTENT_ANALYSIS_PROMPT}

**User Request:** "{user_message}"

**Current Context:**
{context_str}

Provide your analysis as a JSON object following the example format above."""

            response = await self._client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            # Extract JSON from response
            content = response.content[0].text

            # Try to parse JSON from the response
            import json
            import re

            # Find JSON block in response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                analysis = json.loads(json_match.group(0))
                logger.info("Intent analysis completed",
                          primary_goal=analysis.get("primary_goal"),
                          steps_count=len(analysis.get("execution_plan", [])))
                return analysis
            else:
                # Fallback if no JSON found
                logger.warning("Could not extract JSON from intent analysis, using simple plan")
                return self._create_simple_plan(user_message)

        except Exception as e:
            logger.error("Intent analysis failed", error=str(e))
            return self._create_simple_plan(user_message)

    def _create_simple_plan(self, user_message: str) -> Dict[str, Any]:
        """Create a simple fallback plan."""
        return {
            "primary_goal": user_message,
            "success_criteria": ["Task completed as requested"],
            "execution_plan": [{
                "step": 1,
                "action": user_message,
                "expected_result": "Task completed",
                "verification": "User confirms completion"
            }],
            "task_type": "simple",
            "requires_verification": False,
            "estimated_steps": 1
        }


# Global intent analyzer instance
intent_analyzer = IntentAnalyzer()
