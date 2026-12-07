from flask import Flask, request, session, redirect, render_template_string
import sqlite3, os, json, urllib.request, datetime, random
from collections import defaultdict
app = Flask(__name__)
app.secret_key = "school-secret-123"
DB = "school.db"
STYLE="""
*{box-sizing:border-box} body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:#f1f5f9;color:#1e293b}
.top{background:#0f172a;color:#fff;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap}
.top b{font-size:18px} .top span{font-size:12px;color:#94a3b8}
.nav{background:#fff;border-bottom:1px solid #e2e8f0;padding:10px 20px;display:flex;gap:16px;flex-wrap:wrap;font-size:14px}
.nav a{color:#334155;text-decoration:none;font-weight:600} .nav a:hover{color:#2563eb}
.wrap{max-width:980px;margin:20px auto;padding:0 16px}
.card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.05)}
h2{margin:0 0 6px;font-size:22px} h3{margin:20px 0 10px;font-size:17px} .muted{color:#64748b;font-size:14px}
input,select{width:100%;padding:11px;border:1px solid #cbd5e1;border-radius:8px;margin:6px 0;font-size:15px;background:#fff}
.btn{display:inline-block;padding:11px 18px;background:#2563eb;color:#fff;border:none;border-radius:8px;font-weight:700;cursor:pointer;text-decoration:none;font-size:15px}
.btn-green{background:#059669} .btn-dark{background:#0f172a} .btn-gold{background:#d97706}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden} th{background:#0f172a;color:#fff;padding:11px;text-align:left;font-size:13px} td{padding:11px;border-bottom:1px solid #e2e8f0;font-size:14px}
.badge{display:inline-block;padding:4px 10px;border-radius:20px;font-size:12px;font-weight:700}
.badge-green{background:#dcfce7;color:#166534} .badge-red{background:#fee2e2;color:#991b1b} .badge-blue{background:#dbeafe;color:#1e40af} .badge-gold{background:#fef3c7;color:#92400e}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px} .kpi div{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:16px} .kpi small{color:#64748b} .kpi b{font-size:22px;display:block;margin-top:4px}
.footer{margin-top:30px;background:#0f172a;color:#cbd5e1;text-align:center;padding:22px;font-size:13px;line-height:1.7}
.footer b{color:#fff;font-size:15px} .footer a{color:#93c5fd;text-decoration:none}
.alert{background:#fee2e2;color:#991b1b;padding:12px;border-radius:8px;margin-bottom:12px;font-size:14px;font-weight:600}
.print-box{border:1px solid #0f172a;border-radius:12px;padding:24px;background:#fff}
@media print{.top,.nav,.footer,.no-print{display:none!important} .wrap{margin:0;max-width:100%}}
"""
def page(title, body, show_nav=True):
    nav="<div class='nav'><a href='/dashboard'>Dashboard</a><a href='/fees'>Fees</a><a href='/receipt'>Receipts</a><a href='/receipt-type'>Type Receipt</a><a href='/report-card'>Report Cards</a><a href='/exam-generator'>Exams</a><a href='/ask-ai'>Ask AI</a><a href='/logout'>Logout</a></div>" if show_nav else ""
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>{title} - Busembatia School</title><style>{STYLE}</style></head><body><div class='top'><div><b>BUSEMBATIA SCHOOL</b><br><span>Bugiri District • Uganda • Excellence in Education</span></div><div style='text-align:right;font-size:13px;'>Academic Year 2026<br><span>Term 1</span></div></div>{nav}<div class='wrap'>{body}</div><div class='footer'><b>BUSEMBATIA SCHOOL</b><br>Busembatia, Bugiri District, Uganda &nbsp;|&nbsp; Tel: 0700-000-000 &nbsp;|&nbsp; Email: info@busembatia.ac.ug<br><a href='/dashboard'>Dashboard</a> &nbsp;•&nbsp; <a href='/parent-login'>Parent Portal</a> &nbsp;•&nbsp; <a href='/pupil-login'>Pupil Portal</a><br>© 2026 Busembatia School. All rights reserved.</div></body></html>"
def get_db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
def init_db():
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,phone TEXT UNIQUE,password TEXT,school TEXT,plan TEXT DEFAULT 'Free',role TEXT DEFAULT 'Teacher',child_name TEXT DEFAULT '',child_class TEXT DEFAULT '',pin TEXT DEFAULT '')")
    try: db.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'Teacher'")
    except: pass
    try: db.execute("ALTER TABLE users ADD COLUMN child_name TEXT DEFAULT ''")
    except: pass
    try: db.execute("ALTER TABLE users ADD COLUMN child_class TEXT DEFAULT ''")
    except: pass
    try: db.execute("ALTER TABLE users ADD COLUMN pin TEXT DEFAULT ''")
    except: pass
    db.execute("CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,name TEXT,class_name TEXT,level TEXT DEFAULT 'Primary')")
    db.execute("CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,date TEXT,activity TEXT,class_name TEXT,status TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,date TEXT,class_name TEXT,present INTEGER,absent INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS teachers(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,name TEXT,subject TEXT,phone TEXT,status TEXT DEFAULT 'Pending')")
    db.execute("CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,student_name TEXT,class_name TEXT,term TEXT,total_fees INTEGER,paid INTEGER,balance INTEGER,date TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS receipts(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,student_name TEXT,class_name TEXT,amount INTEGER,for_what TEXT,date TEXT,receipt_no TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,student_name TEXT,class_name TEXT,term TEXT,maths INTEGER,english INTEGER,science INTEGER,sst INTEGER,total INTEGER,average REAL,grade TEXT,comment TEXT)")
    db.commit(); db.close()
def get_api_key():
    try:
        with open("api_key.txt","r") as f:
            k=f.read().strip()
            if k: return k
    except: pass
    return ""
