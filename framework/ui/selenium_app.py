"""Selenium page object."""
from __future__ import annotations

from selenium.common.exceptions import (ElementClickInterceptedException, NoSuchElementException,
                                        StaleElementReferenceException)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from framework.ui import common


class SeleniumShop:
    def __init__(self, driver: WebDriver, base_url: str, timeout: float = 20):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, timeout,
                                  ignored_exceptions=(NoSuchElementException, StaleElementReferenceException))

    # ---- basics -------------------------------------------------------------------------
    def prepare(self):
        """Open the shop once and set the cookies that dismiss the start-up banners."""
        self.driver.get(self.base_url + "/")
        for name, value in common.START_COOKIES.items():
            self.driver.add_cookie({"name": name, "value": value, "path": "/"})
        self.driver.refresh()
        self.visible("#navbarAccount")

    def open(self, route: str):
        self.driver.get(f"{self.base_url}/#{route}")

    def visible(self, css: str):
        return self.wait.until(ec.visibility_of_element_located((By.CSS_SELECTOR, css)))

    def present(self, css: str):
        return self.wait.until(ec.presence_of_element_located((By.CSS_SELECTOR, css)))

    def click(self, css: str, by: str = By.CSS_SELECTOR):
        def attempt(driver):
            element = driver.find_element(by, css)
            if not (element.is_displayed() and element.is_enabled()):
                return False
            try:
                element.click()
            except ElementClickInterceptedException:
                return False
            return True

        self.wait.until(attempt)

    def type(self, css: str, text: str):
        element = self.visible(css)
        element.send_keys(Keys.CONTROL, "a")
        element.send_keys(Keys.DELETE)
        element.send_keys(text)
        return element

    def wait_text(self, css: str, text: str) -> str:
        def found(driver):
            for element in driver.find_elements(By.CSS_SELECTOR, css):
                if text in element.text:
                    return element.text
            return False

        return self.wait.until(found, message=f"'{text}' not shown in {css}")

    def texts(self, css: str) -> list[str]:
        return [e.text.strip() for e in self.driver.find_elements(By.CSS_SELECTOR, css)]

    def is_enabled(self, css: str) -> bool:
        return self.present(css).is_enabled()

    def snackbar(self, text: str) -> str:
        return self.wait_text("mat-snack-bar-container", text)

    # ---- account ------------------------------------------------------------------------
    def fill_login(self, email: str, password: str):
        self.open("/login")
        self.type("#email", email)
        self.type("#password", password)

    def login(self, email: str, password: str):
        self.fill_login(email, password)
        self.click("#loginButton")
        self.wait.until(lambda d: "/login" not in d.current_url, message="still on the login page")
        self.visible("#navbarAccount")

    def open_account_menu(self):
        self.click("#navbarAccount")

    def logged_in_email(self) -> str:
        self.open_account_menu()
        text = self.visible("button[aria-label='Go to user profile']").text
        self.close_overlay()
        return text

    def close_overlay(self):
        self.driver.switch_to.active_element.send_keys(Keys.ESCAPE)
        self.wait.until(ec.invisibility_of_element_located((By.CSS_SELECTOR, ".cdk-overlay-backdrop")))

    def logout(self):
        self.open_account_menu()
        self.click("#navbarLogoutButton")

    def register(self, email: str, password: str, repeat: str, answer: str = "SQA answer"):
        self.open("/register")
        self.type("#emailControl", email)
        self.type("#passwordControl", password)
        self.type("#repeatPasswordControl", repeat)
        self.click("#securityQuestionControl")
        self.click("mat-option")
        self.type("#securityAnswerControl", answer + Keys.TAB)

    # ---- shopping -----------------------------------------------------------------------
    def search(self, term: str):
        self.open("/search")
        self.click("button[aria-label='Open search']")
        self.type("#searchQuery input", term + Keys.ENTER)
        self.wait.until(lambda d: "search?q=" in d.current_url)

    def wait_for_product(self, name: str):
        self.wait.until(lambda _: name in self.texts("app-product .name"),
                        message=f"product '{name}' not listed")

    def add_to_basket(self, name: str):
        self.wait_for_product(name)

        def attempt(driver):
            for card in driver.find_elements(By.CSS_SELECTOR, "app-product"):
                if card.find_element(By.CSS_SELECTOR, ".name").text.strip() == name:
                    button = card.find_element(By.CSS_SELECTOR, "button.btn-basket")
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", button)
                    try:
                        button.click()
                    except ElementClickInterceptedException:
                        return False
                    return True
            return False

        self.wait.until(attempt)

    def basket_quantities(self) -> list[int]:
        return [int(t) for t in self.texts("mat-row span.cell-initial-font") if t.isdigit()]

    def wait_quantities(self, expected: list[int]):
        self.wait.until(lambda _: self.basket_quantities() == expected,
                        message=f"basket quantities never became {expected}")

    # ---- feedback -----------------------------------------------------------------------
    def fill_feedback(self, comment: str, rating: int | None):
        self.open("/contact")
        self.type("#comment", comment)
        if rating is not None:
            slider = self.present("#rating input")
            slider.send_keys(Keys.HOME)
            slider.send_keys(Keys.ARROW_RIGHT)
            slider.send_keys(Keys.ARROW_LEFT)
            for _ in range(rating - 1):
                slider.send_keys(Keys.ARROW_RIGHT)
        self.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "#captcha").text.strip() != "")
        self.type("#captchaControl", common.solve_captcha(self.visible("#captcha").text))
