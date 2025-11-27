"""
Configuration file for FEDS Research Papers Scraper.
Contains all constant values and settings used across the project.
"""

import os

# -----------------------------
# Base URLs and Target Pages
# -----------------------------
BASE_URL = "https://www.federalreserve.gov/econres/feds/2025.htm"

# -----------------------------
# Paths Configuration
# -----------------------------
# Project root directory (auto-detect)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Data paths
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")
OUTPUT_DATA_DIR = os.path.join(BASE_DIR, "data", "output")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")

# -----------------------------
# WebDriver Settings
# -----------------------------
# Choose your browser: "chrome" or "firefox"
BROWSER = "chrome"

# Headless mode (True for silent background execution)
HEADLESS = False

# Timeout settings (in seconds)
IMPLICIT_WAIT = 10
EXPLICIT_WAIT = 20
PAGE_LOAD_TIMEOUT = 30

# -----------------------------
# Output File Settings
# -----------------------------
OUTPUT_FILENAME = "feds_research_papers.csv"

# -----------------------------
# Logging Settings
# -----------------------------
LOG_FILE = os.path.join(LOGS_DIR, "scraper.log")

# -----------------------------
# Ensure Directories Exist
# -----------------------------
for folder in [RAW_DATA_DIR, OUTPUT_DATA_DIR, LOGS_DIR, SCREENSHOT_DIR]:
    os.makedirs(folder, exist_ok=True)
