"""Playwright page object (synchronous API)."""
from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from framework.ui import common


class PlaywrightShop:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    # ---- basics -------------------------------------------------------------------------
    def prepare(self):
        self.page.context.add_cookies(
            [{"name": n, "value": v, "url": self.base_url} for n, v in common.START_COOKIES.items()])

    def open(self, route: str):
        self.page.goto(f"{self.base_url}/#{route}")

    def snackbar(self, text: str) -> Locator:
        locator = self.page.locator("mat-snack-bar-container").filter(has_text=text)
        expect(locator.first).to_be_visible()
        return locator.first

    def field(self, label: str) -> Locator:
        """The input of the Angular Material form field that has this label."""
        exact = re.compile(rf"^\s*{re.escape(label)}\s*$")
        return self.page.locator("mat-form-field").filter(
            has=self.page.locator("mat-label", has_text=exact)).locator("input, textarea")

    # ---- account ------------------------------------------------------------------------
    def fill_login(self, email: str, password: str):
        self.open("/login")
        self.page.locator("#email").fill(email)
        self.page.locator("#password").fill(password)

    def login(self, email: str, password: str):
        self.fill_login(email, password)
        self.page.locator("#loginButton").click()
        expect(self.page).not_to_have_url(re.compile(r"/login"))

    def profile_button(self) -> Locator:
        self.page.locator("#navbarAccount").click()
        return self.page.locator("button[aria-label='Go to user profile']")

    def close_overlay(self):
        self.page.keyboard.press("Escape")
        expect(self.page.locator(".cdk-overlay-backdrop")).to_have_count(0)

    def logout(self):
        self.page.locator("#navbarAccount").click()
        self.page.locator("#navbarLogoutButton").click()

    def register(self, email: str, password: str, repeat: str, answer: str = "SQA answer"):
        self.open("/register")
        self.page.locator("#emailControl").fill(email)
        self.page.locator("#passwordControl").fill(password)
        self.page.locator("#repeatPasswordControl").fill(repeat)
        self.page.locator("#securityQuestionControl").click()
        self.page.locator("mat-option").first.click()
        self.page.locator("#securityAnswerControl").fill(answer)
        self.page.locator("#securityAnswerControl").press("Tab")

    # ---- shopping -----------------------------------------------------------------------
    def search(self, term: str):
        self.open("/search")
        self.page.locator("button[aria-label='Open search']").click()
        box = self.page.locator("#searchQuery input")
        box.fill(term)
        box.press("Enter")
        expect(self.page).to_have_url(re.compile(r"search\?q="))

    def product_card(self, name: str) -> Locator:
        exact = re.compile(rf"^\s*{re.escape(name)}\s*$")
        return self.page.locator("app-product").filter(has=self.page.locator(".name", has_text=exact))

    def add_to_basket(self, name: str):
        self.product_card(name).locator("button.btn-basket").click()

    def basket_quantity(self) -> Locator:
        return self.page.locator("mat-row span.cell-initial-font")

    # ---- feedback -----------------------------------------------------------------------
    def fill_feedback(self, comment: str, rating: int | None):
        self.open("/contact")
        self.page.locator("#comment").fill(comment)
        if rating is not None:
            slider = self.page.locator("#rating input")
            for key in ["Home", "ArrowRight", "ArrowLeft"] + ["ArrowRight"] * (rating - 1):
                slider.press(key)
        captcha = self.page.locator("#captcha")
        expect(captcha).not_to_have_text("")
        self.page.locator("#captchaControl").fill(common.solve_captcha(captcha.inner_text()))
