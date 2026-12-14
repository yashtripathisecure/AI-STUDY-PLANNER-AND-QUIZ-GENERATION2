from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3, os, re, random, json, hashlib, requests
from datetime import date, timedelta
from pathlib import Path

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'studysphere-local-dev-key-change-me')
DB = Path(__file__).with_name('studysphere.db')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2')

# A broad offline bank guarantees quiz practice even when Ollama is unavailable.
FALLBACK_QUESTIONS = {
 'python': [
  ('What is the output type of range(5)?',['A list','A range object','A tuple','A generator function'],1,'range() creates a range object.'),
  ('Which keyword handles an exception?',['catch','except','error','rescue'],1,'Python uses try and except to handle exceptions.'),
  ('Which collection stores unique values?',['List','Tuple','Set','String'],2,'A set stores unique hashable elements.'),
  ('What does ** do in Python?',['Floor division','Exponentiation','Modulo','Bitwise AND'],1,'The ** operator raises a number to a power.'),
  ('Which method adds one item to a list?',['append()','add()','insert_end()','push()'],0,'append() adds one item at the end of a list.'),
  ('What is the result of bool([])?',['True','False','None','Error'],1,'An empty list is falsy.'),
  ('Which statement imports a module?',['include math','using math','import math','module math'],2,'Use import to load a module.'),
  ('What does len("study") return?',['4','5','6','7'],1,'The string contains five characters.'),
  ('Which type is immutable?',['List','Dictionary','Set','Tuple'],3,'Tuples cannot be changed after creation.'),
  ('What does enumerate() provide?',['Only values','Index-value pairs','Sorted values','Unique values'],1,'enumerate() yields index and value pairs.'),
  ('Which operator checks equality?',['=','==','===','!='],1,'== compares two values for equality.'),
  ('What does a dictionary store?',['Only numbers','Key-value pairs','Ordered characters','Unique indexes only'],1,'Dictionaries map keys to values.'),
  ('Which keyword creates a class?',['object','struct','class','define'],2,'A class statement defines a class.'),
  ('What does // perform?',['True division','Floor division','Exponentiation','String joining'],1,'// divides and rounds down to an integer-like floor.'),
  ('Which block runs whether an exception occurs or not?',['except','raise','finally','assert'],2,'finally runs during normal and exceptional exits.'),
 ],
 'machine learning': [
  ('What is supervised learning based on?',['Unlabelled data','Labelled examples','Random guesses','Only rewards'],1,'Supervised learning learns from labelled input-output examples.'),
  ('What is overfitting?',['Model performs well on unseen data','Model memorizes training patterns and generalizes poorly','Model has no parameters','Data is normalized'],1,'Overfitting occurs when a model fits training noise too closely.'),
  ('Which task predicts a continuous value?',['Classification','Clustering','Regression','Association'],2,'Regression predicts numeric continuous targets.'),
  ('What is a test set used for?',['Training weights','Evaluating generalization','Cleaning labels','Increasing features'],1,'A held-out test set estimates performance on unseen data.'),
  ('What does a confusion matrix summarize?',['Feature scales','Classification predictions vs actual labels','Training duration','Missing values'],1,'It counts true/false positives and negatives.'),
  ('Which algorithm is commonly used for clustering?',['K-means','Linear regression','Naive Bayes','Logistic regression'],0,'K-means groups observations into clusters.'),
  ('What is feature scaling?',['Deleting features','Putting features on comparable scales','Adding labels','Duplicating rows'],1,'Scaling helps features contribute on comparable numeric ranges.'),
  ('What does precision measure?',['Correct positives among predicted positives','Correct negatives among all negatives','All correct predictions','Training speed'],0,'Precision is TP divided by TP plus FP.'),
  ('Why use cross-validation?',['To remove labels','To estimate performance across data splits','To increase dataset size','To avoid testing'],1,'Cross-validation evaluates stability across multiple folds.'),
  ('What is an epoch?',['One model prediction','One full pass through training data','A loss function','A feature column'],1,'An epoch is one complete pass through the training dataset.'),
  ('Which method can reduce overfitting?',['Dropout','Adding noise labels','Removing test data','Increasing model complexity'],0,'Dropout randomly disables units during training.'),
  ('What is an unsupervised learning example?',['Spam classification','House price prediction','Customer clustering','Digit labels prediction'],2,'Clustering can discover structure without labels.'),
 ],
 'data structures': [
  ('Which structure follows LIFO?',['Queue','Stack','Graph','Heap'],1,'A stack removes the most recently added item first.'),
  ('Which structure follows FIFO?',['Stack','Tree','Queue','Set'],2,'A queue removes the earliest added item first.'),
  ('What is binary search time complexity on sorted data?',['O(n)','O(log n)','O(n²)','O(1)'],1,'Binary search halves the remaining search interval each step.'),
  ('Which traversal visits left, root, then right in a binary tree?',['Preorder','Postorder','Inorder','Level order'],2,'Inorder traversal visits left subtree, node, then right subtree.'),
  ('What is a hash table designed for?',['Fast key-based lookup','Sorting only','Tree balancing','Sequential file reading'],0,'Hash tables provide average constant-time key lookup.'),
  ('Which structure represents hierarchical data?',['Queue','Tree','Stack','Array only'],1,'Trees represent parent-child relationships.'),
  ('What is the average lookup time in a hash table?',['O(n²)','O(log n)','O(1)','O(n log n)'],2,'Average hash lookup is constant time with a good hash function.'),
  ('Which graph is directed?',['Edges have no direction','Edges have a direction','Every node has two parents','It has no vertices'],1,'Directed graph edges point from one vertex to another.'),
  ('Which structure is best for breadth-first search?',['Stack','Queue','Heap only','Hash only'],1,'BFS explores nodes level by level using a queue.'),
  ('What is the worst-case search time in an unsorted array?',['O(1)','O(log n)','O(n)','O(n²)'],2,'A linear scan may inspect every element.'),
 ],
 'mathematics': [
  ('What is the derivative of x²?',['x','2x','x²','2'],1,'Using the power rule, d(x²)/dx = 2x.'),
  ('What is the value of sin(90°)?',['0','1','-1','0.5'],1,'The sine of 90 degrees is 1.'),
  ('What is the sum of the interior angles of a triangle?',['90°','180°','270°','360°'],1,'A triangle has interior angles summing to 180 degrees.'),
  ('What is the probability of a certain event?',['0','0.25','0.5','1'],3,'A certain event has probability 1.'),
  ('What is the square root of 144?',['10','11','12','14'],2,'12 multiplied by 12 equals 144.'),
  ('What is the slope of y = 3x + 2?',['2','3','5','-3'],1,'In y = mx + c, m is the slope.'),
  ('What is 15% of 200?',['15','20','30','35'],2,'0.15 multiplied by 200 equals 30.'),
  ('What is the value of 2⁵?',['10','16','25','32'],3,'2 multiplied by itself five times is 32.'),
 ],
}
GENERAL_QUESTIONS = [
 ('Which practice improves long-term retention?',['Cramming once','Spaced repetition','Skipping revision','Multitasking'],1,'Spaced repetition revisits information over increasing intervals.'),
 ('What is an effective first step when learning a difficult topic?',['Memorize every line','Break it into smaller concepts','Avoid examples','Study without breaks'],1,'Chunking makes complex material easier to understand.'),
 ('What does active recall involve?',['Rereading passively','Trying to retrieve information from memory','Highlighting every sentence','Copying notes repeatedly'],1,'Active recall strengthens memory by retrieving information.'),
 ('Which goal is most useful?',['Study more','Study chapter 2 for 30 minutes','Become perfect','Work all night'],1,'Specific and measurable goals are easier to follow.'),
 ('What is the purpose of a study break?',['Forget the topic','Support recovery and attention','Replace studying','Avoid planning'],1,'Short breaks can help restore attention.'),
 ('Which tool is useful for organizing tasks by importance and urgency?',['Eisenhower matrix','Pie chart','Compiler','Hash map'],0,'The Eisenhower matrix separates tasks by urgency and importance.'),
 ('What is the Pomodoro technique commonly based on?',['Long sessions without breaks','Focused intervals with short breaks','Studying only at night','Reading two books at once'],1,'Pomodoro uses focused work intervals separated by breaks.'),
 ('Which note-taking habit helps revision?',['Write every word','Organize ideas with headings and summaries','Avoid keywords','Never review notes'],1,'Structured notes make important ideas easier to revisit.'),
 ('What should you do after a practice test?',['Ignore mistakes','Review incorrect answers','Delete your notes','Stop studying the subject'],1,'Reviewing mistakes helps identify gaps in understanding.'),
 ('Which is an example of a measurable study goal?',['Understand everything','Complete 20 practice problems','Study better','Work harder'],1,'A measurable target can be tracked and evaluated.'),
 ('Why is sleep important for learning?',['It replaces studying','It supports memory consolidation','It removes the need for practice','It prevents all mistakes'],1,'Sleep supports memory processing and consolidation.'),
 ('What is interleaved practice?',['Studying one skill only','Mixing related topics or problem types during practice','Skipping difficult topics','Reading without questions'],1,'Interleaving helps learners distinguish between problem types.'),
 ('Which approach checks understanding while reading?',['Self-questioning','Copying paragraphs','Highlighting every line','Skipping examples'],0,'Self-questioning turns reading into active learning.'),
 ('What is the benefit of setting a deadline?',['It removes effort','It creates a target time for completion','It guarantees a perfect score','It avoids planning'],1,'Deadlines help make plans concrete and time-bound.'),
 ('What is a good way to begin a large assignment?',['Wait until the last day','Break it into smaller steps','Do all tasks simultaneously','Avoid a schedule'],1,'Breaking work into steps makes it more manageable.'),
 ('Which revision method asks you to explain a concept simply?',['Feynman technique','Binary search','Random sampling','Overfitting'],0,'The Feynman technique uses simple explanations to reveal gaps.'),
 ('What is the purpose of a weekly review?',['To forget old goals','To reflect on progress and adjust plans','To avoid future planning','To increase screen time'],1,'A weekly review helps adapt the next study plan.'),
]

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def ensure_column(con, table, column, definition):
    cols = [r['name'] for r in con.execute(f'PRAGMA table_info({table})')]
    if column not in cols:
        con.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')

