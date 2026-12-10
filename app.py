"""CS331-004 Group 15 | Local bookstore demonstration. Python 3.10+."""
import argparse, getpass, hashlib, html, os, re, secrets, sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(32)
STATUSES = ('Pending', 'Shipped', 'Delivered', 'Cancelled')
METHODS = ('Credit Card', 'PayPal', 'Wallet')

def esc(v): return html.escape('' if v is None else str(v), quote=True)
def link(path, **params): return path + ('?' + urlencode(params) if params else '')
def sql_parts(file):
    return [s.strip() for s in re.sub(r'--[^\n]*', '', (ROOT/file).read_text(encoding='utf-8')).split(';') if s.strip()]
REPORTS = list(zip([
    'Books per category','Customers with multiple orders','Books more expensive than every Shonen book',
    'Books in delivered orders','Books and authors','Low inventory (under 20 copies)',
    'Average ratings and review counts','Delivered order revenue','Customer order history','Books without reviews'
], [s for s in sql_parts('bookstore_phase3_queries.sql') if s.startswith('SELECT ')]))

class DB:
    def __init__(self, connection, mysql): self.conn, self.mysql = connection, mysql
    def run(self, sql, args=()):
        cursor = self.conn.cursor()
        try:
            cursor.execute(sql if self.mysql else sql.replace('%s','?').replace(' FOR UPDATE',''), args)
            if cursor.description:
                cols = [x[0] for x in cursor.description]; return cols, cursor.fetchall()
            return cursor.lastrowid, cursor.rowcount
        finally: cursor.close()
    def rows(self, sql, args=()): return self.run(sql,args)[1]
    def report(self, i):
        sql = REPORTS[i][1]
        if not self.mysql and i == 2:
            sql = sql.replace('Price > ALL (','NOT EXISTS (').replace('SELECT b2.Price','SELECT 1').replace("WHERE c.Name = 'Shonen'", "WHERE c.Name = 'Shonen' AND b2.Price >= book.Price")
        return self.run(sql)

def demo_db(path):
    conn = sqlite3.connect(path)
    conn.execute('PRAGMA foreign_keys=ON')
    conn.create_function('SHA2',2,lambda x,n:hashlib.sha256(x.encode()).hexdigest())
    conn.create_function('CONCAT',-1,lambda *a: ''.join(str(x) for x in a) if None not in a else None)
    if not conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='book'").fetchone():
        with conn:
            for s in sql_parts('bookstore_phase3_full.sql'):
                if s.startswith(('CREATE TABLE','INSERT INTO','UPDATE ','DELETE ')):
                    conn.execute(s.replace('INT AUTO_INCREMENT PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT'))
    return DB(conn,False)

def mysql_db(args):
    import mysql.connector
    password = os.environ.get('BOOKSTORE_DB_PASSWORD')
    if password is None: password = getpass.getpass('MySQL password (not displayed): ')
    conn = mysql.connector.connect(host=args.host, port=args.db_port, user=args.user, password=password, database='online_bookstore', connection_timeout=5)
    return DB(conn,True)

def field(label,name,value='',kind='text',extra=''):
    return f'<label>{esc(label)}<input name="{esc(name)}" type="{kind}" value="{esc(value)}" {extra}></label>'
def select(label,name,choices,selected=None,blank=False):
    options = '<option value="">Choose…</option>' if blank else ''
    options += ''.join(f'<option value="{esc(v)}" {"selected" if str(v)==str(selected) else ""}>{esc(t)}</option>' for v,t in choices)
    return f'<label>{esc(label)}<select name="{esc(name)}" required>{options}</select></label>'
def form(action,content,button):
    return f'<form method="post" action="{esc(action)}"><input type="hidden" name="csrf" value="{TOKEN}">{content}<button>{esc(button)}</button></form>'
