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
function summaryProgress(){
 if(!hasSave()){
  if(current)el(detail,'p','Загружена другая игра. Выберите сохранение для этого досье.','note');
  return;
 }
 const box=el(detail,'div',null,'reading');
 const status=romanceStatus(meta,current);
 el(box,'h3',status||'История встречи');
 if(previous){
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
  if(bounds.every(Number.isInteger)&&bounds[0]>=0)el(box,'p','Текущие границы симпатии · '+bounds.join('–'));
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
 if(data.token==='Camelia'&&current.chapter>3&&!current.etudes[meta.active]&&status!=='Не подходит пол героя'){
  el(box,'p','У начала романа нет отметки. Личный разговор требует активной третьей главы. Проверьте сохранение в Дрезене после ритуала до перехода в Бездну.');
  link(2,'Проверить два варианта разговора');
 }
 const closed=meta&&['Роман заблокирован','Ветка завершена','Закрыто до начала'].includes(status);
 const stops=closed?Object.keys(current.answers||{}).filter(id=>R[id]?.links?.some(([dst,rel,path,op])=>
  rel==='action' && /\.OnSelect\.Actions\[\d+\]\.[^.]+$/.test(path) &&
  ((op==='CompleteEtude'&&[meta.start,meta.active].includes(dst))||(op==='RomanceLock'&&dst===meta.counterId)))):[];
 if(stops.length){
  for(const id of stops){
   jump(box,id,say(id),'Выбранный ответ завершает ветку');
   const step=steps.findIndex(x=>x.ids.includes(id));
   el(box,'p','Чтобы изменить выбор, загрузите сохранение до этого разговора.');
   if(step<0 || !steps[step].alternatives?.[id]){
    const siblings=new Set((R[id].before||[]).flatMap(i=>R[i]?.after||[]));
    const alternatives=[...siblings].filter(x=>x!==id&&R[x]?.kind==='Answer'&&say(x)&&
     !rels(x,'action').some(([dst,,,op])=>[meta.start,meta.active,meta.counterId].includes(dst)&&['CompleteEtude','RomanceLock'].includes(op)));
    if(alternatives.length){
     const list=el(box,'details');el(list,'summary','Другие ответы в этой развилке. Проверьте их последствия');
     for(const x of alternatives)jump(list,x,say(x),checks(R[x]));
    }
   }
   if(step>=0){
    const fix=steps[step].alternatives?.[id];
    if(fix)jump(box,fix,say(fix),'Выберите этот ответ для продолжения');
    link(step,'Разобрать развилку');
   }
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
 const gaps=steps.map((s,i)=>(i<last || (data.game==='WOTR' && Number(s.title.match(/^Глава (\d+)/)?.[1])<current.chapter))&&!seen.includes(i)&&s.ids.some(id=>['Answer','Cue','Dialog'].includes(R[id].kind))?i:-1).filter(i=>i>=0);
 if(gaps.length && status!=='Не подходит пол героя'){
  el(box,'p','Возможные пропуски. Если глава уже закончилась, проверьте копию до перехода в следующую главу. У шага могут быть альтернативы.');
  for(const i of gaps)link(i,'Нет в истории');
 }
 el(box,'small','Сверены только записи разбора. Отсутствие отметки не доказывает пропуск. Условия рассчитаны на момент сохранения. Моды, локальные проверки сцены и доступность всей цепочки не учитываются.');
}
