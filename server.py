from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
from pathlib import Path
from youtube_transcript_api import YouTubeTranscriptApi
from requests import Session
from requests.exceptions import ConnectionError


class Client(Session):
    def request(self, *args, **kwargs):
        kwargs['timeout'] = 7
        return super().request(*args, **kwargs)


def load(client, video, lang):
    try:
        tracks = list(YouTubeTranscriptApi(http_client=client).list(video))
        tracks.sort(key=lambda t: (t.language_code != lang, t.is_generated))
        for track in tracks[:3]:
            options = [track]
            if track.language_code != lang and track.is_translatable:
                try:
                    options.insert(0, track.translate(lang))
                except Exception:
                    pass
            for option in options:
                try:
                    rows = [[int(s.start), s.text] for s in option.fetch() if s.text.strip()]
                    if rows:
                        return dict(source='captions', rows=rows)
                except Exception:
                    continue
    except Exception:
        pass
    page = client.get('https://www.youtube.com/watch', params={'v': video, 'hl': lang})
    page.raise_for_status()
    marker = re.search(r'ytInitialPlayerResponse\s*=\s*', page.text)
    if not marker:
        raise ValueError('No video data')
    info = json.JSONDecoder().raw_decode(page.text, marker.end())[0]['videoDetails']
    if info['videoId'] != video:
        raise ValueError('Unexpected video')
    lines = [line.strip() for line in info['shortDescription'].splitlines()
             if 'http' not in line and len(line.split()) >= 4]
    if len(' '.join(lines).split()) < 20:
        raise ValueError('Insufficient description')
    return dict(source='description', rows=[[None, line] for line in lines])


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        match = re.fullmatch('/captions/(ru|en|pl)/([a-zA-Z0-9_-]{11})', self.path)
        if self.path == '/Browser.zip':
            body = Path(__file__).with_name('Browser.zip').read_bytes()
            mime = 'application/zip'
        elif self.path.split('?')[0] in ('/', '/index.html'):
            body = Path(__file__).with_name('index.html').read_bytes()
            mime = 'text/html'
        elif match:
            try:
                with Client() as client:
                    body = json.dumps(load(client, match[2], match[1])).encode()
            except ConnectionError:
                return self.send_error(502)
            except Exception:
                return self.send_error(422)
            mime = 'application/json'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    server = ThreadingHTTPServer((os.getenv('HOST', '127.0.0.1'), 3000), App)
    if os.getenv('OPEN_BROWSER'):
        import webbrowser
        webbrowser.open('http://127.0.0.1:3000')
    server.serve_forever()