def hidden(k,v): return f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">'
def table(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(c)+'</th>' for c in cols)+'</tr></thead><tbody>'+(''.join('<tr>'+''.join('<td>'+esc('NULL' if v is None else v)+'</td>' for v in r)+'</tr>' for r in rows) or f'<tr><td colspan="{len(cols)}">No matching records.</td></tr>')+'</tbody></table></div>'
def rawtable(cols, rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(c)+'</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+v+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def money(x): return f'${Decimal(str(x)):,.2f}'
def price(s):
    try: n=Decimal(s)
    except InvalidOperation: raise ValueError('Enter a valid price.')
    if not n.is_finite() or n<0 or n>Decimal('999999.99') or n!=n.quantize(Decimal('.01')): raise ValueError('Price must be 0–999999.99 with at most two decimals.')
    return str(n.quantize(Decimal('.01')))
def integer(s,low,high):
    try: n=int(s)
    except ValueError: raise ValueError('Enter a whole number.')
    if not low<=n<=high: raise ValueError(f'Number must be between {low} and {high}.')
    return n

def catalog(db,q):
    term='%'+q+'%'
    books=db.rows('''SELECT b.ISBN,b.Title,b.Price,b.StockQty,b.PublicationYear FROM book b
      WHERE b.Title LIKE %s OR b.ISBN LIKE %s OR EXISTS(SELECT 1 FROM book_author ba JOIN author a ON a.AuthorID=ba.AuthorID WHERE ba.ISBN=b.ISBN AND a.Name LIKE %s)
      OR EXISTS(SELECT 1 FROM book_category bc JOIN category c ON c.CategoryID=bc.CategoryID WHERE bc.ISBN=b.ISBN AND c.Name LIKE %s) ORDER BY b.Title''',(term,)*4)
    return books

def page(db,path,p):
    q=p.get('q','')
    if path=='/':
        stats=[('Books','book'),('Customers','customer'),('Orders','orders'),('Reviews','review')]
        counts=''.join(f'<div class="stat"><span>{label}</span><strong>{db.rows("SELECT COUNT(*) FROM "+t)[0][0]}</strong></div>' for label,t in stats)
        cards=[]
        for i,(isbn,title,pr,stock,year) in enumerate(catalog(db,q)):
            authors=', '.join(x[0] for x in db.rows('SELECT a.Name FROM author a JOIN book_author ba ON a.AuthorID=ba.AuthorID WHERE ba.ISBN=%s ORDER BY a.Name',(isbn,)))
            cats=', '.join(x[0] for x in db.rows('SELECT c.Name FROM category c JOIN book_category bc ON c.CategoryID=bc.CategoryID WHERE bc.ISBN=%s ORDER BY c.Name',(isbn,)))
            cards.append(f'<article class="book"><div class="cover c{i%5}"><small>MANGA / {esc(year)}</small><b>{esc(title)}</b><span>BOOKSTORE COLLECTION</span></div><div class="bookbody"><span class="tag">{esc(cats or "Uncategorized")}</span><h3>{esc(title)}</h3><p>{esc(authors or "Unknown author")}</p><div class="price"><strong>{money(pr)}</strong><span>{stock} in stock</span></div><a class="button secondary" href="{esc(link("/book",isbn=isbn))}">View details</a></div></article>')
        return 'Book catalog',f'<div class="hero"><small>CS331 · GROUP 15</small><h1>Discover your next story.</h1><p>Browse the bookstore collection and explore live database records.</p></div><div class="stats">{counts}</div><div class="sectionhead"><h2>Available titles</h2><form class="search" method="get"><input name="q" placeholder="Search title, author, category…" value="{esc(q)}"><button>Search</button><a href="/">Clear</a></form></div><div class="books">'+(''.join(cards) or '<p>No books match your search.</p>')+'</div>'
    if path=='/book':
        isbn=p.get('isbn',''); rows=db.rows('SELECT ISBN,Title,Edition,Price,PublicationYear,StockQty FROM book WHERE ISBN=%s',(isbn,))
        if not rows: raise ValueError('Book not found.')
        b=rows[0]; authors=db.rows('SELECT a.Name FROM author a JOIN book_author ba ON ba.AuthorID=a.AuthorID WHERE ba.ISBN=%s',(isbn,)); categories=db.rows('SELECT c.Name FROM category c JOIN book_category bc ON bc.CategoryID=c.CategoryID WHERE bc.ISBN=%s',(isbn,)); reviews=db.run("SELECT CONCAT(c.FirstName,' ',c.LastName) AS Customer,r.Rating,r.Comment,r.ReviewDate FROM review r JOIN customer c ON c.CustomerID=r.CustomerID WHERE r.ISBN=%s",(isbn,)); customers=db.rows("SELECT CustomerID,CONCAT(FirstName,' ',LastName) FROM customer ORDER BY CustomerID")
        order=form('/place',hidden('isbn',isbn)+select('Customer (class demo)', 'customer',customers,blank=True)+field('Quantity','quantity',1,'number','min="1" max="10000" required')+select('Simulated payment method','method',[(x,x) for x in METHODS]),'Place demo order') if b[5]>0 and customers else '<p>Ordering unavailable.</p>'
        review=form('/review',hidden('isbn',isbn)+select('Customer','customer',customers,blank=True)+select('Rating','rating',[(i,i) for i in range(1,6)])+field('Comment','comment','','text','maxlength="1000"'),'Submit review') if customers else ''
        return b[1],f'<a href="/">← Back to catalog</a><h1>{esc(b[1])}</h1><p>By {esc(", ".join(x[0] for x in authors))} · {esc(", ".join(x[0] for x in categories))}</p><div class="panel"><h2>{money(b[3])} · {b[5]} in stock</h2>'+table(['ISBN','Edition','Publication year'],[(b[0],b[2],b[4])])+'</div><div class="two"><section class="panel"><h2>Place an order</h2><p>Single-title order; payment is a simulated database record only.</p>'+order+'</section><section class="panel"><h2>Write a review</h2><p>Only customers who purchased this title may review it once.</p>'+review+'</section></div><section class="panel"><h2>Customer reviews</h2>'+table(*reviews)+'</section>'
    if path=='/inventory':
        rows=db.rows('SELECT ISBN,Title,Price,StockQty FROM book ORDER BY Title')
        items=[[esc(isbn),esc(t),money(pr),esc(s),f'<a href="{esc(link("/edit",isbn=isbn))}">Edit</a> · <a href="{esc(link("/delete",isbn=isbn))}">Delete</a>'] for isbn,t,pr,s in rows]
        authors=db.rows('SELECT AuthorID,Name FROM author ORDER BY Name'); cats=db.rows('SELECT CategoryID,Name FROM category ORDER BY Name')
        f=field('ISBN (13 digits)','isbn','','text','pattern="[0-9]{13}" required maxlength="13"')+field('Title','title','','text','required maxlength="200"')+field('Edition','edition',1,'number','min="1" required')+field('Publication year','year',2026,'number','min="1" max="9999" required')+field('Price','price','','number','min="0" max="999999.99" step="0.01" required')+field('Stock quantity','stock',0,'number','min="0" required')+select('Author','author',authors,blank=True)+select('Category','category',cats,blank=True)
        return 'Inventory management','<h1>Inventory management</h1><p>Insert, update and delete book records. Existing orders and reviews are protected.</p><section class="panel">'+rawtable(['ISBN','Title','Price','Stock','Actions'],items)+'</section><section class="panel"><h2>Add a new book</h2>'+form('/add','<div class="formgrid">'+f+'</div>','Add book')+'</section>'
    if path in ('/edit','/delete'):
        isbn=p.get('isbn',''); r=db.rows('SELECT ISBN,Title,Price,StockQty FROM book WHERE ISBN=%s',(isbn,))
        if not r: raise ValueError('Book not found.')
        b=r[0]
        if path=='/edit': f=form('/edit',hidden('isbn',isbn)+field('Price','price',b[2],'number','min="0" step="0.01" required')+field('Stock quantity','stock',b[3],'number','min="0" required'),'Save changes')
        else: f='<p>Only books without order items or reviews can be removed. Author/category links are removed in the same transaction.</p>'+form('/delete',hidden('isbn',isbn),'Confirm delete')
        return 'Manage book',f'<a href="/inventory">← Back to inventory</a><h1>{esc(b[1])}</h1><section class="panel">{f}</section>'
    if path=='/orders':
        cols, rows=db.run("SELECT o.OrderID,CONCAT(c.FirstName,' ',c.LastName) AS Customer,o.OrderDate,o.ShippingStatus,o.TotalAmount,p.Method FROM orders o JOIN customer c ON c.CustomerID=o.CustomerID LEFT JOIN payment p ON p.OrderID=o.OrderID ORDER BY o.OrderID DESC")
        r=[[esc(x) for x in row[:4]]+[money(row[4]),esc(row[5]),f'<a href="{esc(link("/order",id=row[0]))}">View / update</a>'] for row in rows]
        return 'Customer orders','<h1>Customer orders</h1><p>Order history and recorded payment methods.</p><section class="panel">'+rawtable(cols+['Details'],r)+'</section>'
    if path=='/order':
        oid=integer(p.get('id',''),1,2147483647); rows=db.rows('SELECT ShippingStatus,TotalAmount FROM orders WHERE OrderID=%s',(oid,))
        if not rows: raise ValueError('Order not found.')
        cols,items=db.run('SELECT b.Title,oi.Quantity,oi.UnitPrice FROM order_item oi JOIN book b ON b.ISBN=oi.ISBN WHERE oi.OrderID=%s',(oid,)); status,total=rows[0]
        choices=[(x,x) for x in ('Pending','Shipped','Delivered')]
        f=form('/status',hidden('id',oid)+select('Shipping status','status',choices,status),'Update status') if status!='Cancelled' else '<p>Cancelled order is read-only.</p>'
        return 'Order details',f'<a href="/orders">← Back to orders</a><h1>Order #{oid}</h1><p>{esc(status)} · {money(total)}</p><section class="panel">'+table(cols,items)+f+'</section>'
    if path=='/reports':
        i=integer(p.get('n','1'),1,len(REPORTS))-1; name,sql=REPORTS[i]; cols,rows=db.report(i)
        nav=''.join(f'<a class="reportlink {"active" if j==i else ""}" href="/reports?n={j+1}"><b>{j+1:02}</b> {esc(t)}</a>' for j,(t,_) in enumerate(REPORTS))
        return 'Database reports',f'<h1>Database reports</h1><p>Ten retrieval queries from Phase III.</p><div class="reportgrid"><aside>{nav}</aside><section class="panel"><small>QUERY {i+1} · {len(rows)} ROW(S)</small><h2>{esc(name)}</h2><pre>{esc(sql)};</pre>{table(cols,rows)}</section></div>'
    raise ValueError('Page not found.')

def mutate(db,path,p):
    isbn=p.get('isbn','')
    if path=='/add':
        if not re.fullmatch(r'[0-9]{13}',isbn): raise ValueError('ISBN must contain exactly 13 digits (project identifier).')
        title=p.get('title','').strip()
        if not 1<=len(title)<=200: raise ValueError('Title must contain 1–200 characters.')
        a=integer(p.get('author',''),1,2147483647); c=integer(p.get('category',''),1,2147483647)
        db.run('INSERT INTO book (ISBN,Title,Edition,Price,PublicationYear,StockQty) VALUES (%s,%s,%s,%s,%s,%s)',(isbn,title,integer(p['edition'],1,10000),price(p['price']),integer(p['year'],1,9999),integer(p['stock'],0,2147483647)))
        db.run('INSERT INTO book_author (ISBN,AuthorID) VALUES (%s,%s)',(isbn,a)); db.run('INSERT INTO book_category (ISBN,CategoryID) VALUES (%s,%s)',(isbn,c))
        return '/inventory','Book added successfully.'
    if path=='/edit':
        if not db.rows('SELECT ISBN FROM book WHERE ISBN=%s',(isbn,)): raise ValueError('Book not found.')
        db.run('UPDATE book SET Price=%s,StockQty=%s WHERE ISBN=%s',(price(p['price']),integer(p['stock'],0,2147483647),isbn)); return '/inventory','Book updated successfully.'
    if path=='/delete':
        if not db.rows('SELECT ISBN FROM book WHERE ISBN=%s',(isbn,)): raise ValueError('Book not found.')
        if db.rows('SELECT ISBN FROM order_item WHERE ISBN=%s',(isbn,)) or db.rows('SELECT ISBN FROM review WHERE ISBN=%s',(isbn,)): raise ValueError('Cannot delete a book referenced by an order or review.')
        db.run('DELETE FROM book_author WHERE ISBN=%s',(isbn,)); db.run('DELETE FROM book_category WHERE ISBN=%s',(isbn,)); db.run('DELETE FROM book WHERE ISBN=%s',(isbn,)); return '/inventory','Book deleted successfully.'
    if path=='/place':
        cust=integer(p.get('customer',''),1,2147483647); qty=integer(p.get('quantity',''),1,10000); method=p.get('method','')
        if method not in METHODS: raise ValueError('Invalid payment method.')
        books=db.rows('SELECT Price,StockQty FROM book WHERE ISBN=%s FOR UPDATE',(isbn,))
        if not books or books[0][1]<qty: raise ValueError('Insufficient stock.')
        pr=Decimal(str(books[0][0])); total=pr*qty
        if total>Decimal('99999999.99'): raise ValueError('Order total exceeds the database limit.')
        today=date.today().isoformat(); oid,_=db.run('INSERT INTO orders (OrderDate,ShippingStatus,TotalAmount,CustomerID) VALUES (%s,%s,%s,%s)',(today,'Pending',str(total),cust))
        db.run('INSERT INTO order_item (OrderID,ISBN,Quantity,UnitPrice) VALUES (%s,%s,%s,%s)',(oid,isbn,qty,str(pr)))
        db.run('INSERT INTO payment (Amount,Method,PaymentDate,OrderID) VALUES (%s,%s,%s,%s)',(str(total),method,today,oid))
        db.run('UPDATE book SET StockQty=StockQty-%s WHERE ISBN=%s',(qty,isbn)); return link('/order',id=oid),'Order, item and simulated payment saved; inventory reduced.'
    if path=='/review':
        cust=integer(p.get('customer',''),1,2147483647); rating=integer(p.get('rating',''),1,5); comment=p.get('comment','').strip()
        if len(comment)>1000: raise ValueError('Comment too long.')
        if not db.rows("SELECT o.OrderID FROM orders o JOIN order_item oi ON oi.OrderID=o.OrderID JOIN payment p ON p.OrderID=o.OrderID WHERE o.CustomerID=%s AND oi.ISBN=%s AND o.ShippingStatus<>'Cancelled'",(cust,isbn)): raise ValueError('Only customers who purchased this book can review it.')
        if db.rows('SELECT ISBN FROM review WHERE CustomerID=%s AND ISBN=%s',(cust,isbn)): raise ValueError('This customer has already reviewed this book.')
        db.run('INSERT INTO review (CustomerID,ISBN,Rating,Comment,ReviewDate) VALUES (%s,%s,%s,%s,%s)',(cust,isbn,rating,comment,date.today().isoformat())); return link('/book',isbn=isbn),'Review added successfully.'
    if path=='/status':
        oid=integer(p.get('id',''),1,2147483647); status=p.get('status',''); rows=db.rows('SELECT ShippingStatus FROM orders WHERE OrderID=%s',(oid,))
        if status not in ('Pending','Shipped','Delivered') or not rows or rows[0][0]=='Cancelled': raise ValueError('Invalid order status update.')
        db.run('UPDATE orders SET ShippingStatus=%s WHERE OrderID=%s',(status,oid)); return link('/order',id=oid),'Shipping status updated.'
    raise ValueError('Unknown operation.')

class Handler(BaseHTTPRequestHandler):
    def send_page(self,title,body,status=200,notice=''):
        mode='MySQL · online_bookstore' if self.server.db.mysql else 'SQLite demo · not MySQL evidence'
        data=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | Chapter &amp; Verse</title><link rel="stylesheet" href="/style.css"></head><body><header><div class="brand"><a href="/">CHAPTER<span>&amp;</span>VERSE</a><small>ONLINE BOOKSTORE</small></div><nav><a href="/">Catalog</a><a href="/inventory">Inventory</a><a href="/orders">Orders</a><a href="/reports">Reports</a></nav><span class="mode">{esc(mode)}</span></header><main>{notice}{body}</main><footer>CS331-004 · Group 15 · Awoodwisen Norelus, Tirth Mehta, Savan Patel<br>Local academic demonstration · No real payment processing</footer></body></html>'''.encode()
        self.send_response(status); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u=urlsplit(self.path)
        if u.path=='/style.css':
            data=(ROOT/'style.css').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/css'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        p={k:v[0] for k,v in parse_qs(u.query,keep_blank_values=True).items()}; db=self.server.db
        try:
            title,body=page(db,u.path,p); db.conn.rollback(); notice=f'<div class="notice">{esc(p["message"])}</div>' if 'message' in p else ''; self.send_page(title,body,notice=notice)
        except Exception as e:
            db.conn.rollback(); self.send_page('Error',f'<h1>Unable to display page</h1><p>{esc(e)}</p><a href="/">Return to catalog</a>',400)
    def do_POST(self):
        db=self.server.db
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<0 or n>65536: raise ValueError('Invalid request size.')
            p={k:v[0] for k,v in parse_qs(self.rfile.read(n).decode(),keep_blank_values=True).items()}
            if p.get('csrf')!=TOKEN: raise ValueError('Invalid form token; reload the page.')
            dest,msg=mutate(db,urlsplit(self.path).path,p); db.conn.commit()
            self.send_response(303); self.send_header('Location',dest+('&' if '?' in dest else '?')+urlencode({'message':msg})); self.end_headers()
        except Exception as e:
            db.conn.rollback(); self.send_page('Operation rejected',f'<h1>Operation rejected</h1><div class="error">{esc(e)}</div><p>No changes from this request were saved.</p><a href="/inventory">Inventory</a> · <a href="/">Catalog</a> · <a href="/orders">Orders</a>',400)

def main():
    parser=argparse.ArgumentParser(description=__doc__); mode=parser.add_mutually_exclusive_group(required=True); mode.add_argument('--mysql',action='store_true'); mode.add_argument('--demo',action='store_true'); parser.add_argument('--host',default='127.0.0.1'); parser.add_argument('--db-port',type=int,default=3306); parser.add_argument('--user',default='root'); parser.add_argument('--port',type=int,default=5000); args=parser.parse_args()
    try: db=mysql_db(args) if args.mysql else demo_db(ROOT/'demo.sqlite3')
    except Exception as e: raise SystemExit(f'Database connection failed: {e}\nSee README.md for setup.')
    try:
        db.rows('SELECT ISBN FROM book LIMIT 1'); db.conn.rollback()
        with HTTPServer(('127.0.0.1',args.port),Handler) as server:
            server.db=db; print(f'Bookstore running at http://localhost:{args.port} — {"MySQL" if args.mysql else "SQLite demo"}. Ctrl+C to stop.',flush=True)
            try: server.serve_forever()
            except KeyboardInterrupt: pass
    finally: db.conn.close()
if __name__=='__main__': main()
