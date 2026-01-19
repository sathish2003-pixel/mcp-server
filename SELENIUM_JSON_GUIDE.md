## ✅ SELENIUM JSON EXTRACTOR - YOUR REAL GOAL!

This is what you ACTUALLY need! Extract complete element data using MCP Playwright and feed it to your Selenium code.

---

## What You Get

### Complete Element Data for Selenium:
- ✅ **XPath** (absolute, relative, by ID, by name, by class)
- ✅ **CSS Selectors** (simple, by ID, by class, by tag)
- ✅ **All Attributes** (id, class, name, data-*, aria-*, custom attributes)
- ✅ **Text Content** (text, innerText, value, placeholder)
- ✅ **Element State** (checked, disabled, readonly, required)
- ✅ **Coordinates** (x, y, width, height, visibility)
- ✅ **Parent Information** (parent tag, parent ID, parent class)
- ✅ **Computed Styles** (display, visibility, colors, fonts)

---

## How to Use

### Step 1: Navigate to any website
```
go to https://example.com
```

### Step 2: Extract for Selenium
```
extract for selenium
```

OR use any of these keywords:
- "selenium"
- "selenium json"
- "xpath"
- "get xpath"
- "css selector"
- "selenium automation"

---

## JSON Output Structure

```json
{
  "extractedAt": "2026-01-18T10:30:00.000Z",
  "pageInfo": {
    "url": "https://example.com",
    "title": "Example Page",
    "totalElements": 245,
    "viewport": {
      "width": 1920,
      "height": 1080,
      "scrollX": 0,
      "scrollY": 0
    }
  },
  "statistics": {
    "buttons": 15,
    "links": 67,
    "inputs": 12,
    "selects": 3,
    "textareas": 2,
    "forms": 1,
    "images": 45,
    "tables": 2,
    "divs": 89,
    "spans": 34,
    "labels": 10,
    "other": 23
  },
  "elementsByType": {
    "buttons": [
      {
        "index": 5,
        "tagName": "button",
        "type": "submit",

        "id": "login-btn",
        "name": "loginButton",
        "className": "btn btn-primary hover:bg-blue-700",
        "classes": ["btn", "btn-primary", "hover:bg-blue-700"],

        "xpath": {
          "absolute": "/html/body/div[1]/form/button[1]",
          "relative": "//button[@id='login-btn']",
          "byId": "//*[@id='login-btn']",
          "byName": "//button[@name='loginButton']",
          "byClass": "//button[@class='btn btn-primary hover:bg-blue-700']"
        },

        "cssSelector": {
          "simple": "button#login-btn.btn.btn-primary",
          "byId": "#login-btn",
          "byClass": ".btn.btn-primary.hover\\:bg-blue-700",
          "byTag": "button"
        },

        "attributes": {
          "id": "login-btn",
          "class": "btn btn-primary hover:bg-blue-700",
          "type": "submit",
          "name": "loginButton",
          "data-testid": "login-button",
          "aria-label": "Login to your account"
        },

        "text": "Login",
        "innerText": "Login",
        "value": null,
        "placeholder": null,

        "disabled": false,
        "required": false,

        "ariaLabel": "Login to your account",
        "ariaRole": "button",
        "ariaHidden": null,

        "dataset": {
          "testid": "login-button",
          "action": "login"
        },

        "coordinates": {
          "x": 326,
          "y": 287,
          "left": 266,
          "top": 267,
          "width": 120,
          "height": 40
        },

        "visible": true,
        "inViewport": true,

        "styles": {
          "display": "block",
          "visibility": "visible",
          "opacity": "1",
          "backgroundColor": "rgb(37, 99, 235)",
          "color": "rgb(255, 255, 255)",
          "fontSize": "14px",
          "fontWeight": "500"
        },

        "parentTagName": "form",
        "parentId": "login-form",
        "parentClass": "auth-form"
      }
      // ... more buttons
    ],
    "inputs": [
      {
        "index": 3,
        "tagName": "input",
        "type": "email",

        "id": "email",
        "name": "email",
        "className": "form-control rounded",
        "classes": ["form-control", "rounded"],

        "xpath": {
          "absolute": "/html/body/div[1]/form/input[1]",
          "relative": "//input[@id='email']",
          "byId": "//*[@id='email']",
          "byName": "//input[@name='email']",
          "byClass": "//input[@class='form-control rounded']"
        },

        "cssSelector": {
          "simple": "input#email.form-control.rounded",
          "byId": "#email",
          "byClass": ".form-control.rounded",
          "byTag": "input"
        },

        "attributes": {
          "id": "email",
          "name": "email",
          "type": "email",
          "class": "form-control rounded",
          "placeholder": "Enter your email",
          "required": "true",
          "autocomplete": "email",
          "pattern": "[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}$",
          "minlength": "5",
          "maxlength": "100"
        },

        "text": "",
        "innerText": "",
        "value": "",
        "placeholder": "Enter your email",

        "required": true,
        "disabled": false,
        "readonly": false,

        "ariaLabel": "Email address",
        "ariaRole": null,

        "coordinates": {
          "x": 326,
          "y": 200,
          "width": 300,
          "height": 40
        },

        "visible": true,
        "inViewport": true,

        "parentTagName": "form",
        "parentId": "login-form"
      }
      // ... more inputs
    ],
    "links": [
      {
        "index": 8,
        "tagName": "a",

        "id": "home-link",
        "className": "nav-link active",
        "classes": ["nav-link", "active"],

        "xpath": {
          "absolute": "/html/body/nav/ul/li[1]/a",
          "relative": "//a[@id='home-link']",
          "byId": "//*[@id='home-link']",
          "byClass": "//a[@class='nav-link active']"
        },

        "cssSelector": {
          "simple": "a#home-link.nav-link.active",
          "byId": "#home-link",
          "byClass": ".nav-link.active",
          "byTag": "a"
        },

        "text": "HOME",
        "href": "https://example.com/",
        "target": "_self",

        "visible": true,
        "coordinates": {
          "x": 200,
          "y": 80
        }
      }
      // ... more links
    ],
    "forms": [...],
    "selects": [...],
    "textareas": [...]
  },
  "allElements": [
    // ALL elements in one flat array (same structure as above)
  ],
  "seleniumUsage": {
    "findByXPath": "driver.find_element(By.XPATH, element['xpath']['relative'])",
    "findById": "driver.find_element(By.ID, element['id'])",
    "findByName": "driver.find_element(By.NAME, element['name'])",
    "findByCssSelector": "driver.find_element(By.CSS_SELECTOR, element['cssSelector']['simple'])",
    "findByClassName": "driver.find_element(By.CLASS_NAME, element['classes'][0])"
  }
}
```

