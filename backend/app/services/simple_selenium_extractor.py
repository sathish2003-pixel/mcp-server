"""
Simple Selenium Extractor - Reliable extraction using simpler JavaScript.

Extracts essential data for Selenium without complex helper functions.
"""
import json
import structlog
from typing import Dict, Any, List, Optional
from .mcp_client import mcp_client

logger = structlog.get_logger()


class SimpleSeleniumExtractor:
    """Simple, reliable element extraction for Selenium."""

    async def extract(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Extract elements with simple, reliable JavaScript.

        Args:
            session_id: Session ID for MCP client

        Returns:
            JSON with XPath, CSS selectors, and attributes
        """
        try:
            logger.info("Starting simple Selenium extraction", session_id=session_id)

            # Simple JavaScript that focuses on essential data
            js_code = """
            () => {
                const elements = [];
                const allElements = document.querySelectorAll('*');

                allElements.forEach((el, idx) => {
                    const rect = el.getBoundingClientRect();
                    const tagName = el.tagName.toLowerCase();

                    // Get XPath
                    let xpath = '';
                    if (el.id) {
                        xpath = '//*[@id="' + el.id + '"]';
                    } else {
                        xpath = '/' + tagName;
                        if (el.className) {
                            xpath = '//' + tagName + '[@class="' + el.className + '"]';
                        }
                    }

                    // Get CSS selector
                    let css = tagName;
                    if (el.id) css = '#' + el.id;
                    else if (el.className) css = '.' + el.className.split(' ').join('.');

                    // Collect all attributes
                    const attrs = {};
                    for (let i = 0; i < el.attributes.length; i++) {
                        attrs[el.attributes[i].name] = el.attributes[i].value;
                    }

                    elements.push({
                        index: idx,
                        tag: tagName,
                        id: el.id || null,
                        name: el.name || null,
                        className: el.className || null,
                        classes: el.className ? el.className.split(' ').filter(c => c) : [],
                        xpath: xpath,
                        css: css,
                        text: (el.textContent || '').trim().substring(0, 100),
                        value: el.value || null,
                        href: el.href || null,
                        type: el.type || null,
                        visible: rect.width > 0 && rect.height > 0,
                        x: Math.round(rect.left + rect.width / 2),
                        y: Math.round(rect.top + rect.height / 2),
                        width: Math.round(rect.width),
                        height: Math.round(rect.height),
                        attrs: attrs
                    });
                });

                return {
                    url: window.location.href,
                    title: document.title,
                    total: elements.length,
                    elements: elements
                };
            }
            """

            evaluate_result = await mcp_client.call_tool(
                "browser_evaluate",
                {"function": js_code},
                session_id=session_id
            )

            if not evaluate_result.success:
                logger.error("Evaluation failed", error=evaluate_result.error)
                return {
                    "error": "Extraction failed",
                    "details": evaluate_result.error
                }

            # Parse result
            if isinstance(evaluate_result.data, str):
                if not evaluate_result.data.strip():
                    return {
                        "error": "Empty result",
                        "details": "JavaScript returned empty string"
                    }
                try:
                    data = json.loads(evaluate_result.data)
                except json.JSONDecodeError as e:
                    logger.error("JSON parse failed", error=str(e), preview=evaluate_result.data[:200])
                    return {
                        "error": "JSON parse failed",
                        "details": str(e)
                    }
            else:
                data = evaluate_result.data

            # Categorize by tag
            by_tag = {}
            for elem in data.get('elements', []):
                tag = elem['tag']
                if tag not in by_tag:
                    by_tag[tag] = []
                by_tag[tag].append(elem)

            result = {
                "url": data.get('url'),
                "title": data.get('title'),
                "totalElements": data.get('total'),
                "elements": data.get('elements', []),
                "byTag": by_tag,
                "buttons": by_tag.get('button', []),
                "links": by_tag.get('a', []),
                "inputs": by_tag.get('input', []),
                "forms": by_tag.get('form', []),
                "usage": {
                    "xpath": "driver.find_element(By.XPATH, element['xpath'])",
                    "css": "driver.find_element(By.CSS_SELECTOR, element['css'])",
                    "id": "driver.find_element(By.ID, element['id'])",
                    "name": "driver.find_element(By.NAME, element['name'])"
                }
            }

            logger.info("Simple extraction completed",
                       session_id=session_id,
                       total=data.get('total'))

            return result

        except Exception as e:
            logger.error("Extraction error", error=str(e), session_id=session_id)
            return {
                "error": "Extraction error",
                "details": str(e)
            }


# Global instance
simple_selenium_extractor = SimpleSeleniumExtractor()
