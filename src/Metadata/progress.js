const meta=data.progress;
const hasSave=()=>current?.game===data.game;
const groupsByKind={Answer:'answers',Cue:'cues',Dialog:'dialogs',Quest:'quests',QuestObjective:'objectives',Etude:'etudes',UnlockableFlag:'flags'};
const words={Male:'мужчина',Female:'женщина',Started:'начато',Playing:'активно',Completed:'завершено',Failed:'провалено',PreCompleted:'закрыто заранее',PreStarted:'предварительный запуск',CompletionInProgress:'завершается',NotStarted:'не начато',Locked:'флаг закрыт',true:'да',false:'нет'};
const valueText=x=>words[x]??x??'нет записи';
function refreshProgress(){
 if(hasSave()&&steps.length){
  if(['Male','Female'].includes(current.gender))$('select').selectedIndex=Number(current.gender==='Female');
  choose('romance');document.body.classList.add('read');
 }else{draw();view(historyIds[pos])}
}
function recorded(id,s=current){
 return s?.[groupsByKind[R[id].kind]]?.[id];
}
function witnessed(id,s=current){
 return ['Answer','Cue','Dialog'].includes(R[id].kind)&&recorded(id,s)===true;
}
function recordProgress(parent,id){
 if(!hasSave())return;
 const r=R[id],v=recorded(id),was=recorded(id,previous);
 const line=(label,cls='')=>el(parent,'span',label,'evidence '+cls);
 if(previous&&v!==was)line('Изменение · '+valueText(was)+' → '+valueText(v));
 if(witnessed(id))line('✓ '+({Answer:'Ответ выбран',Cue:'Реплика показана',Dialog:'Диалог открыт'}[r.kind]),'positive');
 else if(v!=null)line('В сохранении · '+valueText(v));
 else if(['Answer','Cue','Dialog'].includes(r.kind))line(current[groupsByKind[r.kind]]?'В истории не найдено':'История недоступна');
 if(witnessed(id)&&r.logic?.ShowOnce)line('Однократный показ уже состоялся.');
 for(const key of ['ShowConditions','Conditions','SelectConditions','ActivationCondition']){
  const group=r.logic?.[key];
  if(!group?.Conditions?.length)continue;
  const result=StorySave.test(group,current).yes;
  const type={ShowConditions:'Показ',Conditions:'Условия',SelectConditions:'Выбор',ActivationCondition:'Активация'}[key];
  line(type+' сейчас · '+(result===null?'неизвестно':result?'выполнено':'не выполнено')+(group.Conditions.length>1?(group.Operation==='Or'?' (любое)':' (все)'):''));
  for(const c of group.Conditions){
   const {yes,actual}=StorySave.test(c,current);
   const target=Object.values(c).find(x=>typeof x==='string'&&/^(?:Blueprint:|!bp_)[a-f0-9]{32}/i.test(x))?.match(/[a-f0-9]{32}/i)?.[0];
   line((yes===null?'? ':yes?'✓ ':'✗ ')+condition(c)+(actual!=null?' · '+valueText(actual):''),yes===null?'':yes?'positive':'negative');
   if(yes===false&&result===false&&target&&parent===detail){
    const step=steps.findIndex(s=>s.ids.includes(target));
    if(step>=0)button(detail,'Перейти к условию · '+stepTitle(steps[step],step),()=>showStep(step));
    if(R[target])jump(detail,target,say(target)||name(target),'Проверить связанные действия и предыдущие решения');
   }
  }
 }
}
function stepState(i){
 if(!hasSave())return '';
 const ids=steps[i].ids;
 if(ids.some(id=>R[id].kind==='Answer'&&witnessed(id)))return ' · есть выбор';
 if(ids.some(id=>witnessed(id)))return ' · есть сцена';
 if(ids.some(id=>recorded(id)!=null))return ' · есть запись';
 return ' · нет отметок';
}
function branchDetails(parent,pair){
 const {bad,good,step,reason,repair,proof}=pair;
 const block=el(parent,'details',null,'decision');
 el(block,'summary',step);
 el(block,'p',reason);
 for(const id of [bad,good]){
  const b=jump(block,id,say(id),id===bad?'Решение':'Другой ответ в той же развилке');
  recordProgress(b,id);
  const next=(R[id].after||[]).filter(i=>R[i]?.kind==='Cue');
  for(const source of [id,...next]){
   if(source!==id){
    const cue=jump(block,source,say(source)||name(source),'Возможная следующая реплика');
    recordProgress(cue,source);
   }
   for(const [dst,,path,op] of rels(source,'action')){
    const caption=(ops[op]||op||'Действие')+' · '+name(dst);
    const evidence=jump(block,dst,caption,path);
    if(R[dst])recordProgress(evidence,dst);
   }
  }
  b.onclick=()=>{openRecord(id);button($('.history'),'К развилке',()=>{
   openRecord(null);
   const target=[...detail.querySelectorAll('.decision')].find(x=>x.dataset.bad===bad&&x.dataset.good===good);
   if(target){
    if(target.parentElement.tagName==='DETAILS')target.parentElement.open=true;
    target.open=true;target.scrollIntoView()
   }
  },'returnStep')};
 }
 block.dataset.bad=bad;block.dataset.good=good;
 el(block,'small',proof);
 if(hasSave()){
  const result=StorySave.decision(pair,R,current,previous);
  const {now,before}=result;
  const status=romanceStatus(meta,current);
  const candidate=result.candidate&&!['Роман заблокирован','Ветка завершена','Закрыто до начала',
   'Не подходит пол героя','Есть отметка финала'].includes(romanceStatus(meta,previous));
  const stepIndex=steps.findIndex(s=>s.ids.includes(bad)||s.ids.includes(good));
  if(stepIndex>=0)button(block,stepTitle(steps[stepIndex],stepIndex),()=>showStep(stepIndex));
  if(previous&&current.gameId&&current.gameId===previous.gameId){
   for(const key of ['ShowConditions','SelectConditions','Conditions']){
    const group=R[good].logic?.[key];
    if(!group?.Conditions?.length)continue;
    const was=StorySave.test(group,previous).yes,is=StorySave.test(group,current).yes;
    if(was===true&&is===false){
     el(block,'p','У другого ответа перестало выполняться требование. Сравните состояние перед разговором.');
     for(const c of group.Conditions){
      const a=StorySave.test(c,previous),b=StorySave.test(c,current);
      if(a.yes!==b.yes)el(block,'p',condition(c)+' · '+valueText(a.actual??a.yes)+' → '+valueText(b.actual??b.yes));
     }
    }
   }
  }
  if(now==='both')el(block,'p','В истории оба ответа. Порядок и причину определить нельзя.');
  if(now==='good')el(block,'p','В истории есть другой ответ. Это не подтверждает прохождение следующих сцен.');
  if(now==='bad'&&!['Есть отметка финала','Не подходит пол героя'].includes(status)){
   if(status==='Роман активен')el(block,'p','Роман активен. Эта запись не доказывает разрыв.');
   else if(before==='good')el(block,'p','В сравниваемой копии выбран другой ответ. Это две версии решения.');
   else if(candidate)el(block,'p','В первой копии ни один из этих ответов не записан. Проверьте её как точку возврата до разговора.');
   else el(block,'p','Нужна копия до этой сцены. Точный момент отката по истории не установлен.');
   const parents=R[bad].before||[];
   if(parents.some(i=>!R[good].before?.includes(i))){
    const shown=parents.some(i=>R[i]?.kind==='AnswersList'&&R[good].before?.includes(i)&&current.answerLists?.[i]);
    el(block,'p',shown
     ?'Игра показывала общий список ответов. Выбранная реплика встречается и в другом списке. История не подтверждает, где её выбрали и был ли виден второй вариант.'
     :'Выбранный ответ встречается в нескольких списках. Проверьте, что в вашей сцене показаны оба варианта.');
   }
   if(!candidate&&StorySave.availability(R[good],current,good)!==true)
    el(block,'p','Доступность другого ответа не подтверждена. Проверьте требования на копии перед разговором.');
   else if(status!=='Роман активен'){
    el(block,'p','При повторе сначала убедитесь, что другой ответ доступен в самом диалоге.');
    el(block,'p',repair);
   }
  }
 }
 return block;
}
function summaryProgress(){
 if(!hasSave()){
  if(current)el(detail,'p','Загружена другая игра. Выберите сохранение для этого досье.','note');
  return;
 }
 const box=el(detail,'div',null,'reading');
 const status=romanceStatus(meta,current);
 el(box,'h3',status||'История встречи');
 if(previous){
  if(!current.gameId||current.gameId!==previous.gameId)el(box,'p','Связь прохождений не подтверждена. Различия не задают порядок событий.');
  const changes=StorySave.compare(previous,current).filter(x=>R[x.id]||Object.values(meta||{}).includes(x.id));
  const diff=el(box,'details');
  el(diff,'summary','Изменения в досье · '+changes.length);
  for(const x of changes){
   const text=valueText(x.before)+' → '+valueText(x.after);
   if(R[x.id])jump(diff,x.id,say(x.id)||name(x.id),text);
   else el(diff,'p','Счётчик · '+text);
  }
 }
 if(meta?.counter){
  const bounds=[current.flags[meta.min],current.flags[meta.max]];
  const values=s=>[meta.counter,meta.min,meta.max].map(id=>s.flags[id]);
  if(previous&&current.gameId&&current.gameId===previous.gameId&&
     values(previous).every(Number.isInteger)&&values(current).every(Number.isInteger)){
   el(box,'p','Симпатия / минимум / максимум · '+values(previous).join(' / ')+' → '+values(current).join(' / '));
  }else if(bounds.every(Number.isInteger)&&bounds[0]>=0)el(box,'p','Текущие границы симпатии · '+bounds.join('–'));
 }
 if(data.token==='Arueshalae'&&status==='Роман активен'){
  const signs={Wintersun:'Зимнее солнце',Arilab:'Лаборатория Арилу',Beggar:'Нищий',Brothel:'Бордель'};
  const marks=Object.entries(signs).map(([key,title])=>[Object.keys(R).find(i=>R[i].name==='ArueshalaeRomance_'+key),title]);
  const found=marks.filter(([id])=>['Started','Playing','Completed'].includes(current.etudes[id]));
  const details=el(box,'details');
  el(details,'summary','Отметки для лучшего финала · '+found.length+' из 4 (нужны хотя бы две)');
  for(const [id,title] of marks)if(id)jump(details,id,title,valueText(current.etudes[id]));
 }
 if(data.token==='Daeran'){
  for(const [key,title] of [['DaeranTrust_Counter','Доверие'],['DaeranLove_Counter','Близость']]){
   const id=Object.keys(R).find(i=>R[i].name===key);
   if(id)jump(box,id,title,valueText(current.flags[id]));
  }
 }
 const seen=steps.map((s,i)=>s.ids.some(id=>witnessed(id))?i:-1).filter(i=>i>=0);
 const last=seen.at(-1)??-1;
 const link=(i,title)=>button(box,title+' · '+stepTitle(steps[i],i),()=>showStep(i));
 if(last>=0)link(last,'Последний шаг с записью по порядку разбора');
 if(data.token==='Camelia'&&current.chapter>3&&!current.etudes[meta.active]&&!['Не подходит пол героя','Есть отметка финала'].includes(status)){
  el(box,'p','У начала романа нет отметки. Личный разговор требует активной третьей главы. Проверьте сохранение в Дрезене после ритуала до перехода в Бездну.');
  link(2,'Проверить два варианта разговора');
 }
 const closed=meta&&['Роман заблокирован','Ветка завершена','Закрыто до начала'].includes(status);
 const pairs=data.decisions||[];
 const stops=closed?Object.keys(current.answers||{}).filter(id=>R[id]?.links?.some(([dst,rel,path,op])=>
  rel==='action' && /\.OnSelect\.Actions\[\d+\]\.[^.]+$/.test(path) &&
  ((op==='CompleteEtude'&&[meta.start,meta.active].includes(dst))||(op==='RomanceLock'&&dst===meta.counterId)))):[];
 if(meta&&previous&&current.gameId&&current.gameId===previous.gameId){
  const old=romanceStatus(meta,previous);
  if(old!==status)el(box,'p','Состояние маршрута · '+old+' → '+status);
 }
 if(!current.answers)el(box,'p','История ответов недоступна. Для проверки нужна копия с историей диалогов.');
 if(stops.length){
  const locked=meta.counter&&current.flags[meta.counter]<0;
  el(box,'h3',locked?'Выбранные ответы с прямой блокировкой':'Выбранные ответы с прямым действием завершения');
  if(locked){
   el(box,'p','Счётчик заблокирован. Обычный прирост симпатии его не восстановит. Проверьте копию перед выбором.');
   if(previous?.gameId&&previous.gameId===current.gameId&&previous.flags[meta.counter]>=0){
    el(box,'p','В сравниваемой копии счётчик ещё не был заблокирован.');
   }
  }else el(box,'p','Завершение этапа само по себе не доказывает разрыв.');
  if(stops.length>1)el(box,'p','В истории несколько таких ответов. Порядок по этой копии установить нельзя.');
  for(const id of stops){
   jump(box,id,say(id),'Открыть ответ и его последствия');
   const linked=pairs.find(p=>p.bad===id);
   if(linked)button(box,'К развилке · '+linked.step,()=>{
    const target=box.querySelector('.decision[data-bad="'+id+'"]');
    if(target){target.open=true;target.scrollIntoView()}
   });
   const step=steps.findIndex(x=>x.ids.includes(id));
   const fix=steps[step]?.alternatives?.[id];
   if(fix&&!current.answers[fix]&&StorySave.availability(R[fix],current,fix)===true){
    el(box,'p','Чтобы изменить выбор, загрузите сохранение до этого разговора.');
    jump(box,fix,say(fix),'Проверенный вариант продолжения при повторе сцены');
   }
   if(step>=0)link(step,'Разобрать развилку');
  }
 }else if(status==='Закрыто до начала'){
  el(box,'p','Игра закрыла этап до его запуска. Сравните более раннюю копию и проверьте условия первого разговора.');
  link(0,'Проверить начало');
 }else if(closed){
  el(box,'p','Причина завершения по истории ответов не установлена. Сравните с более ранней копией до изменения состояния. Само завершение не доказывает разрыв.');
 }else if(status==='Не подходит пол героя'){
  el(box,'p','Для этой ветки в базовой игре нужен '+(meta.gender==='Male'?'герой-мужчина':'персонаж-женщина')+'. Переключатель формы обращения меняет только текст.');
 }else if(last+1<steps.length && status!=='Есть отметка финала'){
  link(last+1,'Проверить дальше');
  el(box,'p',steps[last+1].text);
 }
 for(const pair of pairs){
  const result=StorySave.decision(pair,R,current,previous);
  const lost=previous?.gameId&&previous.gameId===current.gameId&&
    StorySave.availability(R[pair.good],previous,pair.good)===true&&StorySave.availability(R[pair.good],current,pair.good)===false;
  if(result.now==='bad'||result.now==='both'||result.before==='bad'||lost){
   const block=branchDetails(box,pair);
   block.open=result.now==='bad'&&closed;
  }
 }
 const gaps=steps.map((s,i)=>(i<last || (data.game==='WOTR' && Number(s.title.match(/^Глава (\d+)/)?.[1])<current.chapter))&&!seen.includes(i)&&s.ids.some(id=>['Answer','Cue','Dialog'].includes(R[id].kind))?i:-1).filter(i=>i>=0);
 if(gaps.length && !closed && !['Не подходит пол героя','Есть отметка финала'].includes(status)){
  el(box,'p','Возможные пропуски. Если глава уже закончилась, проверьте копию до перехода в следующую главу. У шага могут быть альтернативы.');
  for(const i of gaps)link(i,'Нет в истории');
 }
 el(box,'small','Сверены только записи разбора. Отсутствие отметки не доказывает пропуск. Условия рассчитаны на момент сохранения. Моды, локальные проверки сцены и доступность всей цепочки не учитываются.');
}