def init_db():
    with db() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY, name TEXT UNIQUE, color TEXT DEFAULT '#8b7cff');
        CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, subject_id INTEGER, minutes INTEGER, studied_on TEXT);
        CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY, subject_id INTEGER, score INTEGER, total INTEGER, taken_on TEXT);
        CREATE TABLE IF NOT EXISTS timetable(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, day TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, subject TEXT NOT NULL, task TEXT DEFAULT '', UNIQUE(user_id,day,start_time));
        CREATE TABLE IF NOT EXISTS seen_questions(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, fingerprint TEXT NOT NULL, question_text TEXT DEFAULT '', asked_on TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id,fingerprint));
        ''')
        ensure_column(con, 'sessions', 'user_id', 'INTEGER DEFAULT 1')
        ensure_column(con, 'quiz_results', 'user_id', 'INTEGER DEFAULT 1')
        ensure_column(con, 'seen_questions', 'question_text', "TEXT DEFAULT ''")
        if con.execute('SELECT COUNT(*) FROM subjects').fetchone()[0] == 0:
            con.executemany('INSERT INTO subjects(name,color) VALUES(?,?)', [('Python','#8b7cff'),('Machine Learning','#48c6a8'),('Data Structures','#f3b65d'),('Mathematics','#6ca7f8')])
        # Keep demo activity attached to the first local account only.
        if con.execute('SELECT COUNT(*) FROM sessions').fetchone()[0] == 0:
            con.executemany('INSERT INTO sessions(subject_id,minutes,studied_on,user_id) VALUES(?,?,?,1)', [(1,50,(date.today()-timedelta(days=1)).isoformat()),(2,35,date.today().isoformat()),(3,60,(date.today()-timedelta(days=2)).isoformat()),(4,25,(date.today()-timedelta(days=3)).isoformat())])
            con.executemany('INSERT INTO quiz_results(subject_id,score,total,taken_on,user_id) VALUES(?,?,?,?,1)', [(1,8,10,date.today().isoformat()),(2,5,10,date.today().isoformat()),(3,6,10,(date.today()-timedelta(days=1)).isoformat())])

init_db()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            if request.path.startswith('/api/'):
                return jsonify(error='Please log in to continue.'), 401
            return redirect(url_for('login_page'))
        return fn(*args, **kwargs)
    return wrapped

@app.get('/login')
def login_page():
    if session.get('user_id'): return redirect(url_for('home'))
    return render_template('login.html')

@app.post('/api/register')
def register():
    d=request.json or {}; username=(d.get('username') or '').strip(); email=(d.get('email') or '').strip().lower(); password=d.get('password') or ''
    if len(username)<2 or '@' not in email or len(password)<8: return jsonify(error='Enter a username, valid email and password with at least 8 characters.'),400
    try:
        with db() as con:
            cur=con.execute('INSERT INTO users(username,email,password_hash) VALUES(?,?,?)',(username,email,generate_password_hash(password)))
            uid=cur.lastrowid
        session['user_id']=uid; session['username']=username
        return jsonify(ok=True,username=username)
    except sqlite3.IntegrityError:
        return jsonify(error='That username or email is already registered. Please log in.'),409

@app.post('/api/login')
def login():
    d=request.json or {}; identity=(d.get('identity') or '').strip().lower(); password=d.get('password') or ''
    with db() as con: user=con.execute('SELECT * FROM users WHERE lower(email)=? OR lower(username)=?',(identity,identity)).fetchone()
    if not user or not check_password_hash(user['password_hash'],password): return jsonify(error='Incorrect username/email or password.'),401
    session.clear(); session['user_id']=user['id']; session['username']=user['username']
    return jsonify(ok=True,username=user['username'])

@app.post('/api/logout')
def logout():
    session.clear(); return jsonify(ok=True)

@app.get('/')
@login_required
def home(): return redirect(url_for('app_page', page='dashboard'))

@app.get('/api/dashboard')
@login_required
def dashboard():
    uid=session['user_id']
    with db() as con:
        subjects=[dict(x) for x in con.execute('''SELECT s.id,s.name,s.color,COALESCE((SELECT SUM(minutes) FROM sessions WHERE subject_id=s.id AND user_id=? AND studied_on>=?),0) minutes,COALESCE((SELECT ROUND(100.0*SUM(score)/NULLIF(SUM(total),0)) FROM quiz_results WHERE subject_id=s.id AND user_id=?),0) accuracy FROM subjects s ORDER BY minutes DESC''',(uid,(date.today()-timedelta(days=6)).isoformat(),uid))]
        total=con.execute('SELECT COALESCE(SUM(minutes),0) FROM sessions WHERE user_id=?',(uid,)).fetchone()[0]
        week=con.execute('SELECT COALESCE(SUM(minutes),0) FROM sessions WHERE user_id=? AND studied_on>=?',(uid,(date.today()-timedelta(days=6)).isoformat())).fetchone()[0]
        avg=con.execute('SELECT ROUND(100.0*SUM(score)/NULLIF(SUM(total),0)) FROM quiz_results WHERE user_id=?',(uid,)).fetchone()[0] or 0
        recent=[dict(x) for x in con.execute('SELECT q.score,q.total,q.taken_on,s.name FROM quiz_results q JOIN subjects s ON s.id=q.subject_id WHERE q.user_id=? ORDER BY q.id DESC LIMIT 5',(uid,))]
    weak=sorted(subjects,key=lambda x:x['accuracy'])[:2]
    return jsonify(subjects=subjects,total_minutes=total,week_minutes=week,accuracy=avg,weak=weak,recent=recent)

@app.get('/api/subjects')
@login_required
def get_subjects():
    with db() as con: return jsonify([dict(x) for x in con.execute('SELECT * FROM subjects ORDER BY name')])

@app.post('/api/session')
@login_required
def add_session():
    d=request.json or {}
    with db() as con: con.execute('INSERT INTO sessions(subject_id,minutes,studied_on,user_id) VALUES(?,?,?,?)',(int(d['subject_id']),int(d['minutes']),date.today().isoformat(),session['user_id']))
    return jsonify(ok=True)

@app.post('/api/quiz-result')
@login_required
def quiz_result():
    d=request.json or {}
    with db() as con: con.execute('INSERT INTO quiz_results(subject_id,score,total,taken_on,user_id) VALUES(?,?,?,?,?)',(int(d['subject_id']),int(d['score']),int(d['total']),date.today().isoformat(),session['user_id']))
    return jsonify(ok=True)

@app.post('/api/subject')
@login_required
def add_subject():
    name=(request.json or {}).get('name','').strip()
    if not name: return jsonify(error='Enter a subject name'),400
    try:
        with db() as con: con.execute('INSERT INTO subjects(name) VALUES(?)',(name,))
    except sqlite3.IntegrityError: return jsonify(error='That subject already exists.'),400
    return jsonify(ok=True)

@app.route('/api/timetable',methods=['GET','POST','DELETE'])
@login_required
def timetable():
    uid=session['user_id']
    if request.method=='GET':
        with db() as con: rows=[dict(x) for x in con.execute('SELECT * FROM timetable WHERE user_id=? ORDER BY CASE day WHEN "Monday" THEN 1 WHEN "Tuesday" THEN 2 WHEN "Wednesday" THEN 3 WHEN "Thursday" THEN 4 WHEN "Friday" THEN 5 WHEN "Saturday" THEN 6 ELSE 7 END,start_time',(uid,))]
        return jsonify(rows)
    d=request.json or {}
    if request.method=='DELETE':
        with db() as con: con.execute('DELETE FROM timetable WHERE id=? AND user_id=?',(int(d.get('id',0)),uid))
        return jsonify(ok=True)
    required=['day','start_time','end_time','subject']
    if any(not str(d.get(k,'')).strip() for k in required): return jsonify(error='Please complete the day, times and subject.'),400
    if d['end_time']<=d['start_time']: return jsonify(error='End time must be later than start time.'),400
    try:
        with db() as con: con.execute('INSERT INTO timetable(user_id,day,start_time,end_time,subject,task) VALUES(?,?,?,?,?,?)',(uid,d['day'],d['start_time'],d['end_time'],d['subject'].strip(),d.get('task','').strip()))
    except sqlite3.IntegrityError: return jsonify(error='You already have a timetable entry at that start time on this day.'),409
    return jsonify(ok=True)

@app.post('/api/quiz/generate')
@login_required
def generate_quiz():
    d=request.json or {}; sid=int(d.get('subject_id') or 0); uid=session['user_id']
    with db() as con:
        sub=con.execute('SELECT name FROM subjects WHERE id=?',(sid,)).fetchone()
        if not sub: return jsonify(error='Choose a valid subject.'),400
        subject=sub['name']
        recent_rows=list(con.execute('SELECT fingerprint,question_text FROM seen_questions WHERE user_id=? ORDER BY id DESC LIMIT 150',(uid,)))
        recent=[r['fingerprint'] for r in recent_rows]
        recent_text=[r['question_text'] for r in recent_rows if r['question_text']]
    prompt=f'''Create exactly 5 different multiple-choice quiz questions for a student studying: {subject}. Make them varied in concept and difficulty. Do not repeat generic questions. Return ONLY valid JSON in this exact shape: {{"questions":[{{"q":"question","a":["option A","option B","option C","option D"],"c":0,"explanation":"brief explanation"}}]}}. c must be an integer 0-3. Every question must have exactly four distinct options and one correct answer. Avoid these recently asked question texts: {json.dumps(recent_text[-60:])}.'''
    questions=[]; provider='Offline question bank'
    try:
        r=requests.post(f'{OLLAMA_URL}/api/generate',json={'model':OLLAMA_MODEL,'prompt':prompt,'stream':False,'format':'json','options':{'temperature':0.9,'top_p':0.95}},timeout=100)
        r.raise_for_status(); raw=r.json().get('response',''); parsed=json.loads(raw)
        for q in parsed.get('questions',[]):
            if isinstance(q,dict) and q.get('q') and isinstance(q.get('a'),list) and len(q['a'])==4 and str(q.get('c','')).isdigit() and 0<=int(q['c'])<=3:
                questions.append({'q':str(q['q']).strip(),'a':[str(x) for x in q['a']],'c':int(q['c']),'explanation':str(q.get('explanation','Review the concept and try again.'))})
        provider=f'Ollama · {OLLAMA_MODEL}'
    except Exception:
        questions=[]
    # Remove duplicates from this round and previously seen exact question texts.
    def fingerprint(q): return hashlib.sha256(re.sub(r'\W+',' ',q.lower()).strip().encode()).hexdigest()
    recent_set=set(recent); unique=[]
    for q in questions:
        fp=fingerprint(q['q'])
        if fp not in recent_set and all(fingerprint(x['q'])!=fp for x in unique): unique.append(q)
    # Fill any missing slots from a subject-matched, shuffled offline bank.
    key=next((k for k in FALLBACK_QUESTIONS if k in subject.lower()),None)
    pool=list(FALLBACK_QUESTIONS.get(key,[]))+GENERAL_QUESTIONS
    random.shuffle(pool)
    for q,a,c,explanation in pool:
        if len(unique)>=5: break
        fp=fingerprint(q)
        if fp not in recent_set and all(fingerprint(x['q'])!=fp for x in unique): unique.append({'q':q,'a':a,'c':c,'explanation':explanation})
    if len(unique)<5:
        # When a small fallback bank has been exhausted, let the user cycle it again rather than blocking quizzes.
        for q,a,c,explanation in random.sample(pool,len(pool)):
            if len(unique)>=5: break
            fp=fingerprint(q)
            if all(fingerprint(x['q'])!=fp for x in unique): unique.append({'q':q,'a':a,'c':c,'explanation':explanation})
    unique=unique[:5]
    with db() as con:
        for q in unique: con.execute('INSERT OR IGNORE INTO seen_questions(user_id,fingerprint,question_text) VALUES(?,?,?)',(uid,fingerprint(q['q']),q['q']))
        # Keep recent history bounded.
        con.execute('DELETE FROM seen_questions WHERE user_id=? AND id NOT IN (SELECT id FROM seen_questions WHERE user_id=? ORDER BY id DESC LIMIT 200)',(uid,uid))
    return jsonify(questions=unique,provider=provider,subject=subject)

@app.post('/api/summarize')
@login_required
def summarize():
    text=(request.json or {}).get('text','').strip()
    if len(text)<30: return jsonify(error='Paste at least 30 characters of notes.'),400
    prompt=f'''Summarize these study notes for a student. Return: 1) a clear short summary, 2) key points, 3) important terms, 4) three revision questions. Use concise headings.\n\nNOTES:\n{text[:18000]}'''
    try:
        r=requests.post(f'{OLLAMA_URL}/api/generate',json={'model':OLLAMA_MODEL,'prompt':prompt,'stream':False},timeout=120); r.raise_for_status()
        return jsonify(summary=r.json().get('response',''),provider=f'Ollama · {OLLAMA_MODEL}')
    except Exception:
        sentences=re.split(r'(?<=[.!?])\s+',text); chosen=sentences[:min(5,len(sentences))]
        from collections import Counter
        words=re.findall(r'\b[A-Za-z][A-Za-z-]{5,}\b',text.lower()); keywords=[w for w,_ in Counter(words).most_common(8)]
        summary='## Quick summary\n'+' '.join(chosen)+'\n\n## Key terms\n'+', '.join(keywords)+'\n\n## Revision prompts\n'+'\n'.join(f'- Explain {w} in your own words.' for w in keywords[:3])
        return jsonify(summary=summary,provider='Offline smart summary (Ollama not detected)')


@app.get('/<page>')
@login_required
def app_page(page):
    allowed = {'dashboard','subjects','quiz','timetable','focus','notes','performance','account'}
    if page not in allowed:
        return redirect(url_for('app_page', page='dashboard'))
    return render_template('page.html', page=page, username=session.get('username','Student'))

@app.get('/api/quiz-history')
@login_required
def quiz_history():
    uid=session['user_id']
    with db() as con:
        rows=[dict(x) for x in con.execute("SELECT q.id,q.score,q.total,q.taken_on,s.name AS subject FROM quiz_results q LEFT JOIN subjects s ON s.id=q.subject_id WHERE q.user_id=? ORDER BY q.id DESC LIMIT 100",(uid,))]
    return jsonify(rows)

@app.post('/api/reset-progress')
@login_required
def reset_progress():
    uid=session['user_id']
    with db() as con:
        con.execute('DELETE FROM quiz_results WHERE user_id=?',(uid,))
        con.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
        con.execute('DELETE FROM seen_questions WHERE user_id=?',(uid,))
    return jsonify(ok=True,message='Your quiz history and study statistics have been reset. Your account, subjects and timetable were kept.')

@app.get('/api/account')
@login_required
def account_info():
    with db() as con:
        user=con.execute('SELECT username,email,created_at FROM users WHERE id=?',(session['user_id'],)).fetchone()
    return jsonify(dict(user) if user else {})

if __name__=='__main__': app.run(debug=True,port=5000)
