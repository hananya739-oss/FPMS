from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from jinja2 import Environment, select_autoescape
import uvicorn
import sqlite3, os, uuid, datetime, hmac, sys
app=FastAPI(title='Florist Portal Management System'); app.add_middleware(SessionMiddleware,secret_key=os.environ.get('FPMS_SECRET',uuid.uuid4().hex)); DB=os.path.join(os.path.dirname(sys.executable if getattr(sys,'frozen',False) else __file__),'florist.db')
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init():
 with db() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,category TEXT,price INTEGER,stock INTEGER,description TEXT,active INTEGER DEFAULT 1);CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,customer TEXT,address TEXT,delivery TEXT,slot TEXT,total INTEGER,status TEXT,txn TEXT,method TEXT,owner TEXT);CREATE TABLE IF NOT EXISTS items(oid TEXT,name TEXT,qty INTEGER,price INTEGER,message TEXT);CREATE TABLE IF NOT EXISTS payments(txn TEXT PRIMARY KEY,oid TEXT,amount INTEGER,method TEXT,status TEXT,created TEXT);')
  if not c.execute('SELECT 1 FROM products').fetchone():c.executemany('INSERT INTO products(name,category,price,stock,description) VALUES(?,?,?,?,?)',[('Red Rose Bouquet','Flowers',499,20,'Fresh red roses'),('Sunshine Bouquet','Flowers',599,15,'Yellow seasonal flowers'),('Chocolate Cake','Cakes',699,10,'Chocolate celebration cake'),('Peace Lily','Plants',349,12,'Indoor flowering plant'),('Gift Hamper','Gifts',899,8,'Assorted gift hamper')])
init()
BASE='''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Florist Portal</title><style>body{font:16px system-ui;margin:0;background:#faf7f3;color:#253c32}header{background:#244c3b;color:white;padding:20px 5%}nav a{color:white;margin-right:18px}main{max-width:1050px;margin:30px auto;padding:0 18px}h1{font-family:Georgia}article{background:white;border:1px solid #e1ddd5;border-radius:12px;padding:20px;margin:12px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:15px}input,select,button{padding:9px;border:1px solid #bbb;border-radius:6px;margin:4px;max-width:95%}button{background:#315e48;color:white;cursor:pointer}a{color:#315e48}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd}.note{color:#79532e}label{display:block}</style></head><body><header><h2>Florist Portal Management System</h2><nav><a href="/">Catalogue</a><a href="/cart">Cart</a><a href="/orders">My orders</a><a href="/admin">Florist admin</a></nav></header><main>BODY</main></body></html>'''
templates=Environment(autoescape=select_autoescape(default_for_string=True))
def page(body,status_code=200,**kw):
 return HTMLResponse(templates.from_string(BASE.replace('BODY',body)).render(**kw),status_code=status_code)
def redirect(path):return RedirectResponse(path,status_code=303)
def abort(code,message='Invalid request'):raise HTTPException(status_code=code,detail=message)
def owner(session):
 if 'owner' not in session:session['owner']=uuid.uuid4().hex
 return session['owner']
def cart_items(c,session):
 out=[]
 for k,v in session.get('cart',{}).items():
  p=c.execute('SELECT * FROM products WHERE id=? AND active=1',(k,)).fetchone()
  if p:out.append((p,int(v['qty']),v.get('message','')))
 return out
@app.get('/')
async def home(request:Request):
 q=request.query_params.get('q','');cat=request.query_params.get('category','');
 with db() as c: products=c.execute('SELECT * FROM products WHERE active=1 AND name LIKE ? AND (?="" OR category=?)',('%'+q+'%',cat,cat)).fetchall()
 return page('''<h1>Flowers & gifts for every occasion</h1><form><input name="q" placeholder="Search product" value="{{q}}"><select name="category"><option value="">All categories</option>{% for x in ['Flowers','Cakes','Plants','Gifts'] %}<option {% if cat==x %}selected{% endif %}>{{x}}</option>{% endfor %}</select><button>Search</button></form><div class="grid">{% for p in products %}<article><h2>{{p.name}}</h2><p>{{p.description}}</p><p>₹{{p.price}} · {{p.stock}} in stock</p><form method="post" action="/add/{{p.id}}"><input type="number" name="qty" min="1" max="{{p.stock}}" value="1" required><input name="message" placeholder="Gift message"><button {% if not p.stock %}disabled{% endif %}>Add to cart</button></form></article>{% else %}<p>No products found.</p>{% endfor %}</div>''',products=products,q=q,cat=cat)