MODELS_30=["openai/gpt-4o-mini","meta-llama/llama-3.1-70b-instruct","microsoft/phi-4","meta-llama/llama-3.3-70b-instruct:free","google/gemma-3-27b-it:free","google/gemma-3-12b-it:free","google/gemma-3-4b-it:free","deepseek/deepseek-chat-v3.1:free","deepseek/deepseek-r1:free","qwen/qwen3-235b-a22b:free","qwen/qwen3-32b:free","qwen/qwen3-14b:free","qwen/qwen-2.5-72b-instruct:free","mistralai/mistral-small-24b-instruct-2501:free","mistralai/devstral-small-2505:free","mistralai/mistral-7b-instruct:free","meta-llama/llama-4-maverick:free","meta-llama/llama-4-scout:free","meta-llama/llama-3.1-8b-instruct:free","google/gemini-2.0-flash-exp:free","google/gemini-flash-1.5-8b","nvidia/nemotron-nano-9b-v2:free","microsoft/mai-ds-r1:free","openai/gpt-oss-20b:free","openai/gpt-oss-120b:free","z-ai/glm-4.5-air:free","moonshotai/kimi-k2:free","tngtech/deepseek-r1t2-chimera:free","cognitivecomputations/dolphin-mistral-24b-venice-edition:free","arliai/qwq-32b-arliai-rpr-v1:free"]
def call_ai(prompt, temp=0.9):
    key=get_api_key()
    if not key: return "No API Key configured. Please contact school administration."
    last=""
    for model in MODELS_30:
        try:
            data=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"temperature":temp,"top_p":0.95,"max_tokens":1200}).encode()
            req=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=data,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
            with urllib.request.urlopen(req,timeout=30) as r:
                ans=json.loads(r.read())["choices"][0]["message"]["content"]
                return ans
        except Exception as e:
            last=str(e)[:80]; continue
    return "Service temporarily unavailable. Please try again later."
def test_one_model(model):
    key=get_api_key()
    if not key: return "No Key"
    try:
        data=json.dumps({"model":model,"messages":[{"role":"user","content":"Say Hi in 3 words"}]}).encode()
        req=urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",data=data,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=15) as r:
            j=json.loads(r.read()); return "Available: "+j["choices"][0]["message"]["content"][:60]
    except Exception as e:
        return "Unavailable: "+str(e)[:80]
@app.route('/')
def home(): return redirect('/login')
# ========== FIXED SIGNUP ==========
@app.route('/signup', methods=['GET','POST'])
def signup():
    init_db()
    if request.method=='POST':
        role=request.form.get('role','Teacher')
        name=request.form.get('name','').strip()
        phone=request.form.get('phone','').strip()
        pwd=request.form.get('password','').strip()
        if role=='Parent' and not pwd:
            pwd=request.form.get('parent_password','').strip()
        child_name=request.form.get('child_name','').strip()
        child_class=request.form.get('child_class','').strip()
        pin=request.form.get('pin','').strip()
        if role=='Parent' and not child_name:
            return page("Sign Up","<div class='card'><div class='alert'>Parent must enter Child Name!</div><a href='/signup'>Go Back</a></div>",False)
        if role=='Pupil' and (not pin or len(pin)!=4):
            return page("Sign Up","<div class='card'><div class='alert'>Pupil must create a 4-digit PIN! Example: 1234</div><a href='/signup'>Go Back</a></div>",False)
        if role in ['Teacher','Parent'] and not pwd:
            return page("Sign Up","<div class='card'><div class='alert'>You must create a password.</div><a href='/signup'>Go Back</a></div>",False)
        db=get_db()
        try:
            final_pwd = pin if role=='Pupil' else pwd
            cc = child_class if role in ['Parent','Pupil'] else ''
            cn = child_name if role=='Parent' else ''
            cur=db.execute("INSERT INTO users(name,phone,password,school,plan,role,child_name,child_class,pin) VALUES(?,?,?,?,?,?,?,?,?)",(name,phone,final_pwd,request.form.get('school',''),request.form.get('plan','Free'),role,cn,cc,pin))
            db.commit(); uid=cur.lastrowid
        except:
            db.close()
            return page("Sign Up","<div class='card'><div class='alert'>This phone is already registered. Use a different phone or login.</div><a href='/signup'>Go Back</a> | <a href='/login'>Teacher Login</a> | <a href='/parent-login'>Parent Login</a> | <a href='/pupil-login'>Pupil Login</a></div>",False)
        db.close()
        session['user_id']=uid; session['name']=name; session['role']=role; session['child_name']=child_name; session['child_class']=child_class
        if role=='Parent': return redirect('/parent-dashboard')
        if role=='Pupil': return redirect('/pupil-dashboard')
        return redirect('/dashboard')
    return page("Create Account","<div class='card' style='max-width:520px;margin:auto;'><h2>Create Account</h2><p class='muted'>Choose your role first.</p><form method='POST'><label><b>I am a:</b></label><select name='role' id='role' onchange='showFields()' required><option value='Teacher'>Teacher / School Admin</option><option value='Parent'>Parent / Guardian</option><option value='Pupil'>Pupil / Student</option></select><input name='name' placeholder='Full Name' required><input name='phone' placeholder='Phone Number' required><div id='teacherFields'><input name='password' id='t_pwd' placeholder='Create Password' type='password'><input name='school' id='t_school' placeholder='School Name'></div><div id='parentFields' style='display:none;'><input name='child_name' id='p_child' placeholder='Child Full Name'><input name='child_class' id='p_class' placeholder='Child Class e.g. P.4'><input name='parent_password' id='p_pwd' placeholder='Create Parent Password' type='password'></div><div id='pupilFields' style='display:none;'><input name='child_class' id='s_class' placeholder='Your Class e.g. P.4'><input name='pin' id='s_pin' placeholder='Create 4-digit PIN e.g. 1234' maxlength='4'></div><select name='plan'><option>Free</option><option>Pro</option><option>School</option></select><button class='btn' style='width:100%;margin-top:10px;'>Create My Secure Account</button></form></div><script>function showFields(){var r=document.getElementById('role').value;['t_pwd','t_school','p_child','p_class','p_pwd','s_class','s_pin'].forEach(function(id){document.getElementById(id).disabled=true;});var show={Teacher:['t_pwd','t_school'],Parent:['p_child','p_class','p_pwd'],Pupil:['s_class','s_pin']};show[r].forEach(function(id){document.getElementById(id).disabled=false;});document.getElementById('teacherFields').style.display=r=='Teacher'?'block':'none';document.getElementById('parentFields').style.display=r=='Parent'?'block':'none';document.getElementById('pupilFields').style.display=r=='Pupil'?'block':'none';}showFields();</script>",False)
