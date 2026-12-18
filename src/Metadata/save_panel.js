// One tab, no server. Keep only the story snapshot, never the original archive.
const panel=document.querySelector('#savePanel'), message=panel.querySelector('output');
const pick=panel.querySelector('input'), clearSave=panel.querySelector('button');
const saveKey='pfkit.story.2';
let current=null, previous=null, requestId=0;
function restoreSave(){
 current=previous=null;
 try{[current,previous]=JSON.parse(sessionStorage.getItem(saveKey)||'[null,null]')}catch{}
}
function drawSave(){
 const s=current;
 message.textContent=s ? [s.game,'глава '+s.chapter,{Female:'героиня',Male:'герой'}[s.gender],s.label||s.hash.slice(0,8),
  previous?'сравнение с '+(previous.label||previous.hash.slice(0,8)):''].filter(Boolean).join(' · ') : 'Один .zks или две копии для сравнения. Вторая считается текущей. Данные остаются в этой вкладке.';
 clearSave.hidden=!s;panel.querySelector('#reverse').hidden=!previous;
}
function commitSave(a,b){
 current=a;previous=b;
 drawSave();
 try{
  sessionStorage.removeItem(saveKey);
  if(a)sessionStorage.setItem(saveKey,JSON.stringify([a,b]));

 }catch{message.textContent+=' · Браузер не сохраняет выбор при переходе на другую страницу.'}
 refreshProgress();
}
panel.querySelector('#reverse').onclick=()=>{requestId++;pick.disabled=false;commitSave(previous,current)};
clearSave.onclick=()=>{requestId++;pick.disabled=false;commitSave(null,null)};
pick.onchange=async()=>{
 const files=[...pick.files];pick.value='';
 if(!files.length)return;
 const id=++requestId;
 pick.disabled=true;message.textContent='Читаю копию…';
 try{
  if(files.length>2)throw new Error('Выберите один или два файла.');
  const states=[];
  for(const file of files)states.push(await StorySave.read(file,typeof data==='undefined'?null:data.game));
  if(states.length===2)StorySave.compare(...states);
  if(id===requestId)commitSave(states.at(-1),states.length===2?states[0]:null);
 }catch(e){
  if(id===requestId){
   commitSave(null,null);
   message.textContent='Не удалось прочитать сохранение. '+e.message;
  }
 }finally{if(id===requestId)pick.disabled=false}
};
window.addEventListener('pageshow',e=>{if(e.persisted){restoreSave();drawSave();refreshProgress()}});
restoreSave();drawSave();
function romanceStatus(meta,s){
 if(!s||!meta)return '';
 const {counter,active,start,final,gender,pre}=meta;
 if(counter && s.flags[counter]<0)return 'Роман заблокирован';
 if(meta?.fail && ['Playing','Started'].includes(s.etudes[meta.fail]))return 'Роман заблокирован';
 if(final?.some(id=>['Playing','Started','Completed'].includes(s.etudes[id])))return 'Есть отметка финала';
 const stage=s.etudes[active];
 if(stage==='Playing')return 'Роман активен';
 if(stage==='Started'||stage==='PreStarted')return 'Ветка начата';
 if(stage==='CompletionInProgress')return 'Ветка завершается';

 if(gender && ['Male','Female'].includes(s.gender) && s.gender!==gender)return 'Не подходит пол героя';
 if(stage==='PreCompleted'||s.etudes[start]==='PreCompleted')return 'Закрыто до начала';
 if(stage==='Completed'||s.etudes[start]==='Completed')return 'Ветка завершена';
 if(counter && counter in s.flags)return 'Симпатия · '+s.flags[counter];
 if(['Started','Playing'].includes(s.etudes[pre]))return 'Предварительный этап';
 return 'Начало не подтверждено';
}
