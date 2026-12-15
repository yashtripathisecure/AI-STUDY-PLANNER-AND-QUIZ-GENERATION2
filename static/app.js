'use strict';
const $ = id => document.getElementById(id);
let subjects=[], timerSeconds=1800, selectedMinutes=30, timerInterval=null;
let quizQuestions=[], quizIndex=0, quizScore=0, answered=false, quizBusy=false;
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = minutes => `${Math.floor(minutes/60)}h ${minutes%60}m`;
async function api(url, options={}) {
  const response=await fetch(url,{credentials:'same-origin',...options});
  if(response.status===401){location.replace('/login');throw new Error('Your session expired. Please log in again.');}
  return response;
}
async function loadSubjects(){
  const r=await api('/api/subjects'); subjects=await r.json();
  const quizSel=$('quizSubject'), focusSel=$('focusSubject');
  [quizSel,focusSel].forEach(sel=>{if(!sel)return;const old=sel.value;sel.innerHTML=subjects.map(s=>`<option value="${s.id}">${esc(s.name)}</option>`).join('');if(old)sel.value=old;});
}
async function loadDashboard(){
  const r=await api('/api/dashboard'), d=await r.json();
  if($('totalTime')) $('totalTime').textContent=fmt(d.total_minutes);
  if($('weekTime')) $('weekTime').textContent=fmt(d.week_minutes);
  if($('accuracy')) $('accuracy').textContent=d.accuracy+'%';
  if($('subjectCount')) $('subjectCount').textContent=d.subjects.length;
  if($('subjects')) $('subjects').innerHTML=d.subjects.map(s=>`<div class="subject-line"><div><b>${esc(s.name)}</b><small>${s.minutes} min this week</small></div><div class="bar"><span style="width:${Math.min(100,Math.max(3,s.minutes/Math.max(1,...d.subjects.map(x=>x.minutes))*100))}%"></span></div><b>${s.accuracy}%</b></div>`).join('')||'<p class="muted">No subjects yet.</p>';
  if($('weakSubjects')) $('weakSubjects').innerHTML=d.weak.map(s=>`<div class="weak-item"><b>${esc(s.name)}</b><span>${s.accuracy}% accuracy · revise</span></div>`).join('')||'<p class="muted">Complete a quiz to see revision suggestions.</p>';
}
async function addSubject(){
 const input=$('newSubject');if(!input?.value.trim())return;
 const r=await api('/api/subject',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:input.value.trim()})});
 const d=await r.json();if(!r.ok){alert(d.error);return;}input.value='';await loadSubjects();await loadDashboard();
}
function drawTimer(){
 const node=$('timer');if(!node)return;
 node.textContent=String(Math.floor(timerSeconds/60)).padStart(2,'0')+':'+String(timerSeconds%60).padStart(2,'0');
 const ring=document.querySelector('.timer-ring');if(ring)ring.style.background=`conic-gradient(var(--yellow) ${1-timerSeconds/(selectedMinutes*60)}turn,#343434 0)`;
}
function setupTimer(){
 document.querySelectorAll('.time-option').forEach(btn=>btn.addEventListener('click',()=>{
  if(timerInterval)return;document.querySelectorAll('.time-option').forEach(x=>x.classList.remove('selected'));
  btn.classList.add('selected');selectedMinutes=Number(btn.dataset.min);timerSeconds=selectedMinutes*60;drawTimer();
 }));
 $('timerStart')?.addEventListener('click',()=>{
  if(timerInterval){clearInterval(timerInterval);timerInterval=null;$('timerStart').textContent='Resume focus';return;}
  $('timerStart').textContent='Pause';if($('timerLabel'))$('timerLabel').textContent='YOU ARE IN THE ZONE';
  timerInterval=setInterval(async()=>{
   timerSeconds--;drawTimer();if(timerSeconds<=0){clearInterval(timerInterval);timerInterval=null;
    if($('timerStart'))$('timerStart').textContent='Start focus';if($('timerLabel'))$('timerLabel').textContent='SESSION COMPLETE';
    const sid=Number($('focusSubject')?.value||subjects[0]?.id);
    if(sid)await api('/api/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject_id:sid,minutes:selectedMinutes})});
    alert('Focus session complete. Your study time has been saved.');await loadDashboard();
   }
  },1000);
 });
 $('timerReset')?.addEventListener('click',()=>{if(timerInterval)clearInterval(timerInterval);timerInterval=null;timerSeconds=selectedMinutes*60;if($('timerStart'))$('timerStart').textContent='Start focus';if($('timerLabel'))$('timerLabel').textContent='READY TO FOCUS?';drawTimer();});
 drawTimer();
}
function renderQuestion(){
 const q=quizQuestions[quizIndex];if(!q)return;answered=false;
 $('quizCounter').textContent=`QUESTION ${String(quizIndex+1).padStart(2,'0')} / ${quizQuestions.length}`;
 $('question').textContent=q.q;
 $('answers').innerHTML=q.a.map((a,i)=>`<button type="button" class="answer" data-answer="${i}">${String.fromCharCode(65+i)}. ${esc(a)}</button>`).join('');
 document.querySelectorAll('.answer').forEach(btn=>btn.addEventListener('click',()=>chooseAnswer(Number(btn.dataset.answer))));
 $('nextQuestion').textContent=quizIndex===quizQuestions.length-1?'Finish quiz':'Next question →';
 $('nextQuestion').disabled=false;
 $('quizFeedback').textContent='Select one answer.';
}
function chooseAnswer(index){
 if(answered)return;answered=true;const q=quizQuestions[quizIndex];
 document.querySelectorAll('.answer').forEach((btn,i)=>{if(i===q.c)btn.classList.add('correct');else if(i===index)btn.classList.add('wrong');btn.disabled=true;});
 if(index===q.c)quizScore++;
 $('quizFeedback').textContent=(index===q.c?'Correct. ':'Not quite. ')+(q.explanation||'Review this concept.');
}
async function startQuiz(){
 if(quizBusy)return;const subjectId=Number($('quizSubject')?.value);if(!subjectId){$('quizFeedback').textContent='Add a subject before starting a quiz.';return;}
 quizBusy=true;$('newQuiz').disabled=true;$('newQuiz').textContent='Generating…';$('question').textContent='Creating five questions…';$('answers').innerHTML='';$('nextQuestion').disabled=true;$('quizFeedback').textContent='Connecting to Ollama…';
 try{
  const r=await api('/api/quiz/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject_id:subjectId})});const d=await r.json();if(!r.ok)throw Error(d.error||'Quiz generation failed.');
  quizQuestions=Array.isArray(d.questions)?d.questions.slice(0,5):[];if(quizQuestions.length!==5)throw Error('The quiz service did not return five valid questions. Please generate another quiz.');
  quizIndex=0;quizScore=0;$('quizProvider').textContent=`${d.provider} · ${d.subject}`;renderQuestion();
 }catch(e){$('question').textContent=e.message;$('quizFeedback').textContent='Please try again.';$('nextQuestion').disabled=true;}
 finally{quizBusy=false;$('newQuiz').disabled=false;$('newQuiz').textContent='↻ New quiz';}
}
async function nextQuestion(){
 if(!quizQuestions.length)return;if(!answered){$('quizFeedback').textContent='Please select an answer first.';return;}
 if(quizIndex<quizQuestions.length-1){quizIndex++;renderQuestion();return;}
 const sid=Number($('quizSubject').value);
 const r=await api('/api/quiz-result',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject_id:sid,score:quizScore,total:quizQuestions.length})});
 if(!r.ok){$('quizFeedback').textContent='Could not save your result. Please retry.';return;}
 const percent=Math.round(quizScore/quizQuestions.length*100);
 $('quizCounter').textContent='QUIZ COMPLETED';$('question').textContent=`Your score: ${quizScore}/${quizQuestions.length}`;
 $('answers').innerHTML='';$('nextQuestion').disabled=true;$('nextQuestion').textContent='Completed';
 $('quizFeedback').textContent=`${percent}% accuracy · ${percent>=80?'Excellent work!':percent>=60?'Good effort. Keep practicing!':'Review the explanations and try again.'}`;
 quizQuestions=[];await loadDashboard();
}
async function summarizeNotes(){
 const text=$('notesInput').value.trim();if(text.length<30){alert('Please paste at least 30 characters of notes.');return;}
 const out=$('summaryOutput');out.classList.remove('hidden');out.textContent='Creating your summary…';$('summarizeBtn').disabled=true;
 try{const r=await api('/api/summarize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});const d=await r.json();if(!r.ok)throw Error(d.error);out.textContent=d.summary+'\\n\\n— '+d.provider;}
 catch(e){out.textContent=e.message;}finally{$('summarizeBtn').disabled=false;}
}
async function loadTimetable(){
 const r=await api('/api/timetable'),rows=await r.json(),days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
 $('timetableList').innerHTML=days.map(day=>{const entries=rows.filter(x=>x.day===day);return `<div class="tt-day"><b>${day}</b><div>${entries.length?entries.map(x=>`<div class="tt-entry"><span><b>${esc(x.subject)}</b><small>${x.start_time}–${x.end_time}${x.task?' · '+esc(x.task):''}</small></span><button class="tt-delete" data-id="${x.id}" aria-label="Delete entry">×</button></div>`).join(''):'<span class="tt-empty">No study blocks planned</span>'}</div></div>`}).join('');
 document.querySelectorAll('.tt-delete').forEach(btn=>btn.addEventListener('click',async()=>{await api('/api/timetable',{method:'DELETE',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:Number(btn.dataset.id)})});loadTimetable();}));
}
async function loadHistory(){
 const r=await api('/api/quiz-history'),rows=await r.json();
 $('historyList').innerHTML=rows.length?rows.map(x=>`<div class="history-row"><b>${esc(x.subject||'Subject')}</b><span>${x.score}/${x.total} · ${Math.round(x.score/x.total*100)}%</span><small>${esc(x.taken_on)}</small></div>`).join(''):'<p class="muted">No quiz results yet. Complete a quiz to see your history.</p>';
}
async function resetProgress(){
 if(!confirm('Reset your quiz results and study-time statistics? Your account, subjects and timetable will remain.'))return;
 const r=await api('/api/reset-progress',{method:'POST'}),d=await r.json();if(!r.ok){alert(d.error||'Reset failed');return;}
 alert(d.message);await loadDashboard();await loadHistory();
}
async function loadAccount(){
 const r=await api('/api/account'),d=await r.json();
 $('accountDetails').innerHTML=`<p><b>Username:</b> ${esc(d.username)}</p><p><b>Email:</b> ${esc(d.email)}</p><p><b>Account created:</b> ${esc(d.created_at||'')}</p>`;
}
async function logout(){
 try{await fetch('/api/logout',{method:'POST',credentials:'same-origin'});}finally{location.replace('/login');}
}
$('logoutBtn')?.addEventListener('click',logout);$('logoutPageBtn')?.addEventListener('click',logout);
$('addSubjectBtn')?.addEventListener('click',addSubject);
$('newQuiz')?.addEventListener('click',startQuiz);$('nextQuestion')?.addEventListener('click',nextQuestion);
$('summarizeBtn')?.addEventListener('click',summarizeNotes);
$('resetProgressBtn')?.addEventListener('click',resetProgress);
$('quizSubject')?.addEventListener('change',()=>{quizQuestions=[];$('question').textContent='Start a new quiz for this subject.';$('answers').innerHTML='';$('quizCounter').textContent='QUESTION 01 / 05';$('quizFeedback').textContent='Ready when you are.';$('nextQuestion').disabled=true;});
$('timetableForm')?.addEventListener('submit',async e=>{
 e.preventDefault();const payload={day:$('ttDay').value,start_time:$('ttStart').value,end_time:$('ttEnd').value,subject:$('ttSubject').value,task:$('ttTask').value};
 const r=await api('/api/timetable',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}),d=await r.json();if(!r.ok){alert(d.error);return;}$('ttSubject').value='';$('ttTask').value='';await loadTimetable();
});
(async()=>{
 try{
  if(['dashboard','subjects','focus','quiz'].includes(document.body.dataset.page)){await loadSubjects();await loadDashboard();}
  if(document.body.dataset.page==='timetable')await loadTimetable();
  if(document.body.dataset.page==='performance')await loadHistory();
  if(document.body.dataset.page==='account')await loadAccount();
  if(document.body.dataset.page==='quiz')$('nextQuestion').disabled=true;
  setupTimer();
 }catch(e){console.error(e);}
})();