# ========== FIXED LOGIN - TEACHER ==========
@app.route('/login', methods=['GET','POST'])
def login():
    init_db()
    if request.method=='POST':
        phone=request.form.get('phone','').strip()
        pwd=request.form.get('password','').strip()
        db=get_db()
        u=db.execute("SELECT * FROM users WHERE phone=? AND password=? AND role='Teacher'",(phone,pwd)).fetchone()
        if u:
            session['user_id']=u['id']; session['name']=u['name']; session['role']='Teacher'
            db.close(); return redirect('/dashboard')
        other=db.execute("SELECT role FROM users WHERE phone=?",(phone,)).fetchone()
        db.close()
        if other:
            msg=f"Wrong portal! Your account is a <b>{other['role']}</b> account, not Teacher. Go to {'Parent Portal' if other['role']=='Parent' else 'Pupil Portal'}."
            return page("Login",f"<div class='card'><div class='alert'>{msg}</div><a href='/parent-login'>Parent Portal</a> | <a href='/pupil-login'>Pupil Portal</a> | <a href='/login'>Teacher Login</a></div>",False)
        return page("Login","<div class='card'><div class='alert'>Wrong phone or password. No Teacher account found.</div><a href='/login'>Try again</a> | <a href='/signup'>Create Account</a></div>",False)
    return page("Staff Login","<div class='card' style='max-width:480px;margin:auto;'><h2>Staff Sign In</h2><p class='muted'>Teachers only.</p><form method='POST'><input name='phone' placeholder='Phone Number' required><input name='password' type='password' placeholder='Password' required><button class='btn' style='width:100%;margin-top:10px;'>Sign In as Teacher</button></form><p class='muted'>New school? <a href='/signup'>Create account</a> • <a href='/parent-login'>Parent Portal</a> • <a href='/pupil-login'>Pupil Portal</a></p></div>",False)
# ========== FIXED LOGIN - PARENT ==========
@app.route('/parent-login', methods=['GET','POST'])
def parent_login():
    if request.method=='POST':
        phone=request.form.get('phone','').strip()
        pwd=request.form.get('password','').strip()
        db=get_db(); u=db.execute("SELECT * FROM users WHERE phone=? AND password=? AND role='Parent'",(phone,pwd)).fetchone(); db.close()
        if u:
            session['user_id']=u['id']; session['name']=u['name']; session['role']='Parent'; session['parent_child']=u['child_name']; session['parent_class']=u['child_class']
            return redirect('/parent-dashboard')
        return page("Parent Portal","<div class='card'><div class='alert'>Wrong phone or password for Parent account. Make sure you signed up as Parent.</div><a href='/parent-login'>Try again</a> | <a href='/signup'>Create Parent Account</a></div>",False)
    return page("Parent Portal", "<div class='card' style='max-width:460px;margin:auto;'><h2>Parent Portal</h2><p class='muted'>Parents only. You will only see your own child's records.</p><form method='POST'><input name='phone' placeholder='Your Phone Number (used at signup)' required><input name='password' type='password' placeholder='Your Parent Password' required><button class='btn btn-green' style='width:100%;margin-top:10px;'>Sign In as Parent</button></form><p class='muted'>No account? <a href='/signup'>Create Parent Account</a></p></div>", False)
# ========== FIXED LOGIN - PUPIL ==========
@app.route('/pupil-login', methods=['GET','POST'])
def pupil_login():
    if request.method=='POST':
        name=request.form.get('student_name','').strip()
        cls=request.form.get('class_name','').strip()
        pin=request.form.get('pin','').strip()
        db=get_db(); u=db.execute("SELECT * FROM users WHERE name=? AND child_class=? AND pin=? AND role='Pupil'",(name,cls,pin)).fetchone(); db.close()
        if u:
            session['user_id']=u['id']; session['name']=u['name']; session['role']='Pupil'; session['pupil_name']=u['name']; session['pupil_class']=u['child_class']
            return redirect('/pupil-dashboard')
        return page("Pupil Portal","<div class='card'><div class='alert'>Wrong Name, Class or PIN. Names must match EXACTLY as you signed up. Check capital letters.</div><a href='/pupil-login'>Try again</a> | <a href='/signup'>Create Pupil Account</a></div>",False)
    return page("Pupil Portal", "<div class='card' style='max-width:460px;margin:auto;'><h2>Pupil Portal</h2><p class='muted'>Pupils only. Login with Name + Class + PIN.</p><form method='POST'><input name='student_name' placeholder='Your Full Name - EXACT as signup' required><input name='class_name' placeholder='Your Class e.g. P.4' required><input name='pin' placeholder='Your 4-digit PIN' maxlength='4' required><button class='btn' style='width:100%;margin-top:10px;'>Sign In as Pupil</button></form><p class='muted'>No account? <a href='/signup'>Create Pupil Account</a></p></div>", False)
