"""
Smart Website Automation Agent
-------------------------------
A small set of primitive browser tools + a smart `fill_form` planner that
works on ANY website, not just one hardcoded page.

How the smart part works:
  1. Scan the page for every visible <input> and <textarea>.
  2. For each one, collect its label / placeholder / name / id / aria-label.
  3. Given a task like {"name": "...", "description": "..."}, score every
     field against every task key with simple keyword matching and pick
     the best match.
  4. Use the primitive tools (click_on_screen + send_keys) to fill it in,
     the same way a vision agent would.
"""

from playwright.sync_api import sync_playwright


# Synonyms used by the smart matcher. Add more keys here to teach the
# agent new field types. Works on any site.
SYNONYMS = {
    "name":        ["name", "fullname", "full name", "username", "your name", "first name"],
    "description": ["description", "bio", "about", "yourself", "details", "message", "tell us"],
    "email":       ["email", "e-mail", "mail"],
    "phone":       ["phone", "mobile", "tel", "contact number"],
    "address":     ["address", "street", "location"],
    "subject":     ["subject", "title", "topic"],
    "password":    ["password", "passcode", "pwd"],
}


class Agent:
    def __init__(self, headless=False):
        self.headless = headless
        self.pw = None
        self.browser = None
        self.page = None

    # ---------- Primitive tools (required by the assignment) ----------

    def open_browser(self):
        print("[tool] open_browser")
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=self.headless)
        self.page = self.browser.new_page(viewport={"width": 1280, "height": 800})

    def navigate_to_url(self, url):
        print(f"[tool] navigate_to_url -> {url}")
        self.page.goto(url, wait_until="domcontentloaded")
        self.page.wait_for_timeout(1500)

    def take_screenshot(self, path="screenshot.png"):
        print(f"[tool] take_screenshot -> {path}")
        self.page.screenshot(path=path, full_page=True)
        return path

    def click_on_screen(self, x, y):
        print(f"[tool] click_on_screen ({x}, {y})")
        self.page.mouse.click(x, y)
        self.page.wait_for_timeout(400)

    def double_click(self, x, y):
        print(f"[tool] double_click ({x}, {y})")
        self.page.mouse.dblclick(x, y)
        self.page.wait_for_timeout(400)

    def send_keys(self, text):
        print(f"[tool] send_keys -> {text!r}")
        self.page.keyboard.type(text, delay=30)

    def scroll(self, dy=400):
        print(f"[tool] scroll dy={dy}")
        self.page.mouse.wheel(0, dy)
        self.page.wait_for_timeout(300)

    def close(self):
        print("[tool] close")
        if self.browser:
            self.browser.close()
        if self.pw:
            self.pw.stop()

    # ---------- Smart layer ----------

    def scan_fields(self):
        """Return a list of dicts describing every visible input/textarea."""
        script = """
        () => {
          const out = [];
          const nodes = document.querySelectorAll('input, textarea');
          for (const el of nodes) {
            const type = (el.getAttribute('type') || 'text').toLowerCase();
            if (['hidden','submit','button','checkbox','radio','file'].includes(type)) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width < 5 || rect.height < 5) continue;

            let labelText = '';
            if (el.id) {
              const lab = document.querySelector(`label[for="${el.id}"]`);
              if (lab) labelText = lab.innerText;
            }
            if (!labelText) {
              const parentLabel = el.closest('label');
              if (parentLabel) labelText = parentLabel.innerText;
            }
            if (!labelText) {
              // shadcn-style: label is a sibling above the input
              const prev = el.parentElement && el.parentElement.previousElementSibling;
              if (prev) labelText = prev.innerText || '';
            }

            out.push({
              tag: el.tagName.toLowerCase(),
              type,
              name: el.getAttribute('name') || '',
              id: el.id || '',
              placeholder: el.getAttribute('placeholder') || '',
              aria: el.getAttribute('aria-label') || '',
              label: (labelText || '').trim().slice(0, 80),
              x: rect.x + rect.width / 2,
              y: rect.y + rect.height / 2,
            });
          }
          return out;
        }
        """
        return self.page.evaluate(script)

    @staticmethod
    def _score(field, key):
        """Score how well a scanned field matches a task key like 'name'."""
        words = SYNONYMS.get(key.lower(), [key.lower()])
        haystack = " ".join([
            field.get("label", ""),
            field.get("placeholder", ""),
            field.get("name", ""),
            field.get("id", ""),
            field.get("aria", ""),
        ]).lower()

        score = 0
        for w in words:
            if w and w in haystack:
                # longer matches and exact-word matches score higher
                score += len(w)
                if f" {w} " in f" {haystack} ":
                    score += 2

        # Prefer textareas for long-form fields, inputs for short ones
        if key.lower() in ("description", "bio", "message", "address"):
            if field["tag"] == "textarea":
                score += 3
        else:
            if field["tag"] == "input":
                score += 1
        return score

    def fill_form(self, task):
        """
        task: dict like {"name": "Aditya", "description": "Hello world"}
        Works on any website by matching fields semantically.
        """
        # Make sure the form is in view
        self.scroll(400)
        self.scroll(400)

        fields = self.scan_fields()
        print(f"[smart] found {len(fields)} candidate fields")
        for f in fields:
            print(f"   - <{f['tag']}> name={f['name']!r} ph={f['placeholder']!r} "
                  f"label={f['label']!r}")

        used = set()
        for key, value in task.items():
            best, best_score = None, 0
            for i, f in enumerate(fields):
                if i in used:
                    continue
                s = self._score(f, key)
                if s > best_score:
                    best, best_score = (i, f), s

            if not best:
                print(f"[smart] no field matched for '{key}'")
                continue

            idx, f = best
            used.add(idx)
            print(f"[smart] '{key}' -> field #{idx} (score={best_score}, "
                  f"label={f['label']!r}, ph={f['placeholder']!r})")
            self.click_on_screen(int(f["x"]), int(f["y"]))
            self.send_keys(value)
