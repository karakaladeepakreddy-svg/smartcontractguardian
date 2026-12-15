import requests, websocket, json, time
page=requests.get('http://127.0.0.1:9222/json/list').json()[0]
ws=websocket.create_connection(page['webSocketDebuggerUrl'])
seq=0
def call(method,params=None):
 global seq
 seq+=1; ws.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
 while True:
  d=json.loads(ws.recv())
  if d.get('id')==seq: return d

def ev(expression): return call('Runtime.evaluate',{'expression':expression,'returnByValue':True})['result']['result'].get('value')
print('url',page['url'])
print('inputs',ev("Array.from(document.querySelectorAll('input,textarea,button')).map(x=>({tag:x.tagName,type:x.type,text:x.innerText,placeholder:x.placeholder,aria:x.getAttribute('aria-label')}))"))
print('body',ev('document.body.innerText'))
