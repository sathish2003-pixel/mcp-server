"""
Selenium JSON Extractor - Extracts complete element details for Selenium automation.

Extracts:
- XPath (absolute and relative)
- CSS selectors
- All attributes (id, class, name, data-*, aria-*, etc.)
- Tag names
- Text content
- Element hierarchy
- Coordinates
- Visibility

Output: JSON that can be directly used in Selenium scripts
"""
import json
import structlog
from typing import Dict, Any, List, Optional
from .mcp_client import mcp_client

logger = structlog.get_logger()


class SeleniumJsonExtractor:
    """Extracts complete element information for Selenium automation."""

    async def extract_for_selenium(
        self,
        session_id: str,
        url: Optional[str] = None,
        element_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract ALL elements with complete Selenium-compatible selectors.

        Args:
            session_id: Session ID for MCP client
            url: Optional URL
            element_types: List of element types to extract (default: all interactive)

        Returns:
            Complete JSON with XPath, CSS selectors, attributes for Selenium
        """
        try:
            logger.info("Starting Selenium JSON extraction", session_id=session_id)

            # Step 1: Get page snapshot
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

            # Step 2: Execute comprehensive JavaScript extraction
            js_selenium_extractor = """
            () => {
                // Helper function to get XPath
                function getXPath(element) {
                    if (element.id !== '') {
                        return '//*[@id="' + element.id + '"]';
                    }
                    if (element === document.body) {
                        return '/html/body';
                    }

                    let ix = 0;
                    const siblings = element.parentNode ? element.parentNode.childNodes : [];

                    for (let i = 0; i < siblings.length; i++) {
                        const sibling = siblings[i];
                        if (sibling === element) {
                            const tagName = element.tagName.toLowerCase();
                            return getXPath(element.parentNode) + '/' + tagName + '[' + (ix + 1) + ']';
                        }
                        if (sibling.nodeType === 1 && sibling.tagName === element.tagName) {
                            ix++;
                        }
                    }
                }

                // Helper function to get relative XPath
                function getRelativeXPath(element) {
                    const attributes = [];

                    if (element.id) {
                        return '//' + element.tagName.toLowerCase() + '[@id="' + element.id + '"]';
                    }

                    if (element.className) {
                        const classes = element.className.split(' ').filter(c => c.trim());
                        if (classes.length > 0) {
                            return '//' + element.tagName.toLowerCase() + '[@class="' + element.className + '"]';
                        }
                    }

                    if (element.name) {
                        return '//' + element.tagName.toLowerCase() + '[@name="' + element.name + '"]';
                    }

                    // Use text content if unique
                    const text = element.textContent.trim();
                    if (text && text.length < 50 && text.length > 0) {
                        return '//' + element.tagName.toLowerCase() + '[contains(text(), "' + text.substring(0, 30) + '")]';
                    }

                    return getXPath(element);
                }

                // Helper to get all attributes
                function getAllAttributes(element) {
                    const attrs = {};
                    for (let i = 0; i < element.attributes.length; i++) {
                        const attr = element.attributes[i];
                        attrs[attr.name] = attr.value;
                    }
                    return attrs;
                }

                // Helper to get CSS selector
                function getCssSelector(element) {
                    if (element.id) {
                        return '#' + element.id;
                    }

                    let selector = element.tagName.toLowerCase();

                    if (element.className) {
                        const classes = element.className.split(' ').filter(c => c.trim());
                        if (classes.length > 0) {
                            selector += '.' + classes.join('.');
                        }
                    }

                    return selector;
                }

                // Extract ALL elements
                const allElements = document.querySelectorAll('*');
                const elements = [];

                allElements.forEach((element, index) => {
                    const rect = element.getBoundingClientRect();
                    const tagName = element.tagName.toLowerCase();

                    // Get computed styles
                    const styles = window.getComputedStyle(element);
                    const isVisible = rect.width > 0 && rect.height > 0 &&
                                    styles.display !== 'none' &&
                                    styles.visibility !== 'hidden' &&
                                    styles.opacity !== '0';

                    // Extract element details
                    const elementData = {
                        index: index,
                        tagName: tagName,
                        type: element.type || null,

                        // Identifiers
                        id: element.id || null,
                        name: element.name || null,
                        className: element.className || null,
                        classes: element.className ? element.className.split(' ').filter(c => c.trim()) : [],

                        // Selectors for Selenium
                        xpath: {
                            absolute: getXPath(element),
                            relative: getRelativeXPath(element),
                            byId: element.id ? '//*[@id="' + element.id + '"]' : null,
                            byName: element.name ? '//' + tagName + '[@name="' + element.name + '"]' : null,
                            byClass: element.className ? '//' + tagName + '[@class="' + element.className + '"]' : null
                        },
                        cssSelector: {
                            simple: getCssSelector(element),
                            byId: element.id ? '#' + element.id : null,
                            byClass: element.className ? '.' + element.className.split(' ').join('.') : null,
                            byTag: tagName
                        },

                        // All attributes
                        attributes: getAllAttributes(element),

                        // Text content
                        text: element.textContent ? element.textContent.trim().substring(0, 200) : '',
                        innerText: element.innerText ? element.innerText.trim().substring(0, 200) : '',
                        value: element.value || null,
                        placeholder: element.placeholder || null,

                        // Link specific
                        href: element.href || null,
                        target: element.target || null,

                        // Form specific
                        required: element.required || false,
                        disabled: element.disabled || false,
                        readonly: element.readOnly || false,

                        // ARIA attributes
                        ariaLabel: element.getAttribute('aria-label'),
                        ariaRole: element.getAttribute('role'),
                        ariaHidden: element.getAttribute('aria-hidden'),

                        // Data attributes
                        dataset: Object.assign({}, element.dataset),

                        // Position and visibility
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2),
                            left: Math.round(rect.left),
                            top: Math.round(rect.top),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height)
                        },
                        visible: isVisible,
                        inViewport: rect.top >= 0 && rect.left >= 0 &&
                                   rect.bottom <= window.innerHeight &&
                                   rect.right <= window.innerWidth,

                        // Computed styles (useful for Selenium)
                        styles: {
                            display: styles.display,
                            visibility: styles.visibility,
                            opacity: styles.opacity,
                            backgroundColor: styles.backgroundColor,
                            color: styles.color,
                            fontSize: styles.fontSize,
                            fontWeight: styles.fontWeight
                        },

                        // Element state
                        checked: element.checked || false,
                        selected: element.selected || false,

                        // Parent info
                        parentTagName: element.parentElement ? element.parentElement.tagName.toLowerCase() : null,
                        parentId: element.parentElement ? element.parentElement.id : null,
                        parentClass: element.parentElement ? element.parentElement.className : null
                    };

                    elements.push(elementData);
                });

                // Get page info
                return {
                    url: window.location.href,
                    title: document.title,
                    totalElements: elements.length,
                    viewport: {
                        width: window.innerWidth,
                        height: window.innerHeight,
                        scrollX: window.scrollX,
                        scrollY: window.scrollY
                    },
                    elements: elements
                };
            }
            """

            evaluate_result = await mcp_client.call_tool(
                "browser_evaluate",
                {"function": js_selenium_extractor},
                session_id=session_id
            )

            if not evaluate_result.success:
                logger.error("JavaScript evaluation failed", error=evaluate_result.error)
                return {
                    "error": "Failed to extract elements",
                    "details": evaluate_result.error
                }

            # Log what we got back
            logger.info("Evaluate result type", data_type=type(evaluate_result.data).__name__)
            if evaluate_result.data:
                logger.info("Evaluate result preview", preview=str(evaluate_result.data)[:200])
            else:
                logger.warning("Evaluate result is empty or None")

            # Parse JSON if string
            if isinstance(evaluate_result.data, str):
                if not evaluate_result.data or evaluate_result.data.strip() == "":
                    logger.error("Evaluate returned empty string")
                    return {
                        "error": "JavaScript returned empty result",
                        "details": "The browser_evaluate tool returned an empty string. The page might not be fully loaded or JavaScript execution failed."
                    }
                try:
                    page_data = json.loads(evaluate_result.data)
                except json.JSONDecodeError as e:
                    logger.error("Failed to parse JSON", error=str(e), data_preview=evaluate_result.data[:500])
                    return {
                        "error": "Failed to parse extraction result",
                        "details": f"JSON decode error: {str(e)}. Data preview: {evaluate_result.data[:200]}"
                    }
            elif evaluate_result.data is None:
                logger.error("Evaluate result is None")
                return {
                    "error": "JavaScript returned null",
                    "details": "The browser_evaluate tool returned null. Check if the page is fully loaded."
                }
            else:
                page_data = evaluate_result.data

            # Step 3: Categorize elements by type for easy Selenium usage
            elements_by_type = {
                "buttons": [],
                "links": [],
                "inputs": [],
                "selects": [],
                "textareas": [],
                "forms": [],
                "images": [],
                "tables": [],
                "divs": [],
                "spans": [],
                "labels": [],
                "other": []
            }

            for elem in page_data.get("elements", []):
                tag = elem.get("tagName")

                if tag == "button" or elem.get("type") == "button" or elem.get("type") == "submit":
                    elements_by_type["buttons"].append(elem)
                elif tag == "a":
                    elements_by_type["links"].append(elem)
                elif tag == "input":
                    elements_by_type["inputs"].append(elem)
                elif tag == "select":
                    elements_by_type["selects"].append(elem)
                elif tag == "textarea":
                    elements_by_type["textareas"].append(elem)
                elif tag == "form":
                    elements_by_type["forms"].append(elem)
                elif tag == "img":
                    elements_by_type["images"].append(elem)
                elif tag == "table":
                    elements_by_type["tables"].append(elem)
                elif tag == "div":
                    elements_by_type["divs"].append(elem)
                elif tag == "span":
                    elements_by_type["spans"].append(elem)
                elif tag == "label":
                    elements_by_type["labels"].append(elem)
                else:
                    elements_by_type["other"].append(elem)

            # Step 4: Build Selenium-ready JSON
            from datetime import datetime

            selenium_json = {
                "extractedAt": datetime.utcnow().isoformat() + "Z",
                "pageInfo": {
                    "url": page_data.get("url"),
                    "title": page_data.get("title"),
                    "totalElements": page_data.get("totalElements"),
                    "viewport": page_data.get("viewport")
                },
                "statistics": {
                    "buttons": len(elements_by_type["buttons"]),
                    "links": len(elements_by_type["links"]),
                    "inputs": len(elements_by_type["inputs"]),
                    "selects": len(elements_by_type["selects"]),
                    "textareas": len(elements_by_type["textareas"]),
                    "forms": len(elements_by_type["forms"]),
                    "images": len(elements_by_type["images"]),
                    "tables": len(elements_by_type["tables"]),
                    "divs": len(elements_by_type["divs"]),
                    "spans": len(elements_by_type["spans"]),
                    "labels": len(elements_by_type["labels"]),
                    "other": len(elements_by_type["other"])
                },
                "elementsByType": elements_by_type,
                "allElements": page_data.get("elements", []),
                "seleniumUsage": {
                    "findByXPath": "driver.find_element(By.XPATH, element['xpath']['relative'])",
                    "findById": "driver.find_element(By.ID, element['id'])",
                    "findByName": "driver.find_element(By.NAME, element['name'])",
                    "findByCssSelector": "driver.find_element(By.CSS_SELECTOR, element['cssSelector']['simple'])",
                    "findByClassName": "driver.find_element(By.CLASS_NAME, element['classes'][0])"
                }
            }

            logger.info("Selenium JSON extraction completed",
                       session_id=session_id,
                       total_elements=page_data.get("totalElements"),
                       buttons=len(elements_by_type["buttons"]),
                       inputs=len(elements_by_type["inputs"]))

            return selenium_json

        except Exception as e:
            logger.error("Selenium extraction failed", error=str(e), session_id=session_id)
            return {
                "error": "Selenium extraction failed",
                "details": str(e)
            }


# Global instance
selenium_json_extractor = SeleniumJsonExtractor()
