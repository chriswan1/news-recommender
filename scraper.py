import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import os
import requests
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException, TimeoutException


def setup_driver():
    """Set up the Chrome WebDriver."""
    options = Options()
    options.add_argument("--headless")  # Run in headless mode if you don't want a browser UI
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome()
    return driver

def sanitize_filename(filename):
    """Sanitize the filename to remove or replace invalid characters."""
    return re.sub(r'[\\/*?:"<>|]', '_', filename)

def load_full_page(driver):
    """Scroll to the bottom of the page to load all articles."""
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)  # Wait for the page to load
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

def scrape_articles(driver):
    """Scrape articles from Google News."""
    url = "https://news.google.com/topics/CAAqJggKIiBDQkFTRWdvSkwyMHZNR1F3TmpCbkVnVmxiaTFIUWlnQVAB?hl=en-CA&gl=CA&ceid=CA%3Aen"
    driver.get(url)
    time.sleep(5)  # Wait for the page to load completely

    load_full_page(driver)  # Ensure the full page is loaded with all articles

    articles = driver.find_elements(By.XPATH, '//article')

    for i in range(len(articles)):
        retries = 3  # Number of retries for stale elements
        while retries > 0:
            try:
                # Re-fetch article elements after each iteration to avoid stale references
                articles = driver.find_elements(By.XPATH, '//article')
                article = articles[i]

                link_element = article.find_element(By.TAG_NAME, 'a')
                link_url = link_element.get_attribute('href')

                if not link_url:
                    print(f"No link found for article {i}. Skipping.")
                    break

                # Open article in new tab and switch to it
                driver.execute_script(f"window.open('{link_url}', '_blank');")
                driver.switch_to.window(driver.window_handles[1])
                time.sleep(5)  # Wait for the new page to load

                title = sanitize_filename(driver.title)

                full_content_element = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, 'body'))
                )
                full_content = full_content_element.text

                image_element = driver.find_element(By.XPATH, '//img') if driver.find_elements(By.XPATH, '//img') else None
                image_url = image_element.get_attribute('src') if image_element else ""

                save_article(i, title, "", image_url, full_content)

                # Close the tab and switch back to the main window
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

                break  # If successful, break out of the retry loop
            except StaleElementReferenceException:
                print(f"Retrying article {i} due to stale element reference.")
                retries -= 1
                time.sleep(2)
            except NoSuchElementException as e:
                print(f"Failed to scrape article {i}: Element not found: {e}")
                break  # If elements are not found, no need to retry
            except TimeoutException as e:
                print(f"Failed to load element for article {i}: {e}")
                break  # Timeout is a hard stop; we move to the next article
            except Exception as e:
                print(f"Failed to scrape article {i}: {e}")
                break  # Handle other unexpected exceptions

def save_article(index, title, description, image_url, full_content):
    """Save the scraped article information to a local directory."""
    dir_name = f"article_{index}_{title}"
    os.makedirs(dir_name, exist_ok=True)

    with open(os.path.join(dir_name, "title.txt"), "w", encoding="utf-8") as f:
        f.write(title)

    with open(os.path.join(dir_name, "description.txt"), "w", encoding="utf-8") as f:
        f.write(description)

    with open(os.path.join(dir_name, "content.txt"), "w", encoding="utf-8") as f:
        f.write(full_content)

    if image_url:
        try:
            image_data = requests.get(image_url).content
            with open(os.path.join(dir_name, "image.jpg"), "wb") as f:
                f.write(image_data)
        except Exception as e:
            print(f"Failed to save image for article {index}: {e}")

if __name__ == "__main__":
    driver = setup_driver()
    try:
        scrape_articles(driver)
    finally:
        driver.quit()