@app.route('/logout')
def logout(): session.clear(); return redirect('/login')
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    init_db(); uid=session['user_id']; myname=session.get('name','Staff')
    db=get_db()
    prim=db.execute("SELECT * FROM students WHERE user_id=? AND level='Primary'",(uid,)).fetchall()
    sec=db.execute("SELECT * FROM students WHERE user_id=? AND level='Secondary'",(uid,)).fetchall()
    acts=db.execute("SELECT * FROM activities WHERE user_id=? ORDER BY id DESC",(uid,)).fetchall()
    atts=db.execute("SELECT * FROM attendance WHERE user_id=? ORDER BY id DESC",(uid,)).fetchall()
    teachers=db.execute("SELECT * FROM teachers WHERE user_id=?",(uid,)).fetchall()
    fees_rows=db.execute("SELECT SUM(total_fees) as t, SUM(paid) as p, SUM(balance) as b FROM fees WHERE user_id=?",(uid,)).fetchone()
    db.close()
    def grp(rows):
        d=defaultdict(list)
        for s in rows: d[s['class_name']].append(s['name'])
        return sorted(d.items())
    def trows(rows):
        h=""
        for cls,names in rows: h+=f"<tr><td><b>{cls}</b></td><td>{', '.join(names)}</td><td>{len(names)}</td></tr>"
        return h or "<tr><td colspan='3'>No students yet</td></tr>"
    act_h="".join([f"<tr><td>{a['date']}</td><td>{a['activity']}</td><td>{a['class_name']}</td><td><span class='badge badge-blue'>{a['status']}</span></td></tr>" for a in acts]) or "<tr><td colspan='4'>No activities yet</td></tr>"
    att_h="".join([f"<tr><td>{a['date']}</td><td><b>{a['class_name']}</b></td><td>{a['present']}</td><td>{a['absent']}</td><td>{a['present']+a['absent']}</td></tr>" for a in atts]) or "<tr><td colspan='5'>No attendance yet</td></tr>"
    th=", ".join([t['name']+" — "+t['subject'] for t in teachers]) or "No teachers yet"
    tot_p=fees_rows['p'] or 0; tot_b=fees_rows['b'] or 0
    body=f"<h2>Good afternoon, {myname}</h2><p class='muted'>School Management Overview — Busembatia School &nbsp;|&nbsp; <span class='badge badge-blue'>Role: Teacher / Admin</span></p><div class='kpi'><div><small>Total Pupils</small><b>{len(prim)+len(sec)}</b></div><div><small>Primary</small><b>{len(prim)}</b></div><div><small>Secondary</small><b>{len(sec)}</b></div><div><small>Fees Collected</small><b>UGX {tot_p:,}</b></div><div><small>Outstanding Balance</small><b style='color:#dc2626;'>UGX {tot_b:,}</b></div></div><div class='card'><h3>Quick Actions</h3><a class='btn' href='/fees'>Manage Fees</a> <a class='btn btn-green' href='/receipt'>New Receipt</a> <a class='btn btn-gold' href='/receipt-type'>Type & Print Receipt</a> <a class='btn btn-dark' href='/report-card'>New Report Card</a> <a class='btn btn-gold' href='/exam-generator'>Generate Exam</a></div><div class='card'><h3>Add Pupil</h3><form action='/add-student' method='POST' style='display:grid;grid-template-columns:1fr 1fr 1fr auto;gap:10px;'><input name='name' placeholder='Full Name' required><input name='class_name' placeholder='Class e.g. P.4 / S.1' required><select name='level'><option>Primary</option><option>Secondary</option></select><button class='btn'>Add Pupil</button></form></div><div class='card'><h3>Primary Pupils — {len(prim)}</h3><table><tr><th>Class</th><th>Pupils</th><th>Count</th></tr>{trows(grp(prim))}</table><h3>Secondary Pupils — {len(sec)}</h3><table><tr><th>Class</th><th>Students</th><th>Count</th></tr>{trows(grp(sec))}</table></div><div class='card'><h3>School Activities</h3><form action='/add-activity' method='POST' style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr auto;gap:10px;'><input name='date' type='date' required><input name='activity' placeholder='Activity' required><input name='class_name' placeholder='Class'><input name='status' placeholder='Status'><button class='btn btn-green'>Add</button></form><br><table><tr><th>Date</th><th>Activity</th><th>Class</th><th>Status</th></tr>{act_h}</table></div><div class='card'><h3>Attendance</h3><form action='/add-attendance' method='POST' style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr auto;gap:10px;'><input name='date' type='date' required><input name='class_name' placeholder='Class' required><input name='present' type='number' placeholder='Present' required><input name='absent' type='number' placeholder='Absent' required><button class='btn'>Save</button></form><br><table><tr><th>Date</th><th>Class</th><th>Present</th><th>Absent</th><th>Total</th></tr>{att_h}</table></div><div class='card'><h3>Teaching Staff</h3><p>{th}</p><a class='btn' href='/apply-teacher'>Add Teacher</a> <a class='btn btn-dark' href='/get-teacher'>View Teachers</a></div>"
    return page("Dashboard",body)