@app.post('/add/{pid}')
async def add(request:Request,pid:int):
 session=request.session;form=await request.form()
 try:q=int(form['qty'])
 except (ValueError,KeyError):abort(400)
 with db() as c:p=c.execute('SELECT * FROM products WHERE id=? AND active=1',(pid,)).fetchone()
 cart=session.get('cart',{});k=str(pid);q+=cart.get(k,{}).get('qty',0)
 if not p or q<1 or q>p['stock']:abort(400,'Invalid quantity or insufficient stock')
 cart[k]={'qty':q,'message':form.get('message','')[:200]};session['cart']=cart;return redirect('/cart')
@app.api_route('/cart',methods=['GET','POST'])
async def cart(request:Request):
 session=request.session;form=await request.form() if request.method=='POST' else {}
 if request.method=='POST':
  k=form['id'];d=session.get('cart',{});
  try:q=int(form['qty'])
  except (ValueError,KeyError):abort(400,'Invalid quantity')
  if k in d:
   if q<=0:d.pop(k)
   else:
    with db() as c:p=c.execute('SELECT stock FROM products WHERE id=? AND active=1',(k,)).fetchone()
    if not p or q>p['stock']:abort(400,'Insufficient stock')
    d[k]['qty']=q
  session['cart']=d;return redirect('/cart')
 with db() as c:items=cart_items(c,session)
 total=sum(p['price']*q for p,q,m in items)
 return page('''<h1>Shopping cart</h1>{% for p,q,m in items %}<article><b>{{p.name}}</b> — ₹{{p.price*q}}<p>{{m}}</p><form method="post"><input type="hidden" name="id" value="{{p.id}}"><input type="number" name="qty" value="{{q}}" min="0"><button>Update (0 removes)</button></form></article>{% endfor %}<h2>Subtotal ₹{{total}}</h2>{% if items %}<p>Delivery charge: ₹50</p><a href="/checkout">Proceed to checkout</a>{% else %}<p>Your cart is empty.</p>{% endif %}''',items=items,total=total)
@app.api_route('/checkout',methods=['GET','POST'])
async def checkout(request:Request):
 session=request.session;form=await request.form() if request.method=='POST' else {}
 oid=uuid.uuid4().hex[:12].upper();o=owner(session)
 with db() as c:
  c.execute('BEGIN IMMEDIATE');items=cart_items(c,session)
  if not items:return redirect('/cart')
  total=sum(p['price']*q for p,q,m in items)+50
  if request.method=='POST':
   name=form.get('name','').strip();address=form.get('address','').strip();date=form.get('date','');slot=form.get('slot','');method=form.get('method','')
   try: parsed_date=datetime.date.fromisoformat(date)
   except ValueError:abort(400,'Invalid delivery date')
   if not name or not address or parsed_date<datetime.date.today() or slot not in ['Morning','Evening'] or method not in ['Demo UPI','Demo Card']:abort(400,'Invalid checkout details')
   if form.get('payment')!='success':
    c.execute('INSERT INTO payments VALUES(?,?,?,?,?,?)',('DEMO-'+uuid.uuid4().hex[:10],oid,total,method,'Failed',datetime.datetime.now().isoformat()));return page('<h1>Payment declined (simulation)</h1><p>No order or stock deduction occurred.</p><a href="/checkout">Retry</a>',status_code=400)
   if len(items)!=len(session.get('cart',{})) or any(q<1 or q>p['stock'] for p,q,m in items):abort(400,'Stock changed; revise cart')
   txn='DEMO-'+uuid.uuid4().hex[:10];c.execute('INSERT INTO payments VALUES(?,?,?,?,?,?)',(txn,oid,total,method,'Success',datetime.datetime.now().isoformat()));c.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?)',(oid,name,address,date,slot,total,'Confirmed',txn,method,o))
   for p,q,m in items:
    c.execute('UPDATE products SET stock=stock-? WHERE id=?',(q,p['id']));c.execute('INSERT INTO items VALUES(?,?,?,?,?)',(oid,p['name'],q,p['price'],m))
   session.pop('cart',None);return redirect('/receipt/'+oid)
 return page('''<h1>Checkout</h1><h2>Payable ₹{{total}}</h2><form method="post"><label>Recipient <input name="name" required></label><label>Delivery address <input name="address" required></label><label>Date <input type="date" name="date" min="{{today}}" required></label><label>Slot <select name="slot"><option>Morning</option><option>Evening</option></select></label><label>Payment <select name="method"><option>Demo UPI</option><option>Demo Card</option></select></label><label>Simulate authorization <select name="payment"><option value="success">Success</option><option value="fail">Failure</option></select></label><p class="note">Demo only. No real payment is collected.</p><button>Place order</button></form>''',total=total,today=datetime.date.today().isoformat())
@app.get('/orders')
async def orders(request:Request):
 session=request.session
 with db() as c:rows=c.execute('SELECT * FROM orders WHERE owner=?',(owner(session),)).fetchall()
 return page('''<h1>My orders & tracking</h1>{% for r in rows %}<article><a href="/receipt/{{r.id}}">{{r.id}}</a> — {{r.status}} — ₹{{r.total}}</article>{% else %}<p>No orders yet.</p>{% endfor %}''',rows=rows)
