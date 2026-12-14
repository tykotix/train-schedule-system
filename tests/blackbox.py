import json,re,sys
from playwright.sync_api import sync_playwright
B='http://localhost:3000';R=[]
import os
os.makedirs('shots',exist_ok=True)
with sync_playwright() as p:
    br=p.chromium.launch()
    def new(w=1280,h=800):
        c=br.new_context(viewport={'width':w,'height':h});pg=c.new_page();pg.set_default_timeout(8000);return pg
    def go(pg,path): pg.goto(B+path,wait_until='networkidle'); pg.wait_for_timeout(500)
    def reg(pg,email,pw):
        go(pg,'/register');pg.fill('#register-name','Test User');pg.fill('#register-email',email);pg.fill('#register-password',pw);pg.fill('#register-confirm',pw);pg.click('#register-submit');pg.wait_for_timeout(1000)
        return pg.evaluate("(localStorage.getItem('ksa_registered_users')||'')")
    def login(pg,e,pw):
        go(pg,'/login');pg.fill('#customer-email',e);pg.fill('#customer-password',pw);pg.click('#customer-login-btn');pg.wait_for_timeout(2500)
    def add(i,req,tech,inp,exp,fn):
        try: ok,act=fn()
        except Exception as e: ok,act=None,'ERROR '+str(e).split('\n')[0]
        R.append([i,req,tech,inp,exp,act,'Pass' if ok else 'Fail' if ok is False else 'ERR']);print(R[-1][0],R[-1][5],R[-1][6])
    def r1():
        pg=new();s=reg(pg,'userexample.com','abc123');ok='userexample.com' not in s;return ok,'Form blocked by email validation' if ok else 'Account created'
    def r2():
        pg=new();s=reg(pg,'a@test.com','abc12');ok='a@test.com' not in s;return ok,'Rejected: password too short' if ok else 'Account created'
    def r3():
        pg=new();s=reg(pg,'b@test.com','abc123');ok='b@test.com' in s;return ok,'Account created' if ok else 'Not created'
    add('BB-01','Create account','EP','Email without "@"','Rejected',r1)
    add('BB-02','Create account','BVA','Password of 5 characters','Rejected',r2)
    add('BB-03','Create account','BVA','Password of 6 characters','Account is created',r3)
    u=new();reg(u,'c@test.com','abc123');login(u,'c@test.com','abc123')
    def seats(n):
        go(u,'/');u.evaluate(f"(()=>{{let t=JSON.parse(localStorage.getItem('ksa_trains'));t[0].availableSeats={n};localStorage.setItem('ksa_trains',JSON.stringify(t))}})()")
    st=lambda:u.evaluate("JSON.parse(localStorage.getItem('ksa_trains'))[0].availableSeats")
    cnt=lambda:u.evaluate("JSON.parse(localStorage.getItem('ksa_reservations')).length")
    def book():
        go(u,'/book');u.select_option('#train-select','RYD-001');u.click('#submit-booking');u.wait_for_timeout(1800)
    def b1():
        seats(1);n=cnt();book();ok=cnt()==n+1 and st()==0;return ok,'Reservation confirmed, seats 1 to 0' if ok else f'Not booked, seats {st()}'
    add('BB-04','Reservations','BVA','Book a train with 1 seat left','Confirmed, 0 seats left',b1)
    def b2():
        seats(0);n=cnt()
        try: book()
        except Exception: pass
        ok=cnt()==n;return ok,'No reservation created' if ok else 'Reservation created'
    add('BB-05','Reservations','BVA','Book a train with 0 seats','Rejected',b2)
    def b3():
        go(u,'/my-reservations');before=st();u.get_by_role('button',name=re.compile('إلغاء الحجز')).last.click();u.wait_for_timeout(800);ok=st()==before+1
        return ok,'Cancelled and seat restored' if ok else f'Seats {before} to {st()}'
    add('BB-06','Reservations','ST','Cancel a confirmed reservation','Cancelled, seat restored',b3)
    def search(q):
        go(u,'/');u.fill('#search-trains',q);u.wait_for_timeout(500);return re.search(r'عرض (\d+) من (\d+)',u.inner_text('body'))
    def s1():
        m=search('العليا');ok=int(m[1])>0;return ok,f'{m[1]} of {m[2]} trips shown'
    def s2():
        m=search('zzzz');ok=int(m[1])==0;return ok,f'{m[1]} of {m[2]} trips shown'
    add('BB-07','Discover trips','EP','Search an existing destination','Matching trips are listed',s1)
    add('BB-08','Discover trips','EP','Search "zzzz"','No trips listed',s2)
    def pay(v):
        def f():
            seats(5);book()
            has=u.locator('input[autocomplete^="cc-"], input[id*="card"], input[id*="pay"]').count()>0
            return has,'Payment form shown' if has else 'No payment step; booking confirms directly'
        return f
    add('BB-09','Process payment','DT','Logged in, confirm a booking','Payment is requested',pay(1))
    add('BB-10','Process payment','DT','Logged in, no payment details','Booking is not confirmed',lambda:(lambda n:(book(),(cnt()==n,'Booking confirmed without payment' if cnt()>n else 'Not confirmed'))[1])((seats(5),cnt())[1]))
    def t1():
        go(u,'/my-reservations');ok='RYD-001' in u.inner_text('body');return ok,'Booked trip is listed' if ok else 'Not listed'
    add('BB-11','Track trips','ST','Open My Reservations after booking','Booked trip is listed',t1)
    def t2():
        pg=new();go(pg,'/my-reservations');pg.wait_for_timeout(1500);ok='/login' in pg.url;return ok,'Redirected to login' if ok else 'Page opened'
    add('BB-12','Data security','EP','Open My Reservations logged out','Redirected to login',t2)
    def resp(w,h):
        def f():
            pg=new(w,h);go(pg,'/book');o=pg.evaluate("document.documentElement.scrollWidth-window.innerWidth");pg.screenshot(path=f'shots/book_{w}.png');ok=o<=1 and pg.locator('#submit-booking').is_visible()
            return ok,'Form visible, no horizontal scroll' if ok else f'Horizontal overflow {o}px'
        return f
    add('BB-13','Multi-platform','EP','Booking page at 1280 px','Usable layout',resp(1280,800))
    add('BB-14','Multi-platform','EP','Booking page at 375 px','Usable layout',resp(375,740))
    def a1():
        pg=new();go(pg,'/admin');pg.wait_for_timeout(1500);pg.screenshot(path='shots/admin_logged_out.png');ok='/admin' not in pg.url.replace('/admin/login','');return ok,'Redirected' if ok else 'Admin dashboard opened without login'
    add('BB-15','Data security','EP','Open /admin logged out','Access is denied',a1)
    def a2():
        pg=new();login(pg,'admin@trains.com','wrong');u_=pg.evaluate("localStorage.getItem('ksa_auth_user')");ok=not u_;return ok,'Rejected' if ok else 'Logged in as admin with a wrong password'
    add('BB-16','Data security','EP','Admin email with a wrong password','Rejected',a2)
    def a3():
        s=u.evaluate("localStorage.getItem('ksa_registered_users')");ok='abc123' not in s;return ok,'Password protected' if ok else 'Password stored in plain text'
    add('BB-17','Data security','EP','Inspect the stored user record','Password is not readable',a3)
    br.close()
json.dump(R,open('blackbox-results.json','w'),ensure_ascii=False,indent=1)
KNOWN={'BB-09','BB-10','BB-15','BB-16','BB-17'}
new=[r[0] for r in R if r[6]!='Pass' and r[0] not in KNOWN]
print(sum(r[6]=='Pass' for r in R),'passed',sum(r[6]!='Pass' for r in R),'failed; unexpected:',new)
sys.exit(1 if new else 0)
