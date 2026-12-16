"""End-to-end on this machine, using the Neo proxy and real WebGL picking."""

import sys, subprocess
from playwright.sync_api import sync_playwright
from loader.neo import url, root

with sync_playwright() as p:
    b = p.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width": 1350, "height": 980})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda e: print(e.text[:140]) if e.type == "error" else None)
    page.set_default_timeout(40000)

    def ready():
        page.wait_for_selector("#msg", state="hidden")

    def click(name):
        page.locator(name).click()
        ready()

    def shot(name):
        page.wait_for_timeout(350)
        page.screenshot(path=str(root / ".cache" / (name + ".png")))

    page.goto(url + "/web/services/bems/ui/")
    page.wait_for_selector("#metrics button")
    shot("clinic")
    page.locator("#scene canvas").hover(position={"x": 276, "y": 289})
    code = page.locator("#tip").inner_text().split(" · ")[0]
    page.locator("#scene canvas").click(position={"x": 276, "y": 289})
    ready()
    assert page.input_value("#room") == code and code in page.inner_text("#title"), code
    print("3D", code, page.inner_text("#detail"), flush=True)
    page.evaluate(
        """()=>{for(const code of ['2D18','2D19','2C22']){
      let sel=document.querySelector('#room');sel.value=code;sel.dispatchEvent(new Event('change'))}}"""
    )
    ready()
    assert "2C22" in page.inner_text("#title")
    click("#mode")
    page.wait_for_function(
        "document.querySelector('#period').textContent.includes('가상')"
    )
    print(page.inner_text("#period"), page.inner_text("#tag"))
    if "--mqtt" in sys.argv:
        old = page.inner_text("#period")
        subprocess.run(
            [sys.executable, "loader/simulate.py", "--minutes", "1"], check=True
        )
        page.wait_for_function(
            "prior=>document.querySelector('#period').textContent!==prior", arg=old
        )
        print(page.inner_text("#period"), page.inner_text("#tag"))
        from checks.sql import live

        live()
    click("#mode")
    click('[data-code="1A03"]')
    click('[data-code="2D20"]')
    assert "81실" in page.inner_text("#detail")
    shot("ahu")
    click("#sql")
    assert "WITH RECURSIVE" in page.inner_text("pre")
    click("#close")
    click("#ask button")
    assert "31실" in page.inner_text("#answer")
    shot("rank")
    click('[data-tab="energy"]')
    shot("energy")
    for i in (2, 3, 4, 5):
        click(f'#tree [data-id="{i}"]')
    assert "electricity" in page.inner_text("#scope")
    page.evaluate(
        """()=>{for(const id of [1,2,5])document.querySelector('#path [data-id="'+id+'"]').click()}"""
    )
    ready()
    assert "electricity" in page.inner_text("#scope")
    page.select_option("#year", "2016")
    ready()
    assert "2016" in page.inner_text("#scope")
    click('[data-export="npy"]')
    with page.expect_download() as download:
        click("#download a")
    assert download.value.path().stat().st_size > 10000
    click('[data-tab="dashboard"]')
    for i in range(2):
        page.frame_locator("iframe").nth(i).locator("canvas").first.wait_for()
    shot("tql")
    assert not errors, errors
    print("browser OK")