@app.route('/add-student', methods=['POST'])
def add_student():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    db=get_db(); db.execute("INSERT INTO students(user_id,name,class_name,level) VALUES(?,?,?,?)",(session['user_id'],request.form.get('name'),request.form.get('class_name'),request.form.get('level'))); db.commit(); db.close(); return redirect('/dashboard')
@app.route('/add-activity', methods=['POST'])
def add_activity():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    db=get_db(); db.execute("INSERT INTO activities(user_id,date,activity,class_name,status) VALUES(?,?,?,?,?)",(session['user_id'],request.form.get('date'),request.form.get('activity'),request.form.get('class_name'),request.form.get('status'))); db.commit(); db.close(); return redirect('/dashboard')
@app.route('/add-attendance', methods=['POST'])
def add_attendance():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    db=get_db(); db.execute("INSERT INTO attendance(user_id,date,class_name,present,absent) VALUES(?,?,?,?,?)",(session['user_id'],request.form.get('date'),request.form.get('class_name'),int(request.form.get('present') or 0),int(request.form.get('absent') or 0))); db.commit(); db.close(); return redirect('/dashboard')
@app.route('/exam-generator', methods=['GET','POST'])
def exam_generator():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        subj=request.form.get('subject'); cls=request.form.get('class_name'); topic=request.form.get('topic')
        seed=random.randint(1000,999999)
        style=random.choice(["word problems","real-life examples from Uganda village life","diagrams to draw","multiple choice + short answers","fill in blanks + word problems"])
        nums=[random.randint(5,99) for _ in range(6)]
        diff=random.choice(["easy and medium","medium and tricky","mix of easy, medium and hard"])
        qcount=request.form.get('qcount') or "5"
        prompt=f"Create a COMPLETELY NEW, UNIQUE {cls} {subj} exam for a Uganda school. Topic: {topic}. Exam ID: {seed}. DO NOT repeat old questions. Use these numbers in questions: {nums}. Style: {style}. Difficulty: {diff}. Give {qcount} DIFFERENT questions with marks. Use Ugandan names like Kato, Nakato, Musa, Amina, places like Busembatia, Bugiri, Kampala, market, garden, borehole. Make questions fresh and creative. Put answers at the end under ANSWERS. Simple English for {cls} pupils."
        txt=call_ai(prompt, temp=1.0)
        return page("Exam Generated",f"<div class='card'><h2>Examination — {subj} • {cls}</h2><p class='muted'>Topic: {topic} &nbsp;|&nbsp; Exam ID: <b>#{seed}</b> &nbsp;|&nbsp; Style: {style} &nbsp;|&nbsp; <span class='badge badge-green'>New Questions Generated</span></p><hr><p>{txt.replace(chr(10),'<br>')}</p><br><button class='btn no-print' onclick='window.print()'>Print Exam</button> <a class='btn btn-dark no-print' href='/exam-generator'>Generate DIFFERENT Exam</a></div>")
    return page("Exam Generator","<div class='card' style='max-width:560px;margin:auto;'><h2>Examination Generator</h2><p class='muted'>Every click generates NEW, DIFFERENT questions. Never repeats!</p><form method='POST'><input name='subject' placeholder='Subject e.g. Mathematics' required><input name='class_name' placeholder='Class e.g. P.4' required><input name='topic' placeholder='Topic e.g. Fractions' required><select name='qcount'><option value='5'>5 Questions</option><option value='10'>10 Questions</option><option value='20'>20 Questions</option></select><button class='btn' style='width:100%;margin-top:10px;'>Generate NEW Exam</button></form></div>")
@app.route('/apply-teacher', methods=['GET','POST'])
def apply_teacher():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        db=get_db(); db.execute("INSERT INTO teachers(user_id,name,subject,phone,status) VALUES(?,?,?,?, 'Pending')",(session['user_id'],request.form.get('name'),request.form.get('subject'),request.form.get('phone'))); db.commit(); db.close(); return redirect('/dashboard')
    return page("Add Teacher","<div class='card' style='max-width:560px;margin:auto;'><h2>Add Teaching Staff</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='subject' placeholder='Subject' required><input name='phone' placeholder='Phone Number' required><button class='btn btn-green' style='width:100%;margin-top:10px;'>Save Teacher</button></form></div>")
@app.route('/get-teacher')
def get_teacher():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    db=get_db(); teachers=db.execute("SELECT * FROM teachers WHERE user_id=?",(session['user_id'],)).fetchall(); db.close()
    rows="".join([f"<tr><td><b>{t['name']}</b></td><td>{t['subject']}</td><td>{t['phone']}</td><td><span class='badge badge-gold'>{t['status']}</span></td></tr>" for t in teachers]) or "<tr><td colspan='4'>No teachers yet</td></tr>"
    return page("Teachers",f"<div class='card'><h2>Teaching Staff</h2><table><tr><th>Name</th><th>Subject</th><th>Phone</th><th>Status</th></tr>{rows}</table></div>")
@app.route('/ask-ai', methods=['GET','POST'])
def ask_ai():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    ans=""
    if request.method=='POST':
        q=request.form.get('q',''); txt=call_ai(q); ans=f"<div class='card'><p><b>Question:</b> {q}</p><hr><p>{txt.replace(chr(10),'<br>')}</p></div>"
    return page("Ask AI",f"<div class='card'><h2>School Assistant</h2><p class='muted'>Ask about lessons, exams, or school management.</p><form method='POST' style='display:flex;gap:10px;'><input name='q' placeholder='Ask anything...' required style='margin:0;'><button class='btn' style='white-space:nowrap;'>Ask</button></form></div>{ans}")
@app.route('/test-models')
def test_models():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    rows=""
    for m in MODELS_30:
        res=test_one_model(m); color="badge-green" if "Available" in res else "badge-red"
        rows+=f"<tr><td>{m}</td><td><span class='badge {color}'>{res}</span></td></tr>"
    return page("System Status",f"<div class='card'><h2>AI Service Status</h2><p class='muted'>System automatically selects an available service.</p><table><tr><th>Service</th><th>Status</th></tr>{rows}</table></div>")
@app.route('/settings', methods=['GET','POST'])
def settings():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        with open('api_key.txt','w') as f: f.write(request.form.get('api_key','').strip())
        return redirect('/dashboard')
    return page("Settings","<div class='card' style='max-width:560px;margin:auto;'><h2>API Configuration</h2><p class='muted'>Update the AI service key. Administrators only.</p><form method='POST'><input name='api_key' placeholder='Paste new key'><button class='btn btn-gold' style='width:100%;margin-top:10px;'>Save Key</button></form></div>")
