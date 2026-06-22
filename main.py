"""
Drive the smart agent. The URL and field values are just inputs —
the agent figures out which fields are which on any page.

Try changing URL and TASK below to point at any other form on the web.
"""

from agent import Agent


URL = "https://ui.shadcn.com/docs/forms/react-hook-form"

# The agent matches keys against the page semantically.
# Add/remove keys freely — works on any form.
TASK = {
    "name": "Aditya Sharma",
    "description": "Filled automatically by my smart Playwright agent.",
}


def run():
    bot = Agent(headless=False)
    try:
        bot.open_browser()
        bot.navigate_to_url(URL)
        bot.take_screenshot("01_loaded.png")

        bot.fill_form(TASK)

        bot.take_screenshot("02_filled.png")
        print("Done. See 01_loaded.png and 02_filled.png")
        bot.page.wait_for_timeout(3000)
    finally:
        bot.close()


if __name__ == "__main__":
    run()
