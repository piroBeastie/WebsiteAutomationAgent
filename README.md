# Smart Website Automation Agent

A small browser automation agent (Python + Playwright) that works on **any**
website — the shadcn page in the assignment is just one example.

The agent exposes the primitive tools required by the assignment and adds a
smart `fill_form(task)` planner that understands forms on any page.

## Required tools (all implemented in `agent.py`)

- `open_browser()`
- `navigate_to_url(url)`
- `take_screenshot(path)`
- `click_on_screen(x, y)`
- `double_click(x, y)`
- `send_keys(text)`
- `scroll(dy)`

## What makes it "smart" (works on any site)

`fill_form(task)` takes a dictionary like `{"name": "...", "description": "..."}`
and figures out which input on the page corresponds to each key:

1. **Scan** — JavaScript runs in the page and collects every visible
   `<input>` and `<textarea>` along with its `label`, `placeholder`,
   `name`, `id`, `aria-label`, and on-screen coordinates.
2. **Match** — each task key (e.g. `"name"`) is expanded with synonyms
   (`name`, `fullname`, `username`, `your name`, …) and scored against
   every field's metadata. The highest scoring field wins.
3. **Act** — the agent uses the primitive tools `click_on_screen(x, y)` and
   `send_keys(text)` to fill the field, just like a vision-based agent.

The matcher already knows: name, description, email, phone, address,
subject, password. Add a new entry to `SYNONYMS` in [agent.py](agent.py)
to teach it new field types.

## Setup

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## Run

```bash
python main.py
```

Edit `URL` and `TASK` at the top of [main.py](main.py) to point the agent at
any other form on the web. For example:

```python
URL = "https://www.w3schools.com/html/html_forms.asp"
TASK = {"name": "Aditya", "email": "me@example.com"}
```

Outputs `01_loaded.png` and `02_filled.png`.

## Architecture

```
+--------------------+
|      main.py       |  picks the URL and the task dict
+----------+---------+
           |
+----------v-----------------------------+
|   Agent (agent.py)                    |
|   - primitive tools (open, click, ...) |
|   - scan_fields()  : DOM -> metadata   |
|   - _score()       : keyword matching  |
|   - fill_form()    : plan + act        |
+----------+-----------------------------+
           |
+----------v---------+
|   Playwright /     |
|   real Chromium    |
+--------------------+
```

The primitive tools are decoupled from the planner. You can swap
`fill_form` for an LLM-driven planner (Browser Use / OpenAI Agents SDK)
without changing the tool layer.

## Error handling

- `scan_fields` ignores hidden, off-screen, and non-text inputs.
- If no field matches a task key the agent logs it and moves on instead
  of crashing.
- `try/finally` guarantees the browser closes even on failure.
- Element lookup is done via Playwright's evaluated DOM snapshot, so a
  redesigned page does not break hardcoded selectors.