---

## Using in Your Selenium Code

### Example 1: Find and Click Button

```python
import json
from selenium import webdriver
from selenium.webdriver.common.by import By

# Load JSON
with open('page_elements.json', 'r') as f:
    data = json.load(f)

driver = webdriver.Chrome()
driver.get(data['pageInfo']['url'])

# Get login button
login_button = data['elementsByType']['buttons'][0]  # First button

# Find using XPath (most reliable)
element = driver.find_element(By.XPATH, login_button['xpath']['relative'])
element.click()

# OR find by ID
if login_button['id']:
    element = driver.find_element(By.ID, login_button['id'])
    element.click()

# OR find by CSS Selector
element = driver.find_element(By.CSS_SELECTOR, login_button['cssSelector']['simple'])
element.click()
```

### Example 2: Fill Form

```python
# Get all inputs
inputs = data['elementsByType']['inputs']

for input_field in inputs:
    if input_field['name'] == 'email':
        # Fill email field
        element = driver.find_element(By.XPATH, input_field['xpath']['relative'])
        element.send_keys('user@test.com')

    elif input_field['name'] == 'password':
        # Fill password field
        element = driver.find_element(By.XPATH, input_field['xpath']['relative'])
        element.send_keys('password123')
```

### Example 3: Loop Through All Buttons

```python
# Click all visible buttons
buttons = data['elementsByType']['buttons']

for button in buttons:
    if button['visible'] and not button['disabled']:
        print(f"Button: {button['text']}")
        print(f"  XPath: {button['xpath']['relative']}")
        print(f"  CSS: {button['cssSelector']['simple']}")
        print(f"  ID: {button['id']}")
        print(f"  Classes: {button['classes']}")

        # Click it
        element = driver.find_element(By.XPATH, button['xpath']['relative'])
        element.click()
```

### Example 4: Find by Data Attribute

```python
# Find button with data-testid="login-button"
for button in data['elementsByType']['buttons']:
    if button['dataset'].get('testid') == 'login-button':
        element = driver.find_element(By.XPATH, button['xpath']['relative'])
        element.click()
        break
```

### Example 5: Check Element State

```python
# Find all required inputs
required_inputs = [
    inp for inp in data['elementsByType']['inputs']
    if inp['required']
]

print(f"Found {len(required_inputs)} required fields")

# Fill them
for inp in required_inputs:
    element = driver.find_element(By.XPATH, inp['xpath']['relative'])
    element.send_keys('test_value')
```

### Example 6: Find Elements in Viewport

```python
# Get only visible elements in current viewport
visible_buttons = [
    btn for btn in data['elementsByType']['buttons']
    if btn['visible'] and btn['inViewport']
]

for btn in visible_buttons:
    element = driver.find_element(By.XPATH, btn['xpath']['relative'])
    element.click()
```

