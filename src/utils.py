"""
Utility helpers for the FEDS Research Papers scraper.

This module centralizes:
- WebDriver creation (Chrome/Firefox)
- Robust waits & safe-clicks
- Scrolling utilities
- Text cleaning helpers
- Lightweight error-handling aids (screenshots, HTML snapshots)
"""

from __future__ import annotations

import os
import time
import logging
from typing import Tuple, Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver, WebElement
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoSuchElementException,
    WebDriverException,
)

from . import config

# Optional: webdriver-manager makes local setup easier for Chrome/Firefox.
# (We'll list it in requirements.txt; if teams prefer pinned drivers, they can swap this out.)
try:
    from webdriver_manager.chrome import ChromeDriverManager  # type: ignore
    from webdriver_manager.firefox import GeckoDriverManager  # type: ignore
except Exception:  # pragma: no cover - safe fallback if manager not installed yet
    ChromeDriverManager = None
    GeckoDriverManager = None


# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------
def get_logger(name: str = "feds_scraper") -> logging.Logger:
    """
    Create or fetch a module-level logger with a sane default formatter.
    Safe to call multiple times; returns the same configured logger.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
        fh = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
        ch = logging.StreamHandler()

        fmt = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        fh.setFormatter(fmt)
        ch.setFormatter(fmt)

        logger.addHandler(fh)
        logger.addHandler(ch)
    return logger


log = get_logger()


# -----------------------------------------------------------------------------
# WebDriver Factory
# -----------------------------------------------------------------------------
def create_driver() -> WebDriver:
    """
    Build a Selenium WebDriver based on config.BROWSER and config.HEADLESS.
    - Chrome or Firefox supported out of the box.
    - Applies timeouts (page load + implicit).
    """
    browser = (config.BROWSER or "chrome").lower()

    if browser == "chrome":
        from selenium.webdriver.chrome.service import Service as ChromeService
        from selenium.webdriver.chrome.options import Options as ChromeOptions

        options = ChromeOptions()
        if config.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-notifications")
        options.add_argument("--start-maximized")

        if ChromeDriverManager:
            service = ChromeService(ChromeDriverManager().install())
        else:
            service = ChromeService()  # expects chromedriver on PATH

        driver = webdriver.Chrome(service=service, options=options)

    elif browser == "firefox":
        from selenium.webdriver.firefox.service import Service as FirefoxService
        from selenium.webdriver.firefox.options import Options as FirefoxOptions

        options = FirefoxOptions()
        options.headless = bool(config.HEADLESS)

        if GeckoDriverManager:
            service = FirefoxService(GeckoDriverManager().install())
        else:
            service = FirefoxService()  # expects geckodriver on PATH

        driver = webdriver.Firefox(service=service, options=options)
        driver.set_window_size(1920, 1080)

    else:
        raise ValueError(f"Unsupported browser: {browser}")

    # Apply timeouts
    try:
        driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)
    except Exception:
        # Some drivers may not support set_page_load_timeout reliably.
        pass

    driver.implicitly_wait(config.IMPLICIT_WAIT)
    log.info("WebDriver initialized (browser=%s, headless=%s)", browser, config.HEADLESS)
    return driver


# -----------------------------------------------------------------------------
# Wait Helpers
# -----------------------------------------------------------------------------
def wait_visible(
    driver: WebDriver,
    locator: Tuple[str, str],
    timeout: Optional[int] = None,
) -> WebElement:
    """Wait until element located by `locator` is visible; return it."""
    t = timeout or config.EXPLICIT_WAIT
    return WebDriverWait(driver, t).until(EC.visibility_of_element_located(locator))


def wait_all_present(
    driver: WebDriver,
    locator: Tuple[str, str],
    timeout: Optional[int] = None,
) -> list[WebElement]:
    """Wait until all elements located by `locator` are present in DOM; return list."""
    t = timeout or config.EXPLICIT_WAIT
    return WebDriverWait(driver, t).until(EC.presence_of_all_elements_located(locator))


def wait_clickable(
    driver: WebDriver,
    locator: Tuple[str, str],
    timeout: Optional[int] = None,
) -> WebElement:
    """Wait until element is clickable; return it."""
    t = timeout or config.EXPLICIT_WAIT
    return WebDriverWait(driver, t).until(EC.element_to_be_clickable(locator))


# -----------------------------------------------------------------------------
# Click & Scroll Utilities
# -----------------------------------------------------------------------------
def safe_click(driver: WebDriver, locator: Tuple[str, str], retry: int = 2) -> None:
    """
    Click an element with resilience:
    - waits for clickable
    - retries on common transient errors
    - falls back to JS click if needed
    """
    last_err = None
    for attempt in range(1, retry + 2):
        try:
            elem = wait_clickable(driver, locator)
            scroll_into_view(driver, elem)
            elem.click()
            return
        except (ElementClickInterceptedException, ElementNotInteractableException, StaleElementReferenceException) as e:
            last_err = e
            log.warning("safe_click retry %s for %s due to %s", attempt, locator, e.__class__.__name__)
            try:
                elem = driver.find_element(*locator)
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elem)
                driver.execute_script("arguments[0].click();", elem)
                return
            except Exception as inner:
                last_err = inner
                time.sleep(0.5)
        except TimeoutException as e:
            last_err = e
            time.sleep(0.5)
    raise last_err or WebDriverException(f"Failed to click: {locator}")


def scroll_into_view(driver: WebDriver, element: WebElement) -> None:
    """Scroll the page so that `element` is nicely centered for interaction."""
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        time.sleep(0.1)  # tiny pause to stabilize layout
    except Exception as e:
        log.debug("scroll_into_view skipped: %s", e)


def scroll_page_incremental(
    driver: WebDriver,
    step_px: int = 800,
    pause_s: float = 0.3,
    max_attempts: int = 50,
) -> None:
    """
    Smoothly scroll down to the bottom, useful to trigger lazy-loading.
    Stops if the page height stops increasing.
    """
    last_height = driver.execute_script("return document.body.scrollHeight")
    attempts = 0

    while attempts < max_attempts:
        driver.execute_script(f"window.scrollBy(0, {step_px});")
        time.sleep(pause_s)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            # One more nudge to ensure we truly reached the end
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause_s)
            check = driver.execute_script("return document.body.scrollHeight")
            if check == last_height:
                break
        last_height = new_height
        attempts += 1


# -----------------------------------------------------------------------------
# Content Helpers
# -----------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """
    Normalize whitespace and strip leading/trailing spaces.
    Keeps punctuation intact.
    """
    if text is None:
        return ""
    return " ".join(text.split())


def get_text_safe(element: Optional[WebElement]) -> str:
    """Return cleaned .text from a WebElement; safe on None."""
    if not element:
        return ""
    try:
        return clean_text(element.text)
    except StaleElementReferenceException:
        return ""


def authors_text_from_container(container: WebElement) -> str:
    """
    Extract authors text from the <div class="authors"> container.
    The page mixes links and plain text; .text returns a clean readable string.
    """
    return get_text_safe(container)


# -----------------------------------------------------------------------------
# Diagnostics
# -----------------------------------------------------------------------------
def screenshot_on_error(driver: WebDriver, name: str = "error") -> str:
    """
    Capture a timestamped screenshot into the configured screenshots folder.
    Returns the file path.
    """
    ts = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(config.SCREENSHOT_DIR, f"{name}_{ts}.png")
    try:
        driver.save_screenshot(path)
        log.info("Saved screenshot: %s", path)
    except Exception as e:
        log.error("Failed to save screenshot: %s", e)
    return path


def save_html_snapshot(driver: WebDriver, name: str = "page") -> str:
    """
    Save current page HTML into data/raw for offline debugging.
    Returns the file path.
    """
    ts = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(config.RAW_DATA_DIR, f"{name}_{ts}.html")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        log.info("Saved HTML snapshot: %s", path)
    except Exception as e:
        log.error("Failed to save HTML snapshot: %s", e)
    return path
