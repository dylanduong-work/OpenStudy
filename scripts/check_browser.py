"""Browser smoke test. Uses a fresh server, temporary data and a clean browser profile."""
import argparse
import json
import re
from pathlib import Path
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app


def exercise_tabs(page):
    """Check that an open study session reflects changes made in another tab."""
    errors = []
    other = page.context.new_page()
    other.on('pageerror', lambda error: errors.append(str(error)))
    page.on('pageerror', lambda error: errors.append(str(error)))

    def click(tab, action):
        tab.locator(f'[data-action="{action}"]:visible').first.click(timeout=5000)

    other.goto(page.url)
    expect(other.locator('#practice-count')).to_have_text('0')
    click(other, 'practice')
    expect(other.locator('#practice-empty')).to_be_visible()
    click(page, 'import')
    click(page, 'text-tab')
    page.locator('#import-name').fill('Two tabs')
    page.locator('#import-text').fill(
        'A triangle is a shape with three sides.\n\nA square is a shape with four equal sides.')
    page.locator('#import-submit').click()
    expect(page.locator('#lecture-title')).to_have_text('Two tabs')
    click(page, 'flip')
    click(page, 'verify')
    front = other.locator('#practice-front')
    expect(front).to_be_visible()
    expect(front).to_contain_text('triangle')
    click(other, 'reveal-practice')
    click(other, 'practice-evidence')
    expect(other.locator('#source-dialog')).to_be_visible()
    click(page, 'next')
    click(page, 'flip')
    click(page, 'verify')
    expect(other.locator('#practice-count')).to_have_text('2')
    expect(other.locator('#practice-back')).to_be_visible()
    click(page, 'practice')
    expect(page.locator('#practice-front')).to_contain_text('triangle')
    click(page, 'reveal-practice')
    page.locator('[data-action="rate-practice"][data-rating="3"]').click()
    expect(front).to_contain_text('square')
    expect(other.locator('#source-dialog')).to_be_hidden()
    expect(other.locator('#practice-back')).to_be_hidden()
    expect(other.locator('#practice-count')).to_have_text('1')
    expect(page.locator('#practice-front')).to_contain_text('square')
    # Retiring the previously rated card invalidates its return-time hint.
    expect(page.locator('#practice-next')).to_be_visible()
    other.keyboard.press('Escape')
    other.goto(page.url)
    expect(other.locator('#lecture-title')).to_have_text('Two tabs')
    click(other, 'verify')
    expect(page.locator('#practice-next')).to_be_hidden()
    expect(page.locator('#practice-front')).to_contain_text('square')
    click(other, 'practice')
    expect(front).to_contain_text('square')
    page.keyboard.press('Escape')
    click(other, 'reveal-practice')
    click(page, 'verify')  # Undo the square's source approval.
    expect(other.locator('#practice-empty')).to_be_visible()
    expect(other.locator('#practice-count')).to_have_text('0')
    expect(other.locator('#practice-check')).to_have_text('Check 2 cards')
    other.locator('#practice-check').click()
    expect(other.locator('#verified-count')).to_have_text('0/2 source-checked')
    expect(other.locator('#cards-title')).to_be_focused()
    click(other, 'practice')
    expect(other.locator('#practice-empty')).to_be_visible()
    click(page, 'verify')
    expect(front).to_be_visible()
    expect(other.locator('#practice-back')).to_be_hidden()
    click(other, 'reveal-practice')
    click(page, 'edit')
    page.locator('#edit-front').fill('How many sides does a square have?')
    page.locator('#edit-save').click()
    expect(other.locator('#practice-empty')).to_be_visible()
    click(page, 'verify')
    expect(front).to_have_text('How many sides does a square have?')
    expect(other.locator('#practice-back')).to_be_hidden()
    click(other, 'reveal-practice')
    click(page, 'practice')
    click(page, 'reveal-practice')
    page.locator('[data-action="rate-practice"][data-rating="3"]').click()
    expect(other.locator('#practice-count')).to_have_text('0')
    expect(other.locator('#practice-empty')).to_be_visible()
    expect(other.locator('#practice-next')).to_be_visible()
    expect(other.locator('#practice-ratings')).to_be_hidden()
    expect(page.locator('#practice-next')).to_be_visible()
    page.keyboard.press('Escape')
    click(page, 'delete')
    page.locator('#delete-confirm').click()
    expect(other.locator('#practice-next')).to_be_hidden()
    expect(page.locator('#lecture-title')).to_have_text('How memory works')
    other.close()
    assert not errors, errors
    print('Two-tab practice checks passed')


