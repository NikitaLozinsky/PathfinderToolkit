// Shared by the offline pages and the catalogue comparison command.
const StorySave = (() => {
 const requireValue = (ok, message='Повреждённое сохранение или неизвестный формат.') => {
  if (!ok) throw new Error(message);
 };
 const guid = /^[a-f0-9]{32}$/i;
 const crcTable = Uint32Array.from({length:256}, (_,n)=>{
  for(let j=0;j<8;j++) n=(n>>>1)^((n&1)?0xedb88320:0);
  return n;
 });
 // Only read the three JSON members. No archive paths are written to disk.
 async function unpack(buffer) {
  const view=new DataView(buffer), bytes=new Uint8Array(buffer);
  const u16=i=>view.getUint16(i,true), u32=i=>view.getUint32(i,true);
  let end=bytes.length-22;
  while(end>=0 && bytes.length-end<=65557 && u32(end)!==0x06054b50) end--;
  requireValue(end>=0 && u32(end)===0x06054b50 && end+22+u16(end+20)===bytes.length);
  const limits=new Map([['header.json',2],['player.json',128],['party.json',128]]);
  const decoder=new TextDecoder('utf-8',{fatal:true}), result={};
  let pos=u32(end+16);
  for(let i=0;i<u16(end+10);i++){
   requireValue(u32(pos)===0x02014b50);
   const n=u16(pos+28), file=decoder.decode(bytes.subarray(pos+46,pos+46+n));
   const size=u32(pos+24), length=u32(pos+20), offset=u32(pos+42), method=u16(pos+10), crc=u32(pos+16);
   pos+=46+n+u16(pos+30)+u16(pos+32);
   if(!limits.has(file)) continue;
   requireValue(!result[file] && size>0 && size<=limits.get(file)*1048576 && [0,8].includes(method));
   requireValue(u32(offset)===0x04034b50 && u16(offset+8)===method && !(u16(offset+6)&1));
   const start=offset+30+u16(offset+26)+u16(offset+28);
   requireValue(start+length<=u32(end+16) && decoder.decode(bytes.subarray(offset+30,offset+30+u16(offset+26)))===file);
   let raw=bytes.subarray(start,start+length);
   if(method===8){
    const reader=new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
    raw=new Uint8Array(size);
    let count=0;
    try {
     for(;;){
      const {done,value}=await reader.read();
      if(done) break;
      raw.set(value,count); count+=value.length;
     }
    } finally {await reader.cancel()}
    requireValue(count===size);
   }
   let sum=-1;
   for(const b of raw) sum=crcTable[(sum^b)&255]^(sum>>>8);
   requireValue(raw.length===size && (~sum>>>0)===crc);
   result[file]=JSON.parse(decoder.decode(raw));
  }
  requireValue(pos===end && Object.keys(result).length===3);
  return result;
 }
 function extract(files,expected){
  const h=files['header.json'], p=files['player.json'], km=Array.isArray(p.m_QuestBook?.PersistentQuests);
  const game=km?'KM':'WOTR';
  requireValue(!expected || expected===game,'Сохранение другой игры. Откройте соответствующее досье.');
  requireValue(h.GameId && h.Area && Array.isArray(h.Versions) && h.Versions.length && h.Versions.every(Number.isInteger) && Number.isInteger(p.Chapter));
  requireValue(km ? h.CompatibilityVersion===1 && 'CampaignDLC' in h && !p.EtudesSystem :
    h.CompatibilityVersion===2 && h.Campaign && p.EtudesSystem,'Неподдерживаемая версия сохранения.');
  const uid=km?p.m_MainCharacter?.m_UniqueId:p.m_MainCharacter;
  requireValue(typeof uid==='string' && uid.length>0);
  const hero=files['party.json'].m_EntityData.find(e=>e.UniqueId===uid);
  requireValue(uid && hero,'Не найден главный герой.');
  const state={game,gameId:h.GameId,chapter:p.Chapter,gender:hero.Descriptor?.CustomGender,
   gameTime:h.GameSaveTime,area:h.Area,
   version:h.CompatibilityVersion,versions:h.Versions,campaign:h.Campaign||h.CampaignDLC||null,
   flags:{},quests:{},objectives:{},etudes:{},answers:{},answerLists:{},cues:{},dialogs:{}};
  if(km)state.imports=Array.isArray(p.ImportedCampaignSaves)?p.ImportedCampaignSaves:null;
  if(!km)state.companions=files['party.json'].m_EntityData.flatMap(unit=>
   (unit.Parts?.m_Parts||[]).filter(part=>part?.$type?.startsWith('Kingmaker.UnitLogic.Parts.UnitPartCompanion,'))
    .map(part=>[unit.Descriptor?.OriginalBlueprint,part.State]));
  function put(group,id,value){
   requireValue(typeof id==='string' && guid.test(id) && value!=null);
   state[group][id.toLowerCase()]=value;
  }
  requireValue(Array.isArray(p.m_UnlockableFlags.m_UnlockedFlags));
  for(const {Key,Value} of p.m_UnlockableFlags.m_UnlockedFlags){
   requireValue(Number.isSafeInteger(Value));put('flags',Key,Value);
  }
  for(const [group,key] of [['answers','SelectedAnswers'],['answerLists','ShownAnswerLists'],['cues','ShownCues'],['dialogs','ShownDialogs']]){
   const rows=p.m_Dialog[key];
   if(rows==null){state[group]=null;continue}
   requireValue(Array.isArray(rows));
   for(const id of rows)put(group,id,true);
  }
  const quests=km?p.m_QuestBook.PersistentQuests:p.m_QuestBook.Facts.m_Facts;
  requireValue(Array.isArray(quests));
  for(const q of quests){
   if(!km && !q.$type?.includes('QuestSystem.Quest'))continue;
   put(q.$type?.includes('QuestObjective')?'objectives':'quests',q.Blueprint,q.m_State);
   for(const o of q.PersistentObjectives||[])put('objectives',o.Blueprint,o.m_State);
  }
  if(!km){
   requireValue(Array.isArray(p.EtudesSystem.m_EtudesData));
   const facts=new Map(p.EtudesSystem.Facts.m_Facts.map(x=>[x.Blueprint,x]));
   for(const {Key,Value} of p.EtudesSystem.m_EtudesData){
    const f=facts.get(Key);
    requireValue(['Completed','PreCompleted','Started','PreStarted'].includes(Value));
    put('etudes',Key, Value.endsWith('Completed')?Value:f?.CompletionInProgress?'CompletionInProgress':f?.IsActive?'Playing':Value);
   }
  }
  return state;
 }
 function compare(a,b){
  requireValue(a.game===b.game && a.version===b.version && JSON.stringify(a.versions)===JSON.stringify(b.versions)
   && a.campaign===b.campaign,'У копий разные игры, кампании или версии.');
  const changes=[];
  for(const key of ['flags','quests','objectives','etudes','answers','cues','dialogs']){
   if(!a[key]||!b[key])continue;
   for(const id of new Set([...Object.keys(a[key]),...Object.keys(b[key])])){
    if(a[key][id]!==b[key][id])changes.push({key,id,before:a[key][id]??null,after:b[key][id]??null});
   }
  }
  return changes;
 }
 async function read(file,expected){
  requireValue(file.size>0 && file.size<=256*1048576,'Ожидается файл .zks до 256 МБ.');
  const buffer=await file.arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),x=>x.toString(16).padStart(2,'0')).join('');
  if(/^[a-f0-9]{64}\.zks$/i.test(file.name))requireValue(hash===file.name.slice(0,64).toLowerCase(),'Хеш копии не совпадает с именем.');
  try {
   const state=extract(await unpack(buffer),expected);
   // A disk-backed File becomes unreadable if its source changed during parsing.
   await file.slice(0,1).arrayBuffer();
   return {...state,hash,label:/^[a-f0-9]{64}\.zks$/i.test(file.name)?hash.slice(0,8):file.name.slice(0,96)};
  }catch(e){
   if(e instanceof TypeError || e instanceof SyntaxError || e instanceof RangeError)throw new Error('Повреждённый архив или неподдерживаемая структура сохранения.');
   throw e;
  }
 }
 function test(c,s){
  let yes=null,actual=null;
  const kind=x=>x?.$type?.split(',')[s.game==='KM'?0:1]?.trim().split('.').pop();
  const type=kind(c);
  const ref=(key,x=c)=>(x['m_'+key]||x[key]||'').match?.(/[a-f0-9]{32}/i)?.[0]?.toLowerCase();
  if(c.Conditions?.length && ['And','Or',undefined].includes(c.Operation)){
   const parts=c.Conditions.map(x=>test(x,s).yes), or=c.Operation==='Or';
   yes=parts.includes(or)?or:parts.includes(null)?null:!or;
  }else if(type==='OrAndLogic'&&c.ConditionsChecker){
   yes=test(c.ConditionsChecker,s).yes;
  }else if(type==='LessThan'&&!c.FloatValues){
   const number=x=>{
    if(kind(x)==='IntConstant')return x.Value??0;
    // UnlockableFlags.GetFlagValue returns zero for a locked flag. FlagInRange requires unlock.
    if(kind(x)==='FlagValue'&&ref('Flag',x)&&s.flags)return s.flags[ref('Flag',x)]??0;
    return null;
   };
   const left=number(c.Value),right=number(c.MaxValue);
   if(Number.isSafeInteger(left)&&Number.isSafeInteger(right)){actual=left;yes=left<right}
  }else if(type==='PcMale'||type==='PcFemale'){
   actual=s.gender;
   if(['Male','Female'].includes(actual))yes=actual===type.slice(2);
  }else if(type==='EtudeStatus' && s.game==='WOTR' && s.etudes && ref('Etude')){
   actual=s.etudes[ref('Etude')]||'NotStarted';
   if(actual==='NotStarted')yes=!!c.NotStarted;
   else if(actual.endsWith('Completed'))yes=!!c.Completed;
   else yes=!!c.Started || (actual==='Playing'&&!!c.Playing) || (actual==='CompletionInProgress'&&!!c.CompletionInProgress);
  }else if(type==='QuestStatus'||type==='ObjectiveStatus'){
   const quest=type==='QuestStatus',id=ref(quest?'Quest':'QuestObjective');
   const book=quest?s.quests:s.objectives;
   if(id&&book){
    actual=book[id]??'None';
    yes=actual===(c.State??'None');
   }
  }else if(type==='FlagInRange'||type==='FlagUnlocked'){
   const id=ref(type==='FlagInRange'?'Flag':'ConditionFlag');
   if(id&&s.flags){
    actual=s.flags[id]??'Locked';
    if(actual==='Locked')yes=false;
    else if(type==='FlagInRange')yes=actual>=(c.MinValue??0) && actual<=(c.MaxValue??0);
    else yes=!c.SpecifiedValues?.length || c.SpecifiedValues.includes(actual)!==!!c.ExceptSpecifiedValues;
   }
  }else if(!c.CurrentDialog){
   const pair={AnswerSelected:['answers','Answer'],CueSeen:['cues','Cue'],DialogSeen:['dialogs','Dialog']}[type];
   if(pair && s[pair[0]] && ref(pair[1]))yes=actual=!!s[pair[0]][ref(pair[1])];
  }
  return {yes:yes===null?null:c.Not?!yes:yes,actual};
 }
 function availability(record,state,id){
  const logic=record.logic||{};
  if(logic.ShowOnce&&id){
   const history=state[{AnswersList:'answerLists',Cue:'cues',BookPage:'cues'}[record.kind]||'answers'];
   if(!history)return null;
   if(history[id])return false;
  }
  if(record.unverified||logic.RequireValidCue||logic.AlignmentRequirement||logic.MythicRequirement||logic.ShowOnceCurrentDialog)return null;
  const tests=['ShowConditions','SelectConditions','Conditions']
   .filter(key=>logic[key]?.Conditions?.length).map(key=>test(logic[key],state).yes);
  return tests.includes(false)?false:tests.includes(null)?null:true;
 }
 // GameSaveTime is a .NET TimeSpan. Retain all seven fractional digits, even between branches.
 function ticks(value){
  if(typeof value!=='string')return null;
  const m=/^(?:(\d{1,8})\.)?([01]\d|2[0-3]):([0-5]\d):([0-5]\d)(?:\.(\d{1,7}))?$/.exec(value);
  if(!m)return null;
  return BigInt((+m[1]||0)*86400 + m[2]*3600 + m[3]*60 + +m[4])*10000000n+BigInt((m[5]||'').padEnd(7,'0'));
 }
 function duration(n){
  const s=Number(n/10000000n),fraction=String(n%10000000n).padStart(7,'0').replace(/0+$/,'');
  return Math.floor(s/86400)+' д. '+[Math.floor(s/3600)%24,Math.floor(s/60)%60,s%60]
   .map(x=>String(x).padStart(2,'0')).join(':')+(fraction?','+fraction:'');
 }
 function campaignStatus(meta,s){
  if(!meta?.campaign||s?.game!=='KM'||s.campaign===meta.campaign)return '';
  if(meta.campaign!=='Varnhold')return 'Нужна основная кампания';
  // Both CancelImport and DoImport mark the slot. Check the ending separately.
  if(s.campaign==='None'&&s.imports?.includes('Varnhold')&&Number.isInteger(s.flags?.[meta.dlcEnding])){
   const score=s.flags[meta.counter];
   return 'Финал DLC · '+s.flags[meta.dlcEnding]+(Number.isInteger(score)?' · симпатия '+score:'');
  }
  return 'Нужна копия кампании Варна';
 }
 function sourceAnswer(records,id,state){
  const parents=records[id]?.before||[];
  if(!parents.every(i=>records[i]?.kind==='Answer'))return null;
  const selected=parents.filter(i=>state.answers?.[i]);
  return selected.length===1?selected[0]:null;
 }
 function confirmedReply(pair,records,state){
  if(!pair.stopCue)return true;
  return !!state.cues?.[pair.stopCue]&&sourceAnswer(records,pair.stopCue,state)===pair.bad&&
   !(pair.warningCue&&state.cues[pair.warningCue]);
 }
 function decision(pair,records,state,earlier,meta={}){
  const {bad,good}=pair;
  const selected=s=>!s?.answers?'unknown':s.answers[bad]&&s.answers[good]?'both':
   s.answers[bad]?'bad':s.answers[good]?'good':'unseen';
  const same=!!state.gameId&&state.gameId===earlier?.gameId&&state.game===earlier.game&&state.campaign===earlier.campaign;
  const before=same?selected(earlier):'unknown';
  const now=selected(state);
  const reject=reason=>({now,before,candidate:false,reason});
  if(campaignStatus(meta,state))return reject('Нужна исходная кампания');
  if(pair.optional)return reject('Это дополнительный вариант, откат не требуется');
  if(!confirmedReply(pair,records,state))return reject('Связь ответа с завершающей репликой не подтверждена');
  if(meta.final?.some(k=>['Playing','Started','Completed'].includes(state.etudes?.[k])))
   return reject('Уже отмечен финал');
  if(meta.active&&state.etudes?.[meta.active]==='Playing')return reject('Роман ещё активен');
  if(!earlier)return reject('Нет второй копии');
  if(state.game!==earlier.game||state.campaign!==earlier.campaign)return reject('Другая игра или кампания');
  if(!same)return reject('Другое прохождение');
  if(state.version!==earlier.version||JSON.stringify(state.versions)!==JSON.stringify(earlier.versions))
   return reject('Не совпадают версии');
  const a=ticks(earlier.gameTime),b=ticks(state.gameTime);
  if(a===null||b===null)return reject('Нет игрового времени');
  if(a===b)return reject('Одинаковое игровое время');
  if(a>b||earlier.chapter>state.chapter)return reject('Более поздняя копия');
  if(before==='unknown'||now==='unknown')return reject('Неполная история');
  if(now!=='bad')return reject('В текущей копии нет однозначного отказа');
  if(before!=='unseen')return reject('Выбор уже записан');
  const lists=(records[bad]?.before||[]).filter(k=>['AnswersList','Cue','BookPage'].includes(records[k]?.kind)&&
   (records[good]?.before?.includes(k)||records[pair.entry]?.before?.includes(k)));
  const history=(s,id)=>records[id].kind==='AnswersList'?s.answerLists:s.cues;
  if(!lists.length||lists.some(id=>!history(state,id)||!history(earlier,id)))return reject('Неполная история выбора');
  if(!lists.some(k=>history(state,k)[k]))return reject('Нет подтверждения списка выбора');
  const seen=lists.some(k=>history(earlier,k)[k]);
  if(seen&&(!pair.repeatable||lists.some(k=>records[k].logic?.ShowOnce)))return reject('Список или реплика уже показывались');
  if(meta.counter){
   const bounds=[meta.counter,meta.min,meta.max].map(id=>earlier.flags?.[id]);
   if(!bounds.every(Number.isInteger))return reject('Неизвестно состояние счётчика');
   if(bounds.some(x=>x<0))return reject('Счётчик заблокирован');
  }
  if(meta.gender&&earlier.gender!==meta.gender)return reject('Пол героя не подтверждён или не подходит');
  if((meta.start||meta.active)&&!earlier.etudes)return reject('Нет истории этюдов');
  const stages=earlier.etudes||{};
  if([meta.start,meta.active].some(k=>['Completed','PreCompleted'].includes(stages[k]))||
    meta.final?.some(k=>['Playing','Started','Completed'].includes(stages[k])))return reject('Ветка уже закрыта');
  if(!lists.some(id=>history(state,id)[id]&&availability(records[id],earlier,id)===true))
   return reject('Условия списка не подтверждены');
  for(const id of [good,bad,pair.entry].filter(Boolean)){
   const ok=records[id]&&availability(records[id],earlier,id);
   if(ok!==true)return reject(ok===false?'Условие не выполнено':'Условие не проверено');
  }
  const sameArea=state.area&&earlier.area?earlier.area===state.area:null;
  const scene=[sameArea===false?'Область отличается от контрольной копии.':null,pair.scene].filter(Boolean).join(' ');
  return {now,before,candidate:true,gap:duration(b-a),lineage:'unknown',sameArea,scene,
   reason:seen?'Разговор уже был, но ни один ответ не записан. Проверьте возможность повторить разговор.':
    'Раньше по игровому времени, список ещё не отмечен, проверены условия ответов в архиве'};
 }
 function branches(data){
  const rows=[...(data.decisions||[])];
  for(const step of data.guide||[])for(const [bad,good] of Object.entries(step.alternatives||{})){
   if(!rows.some(row=>row.bad===bad&&row.good===good&&row.entry===step.entry))
    rows.push({bad,good,entry:step.entry,step:step.title,repeatable:step.repeatable});
  }
  return rows;
 }
 // Only report unconditional actions with a matching history witness. A shown cue does
 // not prove its exit action ran, and a completed etude can also be a successful ending.
 function closures(records,meta,state){
  const result=[];
  for(const [group,moments] of [['answers',['OnSelect']],['cues',['OnShow','OnStop']]]){
   for(const id of Object.keys(state[group]||{})){
    if(!state[group][id])continue;
    const row=records[id];
    for(const [dst,rel,path,op] of row?.links||[]){
     if(rel!=='action'||!((op==='RomanceLock'&&meta.counterId===dst)||
        (op==='CompleteEtude'&&[meta.start,meta.active].includes(dst))))continue;
     const when=path.match(/^\$(?:\.Data)?\.(OnSelect|OnShow|OnStop)\.Actions\[\d+\]\.\w+$/)?.[1];
     if(!moments.includes(when))continue;
     const answer=group==='answers'?id:sourceAnswer(records,id,state);
     result.push({id,answer,when,dst});
    }
   }
  }
  return result;
 }
 function rank(rows){
  const candidates=rows.filter(x=>x.candidate).sort((x,y)=>{
   const diff=ticks(y.gameTime)-ticks(x.gameTime);
   return diff>0n?1:diff<0n?-1:x.hash.localeCompare(y.hash);
  });
  const nearest=candidates.filter(x=>ticks(x.gameTime)===ticks(candidates[0].gameTime));
  return {nearest,candidates,excluded:rows.filter(x=>!x.candidate),lineage:'unknown'};
 }
 return {read,compare,extract,test,availability,decision,branches,closures,confirmedReply,rank,campaignStatus};

})();
if(typeof module!=='undefined')module.exports=StorySave;
