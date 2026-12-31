"""Smoke-test the built Pages demo or a deployed copy with Playwright."""

import argparse
import json
from pathlib import Path
import threading
from flask import Flask
from werkzeug.serving import make_server


ROOT = Path(__file__).resolve().parents[1]
LESSON = json.loads((ROOT / 'demo/lecture.json').read_text(encoding='utf-8'))
REPO = 'https://github.com/dylanduong-work/OpenStudy'


def exercise(browser, url, width, screenshots):
    from playwright.sync_api import expect

    page = browser.new_page(viewport={'width': width, 'height': 840}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: errors.append(response.url) if response.status >= 400 else None)
    page.set_default_timeout(12000)
    find = page.locator

    def check_fit():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width

    def capture(name):
        if screenshots:
            page.screenshot(path=screenshots / f'{name}-{width}.png', full_page=True, animations='disabled')

    def check_slide(number):
        page.wait_for_function("""n => {
            const img = document.getElementById('slide-image');
            return img.src.endsWith('/' + n + '.png') && img.complete && img.naturalWidth > 0;
        }""", arg=number)

    page.goto(url)
    check_slide(1)
    expect(find('.slide-cue')).to_have_count(5)
    expect(find('#card-question')).to_have_text(LESSON['cards'][0]['front'])
    links = find('a').evaluate_all('(links) => links.map(a => a.href)')
    assert REPO in links and REPO + '/releases/download/v0.1.0/OpenStudy-v0.1.0.zip' in links
    check_fit()
    capture('lesson')
    find('#play-toggle').click()
    page.wait_for_function("document.querySelector('audio').currentTime > 0.1")
    # Start just before the cue so playback itself must advance the slide.
    find('audio').evaluate('(audio, t) => audio.currentTime = t', LESSON['segments'][1]['start'] - 0.25)
    check_slide(2)
    find('#play-toggle').click()
    find('.slide-cue[data-slide="3"]').click()
    check_slide(4)
    assert abs(find('audio').evaluate('a => a.currentTime') - LESSON['segments'][3]['start']) < 0.5
    find('#slide-prev').click()
    check_slide(3)
    find('#slide-next').click()
    check_slide(4)
    if not find('#transcript').evaluate('e => e.open'):
        find('#transcript summary').click()
    find('.transcript-cue[data-slide="1"]').click()
    check_slide(2)
    check_fit()
    for index, card in enumerate(LESSON['cards']):
        expect(find('#card-question')).to_have_text(card['front'])
        find('#reveal-answer').click()
        expect(find('#answer-text')).to_have_text(card['back'])
        check_fit()
        if index == 0:
            find('#replay-source').click()
            check_slide(1)
            page.wait_for_function("!document.querySelector('audio').paused")
            find('audio').evaluate('(audio, t) => audio.currentTime = t', LESSON['segments'][0]['end'] - 0.25)
            page.wait_for_function("document.querySelector('audio').paused")
            check_slide(1)
            find('#source-excerpt summary').click()
            expect(find('#source-text')).to_have_text(LESSON['segments'][0]['text'])
            capture('answer')
        find('.rating[data-rating="got-it"]').click()
    expect(find('#practice-complete')).to_be_visible()
    check_fit()
    find('#restart-practice').click()
    expect(find('#card-question')).to_have_text(LESSON['cards'][0]['front'])
    expect(find('#practice-complete')).to_be_hidden()
    find('#reveal-answer').press('Enter')
    expect(find('#answer-text')).to_be_visible()
    find('.rating[data-rating="again"]').click()
    expect(find('#card-question')).to_have_text(LESSON['cards'][1]['front'])
    assert not errors, errors
    page.close()
    print(f'Passed at {width}px')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true', help='Preview locally without running tests')
    parser.add_argument('--url', help='Deployed site URL, including trailing slash')
    parser.add_argument('--channel', help='Use chrome for an installed Google Chrome')
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)
    # Serve byte ranges like Pages so browsers can seek in the recording.
    app = Flask(__name__, static_folder=str(ROOT / 'dist/site'), static_url_path='/OpenStudy')
    app.add_url_rule('/OpenStudy/', 'index', lambda: app.send_static_file('index.html'))
    if args.serve:
        app.run(host='127.0.0.1', port=8000)
        raise SystemExit
    from playwright.sync_api import sync_playwright

    server = None
    url = args.url
    if not url:
        server = make_server('127.0.0.1', 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/OpenStudy/'
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=args.channel)
            for width in (1280, 375, 320):
                exercise(browser, url, width, args.screenshots)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
