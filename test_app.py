"""Run with: py test_app.py. Uses a temporary SQLite database, not MySQL."""
import http.client, re, tempfile, threading
from pathlib import Path
from urllib.parse import urlencode
from http.server import HTTPServer
import app

# Create and serve the SQLite connection in the same thread.
with tempfile.TemporaryDirectory() as temp:
    server=HTTPServer(('127.0.0.1',0),app.Handler)
    ready=threading.Event()
    def serve():
        server.db=app.demo_db(Path(temp)/'test.sqlite3'); ready.set()
        try: server.serve_forever()
        finally: server.db.conn.close()
    thread=threading.Thread(target=serve,daemon=True); thread.start(); assert ready.wait(10)
    def req(path,data=None,expected=200,contains=None):
        c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        c.request('POST' if data is not None else 'GET',path,urlencode(data) if data is not None else None,{'Content-Type':'application/x-www-form-urlencoded'} if data is not None else {})
        r=c.getresponse(); s=r.read().decode(); status=r.status; dest=r.getheader('Location'); c.close()
        assert status==expected,(path,status,s[:300]); assert contains is None or contains in s,(path,contains)
        return s,dest
    def post(path,data,expected=303,contains=None): return req(path,{'csrf':token,**data},expected,contains)
    def passed(t): print('PASS:',t)
    try:
        req('/',contains='Berserk'); req('/?q=Naruto',contains='Naruto'); req('/?q=missingtitle',contains='No books match'); req('/style.css',contains='--ink'); passed('Catalog, search and stylesheet')
        req('/?q=Kishimoto',contains='Naruto'); req('/?q=Seinen',contains='Berserk'); passed('Author and category search')
        s,_=req('/inventory',contains='Add a new book'); token=re.search(r'name="csrf" value="([^"]+)"',s)[1]
        new={'isbn':'9990000000001','title':'Phase III Test Book','edition':'1','year':'2026','price':'12.50','stock':'8','author':'1','category':'2'}
        post('/add',new); req('/inventory',contains='Phase III Test Book'); req('/book?isbn=9990000000001',contains='Kentaro Miura'); passed('Insert book with author and category')
        post('/add',new,400); post('/add',{**new,'isbn':'9990000000002','author':'999'},400); req('/book?isbn=9990000000002',expected=400,contains='Book not found'); passed('Duplicate ISBN and invalid foreign key rejected; transaction rolled back')
        post('/edit',{'isbn':new['isbn'],'price':'14.50','stock':'9'}); req('/book?isbn='+new['isbn'],contains='$14.50 · 9 in stock'); post('/edit',{'isbn':new['isbn'],'price':'-1','stock':'9'},400); passed('Update price and inventory; reject negative price')
        post('/delete',{'isbn':new['isbn']}); req('/book?isbn='+new['isbn'],expected=400,contains='Book not found'); post('/delete',{'isbn':'9780132350884'},400,contains='Cannot delete'); passed('Delete unreferenced book; protect referenced book')
        for i in range(1,11): req('/reports?n='+str(i),contains=f'QUERY {i} ·')
        passed('All ten Phase III report pages execute and return HTTP 200')
        req('/orders',contains='John Acosta'); req('/order?id=1',contains='Berserk'); passed('Order history and details')
        isbn='9780547928227'; post('/place',{'isbn':isbn,'customer':'5','quantity':'9999','method':'Wallet'},400,contains='Insufficient stock'); passed('Insufficient stock rejected')
        post('/review',{'isbn':isbn,'customer':'5','rating':'4','comment':'Not purchased'},400,contains='Only customers'); passed('Review without purchase rejected')
        _,dest=post('/place',{'isbn':isbn,'customer':'5','quantity':'2','method':'Wallet'}); req(dest,contains='Order, item and simulated payment saved'); req('/book?isbn='+isbn,contains='16 in stock'); passed('Place order, record payment and decrement stock')
        oid=re.search(r'id=(\d+)',dest)[1]; _,dest=post('/status',{'id':oid,'status':'Shipped'}); req(dest,contains='Shipping status updated'); passed('Update order shipping status')
        post('/review',{'isbn':isbn,'customer':'5','rating':'4','comment':'Test review'}); req('/book?isbn='+isbn,contains='Test review'); post('/review',{'isbn':isbn,'customer':'5','rating':'4','comment':'Again'},400,contains='already reviewed'); passed('Purchased-book review and duplicate rejection')
        req('/edit',{'csrf':'bad'},400,contains='Invalid form token'); passed('Invalid form token rejected')
        print('All HTTP integration checks passed in SQLite demo mode. MySQL not tested.')
    finally: server.shutdown(); thread.join(5); server.server_close()
