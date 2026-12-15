import requests, re, hashlib, json
b='http://127.0.0.1:3000'
h=requests.get(b+'/').text
a=re.search(r'src="([^"]+\.js)',h).group(1)
x=requests.get(b+a)
print('index_asset',a,'http',x.status_code,'sha256',hashlib.sha256(x.content).hexdigest())
for text in ['No exploits generated','No PoC artifact recorded','PoC generation was skipped because no verified findings were eligible.','PoC generation was skipped because no findings were available.']:
 print('asset_text',repr(text),text in x.text)
for j in ['54f6f930-63d4-46b5-b0ed-de8900425c78','19fa3db4-f262-4241-8cf3-9e3ac326b5e1']:
 d=requests.get(b+'/api/results/'+j).json()['results']
 print('job',j,json.dumps({'findings':[(v.get('vulnerability_type'),v.get('affected_functions'),v.get('evidence_source'),v.get('skeptic_status')) for v in d.get('rechecked_vulnerabilities',[])],'generated_pocs':d.get('generated_pocs'),'poc_status':d.get('poc_status'),'analysis_status':d.get('status')},ensure_ascii=False))
