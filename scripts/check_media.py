"""Exercise the installed offline model and Anki export in a disposable library."""
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check(folder):
    os.environ['OPENSTUDY_DATA'] = folder
    os.environ['HF_HUB_OFFLINE'] = '1'
    from app import create_app

    client = create_app().test_client()
    headers = {'X-OpenStudy': '1'}
    assert client.get('/api/status').get_json()['transcription'], 'Install Whisper Tiny first'
    with (ROOT / 'demo/lecture.mp3').open('rb') as f, (ROOT / 'demo/slides.pdf').open('rb') as slides:
        response = client.post('/api/lectures', headers=headers,
                               data={'title': 'Transcription check', 'file': (f, 'sample.mp3'),
                                     'slides': (slides, 'slides.pdf')})
    assert response.status_code in (200, 201, 202), response.get_json()
    path = '/api/lectures/' + response.get_json()['id']
    for _ in range(240):
        doc = client.get(path).get_json()
        if doc['status'] != 'processing':
            break
        time.sleep(0.5)
    assert doc['status'] == 'ready', doc.get('error')
    assert doc['cards'] and doc['notes']
    sources = {s['id']: s for s in doc['segments']}
    for item in doc['cards'] + doc['notes']:
        source = sources[item['source']]
        assert source['end'] > source['start'] >= 0
    truth = json.loads((ROOT / 'demo/lecture.json').read_text())['segments']
    assert len(doc['slides']) == len(truth)
    offsets = [round(page['start'] - reference['start'], 2)
               for page, reference in zip(doc['slides'], truth)]
    print('Slide offsets (seconds)', offsets)
    assert all(abs(offset) < 5 for offset in offsets)
    assert client.get(path + '/slides/2.png').data.startswith(b'\x89PNG')
    card = doc['cards'][0]
    result = client.patch(path + '/cards/' + card['id'], headers=headers, json={'verified': True})
    assert result.get_json()['verified']
    result = client.get(path + '/export.apkg')
    assert result.status_code == 200
    with ZipFile(io.BytesIO(result.data)) as deck:
        media = json.loads(deck.read('media'))
        if shutil.which("ffmpeg"):
            assert len(media) == 1
            assert len(deck.read(next(iter(media)))) > 300
        db = Path(folder) / 'inspection.db'
        db.write_bytes(deck.read('collection.anki2'))
        connection = sqlite3.connect(db)
        try:
            assert connection.execute('SELECT count(*) FROM notes').fetchone()[0] == 1
            assert connection.execute('SELECT count(*) FROM cards').fetchone()[0] == 1
            fields = connection.execute('SELECT flds FROM notes').fetchone()[0]
            for filename in media.values():
                assert f'[sound:{filename}]' in fields
        finally:
            connection.close()
        print(f'{len(sources)} timed segments, {len(doc["cards"])} drafts, 1 exported card, {len(media)} media files')
    assert client.delete(path, headers=headers).get_json()['ok']


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(directory)
