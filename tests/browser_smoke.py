"""CI-only browser checks with actual saved source data and deterministic network fixtures."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import json
from pathlib import Path
import shutil
import tempfile
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / 'browser-checks'
    screenshots.mkdir(exist_ok=True)
    receipt = json.loads((ROOT / 'web/data/example.json').read_text())
    postal = json.loads((ROOT / 'tests/fixtures/postal-no-concordance.json').read_text())
    expected = len(receipt['responses']['representatives']['objects'])
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / 'dist', Path(temporary) / 'civiclookup')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
                page = browser.new_page(viewport={'width': 1280, 'height': 1000})
                errors, requests = [], []
                page.on('pageerror', lambda error: errors.append(str(error)))
                failing = False
                empty_postal = False
                def route_api(route):
                    if route.request.method == 'OPTIONS':
                        route.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, OPTIONS', 'Access-Control-Allow-Headers': 'accept'})
                        return
                    requests.append(route.request.url)
                    if failing:
                        route.fulfill(status=503, content_type='application/json', body='{}')
                        return
                    path = urlsplit(route.request.url).path
                    if path == f"/postcodes/{postal['code']}/":
                        payload = {key: value for key, value in postal.items() if not (empty_postal and key.startswith('representatives_'))}
                    else:
                        kind = 'representatives' if path == '/representatives/' else 'boundaries'
                        payload = receipt['responses'][kind]
                    route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(payload))
                page.route('https://represent.opennorth.ca/**', route_api)
                page.goto(f'http://127.0.0.1:{server.server_port}/civiclookup/')
                page.wait_for_function("document.querySelectorAll('.rep-card').length > 0")
                assert page.locator('.rep-card').count() == expected
                page.wait_for_selector('#matched-ridings .riding-card')
                assert page.locator('#matched-ridings .riding-card').count()==1
                assert page.locator('.rep-card a[href$="/hansardlines/#mp=110572"]').count() == 1
                assert '35,091 votes' in page.inner_text('#matched-ridings')
                assert page.locator('a[href$="/voterecord/#mp=110572"]').count()==1
                assert page.locator('.rep-card a[href$="#mp=110572&q=Housing"]').count()==1
                page.click('a[href="#browse-ridings"]')
                page.fill('#riding-query','Halifax')
                page.click('#riding-list a[href="#riding=12006"]')
                page.wait_for_selector('#chosen-riding .vote-list')
                assert 'District 12006' in page.inner_text('#chosen-riding')
                assert page.locator('#chosen-riding .house-main').get_attribute('href')=='https://coolcode.ca/voterecord/#district=12006&session=45-1'
                assert page.locator('#chosen-riding a[href$="/ballothistory/boundaries/?id=12006"]').count()==1
                assert page.locator('#chosen-riding a[href$="/ballothistory/?group=Federal+2025&q=fed-2025-12006#rows"]').count()==1
                assert page.locator('#chosen-riding .house-votes a').last.get_attribute('href').endswith('&q=C-5')
                assert page.locator('#chosen-riding a[href$="/federal-riding-profiles/halifax/"]').count()==1
                page.fill('#riding-query','Terrebonne')
                page.click('#riding-list a[href="#riding=24073"]')
                page.wait_for_selector('#chosen-riding a:has-text("Elections Canada notice")')
                page.set_viewport_size({'width':320,'height':780})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.evaluate("location.hash=''")
                page.locator('#browse-ridings > summary').click()
                assert not requests, 'Opening saved example must not send location to provider'
                assert 'SAVED PUBLIC EXAMPLE' in page.locator('#receipt-kind').inner_text()
                assert page.locator('#postal-code').is_visible() and page.locator('#postal-code').input_value() == ''
                page.set_viewport_size({'width': 390, 'height': 844})
                assert page.locator('#postal-code').bounding_box()['y'] < 650
                page.locator('#preview-example').click()
                assert page.locator('#results-heading').evaluate("node => node === document.activeElement")
                assert not requests
                page.set_viewport_size({'width': 1280, 'height': 1000})
                page.screenshot(path=str(screenshots / 'desktop.png'), full_page=True)
                page.locator('#filter').fill('no-matching-name-xyz')
                assert page.locator('.rep-card').count() == 0
                page.locator('#filter').fill('')
                page.locator('input[name="mode"][value="coordinates"]').check()
                page.locator('#latitude').fill('49.2827')
                page.locator('#longitude').fill('-123.1207')
                page.locator('#search-button').click()
                page.wait_for_function("document.querySelector('#status').textContent.startsWith('Lookup complete.') && document.querySelector('#results-heading').textContent === '49.2827, -123.1207'")
                assert 'LIVE LOOKUP' in page.locator('#receipt-kind').inner_text()
                assert len(requests) == 2, requests
                assert '49.2827' in requests[0] and '-123.1207' in requests[0]
                assert '49.2827, -123.1207' == page.locator('#results-heading').inner_text()
                assert page.locator('.rep-card').count() == expected
                with page.expect_download() as download_info:
                    page.locator('#export-json').click()
                downloaded = Path(temporary) / 'receipt.json'
                download_info.value.save_as(downloaded)
                exported = json.loads(downloaded.read_text())
                assert exported['query']['latitude'] == 49.2827
                page.locator('#import-receipt').set_input_files(downloaded)
                page.wait_for_function("document.querySelector('#receipt-kind').textContent.includes('IMPORTED')")
                with page.expect_download() as download_info:
                    page.locator('#export-csv').click()
                csv_path = Path(temporary) / 'receipt.csv'
                download_info.value.save_as(csv_path)
                assert 'Retrieved UTC' in csv_path.read_text()
                failing = True
                page.locator('#search-button').click()
                page.wait_for_function("document.querySelector('#status').textContent.includes('previous capture is unchanged')")
                assert page.locator('.rep-card').count() == expected
                failing = False
                page.locator('input[name="mode"][value="postal"]').check()
                page.locator('#postal-code').fill('l5g 4l3')
                page.locator('#search-button').click()
                page.wait_for_function("document.querySelector('#status').textContent.startsWith('Lookup complete.') && document.querySelector('#results-heading').textContent === 'L5G 4L3'")
                assert page.locator('.rep-card').count() > 0
                assert postal['representatives_centroid'][0]['name'] in page.locator('#representatives').inner_text()
                assert 'District 35064' in page.inner_text('#matched-ridings')
                assert 'District 35061' not in page.inner_text('#matched-ridings')
                assert 'MISSISSAUGA, ON' in page.locator('#capture-summary').inner_text()
                assert requests[-1].endswith('/postcodes/L5G4L3/')
                with page.expect_download() as download_info:
                    page.locator('#export-json').click()
                postal_path = Path(temporary) / 'postal-receipt.json'
                download_info.value.save_as(postal_path)
                assert json.loads(postal_path.read_text())['responses']['postal'] == postal
                # Simulate a second possible district without altering the real saved fixture.
                postal['boundaries_concordance'].append({
                    'name':'Mississauga East—Cooksville', 'external_id':'35062',
                    'url':'/boundaries/federal-electoral-districts-2023-representation-order/35062/'})
                page.set_viewport_size({'width':320,'height':780})
                page.locator('#search-button').click()
                choices = page.locator('.riding-chooser > ul > li')
                choices.first.wait_for()
                previous = len(requests)
                assert choices.count() == 2
                assert 'Postal centroid' in choices.first.inner_text()
                assert 'Postal concordance' in choices.last.inner_text()
                assert page.locator('#matched-ridings .house-main, #representatives .house-main').count() == 0
                official = choices.first.locator('a')
                assert official.get_attribute('href') == 'https://www.elections.ca/map_02.aspx?d=35064&lang=e&p=06_ON&t=/1Dis/35064'
                assert official.get_attribute('referrerpolicy') == 'no-referrer'
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                choices.first.locator('button').press('Enter')
                selected = page.locator('#selected-riding')
                assert 'Charles Sousa' in selected.inner_text()
                assert selected.locator('.house-main').get_attribute('href') == 'https://coolcode.ca/voterecord/#mp=114349'
                assert selected.locator('a[href$="/hansardlines/#mp=114349"]').count() == 1
                assert not any('L5G' in href for href in selected.locator('a').evaluate_all('links=>links.map(a=>a.href)'))
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                choices.last.locator('button').click()
                assert selected.locator('a[href*="#mp="]').count() == 0
                assert selected.locator('.house-main').get_attribute('href') == 'https://coolcode.ca/voterecord/#district=35062&session=45-1'
                assert choices.first.locator('button').get_attribute('aria-pressed') == 'false'
                assert len(requests) == previous
                imported = json.loads(postal_path.read_text())
                imported['responses']['postal'] = postal
                postal_path.write_text(json.dumps(imported))
                page.locator('#import-receipt').set_input_files(postal_path)
                page.wait_for_function("document.querySelector('#receipt-kind').textContent.includes('IMPORTED')")
                assert not selected.locator('.riding-card').count()
                choices.first.locator('button').click()
                assert selected.locator('a[href*="#mp="]').count() == 0
                assert 'district=35064&session=45-1' in selected.locator('.house-main').get_attribute('href')
                assert len(requests) == previous
                postal['boundaries_concordance'].clear()
                empty_postal = True
                page.locator('#search-button').click()
                page.wait_for_function("document.querySelector('#status').textContent.startsWith('Lookup complete. 0')")
                assert page.locator('.rep-card').count() == 0
                assert not choices.count()
                assert page.locator('.boundary-row').count() > 0
                assert page.locator('#empty-results').is_visible()
                page.locator('#load-example').click()
                page.set_viewport_size({'width': 390, 'height': 844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=str(screenshots / 'mobile.png'), full_page=True)
                profiles = page.locator('.profile-links a').evaluate_all('links => links.map(link => link.href)')
                assert len(profiles) == 4
                for width in [1280, 320]:
                    page.set_viewport_size({'width': width, 'height': 900})
                    for url in profiles:
                        page.goto(url)
                        assert page.locator('.results tbody tr').count() >= 5
                        assert page.locator('.census tbody tr').count() == 3
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                        assert page.evaluate("Array.from(document.querySelectorAll('th,td')).every(cell=>cell.scrollWidth<=cell.clientWidth+1)")
                        if 'langley-township' in url:
                            page.screenshot(path=str(screenshots / f'profile-{width}.png'), full_page=True)
                page.locator('a[href^="../../#riding="]').click()
                page.wait_for_selector('#chosen-riding .vote-list')
                assert 'District 12005' in page.inner_text('#chosen-riding')
                assert not errors, errors
                browser.close()
            print('Browser checks passed: saved data, custom coordinates and real postal shape, missing representative groups, raw export, filter, import, error retention and mobile layout')
        finally:
            server.shutdown()


if __name__ == '__main__':
    main()
