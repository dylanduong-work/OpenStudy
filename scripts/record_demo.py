"""Record a captioned walkthrough using the real local models and a disposable library."""
import logging
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from time import monotonic

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app

# Captions live outside the app viewport, including when a modal is open.
FRAME = """<!doctype html><meta charset="utf-8">
<style>
body { margin:0; background:#28221e; color:#fffaf0; font-family:system-ui,sans-serif }
iframe { width:100%; height:900px; border:0; display:block }
footer { height:80px; display:flex; align-items:center; gap:28px; padding:0 36px }
b { color:#ffaa8e; letter-spacing:2px; font-size:15px; min-width:178px }
span { font-size:24px; font-weight:520; letter-spacing:-.4px }
i { margin-left:auto; font:600 17px system-ui; color:#d2c5b7 }
</style>
<iframe src="/"></iframe>
<footer><b>OPENSTUDY</b><span>From lecture to spaced practice, on your computer.</span><i>01 / 06</i></footer>"""


def record(work, pw, origin):
    browser = pw.chromium.launch(channel='chrome')
    size = {'width': 1360, 'height': 980}
    context = browser.new_context(viewport=size, record_video_dir=work, color_scheme='light',
                                  record_video_size=size, service_workers='block')
    blocked = []

    def local(route):
        if route.request.url.startswith(origin + '/'):
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    context.route('**/*', local)
    page = context.new_page()
    begin = monotonic()
    page.goto(origin + '/walkthrough')
    frame = page.frame_locator('iframe')
    find = frame.locator
    wait = page.wait_for_timeout

    def caption(number, title, words):
        page.evaluate("""([num,title,words])=>{
            document.querySelector('b').textContent=title;
            document.querySelector('span').textContent=words;
            document.querySelector('i').textContent='0'+num+' / 06';
        }""", [number, title, words])

    def click(name):
        find(f'[data-action="{name}"]:visible').first.click()

    expect(find('#slide-image')).to_be_visible()
    start = monotonic() - begin
    wait(2000)
    caption(2, 'IMPORT', 'Pair an audio recording with the slides used in class.')
    click('import')
    find('#import-file').set_input_files(ROOT / 'demo/lecture.mp3')
    wait(600)
    find('#import-slides').set_input_files(ROOT / 'demo/slides.pdf')
    find('#import-name').fill('Memory in practice')
    wait(1750)
    find('#import-submit').click()
    caption(2, 'TRANSCRIBE', 'Whisper transcribes the recording locally.')
    expect(find('#lecture-title')).to_have_text('Memory in practice')
    expect(find('#slides-panel')).to_be_visible(timeout=90000)
    caption(3, 'FOLLOW ALONG', 'Slides follow playback. Select any page to jump back.')
    find('#lecture-audio').evaluate('audio => audio.currentTime = 6.2')
    click('play')
    wait(4900)
    click('play')
    find('#section-nav').get_by_text('Flashcards').click()
    wait(800)
    caption(4, 'LOCAL AI', 'Generate a question with Qwen. The wait is shortened.')
    click('questions')
    find('#questions-count').select_option('1')
    find('#questions-language').select_option('en')
    wait(1900)
    find('#questions-submit').click()
    cut_from = monotonic() - begin + 2
    expect(find('.card-origin')).to_be_visible(timeout=180000)
    cut_to = monotonic() - begin - .6
    wait(2000)
    caption(5, 'CHECK THE SOURCE', 'Read the original words before adding the card to practice.')
    click('flip')
    find('#card-panel').evaluate("el => el.scrollIntoView({block:'center'})")
    print(find('#card-panel').inner_text(), flush=True)
    wait(2800)
    # Demonstrate an explicit human edit. Never approve the model draft as-is.
    quote = find('#card-panel .evidence-quote').inner_text().lower()
    edits = [
        ('own words', 'Why explain a new idea in your own words?', 'It connects the idea to what you already know.'),
        ('stabilize', 'What does the brain keep doing after you learn something?', 'It continues to stabilize the memory.'),
        ('retrieval', 'What are you doing when you bring an idea back to mind?', 'Practicing retrieval.'),
        ('close your notes', 'What should you try after closing your notes?', 'Explain the idea from memory.'),
        ('spacing', 'How would you space your practice?', 'Spread practice over time.'),
        ('few days', 'When could you practice recalling the idea?', 'Tomorrow, then a few days later.'),
        ('choose one idea', 'How many ideas should you choose for the exercise?', 'One idea from today’s lesson.'),
        ('reminder', 'How can you plan tomorrow’s practice?', 'Set a reminder to recall the idea tomorrow.'),
        ('remember', 'What question opens the lecture?', 'How does a new idea become something you can remember?'),
    ]
    _, front, back = next(item for item in edits if item[0] in quote)
    caption(5, 'EDIT THE DRAFT', 'Rewrite the card in your own words. Check it against the excerpt.')
    click('edit')
    wait(700)
    find('#edit-front').fill(front)
    wait(500)
    find('#edit-back').fill(back)
    wait(1700)
    find('#edit-save').click()
    expect(find('.card-answer')).to_have_text(back)
    wait(2100)
    click('verify')
    expect(find('#practice-count')).to_contain_text('1')
    wait(1300)
    caption(6, 'PRACTICE', 'Recall the answer, then rate how hard it was to remember.')
    click('practice')
    expect(find('#practice-front')).to_be_visible()
    wait(1900)
    click('reveal-practice')
    wait(3200)
    find('[data-action="rate-practice"][data-rating="3"]').click()
    expect(find('#practice-next')).to_be_visible()
    caption(6, 'PRACTICE', 'FSRS schedules your next review. Your library stays on this device.')
    wait(3000)
    context.close()
    path = page.video.path()
    browser.close()
    assert not blocked, blocked
    keep = f'gte(t,{start:.3f})'
    if cut_to > cut_from:
        keep += f'*not(between(t,{cut_from:.3f},{cut_to:.3f}))'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(path), '-an',
                    '-vf', f"select='{keep}',setpts=N/(25*TB)", '-r', '25',
                    '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                    str(ROOT / 'docs/openstudy.mp4')], check=True)


if __name__ == '__main__':
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        app = create_app({'DATA_DIRECTORY': folder})
        app.add_url_rule('/walkthrough', 'walkthrough', lambda: FRAME)
        server = make_server('127.0.0.1', 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            record(folder, playwright, f'http://127.0.0.1:{server.server_port}')
        finally:
            server.shutdown()
            server.server_close()
