import subprocess, sys, time, os, tempfile
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:api", "--port", "8162"],
        env={**os.environ, "CAUSAL_DB": tmp + "/test.db"},
    )
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROME"), args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 1360, "height": 950})
            page.on("pageerror", lambda e: print(e))
            for i in range(60):
                try:
                    page.goto("http://127.0.0.1:8162")
                    break
                except Exception:
                    time.sleep(0.4)

            def click(name):
                page.get_by_role("button", name=name, exact=True).click()

            page.get_by_text("Campaign overview").wait_for()
            page.screenshot(path="overview.png", full_page=True)
            click("Experiment lab")
            click("Targeting")
            page.get_by_label("Campaign", exact=True).select_option("1")
            click("Simulator")
            click("Reduce budget by 30%")
            page.get_by_text("14,000 contacts", exact=False).first.wait_for()
            click("Review with analyst →")
            click("Run analysis")
            click("Approve report")
            page.get_by_text("Review · Approved").wait_for()
            page.reload()
            click("Run history")
            page.get_by_text("Review · Approved").wait_for()
            click("Simulator")
            page.get_by_label("Budget ($)").fill("700")
            page.get_by_label("Cost per email ($)").fill("1")
            page.get_by_text("700 contacts", exact=False).first.wait_for()
            click("Review with analyst →")
            page.get_by_text("Compare with selected run", exact=False).click()
            click("Run analysis")
            page.get_by_text("Hold both campaigns", exact=False).wait_for()
            page.get_by_text("Change from previous settings").wait_for()
            page.screenshot(path="scenario.png", full_page=True)
            click("Model comparison")
            page.get_by_text("Holdout comparison at 30% reach").wait_for()
            page.screenshot(path="models.png", full_page=True)
            page.get_by_label("Model campaign").select_option("1")
            page.get_by_label("Baseline").select_option("Purchase")
            page.get_by_text("Gain vs Purchase", exact=True).wait_for()
            click("Evaluation")
            page.get_by_text("Offline regression checks").wait_for()
            click("Experiment lab")
            page.get_by_text("customers per arm", exact=False).first.wait_for()
            page.set_viewport_size({"width": 390, "height": 844})
            for btn in [
                "Overview",
                "AI analyst",
                "Experiment lab",
                "Targeting",
                "Simulator",
                "Run history",
                "Model comparison",
                "Evaluation",
            ]:
                click(btn)
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), btn
            print("All eight views and approval persistence passed")
            browser.close()
    finally:
        proc.terminate()
        proc.wait()
