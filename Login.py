from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)

    context = browser.new_context()
    page = context.new_page()

    # Open LinkedIn
    page.goto("https://www.linkedin.com/login")

    print("Please login manually in the opened browser...")
    input("After you finish logging in, press ENTER here to save the session...")

    # Save cookies + local storage
    context.storage_state(path="linkedin_session.json")

    print("Session saved to linkedin_session.json")

    browser.close()