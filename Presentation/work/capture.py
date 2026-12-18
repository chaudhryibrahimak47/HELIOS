import sys
sys.path.insert(0,'.venv/qa')
from playwright.sync_api import sync_playwright
from pathlib import Path
d=Path("Presentation/work")
with sync_playwright() as w:
 b=w.chromium.launch(channel="msedge",headless=True)
 p=b.new_page(viewport=dict(width=1750,height=1100),device_scale_factor=2,reduced_motion='reduce')
 p.goto("http://127.0.0.1:8501/")
 p.locator('.solar-image').wait_for()
 p.wait_for_timeout(800)
 p.add_style_tag(content=".solar-stage {position:fixed;inset:0;width:520px;height:520px;min-height:520px;background:#faf8f4;z-index:9999} .solar-legend{display:none} .mission-hero{overflow:visible;transform:none}")
 p.locator('.solar-stage').screenshot(path=d/'sun.png')
 p.set_viewport_size(dict(width=1000,height=1450))
 p.goto('http://127.0.0.1:8501/prediction?demo=1')
 p.get_by_text('Would you raise an alert for this region?',exact=False).first.wait_for()
 p.wait_for_timeout(1100)
 p.locator('[data-testid=stMainBlockContainer]').screenshot(path=d/'dashboard.png')
 b.close()
