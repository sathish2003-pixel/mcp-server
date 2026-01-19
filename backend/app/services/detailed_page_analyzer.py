"""
Detailed Page Analyzer - Comprehensive page analysis using multiple MCP Playwright tools.

This analyzer uses ALL available Playwright MCP tools to extract maximum detail:
- browser_snapshot: Get accessibility tree
- browser_evaluate: Execute multiple JavaScript extraction scripts
- browser_network_requests: Get all network calls
- browser_console_messages: Get console logs
"""
import json
import structlog
from typing import Dict, Any, List, Optional
from .mcp_client import mcp_client

logger = structlog.get_logger()


class DetailedPageAnalyzer:
    """Extracts comprehensive page information using Playwright MCP tools."""

    async def analyze_page_detailed(
        self,
        session_id: str,
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Perform comprehensive page analysis using multiple MCP tools.

        Args:
            session_id: Session ID for MCP client
            url: Optional URL (if not provided, analyzes current page)

        Returns:
            Detailed JSON with all page information
        """
        try:
            logger.info("Starting detailed page analysis", session_id=session_id)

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

            # Step 2: Extract ALL interactive elements with detailed properties
            js_extract_all_elements = """
            () => {
                const result = {
                    url: window.location.href,
                    title: document.title,
                    meta: {
                        description: document.querySelector('meta[name="description"]')?.content || '',
                        keywords: document.querySelector('meta[name="keywords"]')?.content || '',
                        viewport: document.querySelector('meta[name="viewport"]')?.content || '',
                        charset: document.characterSet
                    },
                    buttons: [],
                    links: [],
                    inputs: [],
                    selects: [],
                    textareas: [],
                    forms: [],
                    images: [],
                    videos: [],
                    iframes: [],
                    scripts: [],
                    styles: []
                };

                // Extract ALL buttons
                document.querySelectorAll('button, [role="button"], input[type="button"], input[type="submit"]').forEach((btn, index) => {
                    const rect = btn.getBoundingClientRect();
                    result.buttons.push({
                        index: index,
                        tagName: btn.tagName.toLowerCase(),
                        type: btn.type || 'button',
                        id: btn.id || null,
                        classes: Array.from(btn.classList),
                        text: btn.textContent?.trim() || btn.value || '',
                        name: btn.name || null,
                        disabled: btn.disabled,
                        ariaLabel: btn.getAttribute('aria-label'),
                        ariaRole: btn.getAttribute('role'),
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height)
                        },
                        visible: rect.width > 0 && rect.height > 0 && window.getComputedStyle(btn).display !== 'none',
                        styles: {
                            backgroundColor: window.getComputedStyle(btn).backgroundColor,
                            color: window.getComputedStyle(btn).color,
                            fontSize: window.getComputedStyle(btn).fontSize
                        }
                    });
                });

                // Extract ALL links
                document.querySelectorAll('a').forEach((link, index) => {
                    const rect = link.getBoundingClientRect();
                    result.links.push({
                        index: index,
                        id: link.id || null,
                        classes: Array.from(link.classList),
                        text: link.textContent?.trim() || '',
                        href: link.href,
                        hrefRelative: link.getAttribute('href'),
                        target: link.target || '_self',
                        ariaLabel: link.getAttribute('aria-label'),
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height)
                        },
                        visible: rect.width > 0 && rect.height > 0 && window.getComputedStyle(link).display !== 'none'
                    });
                });

                // Extract ALL input fields
                document.querySelectorAll('input').forEach((input, index) => {
                    const rect = input.getBoundingClientRect();
                    result.inputs.push({
                        index: index,
                        type: input.type,
                        id: input.id || null,
                        name: input.name || null,
                        classes: Array.from(input.classList),
                        placeholder: input.placeholder || null,
                        value: input.value || null,
                        required: input.required,
                        disabled: input.disabled,
                        readonly: input.readOnly,
                        minLength: input.minLength > 0 ? input.minLength : null,
                        maxLength: input.maxLength < 524288 ? input.maxLength : null,
                        pattern: input.pattern || null,
                        ariaLabel: input.getAttribute('aria-label'),
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height)
                        },
                        visible: rect.width > 0 && rect.height > 0 && window.getComputedStyle(input).display !== 'none'
                    });
                });

                // Extract ALL select dropdowns
                document.querySelectorAll('select').forEach((select, index) => {
                    const rect = select.getBoundingClientRect();
                    result.selects.push({
                        index: index,
                        id: select.id || null,
                        name: select.name || null,
                        classes: Array.from(select.classList),
                        required: select.required,
                        disabled: select.disabled,
                        multiple: select.multiple,
                        options: Array.from(select.options).map(opt => ({
                            value: opt.value,
                            text: opt.text,
                            selected: opt.selected
                        })),
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2)
                        },
                        visible: rect.width > 0 && rect.height > 0
                    });
                });

                // Extract ALL textareas
                document.querySelectorAll('textarea').forEach((textarea, index) => {
                    const rect = textarea.getBoundingClientRect();
                    result.textareas.push({
                        index: index,
                        id: textarea.id || null,
                        name: textarea.name || null,
                        classes: Array.from(textarea.classList),
                        placeholder: textarea.placeholder || null,
                        value: textarea.value || null,
                        required: textarea.required,
                        disabled: textarea.disabled,
                        readonly: textarea.readOnly,
                        rows: textarea.rows,
                        cols: textarea.cols,
                        coordinates: {
                            x: Math.round(rect.left + rect.width / 2),
                            y: Math.round(rect.top + rect.height / 2)
                        },
                        visible: rect.width > 0 && rect.height > 0
                    });
                });

                // Extract ALL forms with complete structure
                document.querySelectorAll('form').forEach((form, index) => {
                    result.forms.push({
                        index: index,
                        id: form.id || null,
                        classes: Array.from(form.classList),
                        action: form.action,
                        method: form.method,
                        enctype: form.enctype,
                        fields: Array.from(form.elements).map((field, fieldIndex) => ({
                            index: fieldIndex,
                            tagName: field.tagName.toLowerCase(),
                            type: field.type,
                            name: field.name,
                            id: field.id,
                            required: field.required,
                            placeholder: field.placeholder || null,
                            value: field.value || null
                        }))
                    });
                });

                // Extract ALL images
                document.querySelectorAll('img').forEach((img, index) => {
                    result.images.push({
                        index: index,
                        src: img.src,
                        alt: img.alt,
                        title: img.title,
                        width: img.width,
                        height: img.height,
                        loading: img.loading
                    });
                });

                // Extract ALL videos
                document.querySelectorAll('video').forEach((video, index) => {
                    result.videos.push({
                        index: index,
                        src: video.src || video.currentSrc,
                        poster: video.poster,
                        controls: video.controls,
                        autoplay: video.autoplay,
                        loop: video.loop,
                        muted: video.muted
                    });
                });

                // Extract ALL iframes
                document.querySelectorAll('iframe').forEach((iframe, index) => {
                    result.iframes.push({
                        index: index,
                        src: iframe.src,
                        title: iframe.title,
                        width: iframe.width,
                        height: iframe.height
                    });
                });

                // Extract script sources
                document.querySelectorAll('script[src]').forEach((script, index) => {
                    result.scripts.push({
                        index: index,
                        src: script.src,
                        async: script.async,
                        defer: script.defer,
                        type: script.type
                    });
                });

                // Extract stylesheet links
                document.querySelectorAll('link[rel="stylesheet"]').forEach((link, index) => {
                    result.styles.push({
                        index: index,
                        href: link.href,
                        media: link.media
                    });
                });

                return result;
            }
            """

            evaluate_result = await mcp_client.call_tool(
                "browser_evaluate",
                {"function": js_extract_all_elements},
                session_id=session_id
            )

            if not evaluate_result.success:
                logger.warning("JavaScript evaluation failed",
                              error=evaluate_result.error)
                return {
                    "error": "JavaScript evaluation failed",
                    "details": evaluate_result.error,
                    "snapshot": snapshot_result.data
                }

            # Parse JSON if data is a string
            if isinstance(evaluate_result.data, str):
                try:
                    page_data = json.loads(evaluate_result.data)
                except json.JSONDecodeError as e:
                    logger.warning("Failed to parse evaluate result as JSON",
                                 error=str(e))
                    return {
                        "error": "Failed to parse JavaScript result",
                        "details": str(e),
                        "raw_data": evaluate_result.data[:500]
                    }
            else:
                page_data = evaluate_result.data

            # Step 3: Get network requests
            network_result = await mcp_client.call_tool(
                "browser_network_requests",
                {"includeStatic": False},
                session_id=session_id
            )

            network_requests = []
            if network_result.success:
                if isinstance(network_result.data, str):
                    try:
                        network_requests = json.loads(network_result.data)
                    except:
                        network_requests = []
                elif isinstance(network_result.data, list):
                    network_requests = network_result.data

            # Step 4: Get console messages
            console_result = await mcp_client.call_tool(
                "browser_console_messages",
                {"level": "info"},
                session_id=session_id
            )

            console_messages = []
            if console_result.success:
                if isinstance(console_result.data, str):
                    try:
                        console_messages = json.loads(console_result.data)
                    except:
                        console_messages = []
                elif isinstance(console_result.data, list):
                    console_messages = console_result.data

            # Step 5: Build comprehensive result
            from datetime import datetime

            detailed_result = {
                "analysisId": f"detailed-{session_id[:8]}",
                "analyzedAt": datetime.utcnow().isoformat() + "Z",
                "pageInfo": {
                    "url": page_data.get("url", "Unknown"),
                    "title": page_data.get("title", "Unknown"),
                    "meta": page_data.get("meta", {})
                },
                "statistics": {
                    "buttons": len(page_data.get("buttons", [])),
                    "links": len(page_data.get("links", [])),
                    "inputs": len(page_data.get("inputs", [])),
                    "selects": len(page_data.get("selects", [])),
                    "textareas": len(page_data.get("textareas", [])),
                    "forms": len(page_data.get("forms", [])),
                    "images": len(page_data.get("images", [])),
                    "videos": len(page_data.get("videos", [])),
                    "iframes": len(page_data.get("iframes", [])),
                    "scripts": len(page_data.get("scripts", [])),
                    "styles": len(page_data.get("styles", [])),
                    "networkRequests": len(network_requests),
                    "consoleMessages": len(console_messages)
                },
                "elements": {
                    "buttons": page_data.get("buttons", []),
                    "links": page_data.get("links", []),
                    "inputs": page_data.get("inputs", []),
                    "selects": page_data.get("selects", []),
                    "textareas": page_data.get("textareas", []),
                    "forms": page_data.get("forms", []),
                    "images": page_data.get("images", [])[:50],  # Limit images
                    "videos": page_data.get("videos", []),
                    "iframes": page_data.get("iframes", []),
                    "scripts": page_data.get("scripts", []),
                    "styles": page_data.get("styles", [])
                },
                "network": {
                    "requests": network_requests[:20]  # Limit to 20 requests
                },
                "console": {
                    "messages": console_messages[:20]  # Limit to 20 messages
                },
                "accessibilityTree": {
                    "snapshot": snapshot_result.data.split('\n')[:100] if isinstance(snapshot_result.data, str) else []
                }
            }

            logger.info("Detailed page analysis completed",
                       session_id=session_id,
                       buttons=len(page_data.get("buttons", [])),
                       links=len(page_data.get("links", [])),
                       inputs=len(page_data.get("inputs", [])),
                       forms=len(page_data.get("forms", [])))

            return detailed_result

        except Exception as e:
            logger.error("Detailed page analysis failed", error=str(e), session_id=session_id)
            return {
                "error": "Detailed page analysis failed",
                "details": str(e)
            }


# Global detailed page analyzer instance
detailed_page_analyzer = DetailedPageAnalyzer()