@app.get('/receipt/{oid}')
async def receipt(request:Request,oid:str):
 session=request.session
 with db() as c:r=c.execute('SELECT * FROM orders WHERE id=? AND owner=?',(oid,owner(session))).fetchone();items=c.execute('SELECT * FROM items WHERE oid=?',(oid,)).fetchall()
 if not r:abort(404)
 return page('''<h1>Order receipt</h1><article><p>Order {{r.id}} · {{r.status}}</p><p>Local tracking reference: {{r.id}}</p><p>{{r.customer}} | {{r.address}} | {{r.delivery}} {{r.slot}}</p>{% for i in items %}<p>{{i.name}} × {{i.qty}} — ₹{{i.qty*i.price}}</p>{% endfor %}<p>Delivery ₹50</p><h2>Total ₹{{r.total}}</h2><p>Payment: Simulated success · {{r.method}} · {{r.txn}}</p><button onclick="window.print()">Print receipt</button></article>''',r=r,items=items)
@app.api_route('/admin',methods=['GET','POST'])
async def admin(request:Request):
 session=request.session;form=await request.form() if request.method=='POST' else {}
 if not session.get('admin'):
  if request.method=='POST' and hmac.compare_digest(form.get('password',''),os.environ.get('FPMS_ADMIN','florist-demo')):session['admin']=True;return redirect('/admin')
  return page('<h1>Florist admin</h1><form method="post"><input type="password" name="password" required><button>Sign in</button></form>')
 with db() as c:
  if request.method=='POST':
   action=form.get('action')
   if action=='status':
    r=c.execute('SELECT status FROM orders WHERE id=?',(form['id'],)).fetchone();n=form['status'];allowed={'Confirmed':['Processing','Cancelled'],'Processing':['Dispatched','Cancelled'],'Dispatched':['Delivered']}
    if not r or n not in allowed.get(r['status'],[]):abort(400,'Invalid transition')
    c.execute('UPDATE orders SET status=? WHERE id=?',(n,form['id']))
   elif action=='stock':
    price=int(form['price']);stock=int(form['stock']);
    if min(price,stock)<0:abort(400)
    if not form['name'].strip() or not form['category'].strip():abort(400,'Name and category required')
    c.execute('UPDATE products SET name=?,category=?,description=?,price=?,stock=?,active=? WHERE id=?',(form['name'],form['category'],form['description'],price,stock,int(form.get('active',0)),form['id']))
   elif action=='add':
    price=int(form['price']);stock=int(form['stock']);
    if min(price,stock)<0 or not form['name'].strip():abort(400)
    c.execute('INSERT INTO products(name,category,price,stock,description) VALUES(?,?,?,?,?)',(form['name'],form['category'],price,stock,form['description']))
   return redirect('/admin')
  products=c.execute('SELECT * FROM products').fetchall();rows=c.execute('SELECT * FROM orders').fetchall()
 return page('''<h1>Florist dashboard</h1><p>Orders: {{rows|length}} | Non-cancelled order value ₹{{sales}} | Low stock: {{low}}</p><h2>Inventory</h2>{% for p in products %}<article>{{p.name}}<form method="post"><input type="hidden" name="action" value="stock"><input type="hidden" name="id" value="{{p.id}}"><label>Name <input name="name" value="{{p.name}}" required></label><label>Category <input name="category" value="{{p.category}}" required></label><label>Description <input name="description" value="{{p.description}}"></label>Price <input type="number" name="price" value="{{p.price}}" min="0">Stock <input type="number" name="stock" value="{{p.stock}}" min="0"><label><input type="checkbox" name="active" value="1" {% if p.active %}checked{% endif %}>Active</label><button>Save</button></form></article>{% endfor %}<h2>Add product</h2><form method="post"><input type="hidden" name="action" value="add"><input name="name" placeholder="Name" required><input name="category" placeholder="Category" required><input name="description" placeholder="Description"><input type="number" name="price" min="0" required placeholder="Price"><input type="number" name="stock" min="0" required placeholder="Stock"><button>Add</button></form><h2>Orders</h2>{% for r in rows %}<article>{{r.id}} — {{r.status}}<form method="post"><input type="hidden" name="action" value="status"><input type="hidden" name="id" value="{{r.id}}"><select name="status">{% for s in ['Processing','Dispatched','Delivered','Cancelled'] %}<option>{{s}}</option>{% endfor %}</select><button>Update status</button></form></article>{% endfor %}''',products=products,rows=rows,sales=sum(r['total'] for r in rows if r['status']!='Cancelled'),low=sum(p['stock']<5 for p in products))
if __name__=='__main__':uvicorn.run(app,host='127.0.0.1',port=5000)
