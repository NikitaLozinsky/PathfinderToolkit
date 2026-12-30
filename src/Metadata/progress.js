const meta=data.progress;
const hasSave=()=>current?.game===data.game;
const groupsByKind={Answer:'answers',AnswersList:'answerLists',Cue:'cues',Dialog:'dialogs',Quest:'quests',QuestObjective:'objectives',Etude:'etudes',UnlockableFlag:'flags'};
function valueText(x){
 const words={Male:ui('мужчина',"male"),Female:ui('женщина',"female"),Started:ui('начато',"started"),Playing:ui('активно',"active"),Completed:ui('завершено',"completed"),Failed:ui('провалено',"failed"),PreCompleted:ui('закрыто заранее',"closed early"),PreStarted:ui('предварительный запуск',"preliminary start"),CompletionInProgress:ui('завершается',"completing"),NotStarted:ui('не начато',"not started"),Locked:ui('флаг закрыт',"flag locked"),true:ui('да',"yes"),false:ui('нет',"no")};
 return words[x]??x??ui('нет записи',"no record");
}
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
 if(previous&&v!==was)line(ui('Изменение · ',"Change · ")+valueText(was)+' → '+valueText(v));
 if(r.kind==='AnswersList'&&v)line(ui('✓ Список показан',"✓ List shown"),'positive');
 else if(witnessed(id))line('✓ '+({Answer:ui('Ответ выбран',"Answer selected"),Cue:ui('Реплика показана',"Cue shown"),Dialog:ui('Диалог открыт',"Dialogue opened")}[r.kind]),'positive');
 else if(v!=null)line(ui('В сохранении · ',"In save · ")+valueText(v));
 else if(['Answer','Cue','Dialog'].includes(r.kind))line(current[groupsByKind[r.kind]]?ui('В истории не найдено',"Not found in history"):ui('История недоступна',"History unavailable"));
 if(witnessed(id)&&r.logic?.ShowOnce)line(ui('Однократный показ уже состоялся.',"One-time cue has already been shown."));
 for(const key of ['ShowConditions','Conditions','SelectConditions','ActivationCondition']){
  const group=r.logic?.[key];
  if(!group?.Conditions?.length)continue;
  const result=StorySave.test(group,current).yes;
  const type={ShowConditions:ui('Показ',"Display"),Conditions:ui('Условия',"Conditions"),SelectConditions:ui('Выбор',"Choice"),ActivationCondition:ui('Активация',"Activation")}[key];
  line(type+ui(' сейчас · '," now · ")+(result===null?ui('неизвестно',"unknown"):result?ui('выполнено',"met"):ui('не выполнено',"not met"))+(group.Conditions.length>1?(group.Operation==='Or'?ui(' (любое)'," (any)"):ui(' (все)'," (all)")):''));
  for(const c of group.Conditions){
   const {yes,actual}=StorySave.test(c,current);
   const target=Object.values(c).find(x=>typeof x==='string'&&/^(?:Blueprint:|!bp_)[a-f0-9]{32}/i.test(x))?.match(/[a-f0-9]{32}/i)?.[0];
   line((yes===null?'? ':yes?'✓ ':'✗ ')+condition(c)+(actual!=null?' · '+valueText(actual):''),yes===null?'':yes?'positive':'negative');
   if(yes===false&&result===false&&target&&parent===detail){
    const step=steps.findIndex(s=>s.ids.includes(target));
    if(step>=0)button(detail,ui('Перейти к условию · ',"Go to condition · ")+stepTitle(steps[step],step),()=>showStep(step));
    if(R[target])jump(detail,target,say(target)||name(target),ui('Проверить связанные действия и предыдущие решения',"Check related actions and prior decisions"));
   }
  }
 }
}
function stepState(i){
 if(!hasSave())return '';
 const ids=steps[i].ids;
 if(ids.some(id=>R[id].kind==='Answer'&&witnessed(id)))return ui(' · есть выбор'," · choice recorded");
 if(ids.some(id=>witnessed(id)))return ui(' · есть сцена'," · scene recorded");
 if(ids.some(id=>recorded(id)!=null))return ui(' · есть запись'," · entry recorded");
 return ui(' · нет отметок'," · no markers");
}
function branchDetails(parent,pair){
 const {bad,good,step,reason,repair,proof}=pair;
 const block=el(parent,'details',null,'decision');
 el(block,'summary',step);
 el(block,'p',reason);
 const inGuide=parent.classList.contains('branches');
 function branchLink(id,title){
  const item=jump(block,id,say(id)||name(id),title+' · '+id);
  recordProgress(item,id);
  item.onclick=()=>{openRecord(id);button($('.history'),ui('К развилке',"Go to decision"),()=>{
   openRecord(null);
   const target=detail.querySelector((inGuide?'.branches':'.reading')+' .decision[data-bad="'+bad+'"][data-good="'+good+'"]');
   if(target){
    if(target.parentElement.tagName==='DETAILS')target.parentElement.open=true;
    target.open=true;target.scrollIntoView()
   }
  },'returnStep')};
 }
 const common=R[bad].before.filter(i=>R[good].before.includes(i)&&['AnswersList','Cue','BookPage'].includes(R[i]?.kind));
 for(const id of common)branchLink(id,ui('Общая развилка',"Shared decision point"));
 for(const id of [bad,good]){
  branchLink(id,id===bad?ui('Решение',"Decision"):ui('Другой ответ в той же развилке',"Another answer at this decision point"));
  const next=(R[id].after||[]).filter(i=>R[i]?.kind==='Cue');
  for(const source of [id,...next]){
   if(source!==id)branchLink(source,ui('Возможная следующая реплика',"Possible next cue"));
   for(const [dst,,path,op] of rels(source,'action')){
    const caption=(ops[op]||op||ui('Действие',"Action"))+' · '+name(dst);
    const evidence=jump(block,dst,caption,path);
    if(R[dst])recordProgress(evidence,dst);
   }
  }
 }
 block.dataset.bad=bad;block.dataset.good=good;
 el(block,'small',proof);
 if(hasSave()&&!StorySave.campaignStatus(meta,current)){
  const result=StorySave.decision(pair,R,current,previous,meta);
  const {now,before}=result;
  const status=romanceStatus(meta,current);
  const candidate=result.candidate;
  const stepIndex=steps.findIndex(s=>s.ids.includes(bad)||s.ids.includes(good));
  if(stepIndex>=0)button(block,stepTitle(steps[stepIndex],stepIndex),()=>showStep(stepIndex));
  if(previous&&current.gameId&&current.gameId===previous.gameId&&current.campaign===previous.campaign){
   for(const key of ['ShowConditions','SelectConditions','Conditions']){
    const group=R[good].logic?.[key];
    if(!group?.Conditions?.length)continue;
    const was=StorySave.test(group,previous).yes,is=StorySave.test(group,current).yes;
    if(was===true&&is===false){
     el(block,'p',ui('У другого ответа перестало выполняться требование. Сравните состояние перед разговором.',"The other answer's requirement is no longer met. Compare the state before the conversation."));
     for(const c of group.Conditions){
      const a=StorySave.test(c,previous),b=StorySave.test(c,current);
      if(a.yes!==b.yes)el(block,'p',condition(c)+' · '+valueText(a.actual??a.yes)+' → '+valueText(b.actual??b.yes));
     }
    }
   }
  }
  if(now==='both')el(block,'p',ui('В истории оба ответа. Порядок и причину определить нельзя.',"Both answers are in the history. Order and cause cannot be determined."));
  if(now==='good')el(block,'p',ui('В истории есть другой ответ. Это не подтверждает прохождение следующих сцен.',"Another answer is in the history. This does not confirm completion of subsequent scenes."));
  if(now==='bad'&&pair.optional)el(block,'p',repair);
  else if(now==='bad'&&!StorySave.confirmedReply(pair,R,current)){
   el(block,'p',pair.warningCue&&current.cues?.[pair.warningCue]
    ?ui('Зафиксирована первая настойчивость. Эта реплика оставляет возможность продолжить роман.',"First persistence recorded. This cue still leaves the romance open to continue.")
    :ui('Связь ответа с завершающей репликой не подтверждена. По одному ответу нельзя установить разрыв.',"The answer's link to the ending cue is unconfirmed. A single answer cannot prove a breakup."));
  }
  else if(now==='bad'&&![ui('Есть отметка финала',"Ending marker present"),ui('Не подходит пол героя',"Hero’s gender does not match")].includes(status)){
   if(status===ui('Роман активен',"Romance active"))el(block,'p',ui('Роман активен. Эта запись не доказывает разрыв.',"Romance is active. This entry does not prove a breakup."));
   else if(before==='good')el(block,'p',ui('В сравниваемой копии выбран другой ответ. Это две версии решения.',"Another answer was selected in the compared save. These are two versions of the decision."));
   else if(candidate)el(block,'p',ui('Возможная точка возврата за ',"Possible rollback point ")+result.gap+ui(' до текущей копии. Родство ветвей не подтверждено. '," before the current save. Branch lineage is unconfirmed. ")+result.scene);
   else if(previous)el(block,'p',ui('Копия не выбрана. ',"No save selected. ")+saveText(result.reason)+'.');
   else el(block,'p',ui('Нужна копия до этой сцены. Точный момент отката по истории не установлен.',"A save before this scene is needed. The exact rollback point could not be determined from history."));
   const parents=R[bad].before||[];
   if(parents.some(i=>!R[good].before?.includes(i))){
    const shown=parents.some(i=>R[i]?.kind==='AnswersList'&&R[good].before?.includes(i)&&current.answerLists?.[i]);
    el(block,'p',shown
     ?ui('Игра показывала общий список ответов. Выбранная реплика встречается и в другом списке. История не подтверждает, где её выбрали и был ли виден второй вариант.',"The game displayed a shared answer list. The selected line also appears in another list. History does not confirm where it was chosen or whether the second option was visible.")
     :ui('Выбранный ответ встречается в нескольких списках. Проверьте, что в вашей сцене показаны оба варианта.',"The selected answer appears in multiple lists. Verify that both options are shown in your scene."));
   }
   if(!candidate&&[...common,good,pair.entry].filter(Boolean).some(id=>StorySave.availability(R[id],current,id)!==true))
    el(block,'p',ui('Доступность другого ответа не подтверждена. Проверьте требования на копии перед разговором.',"Availability of the other answer is unconfirmed. Check requirements on a save from before the conversation."));
   else if(status!==ui('Роман активен',"Romance active")){
    el(block,'p',ui('При повторе сначала убедитесь, что другой ответ доступен в самом диалоге.',"When replaying, first verify that the other answer is available in the dialogue itself."));
    el(block,'p',repair);
   }
  }
 }
 return block;
}
window.addEventListener('focus',()=>{
 for(const group of document.querySelectorAll('.rollback'))group.recheck?.();
});
function rollbackSearch(box,pair){
 const group=el(box,'details',null,'rollback');
 el(group,'summary',ui('Найти копию до выбора · ',"Find a save before the choice · ")+stepName(pair.step));
 el(group,'p',ui('Выберите сохранения для поиска. Сравнение ведётся с текущей копией по игровому времени.',"Select saves to search. Comparison is made against the current save by in-game time."));
 const files=el(group,'input'),result=el(group,'div');
 files.type='file';files.multiple=true;files.accept='.zks';
 files.setAttribute('aria-label',ui('Копии до выбора',"Saves before choice"));
 result.setAttribute('aria-live','polite');
 let rows=[],generation=0;
 group.recheck=async()=>{
  const id=generation;
  for(const row of rows){
   if(!row.probe)continue;
   try{await row.probe.arrayBuffer()}
   catch{
    if(id!==generation||!group.isConnected)return;
    rows=rows.filter(r=>r!==row);
    render();
    el(result,'p',ui('Исключена удалённая или изменённая копия · ',"Excluded deleted or modified save · ")+row.label);
   }
  }
 };
 function render(){
  result.replaceChildren();
  const {nearest,candidates,excluded}=StorySave.rank(rows);
  if(nearest.length){
   el(result,'p',ui('Ближайшие по времени · ',"Closest in time · ")+nearest.map(r=>r.label).join(', ')+ui(' · до текущей копии '," · before current save ")+saveText(nearest[0].gap));
   el(result,'small',ui('Это кандидаты для проверки. Родство ветвей и возможность повторить сцену не подтверждены.',"These are candidates to check. Branch lineage and scene replayability are unconfirmed."));
  }else if(rows.length)el(result,'p',ui('Подходящих копий нет.',"No matching saves found."));
  for(const row of [...candidates,...excluded]){
   const item=el(result,'div');
   el(item,'p',[row.label,row.gameTime,saveText(row.reason),saveText(row.gap),saveText(row.scene)].filter(Boolean).join(' · '));
   button(item,ui('Убрать',"Remove"),()=>{rows=rows.filter(r=>r!==row);render()});
  }
 }
 files.onchange=async()=>{
  const selected=Array.from(files.files),id=++generation;
  files.value='';rows=[];
  result.textContent=ui('Читаю копии…',"Reading saves…");
  for(const file of selected){
   let row;
   try{
    const s=await StorySave.read(file);
    row={hash:s.hash,label:s.label,gameTime:s.gameTime,probe:file.slice(0,1),...StorySave.decision(pair,R,current,s,meta)};
   }catch(e){row={label:file.name,reason:e.message}}
   if(id!==generation||!group.isConnected)return;
   if(!row.hash||!rows.some(x=>x.hash===row.hash))rows.push(row);
  }
  render();
 };
}
function summaryProgress(){
 if(!hasSave()){
  if(current)el(detail,'p',ui('Загружена другая игра. Выберите сохранение для этого досье.',"A different game is loaded. Select a save for this dossier."),'note');
  return;
 }
 const box=el(detail,'div',null,'reading');
 const status=romanceStatus(meta,current);
 el(box,'h3',status||ui('История встречи',"Encounter history"));
 if(StorySave.campaignStatus(meta,current)){
  el(box,'p',meta.campaign==='Varnhold'
   ?ui('Роман ведёт генерал в отдельной кампании Варна. Для проверки решений загрузите её ручную копию. В основную игру переносятся исход и значение симпатии. Границы и история разговоров остаются в дополнении. Отметка обработки импорта сама по себе не подтверждает перенос.',"The romance is pursued by the General in the separate Varnhold's Lot campaign. To verify choices, load a manual save from it. The outcome and affection value carry over to the main game; limits and dialogue history remain in the expansion. The import-processed marker alone does not confirm carryover.")
   :ui('Для проверки этого маршрута выберите сохранение основной кампании Kingmaker.',"To inspect this route, select a Kingmaker main campaign save."));
  return;
 }
 if(previous){
  if(!current.gameId||current.gameId!==previous.gameId)el(box,'p',ui('Связь прохождений не подтверждена. Различия не задают порядок событий.',"Playthrough link is unconfirmed. Differences do not establish event order."));
  const changes=StorySave.compare(previous,current).filter(x=>R[x.id]||Object.values(meta||{}).includes(x.id));
  const diff=el(box,'details');
  el(diff,'summary',ui('Изменения в досье · ',"Dossier changes · ")+changes.length);
  for(const x of changes){
   const text=valueText(x.before)+' → '+valueText(x.after);
   if(R[x.id])jump(diff,x.id,say(x.id)||name(x.id),text);
   else el(diff,'p',ui('Счётчик · ',"Counter · ")+text);
  }
 }
 if(meta?.counter){
  const bounds=[current.flags[meta.min],current.flags[meta.max]];
  const values=s=>[meta.counter,meta.min,meta.max].map(id=>s.flags[id]);
  if(previous&&current.gameId&&current.gameId===previous.gameId&&
     values(previous).every(Number.isInteger)&&values(current).every(Number.isInteger)){
   el(box,'p',ui('Симпатия / минимум / максимум · ',"Affection / min / max · ")+values(previous).join(' / ')+' → '+values(current).join(' / '));
  }else if(bounds.every(Number.isInteger)&&bounds[0]>=0)el(box,'p',ui('Текущие границы симпатии · ',"Current affection limits · ")+bounds.join('–'));
 }
 const index=new Map(Object.entries(R).map(([id,n])=>[n.name,id]));
 for(const id of meta?.final||[]){
  if(R[id]&&['Started','Playing','Completed'].includes(current.etudes[id]))
   jump(box,id,ui('Отметка финала · ',"Ending marker · ")+name(id),valueText(current.etudes[id]));
 }
 if(meta?.counter){
  const outcomes={ValerieRomance_WeddingPlanned:ui('Запланирована свадьба с Валери',"Wedding with Valerie planned"),
   ValerieRomance_NOweddingPlanned:ui('Выбран путь без свадьбы',"Non-wedding path chosen"),TristianRomance_WeddingPlanned:ui('Запланирована свадьба с Тристианом',"Wedding with Tristian planned"),
   OctaviaRomance_WeddingPlanned:ui('Запланирована свадьба с Октавией',"Wedding with Octavia planned"),RegongarRomance_WeddingPlanned:ui('Запланирована свадьба с Регонгаром',"Wedding with Regongar planned"),
   OctaviaRegongarRomance_WeddingPlanned:ui('Запланирована свадьба втроём',"Three-way wedding planned"),NyrissaAbsorbedBriar:ui('Нирисса приняла Тёрн',"Nyrissa accepted the Briar")};
  for(const [key,title] of Object.entries(outcomes)){
   const id=index.get(key);
   if(id&&id in current.flags&&steps.some(s=>s.ids.includes(id)))jump(box,id,title,ui('Отметка в сохранении',"Save marker"));
  }
  if(data.token==='Kanerah'&&index.get('KanerahAfterLoveNoDialog') in current.flags)
   el(box,'p',ui('Разговор временно закрыт после встречи. Выйдите из дома на площадь, вернитесь и поднимитесь по лестнице.',"Dialogue is temporarily closed after the encounter. Leave the house to the square, return, and go up the stairs."));
  if(['Octavia','Regongar'].includes(data.token)){
   const other=index.get((data.token==='Octavia'?'Regongar':'Octavia')+'RomanceCounterValue');
   if(other)jump(box,other,ui('Симпатия второго участника · ',"Second participant's affection · ")+valueText(current.flags[other]),name(other));
  }
 }
 if(meta?.warning&&current.etudes[meta.warning]==='Playing'&&![ui('Есть отметка финала',"Ending marker present"),ui('Ветка завершена',"Route completed")].includes(status)){
  jump(box,meta.warning,ui('Предупреждение Арушалай · отношения ещё можно сохранить',"Arueshalae warning · relationship can still be saved"),
   ui('Не предлагайте близость в палатке, в темнице или перед сном в Нексусе. Повторная настойчивость завершит роман.',"Do not suggest intimacy in the tent, in the dungeon, or before sleep in the Nexus. Pressing again will end the romance."));
 }
 if(data.token==='Arueshalae'&&status===ui('Роман активен',"Romance active")){
  const signs={Wintersun:ui('Зимнее солнце',"Wintersun"),Arilab:ui('Лаборатория Арилу',"Areelu’s Laboratory"),Beggar:ui('Нищий',"Beggar"),Brothel:ui('Бордель',"Brothel")};
  const marks=Object.entries(signs).map(([key,title])=>[index.get('ArueshalaeRomance_'+key),title]);
  const found=marks.filter(([id])=>current.etudes[id]==='Playing');
  const details=el(box,'details');
  el(details,'summary',ui('Активные отметки для лучшего финала · ',"Active markers for best ending · ")+found.length+ui(' из 4 (нужны хотя бы две)'," of 4 (at least two needed)"));
  for(const [id,title] of marks)if(id)jump(details,id,title,valueText(current.etudes[id]));
 }
 if(data.token==='Daeran'){
  for(const [key,title] of [['DaeranTrust_Counter',ui('Доверие',"Trust")],['DaeranLove_Counter',ui('Близость',"Intimacy")]]){
   const id=index.get(key);
   if(id)jump(box,id,title,valueText(current.flags[id]));
  }
 }
 const checksByRoute={
  Wenduag:['WenduagRomance_WenduRomTrueFlag1','WenduagRomance_WenduRomTrueFlag2','WenduagRomance_WenduRomTrueFlag3'],
  Lann:['LannRomance_LannTrue3','LannRomance_LannOK1','LannRomance_LannOK2'],
  Camelia:['CamelliaRomance_CamRomGood5'],
  SosielVaenic:['SosielConfidence_Flower','SosielConfidence_Cards','SosielConfidence_Verse','SosielConfidence_Confess','SosielRomanceEndingCounter','Tenshi_Akuma'],
  Ulbrig:['GrifNest_dialogue'],Nyrissa:['CurseResearch','NyrissaAbsorbedBriar'],Kanerah:['KanerahRomanceTurningPointResult']
 };
 const ids=(checksByRoute[data.token]||[]).map(key=>index.get(key)).filter(Boolean);
 if(ids.length){
  const checks=el(box,'details');
  el(checks,'summary',ui('Условия поздней сцены · ',"Late-scene conditions · ")+ids.length);
  for(const id of ids)jump(checks,id,name(id),valueText(recorded(id)));
  if(['Wenduag','Lann','Camelia'].includes(data.token))
   el(checks,'p',ui('К моменту сцены должны быть активны все перечисленные этюды. Окончание этапа позднее само по себе не доказывает ошибку.',"All listed etudes must be active by the time of the scene. The stage ending later does not by itself prove an error."));
  if(data.token==='SosielVaenic')
   el(checks,'p',ui('У портрета игра считает начатые отметки. Проверьте итоговый счётчик после первой реплики. Особый путь Tenshi_Akuma рассматривается отдельно.',"By the portrait, the game counts started markers. Check the resulting counter after the first cue. The special Tenshi_Akuma path is handled separately."));
 }
 const seen=steps.map((s,i)=>s.ids.some(id=>witnessed(id))?i:-1).filter(i=>i>=0);
 const last=seen.at(-1)??-1;
 const link=(i,title)=>button(box,title+' · '+stepTitle(steps[i],i),()=>showStep(i));
 if(last>=0)link(last,ui('Последний шаг с записью по порядку разбора',"Last recorded step in breakdown order"));
 if(data.token==='Camelia'&&current.chapter>3&&!current.etudes[meta.active]&&[ui('Начало не подтверждено',"Start unconfirmed"),ui('Предварительный этап',"Preliminary stage")].includes(status)){
  el(box,'p',ui('У начала романа нет отметки. Личный разговор требует активной третьей главы. Проверьте сохранение в Дрезене после ритуала до перехода в Бездну.',"Romance start has no marker. The personal conversation requires an active Chapter 3. Check a save in Drezen after the ritual and before entering the Abyss."));
  link(2,ui('Проверить два варианта разговора',"Compare two conversation options"));
 }
 const closed=meta&&[ui('Роман заблокирован',"Romance blocked"),ui('Ветка завершена',"Route completed"),ui('Закрыто до начала',"Closed before starting")].includes(status);
 const pairs=data.decisions||[];
 for(const pair of StorySave.branches(data)){
  if(!pair.optional&&closed&&current.answers?.[pair.bad]&&!current.answers[pair.good]&&
     StorySave.confirmedReply(pair,R,current))rollbackSearch(box,pair);
 }
 const witnessedStops=closed?StorySave.closures(R,meta,current):[];
 const stops=[...new Set(witnessedStops.map(x=>x.answer||x.id))];
 if(meta&&previous&&current.gameId&&current.gameId===previous.gameId){
  const old=romanceStatus(meta,previous);
  if(old!==status)el(box,'p',ui('Состояние маршрута · ',"Route state · ")+old+' → '+status);
 }
 if(!current.answers)el(box,'p',ui('История ответов недоступна. Для проверки нужна копия с историей диалогов.',"Answer history is unavailable. Checking requires a save with dialogue history."));
 if(stops.length){
  const locked=meta.counter&&current.flags[meta.counter]<0;
  el(box,'h3',locked?ui('Решения с прямой блокировкой',"Decisions with direct blocking"):ui('Решения с прямым действием завершения',"Decisions with a direct completion action"));
  if(locked){
   el(box,'p',ui('Счётчик заблокирован. Обычный прирост симпатии его не восстановит. Проверьте копию перед выбором.',"Counter is locked. Normal affection gains will not restore it. Check a save from before the choice."));
   if(previous?.gameId&&previous.gameId===current.gameId&&previous.flags[meta.counter]>=0){
    el(box,'p',ui('В сравниваемой копии счётчик ещё не был заблокирован.',"In the compared save, the counter was not yet locked."));
   }
  }else el(box,'p',ui('Завершение этапа само по себе не доказывает разрыв.',"Stage completion alone does not prove a breakup."));
  if(stops.length>1)el(box,'p',ui('В истории несколько таких ответов. Порядок по этой копии установить нельзя.',"Multiple matching answers exist in history. Order cannot be determined from this save."));
  for(const id of stops){
   jump(box,id,say(id)||name(id),R[id].kind==='Answer'?ui('Открыть ответ и его последствия',"Open answer and its outcomes"):ui('Открыть реплику',"Open cue"));
   for(const hit of witnessedStops.filter(x=>(x.answer||x.id)===id)){
    const when={OnShow:ui('При показе реплики',"When the cue appears"),OnSelect:ui('При выборе ответа',"When the answer is selected"),OnStop:ui('При выходе из реплики',"When the cue ends")}[hit.when];
    const effect=when+' · '+name(hit.dst);
    if(hit.id===id)el(box,'small',effect);
    else jump(box,hit.id,say(hit.id)||name(hit.id),effect);
    if(hit.when==='OnStop')el(box,'small',ui('В истории записан показ реплики. Выполнение действия при выходе проверяйте по состоянию после разговора.',"History records the cue being shown. Verify on-exit actions by checking state after the conversation."));
   }
   const linked=pairs.find(p=>p.bad===id&&!current.answers?.[p.good]);
   if(linked)button(box,ui('К развилке · ',"Go to decision · ")+stepName(linked.step),()=>{
    const target=box.querySelector('.decision[data-bad="'+id+'"]');
    if(target){target.open=true;target.scrollIntoView()}
   });
   const step=steps.findIndex(x=>x.ids.includes(id));
   const fix=steps[step]?.alternatives?.[id];
   if(fix&&current.answers?.[id]&&!current.answers[fix]&&StorySave.availability(R[fix],current,fix)===true){
    el(box,'p',ui('Чтобы изменить выбор, загрузите сохранение до этого разговора.',"To change this choice, load a save from before this conversation."));
    jump(box,fix,say(fix),ui('Проверенный вариант продолжения при повторе сцены',"Verified continuation option when replaying the scene"));
   }
   if(step>=0)link(step,ui('Разобрать развилку',"Inspect decision"));
  }
 }else if(status===ui('Закрыто до начала',"Closed before starting")){
  el(box,'p',ui('Игра закрыла этап до его запуска. Сравните более раннюю копию и проверьте условия первого разговора.',"The game closed the stage before it started. Compare an earlier save and check the first conversation's conditions."));
  link(0,ui('Проверить начало',"Check start"));
 }else if(closed){
  el(box,'p',ui('Причина завершения по истории ответов не установлена. Сравните с более ранней копией до изменения состояния. Само завершение не доказывает разрыв.',"Completion reason could not be determined from answer history. Compare with an earlier save before the state change. Completion alone does not prove a breakup."));
 }else if(status===ui('Не подходит пол героя',"Hero’s gender does not match")){
  el(box,'p',ui('Для этой ветки в базовой игре нужен ',"In the base game, this route requires a ")+(meta.gender==='Male'?ui('герой-мужчина',"male hero"):ui('персонаж-женщина',"female character"))+ui('. Переключатель формы обращения меняет только текст.',". Changing the form of address affects only the text."));
 }else if(last+1<steps.length && status!==ui('Есть отметка финала',"Ending marker present")){
  link(last+1,ui('Проверить дальше',"Check next"));
  el(box,'p',steps[last+1].text);
 }
 for(const pair of pairs){
  const result=StorySave.decision(pair,R,current,previous,meta);
  const lost=result.now==='unseen'&&previous?.gameId&&previous.gameId===current.gameId&&previous.campaign===current.campaign&&
    StorySave.availability(R[pair.good],previous,pair.good)===true&&StorySave.availability(R[pair.good],current,pair.good)===false;
  if(result.now==='bad'||result.now==='both'||result.before==='bad'||lost){
   const block=branchDetails(box,pair);
   block.open=result.now==='bad'&&stops.includes(pair.bad);
  }
 }
 const gaps=steps.map((s,i)=>(i<last || (data.game==='WOTR' && Number(s.title.match(/^Глава (\d+)/)?.[1])<current.chapter))&&!seen.includes(i)&&s.ids.some(id=>['Answer','Cue','Dialog'].includes(R[id].kind))?i:-1).filter(i=>i>=0);
 if(gaps.length && current.answers && !closed && ![ui('Не подходит пол героя',"Hero’s gender does not match"),ui('Есть отметка финала',"Ending marker present")].includes(status)){
  el(box,'p',ui('Возможные пропуски. Если глава уже закончилась, проверьте копию до перехода в следующую главу. У шага могут быть альтернативы.',"Possible missed steps. If the chapter has already ended, check a save from before advancing to the next chapter. A step may have alternatives."));
  for(const i of gaps)link(i,ui('Нет в истории',"Not in history"));
 }
 el(box,'small',ui('Сверены только записи разбора. Отсутствие отметки не доказывает пропуск. Условия рассчитаны на момент сохранения. Моды, локальные проверки сцены и доступность всей цепочки не учитываются.',"Only breakdown entries were checked. A missing marker does not prove a skip. Conditions are evaluated as of the save state. Mods, local scene checks, and full-chain availability are not accounted for."));
}
