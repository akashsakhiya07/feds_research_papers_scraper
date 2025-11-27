# FEDS Research Papers Scraper

This project scrapes research paper details from the **Federal Reserve – Finance and Economics Discussion Series (FEDS)** 2025 webpage.

---

## 📊 Data Extracted
From each paper, the scraper collects the following fields:
1. **feds_number**
2. **Month_Year**
3. **Title**
4. **Authors**
5. **Description** (abstract)

---

## ⚙️ Tech Stack
- **Python 3**
- **Selenium WebDriver**
- **Webdriver-Manager** (for automatic driver setup)
- **CSV** for structured output

---

## 🚀 How It Works
1. The scraper opens the official FEDS 2025 page using Selenium.  
2. It scrolls through the page to load all paper entries.  
3. For each paper:
   - Clicks the **“Read Abstract”** button to expand it.  
   - Extracts all five data fields.  
   - Clicks again to collapse the section.  
4. Saves all results into a single CSV file under the `data/output/` folder.

---