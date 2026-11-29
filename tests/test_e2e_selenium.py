"""End-to-end test with Selenium. Skipped automatically if Chrome is unavailable."""
import socket
import threading
import time
from datetime import datetime, timedelta

import pytest
import uvicorn

from app.web import create_app

selenium = pytest.importorskip("selenium")
from selenium import webdriver  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402


@pytest.fixture
def base_url(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(str(tmp_path / "e2e.db"), seed=True),
                                           host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True


@pytest.fixture
def browser():
    opts = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"):
        opts.add_argument(arg)
    try:
        driver = webdriver.Chrome(options=opts)
    except WebDriverException:
        pytest.skip("Chrome/ChromeDriver not available here")
    yield driver
    driver.quit()


def wait_for_text(browser, element_id, text):
    WebDriverWait(browser, 10).until(
        EC.text_to_be_present_in_element((By.ID, element_id), text))


def pick_tomorrow(browser):
    """Set the date box with JavaScript (typing into date inputs depends on the OS locale)."""
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    browser.execute_script(
        "const d=document.getElementById('book-date'); d.value=arguments[0];"
        "d.dispatchEvent(new Event('change'));", tomorrow)
    WebDriverWait(browser, 10).until(
        lambda b: b.find_elements(By.CSS_SELECTOR, "button.slot"))


def fill_booking(browser, name, phone):
    browser.find_element(By.ID, "book-name").send_keys(name)
    browser.find_element(By.ID, "book-phone").send_keys(phone)
    browser.find_element(By.CSS_SELECTOR, "label.doctor").click()  # first card: Dr. Karim Uddin
    pick_tomorrow(browser)
    browser.find_element(By.CSS_SELECTOR, "button.slot[data-time='10:00']").click()


def test_book_pay_and_report_through_ui(browser, base_url):
    browser.get(base_url)
    fill_booking(browser, "Rahim", "01712345678")
    browser.find_element(By.ID, "book").click()
    wait_for_text(browser, "appt-list", "Rahim with Dr. Karim Uddin")
    wait_for_text(browser, "patient-list", "Rahim")

    browser.find_element(By.CSS_SELECTOR, "button.js-invoice").click()
    wait_for_text(browser, "invoice-list", "500 Tk")
    wait_for_text(browser, "invoice-list", "Unpaid")
    browser.find_element(By.CSS_SELECTOR, "button.js-pay").click()
    wait_for_text(browser, "invoice-list", "Paid")
    wait_for_text(browser, "report", "Revenue: 500 Tk")


def test_ui_shows_validation_error(browser, base_url):
    browser.get(base_url)
    fill_booking(browser, "Rahim", "123")
    browser.find_element(By.ID, "book").click()
    wait_for_text(browser, "msg", "Phone must be at least 10 digits")
