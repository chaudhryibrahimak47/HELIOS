import sys
from pathlib import Path
sys.path.insert(0,str(Path('../../.venv/qa').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1250,'height':1700},device_scale_factor=3,reduced_motion='reduce')
 p.goto('http://127.0.0.1:8594/prediction?demo=1')
 p.get_by_text('Reveal the model’s call',exact=False).first.wait_for()
 p.wait_for_timeout(1000)
 c=p.locator('[data-testid=stPlotlyChart]').first.bounding_box()
 btn=p.get_by_text('Reveal the model’s call',exact=False).first.bounding_box()
 p.screenshot(path='../Figures/15-forecast.png',clip={'x':c['x']-16,'y':c['y']-8,'width':c['width']+32,'height':btn['y']+btn['height']-c['y']+36})
 b.close()