@app.route('/fees', methods=['GET','POST'])
def fees():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    init_db()
    if request.method=='POST':
        total=int(request.form.get('total_fees') or 0); paid=int(request.form.get('paid') or 0)
        db=get_db(); db.execute("INSERT INTO fees(user_id,student_name,class_name,term,total_fees,paid,balance,date) VALUES(?,?,?,?,?,?,?,?)",(session['user_id'],request.form.get('student_name'),request.form.get('class_name'),request.form.get('term'),total,paid,total-paid,datetime.date.today().isoformat())); db.commit(); db.close(); return redirect('/fees')
    db=get_db(); rows=db.execute("SELECT * FROM fees WHERE user_id=? ORDER BY id DESC",(session['user_id'],)).fetchall(); db.close()
    h="".join([f"<tr><td><b>{r['student_name']}</b></td><td>{r['class_name']}</td><td>{r['term']}</td><td>UGX {r['total_fees']:,}</td><td>UGX {r['paid']:,}</td><td><span class='badge {'badge-green' if r['balance']==0 else 'badge-red'}'>{'Paid' if r['balance']==0 else 'UGX '+format(r['balance'],',')+' due'}</span></td></tr>" for r in rows]) or "<tr><td colspan='6'>No fee records yet</td></tr>"
    return page("School Fees",f"<div class='card'><h2>School Fees</h2><p class='muted'>Record fees, payments and balances per pupil per term.</p><form method='POST' style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;'><input name='student_name' placeholder='Pupil Name' required><input name='class_name' placeholder='Class e.g. P.4' required><select name='term'><option>Term 1</option><option>Term 2</option><option>Term 3</option></select><input name='total_fees' type='number' placeholder='Total Fees (UGX)' required><input name='paid' type='number' placeholder='Amount Paid (UGX)' required><button class='btn btn-green'>Save Fee Record</button></form></div><div class='card'><table><tr><th>Pupil</th><th>Class</th><th>Term</th><th>Total</th><th>Paid</th><th>Status</th></tr>{h}</table></div>")
@app.route('/receipt', methods=['GET','POST'])
def receipt():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        rno="REC-"+datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        db=get_db(); db.execute("INSERT INTO receipts(user_id,student_name,class_name,amount,for_what,date,receipt_no) VALUES(?,?,?,?,?,?,?)",(session['user_id'],request.form.get('student_name'),request.form.get('class_name'),int(request.form.get('amount') or 0),request.form.get('for_what'),datetime.date.today().isoformat(),rno)); db.commit(); db.close()
        return page("Receipt",f"<div class='card print-box' style='max-width:560px;margin:auto;'><div style='text-align:center;'><b style='font-size:20px;'>BUSEMBATIA SCHOOL</b><br><span class='muted'>Busembatia, Bugiri District, Uganda</span><hr></div><h3 style='text-align:center;'>OFFICIAL PAYMENT RECEIPT</h3><table><tr><td>Receipt No.</td><td><b>{rno}</b></td></tr><tr><td>Date</td><td>{datetime.date.today()}</td></tr><tr><td>Pupil</td><td><b>{request.form.get('student_name')}</b></td></tr><tr><td>Class</td><td>{request.form.get('class_name')}</td></tr><tr><td>Payment For</td><td>{request.form.get('for_what')}</td></tr><tr><td>Amount Paid</td><td><b>UGX {int(request.form.get('amount') or 0):,}</b></td></tr></table><hr><p>Received by: ________________ &nbsp;&nbsp; Signature: ________________</p><p class='muted' style='text-align:center;'>Thank you for your payment.</p></div><div style='text-align:center;' class='no-print'><br><button class='btn' onclick='window.print()'>Print Receipt</button> <a class='btn btn-dark' href='/receipt'>New Receipt</a> <a class='btn btn-gold' href='/receipt-type'>Type Custom Receipt</a></div>")
    db=get_db(); rows=db.execute("SELECT * FROM receipts WHERE user_id=? ORDER BY id DESC LIMIT 10",(session['user_id'],)).fetchall(); db.close()
    h="".join([f"<tr><td><b>{r['receipt_no']}</b></td><td>{r['student_name']}</td><td>UGX {r['amount']:,}</td><td>{r['for_what']}</td><td>{r['date']}</td></tr>" for r in rows]) or "<tr><td colspan='5'>No receipts yet</td></tr>"
    return page("Receipts",f"<div class='card' style='max-width:600px;margin:auto;'><h2>Generate Receipt</h2><form method='POST'><input name='student_name' placeholder='Pupil Name' required><input name='class_name' placeholder='Class e.g. P.4' required><input name='amount' type='number' placeholder='Amount (UGX)' required><select name='for_what'><option>School Fees</option><option>Uniform</option><option>Books</option><option>Feeding</option><option>Exam Fees</option><option>Other</option></select><button class='btn btn-green' style='width:100%;margin-top:10px;'>Generate Receipt</button></form><p style='text-align:center;'><a href='/receipt-type'>Or Type a Custom Receipt →</a></p></div><div class='card'><h3>Recent Receipts</h3><table><tr><th>Receipt No.</th><th>Pupil</th><th>Amount</th><th>For</th><th>Date</th></tr>{h}</table></div>")
@app.route('/receipt-type', methods=['GET','POST'])
def receipt_type():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        rno=request.form.get('receipt_no') or "REC-"+datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        return page("Receipt - Print",f"<div class='card print-box' style='max-width:600px;margin:auto;'><div style='text-align:center;'><b style='font-size:22px;'>{request.form.get('school_name') or 'BUSEMBATIA SCHOOL'}</b><br><span class='muted'>{request.form.get('school_address') or 'Busembatia, Bugiri District, Uganda'}</span><hr><h3>OFFICIAL PAYMENT RECEIPT</h3></div><table><tr><td>Receipt No.</td><td><b>{rno}</b></td></tr><tr><td>Date</td><td>{request.form.get('date') or datetime.date.today()}</td></tr><tr><td>Received From</td><td><b>{request.form.get('pupil_name')}</b></td></tr><tr><td>Class</td><td>{request.form.get('class_name')}</td></tr><tr><td>Parent / Guardian</td><td>{request.form.get('parent_name')}</td></tr><tr><td>Payment For</td><td>{request.form.get('for_what')}</td></tr><tr><td>Amount in Words</td><td>{request.form.get('amount_words')}</td></tr><tr><td>Amount Paid</td><td><b style='font-size:20px;'>UGX {int(request.form.get('amount') or 0):,}</b></td></tr><tr><td>Balance</td><td>UGX {int(request.form.get('balance') or 0):,}</td></tr><tr><td>Payment Method</td><td>{request.form.get('method')}</td></tr><tr><td>Notes</td><td>{request.form.get('notes')}</td></tr></table><hr><p>Received by: {request.form.get('received_by')} &nbsp;&nbsp; Signature: ________________</p><p class='muted' style='text-align:center;'>Thank you for your payment. Please keep this receipt safe.</p></div><div style='text-align:center;' class='no-print'><br><button class='btn' onclick='window.print()'>Print Receipt</button> <a class='btn btn-dark' href='/receipt-type'>Type Another Receipt</a> <a class='btn btn-green' href='/receipt'>Auto Receipt</a></div>")
    return page("Type Receipt",f"<div class='card' style='max-width:640px;margin:auto;'><h2>Type & Print Receipt</h2><p class='muted'>Teacher types everything manually — then prints.</p><form method='POST'><input name='school_name' placeholder='School Name' value='BUSEMBATIA SCHOOL'><input name='school_address' placeholder='School Address' value='Busembatia, Bugiri District, Uganda'><input name='receipt_no' placeholder='Receipt No. - Leave empty for auto'><input name='date' type='date' value='{datetime.date.today()}'><input name='pupil_name' placeholder='Pupil Name - Type here' required><input name='class_name' placeholder='Class e.g. P.4' required><input name='parent_name' placeholder='Parent / Guardian Name'><input name='for_what' placeholder='Payment For e.g. School Fees Term 1' required><input name='amount' type='number' placeholder='Amount Paid UGX' required><input name='amount_words' placeholder='Amount in Words e.g. Fifty Thousand Shillings Only'><input name='balance' type='number' placeholder='Balance Remaining UGX (0 if cleared)' value='0'><select name='method'><option>Cash</option><option>Mobile Money</option><option>Bank</option><option>Other</option></select><input name='received_by' placeholder='Received By - Teacher Name'><input name='notes' placeholder='Notes e.g. Part payment'><button class='btn btn-green' style='width:100%;margin-top:10px;'>Generate & Print Receipt</button></form></div>")
