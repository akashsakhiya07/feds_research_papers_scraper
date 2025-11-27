"""
Main Selenium scraper for FEDS Research Papers (Federal Reserve).

This script:
1. Launches a browser (headless if configured)
2. Loads the FEDS 2025 discussion papers page
3. Iterates through all items on the page
4. Expands each paper (Read Abstract), scrapes data, then collapses it back
5. Exports clean results into CSV
"""

import csv
import time
from typing import Dict, List

from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from . import config, utils


def extract_paper_data(item) -> Dict[str, str]:
    """
    Extracts all 5 columns from a single paper item.

    Expected structure based on HTML snippet:
    - feds_number   => span.badge.badge--feds
    - Month_Year    => time
    - Title         => h5 > a
    - Authors       => div.authors
    - Description   => div[id^='abstract-more']
    """
    try:
        feds_number = utils.get_text_safe(item.find_element(By.CSS_SELECTOR, "span.badge.badge--feds"))
        month_year = utils.get_text_safe(item.find_element(By.TAG_NAME, "time"))
        title = utils.get_text_safe(item.find_element(By.CSS_SELECTOR, "h5 a"))
        authors_div = item.find_element(By.CSS_SELECTOR, "div.authors")
        authors = utils.authors_text_from_container(authors_div)

        # Description appears only after expansion
        desc_div = item.find_element(By.CSS_SELECTOR, "div[id^='abstract-more']")
        description = utils.get_text_safe(desc_div)
    except NoSuchElementException:
        description = ""
        feds_number = month_year = title = authors = ""

    return {
        "feds_number": feds_number,
        "Month_Year": month_year,
        "Title": title,
        "Authors": authors,
        "Description": description,
    }


def scrape_all_papers(driver) -> List[Dict[str, str]]:
    """
    Scrolls through the page and scrapes all FEDS papers.

    Each paper:
    1. Scroll into view
    2. Expand via "Read Abstract"
    3. Extract data
    4. Collapse back
    """
    data = []
    utils.scroll_page_incremental(driver)
    papers = driver.find_elements(By.CSS_SELECTOR, "div.col-xs-12.col-md-9.heading.feds-note")

    for idx, paper in enumerate(papers, start=1):
        try:
            utils.scroll_into_view(driver, paper)
            # Click to expand
            expand_btn = paper.find_element(By.CSS_SELECTOR, "a[data-toggle='collapse']")
            utils.scroll_into_view(driver, expand_btn)
            expand_btn.click()
            time.sleep(1.5)
            
            # Extract data
            row = extract_paper_data(paper)
            data.append(row)
            utils.log.info(f"[{idx}] Scraped: {row['feds_number']} | {row['Title'][:60]}...")
            
            # Collapse it back
            try:
                utils.scroll_into_view(driver, expand_btn)
                expand_btn.click()
                time.sleep(0.8)
            except Exception:
                pass


        except Exception as e:
            utils.log.error(f"Error scraping paper {idx}: {e}")
            utils.screenshot_on_error(driver, f"item_{idx}_error")

    return data


def export_to_csv(records: List[Dict[str, str]]) -> None:
    """Save scraped records into CSV."""
    output_path = config.OUTPUT_DATA_DIR + "/" + config.OUTPUT_FILENAME
    fieldnames = ["feds_number", "Month_Year", "Title", "Authors", "Description"]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    utils.log.info(f"Saved {len(records)} records to {output_path}")


def main():
    """Main entrypoint."""
    driver = None
    try:
        driver = utils.create_driver()
        driver.get(config.BASE_URL)
        utils.log.info("Page loaded successfully")

        records = scrape_all_papers(driver)
        export_to_csv(records)

    except TimeoutException:
        utils.log.error("Page load timed out!")
        utils.screenshot_on_error(driver, "timeout")

    except Exception as e:
        utils.log.error(f"Unexpected error: {e}")
        utils.save_html_snapshot(driver, "fatal_error")

    finally:
        if driver:
            driver.quit()
        utils.log.info("Scraping session finished.")


if __name__ == "__main__":
    main()