---

## JSON Contains Everything You Need

### For Each Element:

**Identifiers:**
- `id` - Element ID
- `name` - Element name
- `className` - Full class string
- `classes` - Array of individual classes

**Selectors (ALL variations):**
- `xpath.absolute` - Full XPath from root
- `xpath.relative` - Short XPath (most common)
- `xpath.byId` - XPath using ID
- `xpath.byName` - XPath using name
- `xpath.byClass` - XPath using class
- `cssSelector.simple` - Full CSS selector
- `cssSelector.byId` - CSS by ID only
- `cssSelector.byClass` - CSS by class only
- `cssSelector.byTag` - Just tag name

**Attributes:**
- `attributes` - Object with ALL attributes
- `dataset` - All data-* attributes
- `ariaLabel`, `ariaRole`, `ariaHidden` - ARIA attributes

**Content:**
- `text` - Element text content
- `innerText` - Inner text
- `value` - Input value
- `placeholder` - Placeholder text

**State:**
- `visible` - Is element visible?
- `inViewport` - Is element in current viewport?
- `disabled` - Is element disabled?
- `required` - Is field required?
- `checked` - Is checkbox/radio checked?
- `selected` - Is option selected?

**Position:**
- `coordinates.x`, `coordinates.y` - Center point
- `coordinates.left`, `coordinates.top` - Top-left corner
- `coordinates.width`, `coordinates.height` - Dimensions

**Styling:**
- `styles.display`, `styles.visibility`, `styles.opacity`
- `styles.backgroundColor`, `styles.color`
- `styles.fontSize`, `styles.fontWeight`

**Hierarchy:**
- `parentTagName` - Parent element tag
- `parentId` - Parent element ID
- `parentClass` - Parent element class

---

## When to Use Each Selector

### XPath (Most Reliable)
```python
# Use when element has unique attribute
driver.find_element(By.XPATH, "//button[@id='login-btn']")

# Use for relative position
driver.find_element(By.XPATH, "//form[@id='login-form']/button[1]")

# Use for text content
driver.find_element(By.XPATH, "//button[contains(text(), 'Login')]")
```

### CSS Selector (Faster)
```python
# Use when element has ID
driver.find_element(By.CSS_SELECTOR, "#login-btn")

# Use for classes
driver.find_element(By.CSS_SELECTOR, ".btn.btn-primary")

# Use for combinations
driver.find_element(By.CSS_SELECTOR, "button#login-btn.btn-primary")
```

### ID (Simplest)
```python
# Use when element has unique ID
driver.find_element(By.ID, "login-btn")
```

### Name (For Forms)
```python
# Use for form fields
driver.find_element(By.NAME, "email")
```

### Class Name (For Styled Elements)
```python
# Use when element has unique class
driver.find_element(By.CLASS_NAME, "btn-primary")
```

---

## Complete Workflow

### 1. Extract JSON
```
User: go to https://example.com
User: extract for selenium
```

### 2. Save JSON
AI returns complete JSON → Save as `page_elements.json`

### 3. Use in Selenium
```python
import json
from selenium import webdriver
from selenium.webdriver.common.by import By

# Load extracted data
with open('page_elements.json', 'r') as f:
    page_data = json.load(f)

driver = webdriver.Chrome()
driver.get(page_data['pageInfo']['url'])

# Use any element
for button in page_data['elementsByType']['buttons']:
    if button['text'] == 'Login':
        element = driver.find_element(By.XPATH, button['xpath']['relative'])
        element.click()
        break
```

---

## Advantages Over Manual Extraction

| Manual | Using This Tool |
|--------|----------------|
| ❌ Inspect each element | ✅ Extract ALL at once |
| ❌ Copy XPath manually | ✅ All XPath variations auto-generated |
| ❌ Miss hidden attributes | ✅ ALL attributes captured |
| ❌ No visibility info | ✅ Visibility + viewport included |
| ❌ No parent info | ✅ Full hierarchy |
| ❌ Tedious and error-prone | ✅ Accurate and complete |
| ❌ Takes hours | ✅ Takes seconds |

---

## Try It Now!

```
Step 1: go to https://skilltap.skillrank.io
Step 2: extract for selenium
Step 3: Copy JSON
Step 4: Use in your Selenium scripts!
```

You'll get complete JSON with:
- ✅ XPath for every element
- ✅ CSS selectors for every element
- ✅ All attributes
- ✅ Real, accurate data from MCP Playwright

**THIS IS EXACTLY WHAT YOU NEED FOR YOUR SELENIUM AUTOMATION!** 🎯
