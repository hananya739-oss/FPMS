"""Run locally with: python test_smoke.py. Isolated disposable SQLite database."""
import tempfile, os, datetime, json
from pathlib import Path
from fastapi.testclient import TestClient
import app as a
results=[]
def check(ids,description,condition):
 assert condition,description
 results.append({'srs_ids':ids,'result':description,'status':'Pass'})
with tempfile.TemporaryDirectory() as d:
 a.DB=os.path.join(d,'test.db');a.init();c=TestClient(a.app,follow_redirects=False)
 check(['2.1.'],'Catalogue renders seeded products',c.get('/').status_code==200 and 'Red Rose Bouquet' in c.get('/').text and 'Chocolate Cake' in c.get('/').text)
 check(['2.2.'],'Name/category search selects matching items (partial requirement)', 'Red Rose Bouquet' in c.get('/?q=Rose&category=Flowers').text and 'Chocolate Cake' not in c.get('/?q=Rose&category=Flowers').text)
 check(['2.3.'],'Catalogue includes price, stock and description; delivery availability not separately shown (partial requirement)','499' in c.get('/').text and '20 in stock' in c.get('/').text and 'Fresh red roses' in c.get('/').text)
 check(['2.4.','3.1.'],'Quantity and gift message are saved in cart',c.post('/add/1',data={'qty':2,'message':'Happy birthday'}).status_code==303 and 'Happy birthday' in c.get('/cart').text)
 check(['3.3.'],'Subtotal for two roses is 998 and delivery charge is 50','998' in c.get('/cart').text and '1048' in c.get('/checkout').text)
 check(['3.2.'],'Cart quantity update and removal work',c.post('/cart',data={'id':'1','qty':'1'}).status_code==303 and '499' in c.get('/cart').text and c.post('/cart',data={'id':'1','qty':'0'}).status_code==303 and 'empty' in c.get('/cart').text)
 check(['3.5.'],'Excessive stock quantity is rejected',c.post('/add/1',data={'qty':100}).status_code==400)
 assert c.post('/add/1',data={'qty':2}).status_code==303
 data=dict(name='Demo Customer',address='Demo address',date=datetime.date.today().isoformat(),slot='Morning',method='Demo UPI',payment='fail')
 check(['3.4.','3.5.'],'Past and malformed delivery dates are rejected',c.post('/checkout',data={**data,'date':'2000-01-01'}).status_code==400 and c.post('/checkout',data={**data,'date':'invalid'}).status_code==400)
 check(['4.1.'],'Simulated UPI and card options are offered; real payment not implemented (partial requirement)','Demo UPI' in c.get('/checkout').text and 'Demo Card' in c.get('/checkout').text)
 check(['4.2.','4.4.','4.5.'],'Failed simulated payment is rejected and transaction is recorded',c.post('/checkout',data=data).status_code==400)
 with a.db() as db:
  assert db.execute('SELECT COUNT(*) FROM orders').fetchone()[0]==0
  assert db.execute('SELECT status FROM payments').fetchone()[0]=='Failed'
  assert db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0]==20
 data['payment']='success';r=c.post('/checkout',data=data)
 check(['4.2.','4.4.','4.5.','5.1.','5.2.'],'Successful simulated payment produces persisted order, transaction and receipt redirect',r.status_code==303 and r.headers['location'].startswith('/receipt/'))
 receipt=c.get(r.headers['location']);check(['7.1.'],'Receipt displays total, delivery, payment and transaction details',receipt.status_code==200 and '1048' in receipt.text and 'Demo UPI' in receipt.text and 'DEMO-' in receipt.text)
 with a.db() as db:
  record=db.execute('SELECT * FROM orders').fetchone();oid=record['id'];stock=db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0];payment=db.execute('SELECT status FROM payments WHERE oid=?',(oid,)).fetchone()[0]
  assert record['customer']=='Demo Customer' and record['address']=='Demo address' and record['slot']=='Morning' and record['total']==1048 and payment=='Success'
 check(['5.3.'],'Stock decreased from 20 to 18 after confirmation',stock==18)
 check(['7.3.'],'Order history links to persisted receipt',oid in c.get('/orders').text and r.headers['location'] in c.get('/orders').text)
 other=TestClient(a.app,follow_redirects=False);check([],'Different browser session cannot view another guest receipt',other.get(r.headers['location']).status_code==404)
 check(['5.4.','8.2.'],'Administrator sign-in opens dashboard and exposes order',c.post('/admin',data={'password':'florist-demo'}).status_code==303 and oid in c.get('/admin').text)
 check(['5.5.','8.2.'],'Invalid order transition rejected',c.post('/admin',data={'action':'status','id':oid,'status':'Delivered'}).status_code==400)
 check(['5.5.','6.3.','8.2.'],'Confirmed → Processing → Dispatched → Delivered; customer can view current local status',all(c.post('/admin',data={'action':'status','id':oid,'status':status}).status_code==303 for status in ['Processing','Dispatched','Delivered']) and 'Delivered' in c.get('/orders').text)
 check(['8.1.'],'Admin adds and deactivates a catalogue item and updates stock',c.post('/admin',data={'action':'add','name':'Test Bouquet','category':'Flowers','description':'Test item','price':300,'stock':3}).status_code==303)
 with a.db() as db:pid=db.execute('SELECT id FROM products WHERE name=?',('Test Bouquet',)).fetchone()[0]
 assert c.post('/admin',data={'action':'stock','id':pid,'name':'Test Bouquet','category':'Flowers','description':'Updated','price':350,'stock':2}).status_code==303
 assert 'Test Bouquet' not in c.get('/').text
 check(['8.3.','8.4.'],'Dashboard displays order, value, inventory and low-stock summary','Non-cancelled order value' in c.get('/admin').text and '1048' in c.get('/admin').text and 'Low stock: 1' in c.get('/admin').text)
 print(f'PASS: {len(results)} automated checks against the local prototype')
 print('\n'.join(f'{i+1:02}. {r["result"]}' for i,r in enumerate(results)))
 Path(__file__).with_name('test_results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
