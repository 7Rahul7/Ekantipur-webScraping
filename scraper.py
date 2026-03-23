import json
from playwright.sync_api import sync_playwright

BASE_URL = "https://ekantipur.com"


def make_absolute(url: str | None) -> str | None:
    # Prepends base URL to relative paths that start with "/"
    if url and url.startswith("/"):
        return BASE_URL + url
    return url


def extract_entertainment_news(page) -> list[dict]:
    # Navigates to the entertainment section and waits for article cards to load
    page.goto(f"{BASE_URL}/entertainment", wait_until="domcontentloaded")
    page.wait_for_selector("div.category", timeout=15000)

    articles = []

    # Selects all div.category elements — each one is a news article card
    cards = page.query_selector_all("div.category")

    for card in cards[:5]:
        try:
            # Reads the headline text from the anchor tag inside h2
            title_el = card.query_selector("div.category-description h2 a")
            title = title_el.text_content().strip() if title_el else None

            # Reads the image URL — checks data-src first since images are lazy-loaded
            img_el = card.query_selector("div.category-image img")
            image_url = None
            if img_el:
                raw_url = (
                    img_el.get_attribute("data-src")
                    or img_el.get_attribute("src")
                )
                image_url = make_absolute(raw_url)

            # No category label exists in the card HTML — defaults to section name
            category = "मनोरञ्जन"

            # Reads the author name — returns None if the element is absent
            author_el = card.query_selector("div.author-name a")
            author = author_el.text_content().strip() if author_el else None

            # Skips the card if no title was found
            if title:
                articles.append({
                    "title": title,
                    "image_url": image_url,
                    "category": category,
                    "author": author,
                })

        except Exception as e:
            # Logs the error and moves on to the next card
            print(f"[WARN] Skipping card: {e}")
            continue

    return articles


def extract_cartoon(page) -> dict:
    # Loads the homepage and waits 2 seconds for dynamic sections to render
    page.goto(BASE_URL, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)

    try:
        # Finds the cartoon section using a partial class name match
        page.wait_for_selector(
            "[class*='cartoon'], [class*='vyang'], [class*='Cartoon']",
            timeout=8000
        )

        section = page.query_selector(
            "[class*='cartoon'], [class*='vyang'], [class*='Cartoon']"
        )

        # Returns empty fields if the cartoon section is not found on the page
        if not section:
            return {"title": None, "image_url": None, "author": None}

        # Reads the cartoon title from the first matching heading or link
        title_el = section.query_selector("h2, h3, h4, .title, .caption, a")
        title = title_el.text_content().strip() if title_el else None

        # Reads the cartoon image URL — checks data-src before src
        img_el = section.query_selector("img")
        image_url = None
        if img_el:
            raw_url = (
                img_el.get_attribute("data-src")
                or img_el.get_attribute("src")
            )
            image_url = make_absolute(raw_url)

        # Reads the cartoonist name — returns None if not found
        author_el = section.query_selector(
            ".author, .byline, .cartoonist, .author-name a"
        )
        author = author_el.text_content().strip() if author_el else None

        return {"title": title, "image_url": image_url, "author": author}

    except Exception as e:
        # Returns empty fields if extraction fails at any point
        print(f"[WARN] Cartoon extraction failed: {e}")
        return {"title": None, "image_url": None, "author": None}


def save_output(data: dict, path: str = "output.json") -> None:
    # Writes the data dict to a JSON file
    # ensure_ascii=False keeps Nepali characters readable instead of escaping them
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[INFO] Saved → {path}")


def main():
    with sync_playwright() as p:
        # Launches a headless Chromium browser instance
        browser = p.chromium.launch(headless=True)

        # Creates a browser context with a desktop user agent and Nepali locale
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="ne-NP",
        )

        page = context.new_page()

        print("[INFO] Extracting entertainment news...")
        entertainment = extract_entertainment_news(page)
        print(f"[INFO] Extracted {len(entertainment)} articles")

        print("[INFO] Extracting cartoon of the day...")
        cartoon = extract_cartoon(page)
        print(f"[INFO] Cartoon: {cartoon['title']}")

        # Combines both results into the final output structure
        output = {
            "entertainment_news": entertainment,
            "cartoon_of_the_day": cartoon,
        }

        save_output(output)
        browser.close()
        print("[INFO] Done.")


if __name__ == "__main__":
    main()