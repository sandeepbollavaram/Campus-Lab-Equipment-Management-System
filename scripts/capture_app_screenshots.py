"""
Capture genuine screenshots of the running Flask application.

Prerequisites: a freshly built database and the application running on
http://127.0.0.1:5000 (python app/app.py). The script drives Google Chrome
through Playwright and really submits the borrow and return forms, so the
quantities shown are produced by the database triggers.

    python scripts/capture_app_screenshots.py
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
BASE = "http://127.0.0.1:5000"

STUDENT_ID = "16"    # 25CSE045 - Tanvi Desai
EQUIPMENT_ID = "3"   # RJ45 Crimping Tool (10 of 10 available in the sample data)


def shot(page, name, full=True):
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("captured", name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.25)

        page.goto(f"{BASE}/")
        shot(page, "01_dashboard")
        page.goto(f"{BASE}/students/")
        shot(page, "02_student_records")
        page.goto(f"{BASE}/laboratories/")
        shot(page, "03_laboratory_records")
        page.goto(f"{BASE}/equipment/")
        shot(page, "04_equipment_inventory")
        page.goto(f"{BASE}/equipment/?show=available")
        shot(page, "05_available_equipment")

        # ---- Borrow operation -------------------------------------------------
        page.goto(f"{BASE}/borrow")
        page.select_option("#student_id", STUDENT_ID)
        page.select_option("#equipment_id", EQUIPMENT_ID)
        page.fill("#quantity", "3")
        page.select_option("#loan_days", "7")
        shot(page, "06a_borrow_form_filled", full=False)
        page.click("button:has-text('Issue equipment')")
        page.wait_for_selector(".flash-message")
        shot(page, "06b_borrow_success")

        # Rejected by the BEFORE INSERT trigger (more than available)
        page.select_option("#student_id", STUDENT_ID)
        page.select_option("#equipment_id", EQUIPMENT_ID)
        page.fill("#quantity", "20")
        page.click("button:has-text('Issue equipment')")
        page.wait_for_selector(".flash-message")
        shot(page, "06c_borrow_rejected_by_trigger", full=False)

        page.goto(f"{BASE}/equipment/")
        shot(page, "08_quantity_after_borrow", full=False)

        # ---- Return operation -------------------------------------------------
        page.goto(f"{BASE}/return")
        shot(page, "07a_return_list")
        page.locator("tr", has_text="Tanvi Desai").filter(has_text="RJ45 Crimping Tool") \
            .locator("button:has-text('Mark returned')").click()
        page.wait_for_selector(".flash-message")
        shot(page, "07b_return_success")

        page.goto(f"{BASE}/equipment/")
        shot(page, "09_quantity_after_return", full=False)

        page.goto(f"{BASE}/maintenance/")
        shot(page, "14_maintenance_records")

        page.goto(f"{BASE}/history")
        shot(page, "17_borrowing_history")

        page.goto(f"{BASE}/reports/")
        page.locator("#report-inventory").screenshot(path=str(OUT / "12b_view_output_in_app.png"))
        print("captured 12b_view_output_in_app")
        page.locator("#report-popular").screenshot(path=str(OUT / "12c_report_most_borrowed.png"))
        print("captured 12c_report_most_borrowed")

        browser.close()


if __name__ == "__main__":
    main()