@app.route('/report-card', methods=['GET','POST'])
def report_card():
    if 'user_id' not in session or session.get('role')!='Teacher': return redirect('/login')
    if request.method=='POST':
        m=int(request.form.get('maths') or 0); e=int(request.form.get('english') or 0); s=int(request.form.get('science') or 0); ss=int(request.form.get('sst') or 0)
        tot=m+e+s+ss; avg=round(tot/4,1); grade="D1" if avg>=80 else "D2" if avg>=70 else "C3" if avg>=60 else "C4" if avg>=50 else "P7" if avg>=40 else "F9"
        comment="Excellent performance. Keep it up!" if avg>=80 else "Very good performance." if avg>=60 else "Good effort. Can improve with more practice." if avg>=40 else "Needs more effort and support."
        db=get_db(); db.execute("INSERT INTO reports(user_id,student_name,class_name,term,maths,english,science,sst,total,average,grade,comment) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(session['user_id'],request.form.get('student_name'),request.form.get('class_name'),request.form.get('term'),m,e,s,ss,tot,avg,grade,comment)); db.commit(); db.close()
        return page("Report Card",f"<div class='card print-box' style='max-width:640px;margin:auto;'><div style='text-align:center;'><b style='font-size:20px;'>BUSEMBATIA SCHOOL</b><br><span class='muted'>Busembatia, Bugiri District, Uganda</span><hr><h3>END OF TERM REPORT CARD</h3></div><p><b>Pupil:</b> {request.form.get('student_name')} &nbsp;|&nbsp; <b>Class:</b> {request.form.get('class_name')} &nbsp;|&nbsp; <b>Term:</b> {request.form.get('term')}</p><table><tr><th>Subject</th><th>Marks / 100</th></tr><tr><td>Mathematics</td><td>{m}</td></tr><tr><td>English</td><td>{e}</td></tr><tr><td>Science</td><td>{s}</td></tr><tr><td>Social Studies</td><td>{ss}</td></tr></table><br><div class='kpi'><div><small>Total</small><b>{tot} / 400</b></div><div><small>Average</small><b>{avg}%</b></div><div><small>Grade</small><b>{grade}</b></div></div><p><b>Class Teacher's Comment:</b> {comment}</p><br><p>Class Teacher: ________________ &nbsp;&nbsp; Head Teacher: ________________</p></div><div style='text-align:center;' class='no-print'><br><button class='btn' onclick='window.print()'>Print Report</button> <a class='btn btn-dark' href='/report-card'>New Report</a></div>")
    return page("Report Card", "<div class='card' style='max-width:560px;margin:auto;'><h2>Generate Report Card</h2><p class='muted'>Enter marks out of 100. Grade and comment are calculated automatically.</p><form method='POST'><input name='student_name' placeholder='Pupil Name' required><input name='class_name' placeholder='Class e.g. P.4' required><select name='term'><option>Term 1</option><option>Term 2</option><option>Term 3</option></select><input name='maths' type='number' placeholder='Mathematics / 100' required><input name='english' type='number' placeholder='English / 100' required><input name='science' type='number' placeholder='Science / 100' required><input name='sst' type='number' placeholder='Social Studies / 100' required><button class='btn' style='width:100%;margin-top:10px;'>Generate Report Card</button></form></div>")
@app.route('/study-ai', methods=['GET','POST'])
def study_ai():
    if 'user_id' not in session or session.get('role') not in ['Parent','Pupil']:
        return redirect('/parent-login')
    role=session.get('role'); name=session.get('name','')
    back='/parent-dashboard' if role=='Parent' else '/pupil-dashboard'
    back_text='Back to Parent Portal' if role=='Parent' else 'Back to Pupil Portal'
    ans=""
    if request.method=='POST':
        q=request.form.get('q','')
        txt=call_ai(f"You are a kind study helper for a Ugandan pupil. Pupil asks: {q}. Answer in simple, short, easy English. Give 1 example. Do NOT talk about fees, money, or other pupils. Keep it encouraging.", temp=0.7)
        ans=f"<div class='card'><p><b>Question:</b> {q}</p><hr><p>{txt.replace(chr(10),'<br>')}</p></div>"
    body=f"<h2>Study Area — Ask AI</h2><p class='muted'>Hello {name} • Role: {role} • Ask homework, Maths, English, Science questions.</p><div class='card'><form method='POST' style='display:flex;gap:10px;'><input name='q' placeholder='Ask homework... e.g. What is 12 x 8? Or Explain fractions?' required style='margin:0;'><button class='btn' style='white-space:nowrap;'>Ask AI</button></form><p class='muted'>Examples: What is photosynthesis? • Help me with English grammar • How to solve 45 + 27?</p></div>{ans}<p><a href='{back}'>{back_text}</a></p>"
    return page("Study Area - Ask AI",body,False)
@app.route('/parent-dashboard')
def parent_dashboard():
    if 'user_id' not in session or session.get('role')!='Parent': return redirect('/parent-login')
    name=session.get('parent_child',''); db=get_db()
    fees_rows=db.execute("SELECT * FROM fees WHERE student_name=? ORDER BY id DESC",(name,)).fetchall()
    rep_rows=db.execute("SELECT * FROM reports WHERE student_name=? ORDER BY id DESC",(name,)).fetchall()
    rec_rows=db.execute("SELECT * FROM receipts WHERE student_name=? ORDER BY id DESC",(name,)).fetchall()
    db.close()
    fh="".join([f"<tr><td><b>{r['class_name']}</b> • {r['term']}</td><td>UGX {r['total_fees']:,}</td><td>UGX {r['paid']:,}</td><td><span class='badge {'badge-green' if r['balance']==0 else 'badge-red'}'>{'Cleared' if r['balance']==0 else 'UGX '+format(r['balance'],',')+' due'}</span></td></tr>" for r in fees_rows]) or "<tr><td colspan='4'>No fee records available. Please contact the school.</td></tr>"
    rh="".join([f"<tr><td><b>{r['class_name']}</b> • {r['term']}</td><td>Maths {r['maths']} • English {r['english']} • Science {r['science']} • SST {r['sst']}</td><td>{r['average']}%</td><td><span class='badge badge-blue'>{r['grade']}</span></td><td>{r['comment']}</td></tr>" for r in rep_rows]) or "<tr><td colspan='5'>No report card published yet.</td></tr>"
    rch="".join([f"<tr><td><b>{r['receipt_no']}</b></td><td>{r['for_what']}</td><td>UGX {r['amount']:,}</td><td>{r['date']}</td></tr>" for r in rec_rows]) or "<tr><td colspan='4'>No receipts available.</td></tr>"
    body=f"<h2>Parent Portal</h2><p><a class='btn' href='/study-ai'>Ask AI - Study Area</a> &nbsp; <a class='btn btn-dark' href='/logout'>Sign Out</a></p><p class='muted'>Welcome, {session.get('name')} &nbsp;•&nbsp; Pupil: <b style='color:#1e293b;'>{name}</b> &nbsp;•&nbsp; <span class='badge badge-green'>Role: Parent — Locked to own child</span></p><div class='card'><h3>Fees Statement</h3><table><tr><th>Class • Term</th><th>Total</th><th>Paid</th><th>Status</th></tr>{fh}</table></div><div class='card'><h3>Report Cards</h3><table><tr><th>Class • Term</th><th>Marks</th><th>Average</th><th>Grade</th><th>Comment</th></tr>{rh}</table></div><div class='card'><h3>Payment Receipts</h3><table><tr><th>Receipt No.</th><th>For</th><th>Amount</th><th>Date</th></tr>{rch}</table></div>"
    return page("Parent Portal",body,False)
@app.route('/pupil-dashboard')
def pupil_dashboard():
    if 'user_id' not in session or session.get('role')!='Pupil': return redirect('/pupil-login')
    name=session.get('pupil_name',''); cls=session.get('pupil_class',''); db=get_db()
    rep_rows=db.execute("SELECT * FROM reports WHERE student_name=? ORDER BY id DESC",(name,)).fetchall()
    db.close()
    ai_text=""
    if rep_rows:
        r=rep_rows[0]
        ai_text=call_ai(f"Write a short, kind, encouraging report for pupil {name} in class {cls}. Marks: Maths {r['maths']}, English {r['english']}, Science {r['science']}, SST {r['sst']}. Average {r['average']}%, Grade {r['grade']}. Tell them what they did well and 1 tip to improve. Use simple English for a child in Uganda. Keep it short and happy.", temp=0.8)
    if not rep_rows:
        body=f"<h2>Hello, {name}</h2><p><a class='btn' href='/study-ai'>Ask AI - Study Area</a> &nbsp; <a class='btn btn-dark' href='/logout'>Sign Out</a></p><p class='muted'>Class: {cls} &nbsp;•&nbsp; <span class='badge badge-blue'>Role: Pupil — Locked to self</span></p><div class='card'><h3>Report Card</h3><p>No report card has been published yet. Please check with your teacher.</p></div>"
    else:
        r=rep_rows[0]
        body=f"<h2>Hello, {name}</h2><p><a class='btn' href='/study-ai'>Ask AI - Study Area</a> &nbsp; <a class='btn btn-dark' href='/logout'>Sign Out</a></p><p class='muted'>Class: {cls} • {r['term']} &nbsp;•&nbsp; <span class='badge badge-blue'>Role: Pupil</span></p><div class='card'><h3>Your Report Card</h3><table><tr><th>Subject</th><th>Marks / 100</th></tr><tr><td>Mathematics</td><td>{r['maths']}</td></tr><tr><td>English</td><td>{r['english']}</td></tr><tr><td>Science</td><td>{r['science']}</td></tr><tr><td>Social Studies</td><td>{r['sst']}</td></tr></table><br><div class='kpi'><div><small>Total</small><b>{r['total']} / 400</b></div><div><small>Average</small><b>{r['average']}%</b></div><div><small>Grade</small><b>{r['grade']}</b></div></div><p><b>Teacher's Comment:</b> {r['comment']}</p></div><div class='card' style='border-left:4px solid #7c3aed;'><h3>Learning Feedback</h3><p>{ai_text.replace(chr(10),'<br>')}</p></div>"
    return page("Pupil Portal",body,False)
if __name__=='__main__':
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)    
 