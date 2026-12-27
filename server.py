from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,re
from pathlib import Path
from youtube_transcript_api import YouTubeTranscriptApi
from requests import Session
class Client(Session):
 def request(self,*a,**kw):
  kw['timeout']=10
  return super().request(*a,**kw)
class App(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path in ('/','/index.html'):
   body=Path(__file__).with_name('index.html').read_bytes()
   mime='text/html'
  elif re.fullmatch('/captions/(?:ru|en|pl)/[a-zA-Z0-9_-]{11}',self.path):
   try:
    with Client() as client:
     tracks=YouTubeTranscriptApi(http_client=client).list(self.path.split('/')[-1])
     lang=self.path.split('/')[2]
     try: track=tracks.find_transcript([lang])
     except Exception: track=next(iter(tracks))
     if track.language_code!=lang and track.is_translatable:
      try: track=track.translate(lang)
      except Exception: pass
     body=json.dumps([[int(s.start),s.text] for s in track.fetch()]).encode()
   except Exception as e:
    print(type(e).__name__,flush=True)
    return self.send_error(422)
   mime='application/json'
  else:return self.send_error(404)
  self.send_response(200)
  self.send_header('Content-Type',mime+'; charset=utf-8')
  self.end_headers()
  self.wfile.write(body)
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',3000),App).serve_forever()
