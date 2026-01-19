"""
Page Analyzer - Uses Playwright MCP server tools to extract page information.
"""
import json
import structlog
from typing import Dict, Any, List, Optional
from .mcp_client import mcp_client

logger = structlog.get_logger()


class PageAnalyzer:
    """Analyzes web pages using Playwright MCP server tools."""

    async def analyze_page(
        self,
        session_id: str,
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze the current page using MCP server tools.

        Uses:
        - browser_snapshot: Get accessibility tree
        - browser_evaluate: Execute JavaScript to extract detailed info

        Args:
            session_id: Session ID for MCP client
            url: Optional URL (if not provided, analyzes current page)

        Returns:
            Structured JSON matching schema.json format
        """
        try:
            logger.info("Starting page analysis", session_id=session_id)

            # Step 1: Get accessibility snapshot
            snapshot_result = await mcp_client.call_tool(
                "browser_snapshot",
                {},
                session_id=session_id
            )

            if not snapshot_result.success:
                return {
                    "error": "Failed to get page snapshot",
                    "details": snapshot_result.error
                }

            # Step 2: Execute JavaScript to extract detailed page info
            js_extract_script = """
            () => {
                // Extract all interactive elements
                const elements = [];
                const interactiveSelectors = [
                    'button', 'a', 'input', 'select', 'textarea',
                    'checkbox', 'radio', '[onclick]', '[role="button"]'
                ];

                // Get all elements
                const allElements = document.querySelectorAll('*');

                allElements.forEach((el, index) => {
                    const tagName = el.tagName.toLowerCase();
                    const isInteractive = interactiveSelectors.some(sel =>
                        el.matches(sel) || el.hasAttribute('onclick')
                    );

                    if (isInteractive || tagName === 'form' || tagName === 'nav') {
                        const rect = el.getBoundingClientRect();

                        elements.push({
                            tagName: tagName,
                            type: el.type || tagName,
                            id: el.id || null,
                            classes: Array.from(el.classList),
                            text: el.textContent?.trim().substring(0, 100) || '',
                            name: el.name || null,
                            placeholder: el.placeholder || null,
                            value: el.value || null,
                            href: el.href || null,
                            ariaLabel: el.getAttribute('aria-label'),
                            coordinates: {
                                x: Math.round(rect.left + rect.width / 2),
                                y: Math.round(rect.top + rect.height / 2)
                            },
                            visible: rect.width > 0 && rect.height > 0,
                            interactive: isInteractive
                        });
                    }
                });

                // Get page metadata
                return {
                    url: window.location.href,
                    title: document.title,
                    totalElements: allElements.length,
                    interactiveElements: elements,
                    forms: Array.from(document.querySelectorAll('form')).map(form => ({
                        id: form.id,
                        classes: Array.from(form.classList),
                        action: form.action,
                        method: form.method,
                        fields: Array.from(form.elements).map(field => ({
                            type: field.type,
                            name: field.name,
                            id: field.id,
                            required: field.required
                        }))
                    }))
                };
            }
            """

            evaluate_result = await mcp_client.call_tool(
                "browser_evaluate",
                {"function": js_extract_script},
                session_id=session_id
            )

            if not evaluate_result.success:
                logger.warning("JavaScript evaluation failed, using snapshot only",
                              error=evaluate_result.error)
                page_data = self._parse_snapshot_only(snapshot_result.data)
            else:
                # Parse JSON if data is a string
                if isinstance(evaluate_result.data, str):
                    try:
                        page_data = json.loads(evaluate_result.data)
                    except json.JSONDecodeError as e:
                        logger.warning("Failed to parse evaluate result as JSON, using snapshot only",
                                     error=str(e))
                        page_data = self._parse_snapshot_only(snapshot_result.data)
                else:
                    page_data = evaluate_result.data

            # Step 3: Format into schema.json structure
            formatted_result = self._format_to_schema(
                page_data,
                snapshot_result.data,
                session_id
            )

            logger.info("Page analysis completed",
                       session_id=session_id,
                       elements_found=len(formatted_result.get("actions", [])))

            return formatted_result

        except Exception as e:
            logger.error("Page analysis failed", error=str(e), session_id=session_id)
            return {
                "error": "Page analysis failed",
                "details": str(e)
            }

    def _parse_snapshot_only(self, snapshot_data: str) -> Dict[str, Any]:
        """
        Fallback: Parse only the accessibility snapshot if JS evaluation fails.

        Args:
            snapshot_data: Accessibility tree from browser_snapshot

        Returns:
            Basic page data
        """
        lines = snapshot_data.strip().split('\n') if isinstance(snapshot_data, str) else []
        url = lines[0] if lines else "Unknown"

        elements = []
        for line in lines[1:]:
            if line.strip():
                elements.append({"raw": line.strip()})

        return {
            "url": url,
            "title": "Unknown",
            "totalElements": len(elements),
            "interactiveElements": elements,
            "forms": []
        }

    def _format_to_schema(
        self,
        page_data: Dict[str, Any],
        snapshot_data: str,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Format extracted data into schema.json structure.

        Args:
            page_data: Data from JavaScript evaluation
            snapshot_data: Raw accessibility snapshot
            session_id: Session ID

        Returns:
            Formatted JSON matching schema.json
        """
        from datetime import datetime

        interactive_elements = page_data.get("interactiveElements", [])
        forms = page_data.get("forms", [])
        url = page_data.get("url", "Unknown")

        # Build actions list
        actions = []
        step_id = 1

        # Add navigation action (always available)
        actions.append({
            "stepId": step_id,
            "actionType": "navigate",
            "description": f"Navigate to {url}",
            "params": {
                "url": url
            }
        })
        step_id += 1

        # Add actions for buttons
        for elem in interactive_elements:
            if elem.get("tagName") == "button" or elem.get("type") == "button":
                actions.append({
                    "stepId": step_id,
                    "actionType": "click",
                    "description": f"Click button: {elem.get('text', 'Unknown')}",
                    "params": {
                        "elementId": elem.get("id"),
                        "selectors": {
                            "css": f"#{elem['id']}" if elem.get("id") else f".{elem['classes'][0]}" if elem.get("classes") else None,
                            "text": elem.get("text")
                        },
                        "timeout": 5000
                    }
                })
                step_id += 1

        # Add actions for links
        for elem in interactive_elements:
            if elem.get("tagName") == "a" and elem.get("href"):
                actions.append({
                    "stepId": step_id,
                    "actionType": "click",
                    "description": f"Navigate to link: {elem.get('text', 'Link')}",
                    "params": {
                        "elementId": elem.get("id"),
                        "selectors": {
                            "css": f"a[href='{elem['href']}']",
                            "text": elem.get("text")
                        },
                        "url": elem.get("href")
                    }
                })
                step_id += 1

        # Add actions for form fields
        for elem in interactive_elements:
            if elem.get("tagName") in ["input", "textarea"] and elem.get("type") != "submit":
                actions.append({
                    "stepId": step_id,
                    "actionType": "type",
                    "description": f"Enter text in: {elem.get('placeholder') or elem.get('name') or 'field'}",
                    "params": {
                        "elementId": elem.get("id"),
                        "selectors": {
                            "css": f"#{elem['id']}" if elem.get("id") else f"input[name='{elem['name']}']" if elem.get("name") else None,
                            "text": elem.get("placeholder")
                        },
                        "value": "<user_input>"
                    }
                })
                step_id += 1

        # Add screenshot action
        actions.append({
            "stepId": step_id,
            "actionType": "screenshot",
            "description": "Capture page screenshot",
            "params": {
                "timeout": 1000
            }
        })

        # Build complete response
        return {
            "flowId": f"page-analysis-{session_id[:8]}",
            "name": f"Page Analysis: {page_data.get('title', 'Unknown')}",
            "description": f"Automated analysis of {url}",
            "startUrl": url,
            "analyzedAt": datetime.utcnow().isoformat() + "Z",
            "pageInfo": {
                "url": url,
                "title": page_data.get("title", "Unknown"),
                "totalElements": page_data.get("totalElements", 0),
                "interactiveElementsCount": len(interactive_elements),
                "formsCount": len(forms)
            },
            "elements": {
                "interactive": interactive_elements[:20],  # Limit to first 20
                "forms": forms,
                "snapshot": snapshot_data.split('\n')[:50] if isinstance(snapshot_data, str) else []  # Include raw snapshot (limited)
            },
            "actions": actions,
            "userCanDo": self._generate_user_capabilities(actions),
            "return": {
                "format": "json",
                "fields": ["url", "title", "elements", "actions"],
                "outputs": []
            }
        }

    def _generate_user_capabilities(self, actions: List[Dict[str, Any]]) -> List[str]:
        """
        Generate human-readable list of what user can do on this page.

        Args:
            actions: List of possible actions

        Returns:
            List of capability descriptions
        """
        capabilities = []

        action_types = {}
        for action in actions:
            action_type = action["actionType"]
            if action_type not in action_types:
                action_types[action_type] = []
            action_types[action_type].append(action)

        if "click" in action_types:
            count = len(action_types["click"])
            capabilities.append(f"Click {count} buttons/links on the page")

        if "type" in action_types:
            count = len(action_types["type"])
            capabilities.append(f"Enter text in {count} input fields")

        if "navigate" in action_types:
            capabilities.append("Navigate to different pages")

        if "screenshot" in action_types:
            capabilities.append("Capture screenshots")

        if not capabilities:
            capabilities.append("View page content (no interactive elements found)")

        return capabilities


# Global page analyzer instance
page_analyzer = PageAnalyzer()
