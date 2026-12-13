import argparse
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright


def parse_args():
    parser = argparse.ArgumentParser(
        description="Exercise FraudGuard in Chromium and capture screenshots."
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--admin-password", default=os.getenv("REVIEW_ADMIN_PASSWORD"))
    parser.add_argument("--user-password", default=os.getenv("REVIEW_USER_PASSWORD"))
    parser.add_argument("--output", default="docs/screenshots")
    args = parser.parse_args()
    if not args.admin_password or not args.user_password:
        parser.error("Provide --admin-password and --user-password or their REVIEW_* variables.")
    return args


def attach_error_listeners(page, errors):
    page.on(
        "console",
        lambda message: (
            errors.append(f"console {message.type}: {message.text}")
            if message.type == "error"
            else None
        ),
    )
    page.on("pageerror", lambda error: errors.append(f"page error: {error}"))


def open_page(page, base, path):
    response = page.goto(f"{base}{path}", wait_until="networkidle")
    assert response is not None and response.status == 200, f"Failed to load {path}"


def assert_no_body_overflow(page):
    dimensions = page.evaluate(
        "({scroll: document.documentElement.scrollWidth, "
        "client: document.documentElement.clientWidth})"
    )
    assert dimensions["scroll"] <= dimensions["client"] + 1, dimensions


def sign_in(page, base, path, username, password, button_name, destination):
    open_page(page, base, path)
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name=button_name, exact=True).click()
    page.wait_for_url(destination)
    page.wait_for_load_state("networkidle")


def submit_transaction(page, base, transaction_type, values):
    open_page(page, base, "/predict/")
    page.locator("#id_transaction_type").select_option(transaction_type)
    for field, value in values.items():
        page.locator(f"#id_{field}").fill(value)
    page.get_by_role("button", name="Analyze transaction").click()
    page.wait_for_url("**/predictions/**")
    page.wait_for_load_state("networkidle")


def main():
    args = parse_args()
    base = args.base_url.rstrip("/")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    errors = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        staff_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        staff = staff_context.new_page()
        attach_error_listeners(staff, errors)

        public_pages = [
            ("/", "home"),
            ("/login/", "user-login"),
            ("/register/", "registration"),
            ("/admin-login/", "staff-login"),
        ]
        for path, name in public_pages:
            open_page(staff, base, path)
            assert "Lorem ipsum" not in staff.content()
            staff.screenshot(path=output / f"{name}.png", full_page=True)

        sign_in(
            staff,
            base,
            "/admin-login/",
            "admin",
            args.admin_password,
            "Sign in to staff workspace",
            "**/staff/",
        )
        staff.screenshot(path=output / "staff-dashboard.png", full_page=True)

        open_page(staff, base, "/staff/users/")
        staff.screenshot(path=output / "user-approval.png", full_page=True)
        open_page(staff, base, "/staff/datasets/upload/")
        staff.screenshot(path=output / "dataset-upload.png", full_page=True)
        open_page(staff, base, "/staff/datasets/")
        detail_href = staff.locator('tbody a[href^="/staff/datasets/"]').first.get_attribute("href")
        match = re.fullmatch(r"/staff/datasets/(\d+)/", detail_href or "")
        assert match, "Seed at least one dataset before running the browser smoke test."
        dataset_id = match.group(1)

        open_page(staff, base, detail_href)
        staff.set_viewport_size({"width": 1440, "height": 1250})
        staff.screenshot(path=output / "dataset-preview.png", full_page=False)
        staff.set_viewport_size({"width": 1440, "height": 1000})

        staff_pages = [
            (f"/staff/models/?dataset={dataset_id}", "model-training"),
            (f"/staff/analysis/?dataset={dataset_id}", "model-analysis"),
            ("/staff/predictions/", "prediction-monitoring"),
        ]
        for path, name in staff_pages:
            open_page(staff, base, path)
            staff.screenshot(path=output / f"{name}.png", full_page=True)

        user_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        user = user_context.new_page()
        attach_error_listeners(user, errors)
        sign_in(
            user,
            base,
            "/login/",
            "demo@example.com",
            args.user_password,
            "Sign in",
            "**/dashboard/",
        )
        user.screenshot(path=output / "user-dashboard.png", full_page=True)

        fraud_values = {
            "amount": "15000",
            "old_balance_origin": "15000",
            "new_balance_origin": "0",
            "old_balance_destination": "0",
            "new_balance_destination": "0",
        }
        submit_transaction(user, base, "TRANSFER", fraud_values)
        assert "Flagged for fraud review" in user.content()
        user.screenshot(path=output / "fraud-result.png", full_page=True)

        genuine_values = {
            "amount": "100",
            "old_balance_origin": "1000",
            "new_balance_origin": "900",
            "old_balance_destination": "500",
            "new_balance_destination": "600",
        }
        submit_transaction(user, base, "PAYMENT", genuine_values)
        assert "Likely genuine transaction" in user.content()
        user.screenshot(path=output / "genuine-result.png", full_page=True)

        mobile_context = browser.new_context(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
        )
        mobile = mobile_context.new_page()
        attach_error_listeners(mobile, errors)
        open_page(mobile, base, "/")
        assert_no_body_overflow(mobile)
        mobile.screenshot(path=output / "mobile-home.png", full_page=False)
        toggle = mobile.get_by_role("button", name="Toggle navigation")
        toggle.click()
        assert toggle.get_attribute("aria-expanded") == "true"
        assert "is-open" in (mobile.locator("#primary-nav").get_attribute("class") or "")
        mobile.screenshot(path=output / "mobile-menu.png", full_page=False)
        open_page(mobile, base, "/login/")
        assert_no_body_overflow(mobile)

        browser.close()

    assert not errors, "\n".join(errors)
    print(f"Browser smoke checks passed; screenshots written to {output}")


if __name__ == "__main__":
    main()
