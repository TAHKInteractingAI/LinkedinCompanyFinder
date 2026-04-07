import re
import os
import csv
import time
import random
from datetime import datetime
from playwright.sync_api import sync_playwright

def get_unique_output_path(base_path):
    if not os.path.exists(base_path):
        return base_path

    name, ext = os.path.splitext(base_path)
    counter = 2

    while True:
        new_path = f"{name}_{counter}{ext}"
        if not os.path.exists(new_path):
            return new_path
        counter += 1


def prompt_text_only(message):
    while True:
        value = input(message).strip()
        if not re.fullmatch(r"[A-Za-z ]+", value):
            print("[WARN] Please use letters and spaces only.")
            continue

        return value


def prompt_number_only(message):
    while True:
        value = input(message).strip()
        if not value:
            print("[WARN] This field is required.")
            continue

        if not value.isdigit() or int(value) <= 0:
            print("[WARN] Please enter a positive number.")
            continue

        return int(value)
    

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(storage_state="linkedin_session.json")
    page = context.new_page()

    # Open LinkedIn
    page.goto("https://www.linkedin.com/search/results/companies")

    print("Logged in successfully using saved session.")

    time.sleep(5)  # Wait for the page to load
    location_filter = page.get_by_role("button", name="Filter by Locations").click()
    while True:
        location = prompt_text_only("Enter a valid location to add (or type done to finish): ")
        if location.lower() == "done":
            break
        # type location
        page.get_by_role("textbox", name="Add a location").fill(location)
        # click suggestion
        suggestion = page.locator('[role="option"]').filter(has_text=location).first
        suggestion.wait_for()
        suggestion.click()
    page.get_by_role("link", name="Show results").click()

    time.sleep(5)  # Wait for filtered results to load
    industry_filter = page.get_by_role("button", name="Filter by Industry").click()
    while True:
        industry = prompt_text_only("Enter a valid industry to add (or type done to finish): ")
        if industry.lower() == "done":
            break
        # type industry
        page.get_by_role("textbox", name="Add an industry").fill(industry)
        # click suggestion
        suggestion = page.locator('[role="option"]').filter(has_text=industry).first
        suggestion.wait_for()
        suggestion.click()
    page.get_by_role("link", name="Show results").click()

    page_number = prompt_number_only("Enter the number of pages to scroll through: ")

    if page.get_by_role("heading", name="No results found").is_visible():
        print("No results found for the given search criteria.")
        browser.close()
        exit()

    file_name = get_unique_output_path(f"linkedin_companies_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.csv")
    with open(file_name, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Name", "Industry", "Location", "Followers", "link"])

        seen = set()  # To track seen companies and avoid duplicates
        for page_num in range(1, page_number + 1):
            time.sleep(random.uniform(2, 4))
            board = page.locator('[role="list"]')
            company_cards = board.locator('[role="listitem"]')
            valid_cards = []
            count = company_cards.count()
            print(f"Found {count} companies on page {page_num}.")

            for i in range(company_cards.count()):
                card = company_cards.nth(i)
                if card.locator("a").count() == 0:
                    continue

                if card.locator("p").count() < 2:
                    continue

                valid_cards.append(card)
                for card in valid_cards:
                    try:
                        name = card.locator("a").first.inner_text().strip()
                        link = card.locator("a").first.get_attribute("href")
                        paragraphs = card.locator("p").all_inner_texts()
                        industry = paragraphs[1] if len(paragraphs) > 1 else ""
                        location = paragraphs[2] if len(paragraphs) > 2 else ""
                        followers = ""
                        for p in paragraphs:
                            if "followers" in p.lower():
                                followers = p

                        key = (name, industry, location, followers, link)
                        if key in seen:
                            print(f"Duplicate: {name}. Skipping.")
                            continue
                        seen.add(key)
                        writer.writerow([name, industry, location, followers, link])
                    except Exception as e:
                        print(f"Error processing company card: {e}")
                        continue
            # Click next page
            if page_num < page_number:
                print("going to page", page_num + 1)
                time.sleep(5)  # Wait for the next page to load
                next_page = page.get_by_test_id("pagination-controls-next-button-visible")
                if next_page.count() == 0:
                    print("No more pages available.")
                    break
                if next_page:
                    next_page.click()

        time.sleep(random.uniform(2, 4))
        
    print(f"Done. Data has been saved to {file_name}")
    time.sleep(5)  # Wait before closing the browser
    browser.close()  # Wait for any remaining operations to complete

print("closing in 10 seconds...")
time.sleep(10)