def exercise(page, screenshot, questions, media):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.set_default_timeout(6000)
    find = page.locator
    def action(name):
        return find(f'[data-action="{name}"]:visible').first

    def capture_workspace(filename):
        page.evaluate('document.activeElement.blur(); window.scrollTo(0, 0)')
        page.wait_for_function('''() => document.querySelector('#slide-image').naturalWidth > 0
            && document.querySelector('.wave-unplayed')?.getBBox().height > 10''')
        page.screenshot(path=str(ROOT / 'docs' / filename), animations='disabled')

    expect(find('#lecture-title')).to_have_text('How memory works')
    expect(find('#card-panel')).to_be_visible()
    page.wait_for_function("document.querySelector('#lecture-audio').duration > 1")
    for width in (320, 375, 768, 851, 1280):
        page.set_viewport_size({'width': width, 'height': 850})
        page.wait_for_timeout(300)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), width
        if width == 320:
            icon = find('#export-menu [data-icon="download"] .inline-icon').first
            assert icon.bounding_box()['width'] >= 14
            find('#export-menu summary').click()
            expect(find('#export-menu .menu-panel')).to_be_in_viewport(ratio=1)
            page.keyboard.press('Escape')
            for selector in ('#speed', '.source-chip', '.transcript-button'):
                assert find(selector).first.bounding_box()['height'] >= 44, selector
        if screenshot and width == 1280:
            page.set_viewport_size({'width': 1280, 'height': 910})
            capture_workspace('workspace.png')
        if screenshot and width == 375:
            capture_workspace('workspace-mobile.png')

    nav = find('#section-nav')
    expect(nav).to_be_visible()
    expect(find('#wave-markers .wave-marker').first).to_be_attached()
    expect(find('html')).to_have_attribute('data-theme', 'light')
    page.emulate_media(color_scheme='dark')
    expect(find('html')).to_have_attribute('data-theme', 'dark')
    page.emulate_media(color_scheme='light')
    expect(find('html')).to_have_attribute('data-theme', 'light')
    find('#theme-toggle').click()
    page.reload()
    expect(find('html')).to_have_attribute('data-theme', 'dark')
    expect(find('#slide-image')).to_be_visible()
    page.wait_for_function("document.querySelector('#slide-image').naturalWidth > 0")
    if screenshot:
        capture_workspace('workspace-dark.png')
    page.set_viewport_size({'width': 375, 'height': 667})
    find('.library-toggle').click()
    expect(find('.drawer-close')).to_be_focused()
    page.keyboard.press('Shift+Tab')
    expect(find('.brand')).to_be_focused()
    page.keyboard.press('Shift+Tab')
    expect(find('#lecture-list button').last).to_be_focused()
    page.keyboard.press('Escape')
    expect(find('.library-toggle')).to_be_focused()
    def expect_card_landing():
        expect(nav.get_by_text('Flashcards')).to_have_attribute('aria-current', 'location')
        gap = find('#cards-title').evaluate('''title => title.getBoundingClientRect().top
            - document.querySelector('#section-nav').getBoundingClientRect().bottom''')
        assert 0 <= gap <= 24, gap

    # Entry from an empty queue returns to the first question without approving it.
    action('next').click()
    action('practice').click()
    expect(find('#practice-check')).to_have_text('Check 5 cards')
    find('#practice-check').click()
    expect(find('#practice-dialog')).to_be_hidden()
    expect_card_landing()
    expect(find('.card-position')).to_have_text('1 / 5')
    expect(find('#verified-count')).to_have_text('0/5 source-checked')
    expect(find('.card-answer')).to_have_count(0)
    assert find('#questions-button').bounding_box()['height'] >= 44
    action('flip').click()
    expect(action('verify')).to_be_in_viewport(ratio=1)
    expect(find('.card-question')).to_be_in_viewport(ratio=1)
    action('flip').click()
    nav.get_by_text('Notes', exact=True).click()
    expect(nav.get_by_text('Notes')).to_have_attribute('aria-current', 'location')
    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
    expect(nav.get_by_text('Flashcards')).to_have_attribute('aria-current', 'location')
    for label, title in [('Flashcards', '#cards-title'), ('Notes', '#notes-title'), ('Slides', '#slides-title')]:
        link = nav.get_by_text(label, exact=True)
        link.click()
        expect(link).to_have_attribute('aria-current', 'location')
        expect(find(title)).to_be_in_viewport(ratio=1)
        expect(nav).to_be_in_viewport(ratio=1)
        page.wait_for_function('''title => document.querySelector(title).getBoundingClientRect().top
            >= document.querySelector('#section-nav').getBoundingClientRect().bottom - 1''', arg=title)
    find('#theme-toggle').click()
    expect(find('html')).to_have_attribute('data-theme', 'light')

    demo = json.loads((ROOT / 'demo/lecture.json').read_text(encoding='utf-8'))
    first = demo['cards'][0]
    source = next(s['text'] for s in demo['segments'] if s['id'] == first['source'])
    panel = find('#card-panel')
    for width in (375, 1280):
        page.set_viewport_size({'width': width, 'height': 850})
        if width == 375:
            nav.get_by_text('Flashcards', exact=True).click()
            expect_card_landing()
        expect(panel).not_to_contain_text(first['back'])
        expect(panel).not_to_contain_text(source)
        action('flip').click()
        question = panel.get_by_text(first['front'], exact=True)
        answer = panel.get_by_text(first['back'], exact=True)
        excerpt = panel.get_by_text(source, exact=True)
        for item in (question, answer, excerpt):
            expect(item).to_be_visible()
            assert item.evaluate('e => e.scrollHeight <= e.clientHeight + 1')
        assert question.bounding_box()['y'] < answer.bounding_box()['y']
        assert question.evaluate('e => parseFloat(getComputedStyle(e).fontSize)') < answer.evaluate(
            'e => parseFloat(getComputedStyle(e).fontSize)')
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), width
        expect(action('verify')).to_contain_text('Answer matches source')
        expect(panel).to_contain_text('Anki')
        if screenshot and width == 375:
            panel.screenshot(path=str(ROOT / 'docs/flashcard-mobile.png'), animations='disabled')
        if width == 375:
            action('verify').click()
            expect(find('#verified-count')).to_contain_text('1')
            expect(find('#review-progress')).to_have_js_property('value', 1)
            expect(action('verify')).to_contain_text('Undo source check')
            action('verify').click()
            expect(find('#verified-count')).to_contain_text('0')
            expect(find('#export-cards')).not_to_have_attribute('href', re.compile('.+'))
        action('flip').click()
        expect(panel).not_to_contain_text(first['back'])
        expect(panel).not_to_contain_text(source)

    def check_slide(number):
        image = find('#slide-image')
        expect(image).to_be_visible()
        expect(image).to_have_attribute('src', re.compile(rf'^/api/lectures/demo/slides/{number}\.png(?:\?revision=\d+)?$'))
        page.wait_for_function("document.querySelector('#slide-image').naturalWidth > 0")

    check_slide(1)
    action('attach-slides').click()
    find('#slides-file').set_input_files(ROOT / 'demo/slides.pdf')
    find('#slides-submit').click()
    expect(find('#slides-dialog')).to_be_hidden()
    check_slide(1)
    action('edit-slide').click()
    find('#slide-start').fill('2')
    find('#slide-time-submit').click()
    expect(find('#slide-time-dialog')).to_be_hidden()
    expect(find('#slide-image')).to_be_hidden()
    expect(find('#slide-list [aria-current]')).to_have_count(0)
    find('[data-action="seek-slide"][data-page="1"]').click()
    check_slide(1)
    page.evaluate("document.querySelector('#lecture-audio').currentTime = 1")
    expect(find('#slide-image')).to_be_hidden()
    find('[data-action="seek-slide"][data-page="4"]').click()
    check_slide(4)
    page.evaluate("document.querySelector('#lecture-audio').pause()")
    page.evaluate("document.querySelector('#lecture-audio').currentTime = 7.8")
    check_slide(1)
    action('play').click()
    check_slide(2)
    action('play').click()
    action('edit-slide').click()
    find('#slide-start').fill('7.25')
    find('#slide-time-submit').click()
    expect(find('#slide-time-dialog')).to_be_hidden()
    page.reload()
    expect(find('#lecture-title')).to_have_text('How memory works')
    page.wait_for_function("document.querySelector('#lecture-audio').duration > 1")
    page.evaluate("document.querySelector('#lecture-audio').currentTime = 7.5")
    check_slide(2)
    expect(find('#slide-method')).to_contain_text('Manual')
    action('next').click()
    find('#card-panel [data-action="evidence"]').click()
    page.wait_for_function("document.querySelector('#lecture-audio').currentTime >= 8")
    action('play').click()
    action('flip').click()
    action('verify').click()
    expect(find('#verified-count')).to_contain_text('1')
    find('#export-menu summary').click()
    with page.expect_download() as dl:
        find('#export-cards').click()
    assert dl.value.suggested_filename.endswith('.apkg')
    assert dl.value.path().stat().st_size > 1000
    page.reload()
    expect(find('#verified-count')).to_contain_text('1')
    # A source check enables practice but is not itself a recall rating.
    expect(find('#practice-count')).to_contain_text('1')
    page.set_viewport_size({'width': 375, 'height': 667})
    with page.expect_response('**/api/reviews'):
        action('practice').click()
    dialog = find('#practice-dialog')
    expect(dialog).to_be_visible()
    expect(find('#practice-front')).to_have_text(demo['cards'][1]['front'])
    expect(find('#practice-back')).to_be_hidden()
    expect(find('[data-action="rate-practice"]:visible')).to_have_count(0)

    expect(find('#practice-description')).to_be_hidden()
    expect(find('#practice-check')).to_be_hidden()
    status = find('#practice-status').inner_text()
    assert status == '1 card left', status

    # Simulate an older review reaching the head of the queue during recall.
    expect(find('#practice-reveal')).to_be_enabled()
    def reordered(route):
        queue = route.fetch().json()
        queue.update(due=2, eligible=2, currentCardDue=True)
        queue['card'].update(front='Another card is now due', token='another-card', id='another')
        route.fulfill(json=queue)

    def background_refresh():
        with page.expect_response('**/api/reviews'):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))")
        expect(find('#practice-front')).to_have_text(demo['cards'][1]['front'])

    page.route('**/api/reviews', reordered)
    background_refresh()
    action('reveal-practice').click()
    background_refresh()
    page.unroute('**/api/reviews', reordered)
    background_refresh()
    expect(find('#practice-back')).to_have_text(demo['cards'][1]['back'])
    expect(dialog).to_contain_text(demo['segments'][1]['text'])
    expect(find('[data-action="rate-practice"]:visible')).to_have_count(4)
    for control in find('[data-action="rate-practice"]').all():
        expect(control).to_be_in_viewport(ratio=0.99)
    assert dialog.evaluate('e => e.scrollWidth <= e.clientWidth + 1')
    if screenshot:
        page.set_viewport_size({'width': 420, 'height': 980})
        dialog.screenshot(path=str(ROOT / 'docs/practice.png'), animations='disabled')
        page.set_viewport_size({'width': 375, 'height': 667})
    action('practice-evidence').click()
    expect(find('#source-dialog')).to_contain_text(demo['segments'][1]['text'])
    expect(find('#source-dialog audio')).to_have_attribute('src', re.compile('/demo/file#t=8.17,16.19$'))
    page.keyboard.press('Escape')
    expect(dialog).to_be_visible()
    with page.expect_response(lambda r: r.url.endswith('/review')) as result:
        find('[data-action="rate-practice"][data-rating="3"]').click()
    saved = result.value.json()
    assert result.value.ok and saved['due'] == 0
    assert saved['scheduled'] == saved['ratings'] == 1
    assert saved['nextDue'] and saved['nextDue'] == saved['ratedDue']
    expect(find('#practice-next')).to_be_visible()
    expect(find('#practice-count')).to_contain_text('0')
    page.reload()
    expect(find('#verified-count')).to_contain_text('1')
    with page.expect_response('**/api/reviews') as refreshed:
        action('practice').click()
    assert refreshed.value.json()['nextDue'] == saved['nextDue']
    expect(find('#practice-check')).to_be_hidden()
    expect(find('#practice-next')).to_be_visible()
    expect(find('[data-action="rate-practice"]:visible')).to_have_count(0)
    page.keyboard.press('Escape')
    page.set_viewport_size({'width': 1280, 'height': 850})
    action('import').click()
    action('text-tab').click()
    find('#import-name').fill('Tiếng Việt')
    # A multi-line source can push the controls below the viewport on reveal.
    source_text = 'Hàm số là một quy tắc xác định giá trị đầu ra.\n' + '\n'.join(
        f'f({n}) = {n * n}' for n in range(32))
    find('#import-text').fill(source_text)
    find('#import-submit').click()
    expect(find('#lecture-title')).to_have_text('Tiếng Việt')
    expect(find('#card-panel')).to_contain_text('Hàm số')
    page.set_viewport_size({'width': 375, 'height': 667})
    action('flip').click()
    expect(panel.get_by_text(source_text, exact=True)).to_be_visible()
    expect(panel.locator('.card-question')).to_be_in_viewport()
    expect(panel.locator('.card-answer')).to_be_in_viewport()
    action('verify').click()
    expect(find('#verified-count')).to_contain_text('1')
    expect(find('#practice-count')).to_contain_text('1')
    action('edit').click()
    find('#edit-back').fill('Một quy tắc xác định giá trị đầu ra.')
    find('#edit-save').click()
    expect(find('#verified-count')).to_contain_text('0')
    expect(find('#practice-count')).to_contain_text('0')
    page.set_viewport_size({'width': 1280, 'height': 850})
    action('delete').click()
    find('#delete-confirm').click()
    expect(find('#lecture-title')).to_have_text('How memory works')
    # A subtitle card has a timestamp but must never play an unrelated recording.
    action('import').click()
    action('file-tab').click()
    find('#import-file').set_input_files({
        'name': 'Geometry.srt', 'mimeType': 'application/x-subrip',
        'buffer': b'1\n00:00:01,000 --> 00:00:05,000\nA triangle is a polygon with three sides.\n',
    })
    find('#import-name').fill('Geometry')
    find('#import-submit').click()
    expect(find('#lecture-title')).to_have_text('Geometry')
    expect(nav.get_by_text('Slides', exact=True)).to_be_hidden()
    expect(nav.get_by_text('Notes', exact=True)).to_be_visible()
    expect(nav.get_by_text('Flashcards', exact=True)).to_be_visible()
    action('flip').click()
    action('verify').click()
    expect(find('#practice-count')).to_contain_text('1')
    find('#lecture-list [data-id="demo"]').click()
    expect(find('#lecture-title')).to_have_text('How memory works')
    action('practice').click()
    expect(find('#practice-lecture')).to_have_text('Geometry')
    action('reveal-practice').click()
    action('practice-evidence').click()
    expect(find('#source-dialog')).to_contain_text('polygon with three sides')
    expect(find('#source-dialog audio, #source-dialog [data-action="evidence"]')).to_have_count(0)
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    find('#lecture-list').get_by_text('Geometry', exact=True).click()
    expect(find('#lecture-title')).to_have_text('Geometry')
    action('delete').click()
    find('#delete-confirm').click()
    expect(find('#lecture-title')).to_have_text('How memory works')
    expect(find('#practice-count')).to_contain_text('0')
    if media:
        action('import').click()
        action('file-tab').click()
        find('#import-file').set_input_files(ROOT / 'demo/lecture.mp3')
        expect(find('#import-slides-field')).to_be_visible()
        find('#import-slides').set_input_files(ROOT / 'demo/slides.pdf')
        find('#import-name').fill('Paired import')
        find('#import-submit').click()
        expect(find('#lecture-title')).to_have_text('Paired import')
        expect(find('#slides-panel')).to_be_visible(timeout=60000)
        expect(find('#slide-list .slide-cue')).to_have_count(5)
        find('[data-action="seek-slide"][data-page="3"]').click()
        page.wait_for_function("document.querySelector('#lecture-audio').currentTime >= 11")
        action('delete').click()
        find('#delete-confirm').click()
        expect(find('#lecture-title')).to_have_text('How memory works')
    if questions:
        action('questions').click()
        find('#questions-language').select_option('vi')
        find('#questions-count').select_option('2')
        with page.expect_response(lambda r: r.url.endswith('/questions'), timeout=240000) as pending:
            find('#questions-submit').click()
        result = pending.value.json()
        assert result.get('added', 0) > 0, result
        expect(find('.card-origin')).to_be_visible()
        action('flip').click()
        expect(find('.evidence-quote').first).to_be_visible()
        cards = result['lecture']['cards'][-result['added']:]
        for card in cards:
            print(card['front'], card['back'], card['quote'])
            assert not card['verified'] and card['origin'] == 'local-llm'
        find('#card-panel [data-action="evidence"]').click()
        page.wait_for_function("!document.querySelector('#lecture-audio').paused")
        action('verify').click()
        expect(find('#verified-count')).to_contain_text('2')
        page.reload()
        expect(find('#verified-count')).to_contain_text('2')
    assert not errors, errors
    print('Browser checks passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--media', action='store_true')
    parser.add_argument('--questions', action='store_true')
    parser.add_argument('--screenshot', action='store_true')
    parser.add_argument('--channel', help='e.g. chrome for an installed Google Chrome')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as data_dir, sync_playwright() as pw:
        server = make_server('127.0.0.1', 0, create_app({'DATA_DIRECTORY': data_dir}), threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(channel=args.channel)
            tab = browser.new_context(color_scheme='light').new_page()
            tab.goto(f'http://127.0.0.1:{server.server_port}/')
            exercise_tabs(tab)
            tab.reload()
            exercise(tab, args.screenshot, args.questions, args.media)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
