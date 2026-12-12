import json,pathlib
p=pathlib.Path('notebooks/02_forecast_backtest_review.ipynb')
d=json.loads(p.read_text(encoding='utf-8'))
for c in d['cells']:
 if c['cell_type']=='code':
  s=''.join(c['source']).replace(chr(92)+'"','"')
  c['source']=s.splitlines(keepends=True)
p.write_text(json.dumps(d,indent=1,ensure_ascii=False)+'\n',encoding='utf-8')
for path in pathlib.Path('notebooks').glob('*.ipynb'):
 book=json.loads(path.read_text(encoding='utf-8'))
 for ix,cell in enumerate(book['cells']):
  if cell['cell_type']=='code': compile(''.join(cell['source']),f'{path}:cell{ix}','exec')
 print(path, 'valid JSON and code cells compile')
