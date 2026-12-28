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
   version:h.CompatibilityVersion,versions:h.Versions,campaign:h.Campaign||h.CampaignDLC||null,
   flags:{},quests:{},objectives:{},etudes:{},answers:{},answerLists:{},cues:{},dialogs:{}};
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
  const type=c.$type?.split(',')[s.game==='KM'?0:1]?.trim().split('.').pop();
  const ref=key=>(c['m_'+key]||c[key]||'').match?.(/[a-f0-9]{32}/i)?.[0]?.toLowerCase();
  if(c.Conditions?.length && ['And','Or',undefined].includes(c.Operation)){
   const parts=c.Conditions.map(x=>test(x,s).yes), or=c.Operation==='Or';
   yes=parts.includes(or)?or:parts.includes(null)?null:!or;
  }else if(type==='PcMale'||type==='PcFemale'){
   actual=s.gender;
   if(['Male','Female'].includes(actual))yes=actual===type.slice(2);
  }else if(type==='EtudeStatus' && s.game==='WOTR' && ref('Etude')){
   actual=s.etudes[ref('Etude')]||'NotStarted';
   if(actual==='NotStarted')yes=!!c.NotStarted;
   else if(actual.endsWith('Completed'))yes=!!c.Completed;
   else yes=!!c.Started || (actual==='Playing'&&!!c.Playing) || (actual==='CompletionInProgress'&&!!c.CompletionInProgress);
  }else if(type==='QuestStatus'||type==='ObjectiveStatus'){
   const quest=type==='QuestStatus',id=ref(quest?'Quest':'QuestObjective');
   actual=(quest?s.quests:s.objectives)[id];
   if(actual!=null && c.State!=null)yes=actual===c.State;
  }else if(type==='FlagInRange'||type==='FlagUnlocked'){
   const id=ref(type==='FlagInRange'?'Flag':'ConditionFlag');
   if(id){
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
  if(logic.ShowOnce&&id&&state.answers?.[id])return false;
  if(record.unverified||logic.AlignmentRequirement||logic.MythicRequirement||logic.ShowOnceCurrentDialog)return null;
  const tests=['ShowConditions','SelectConditions','Conditions']
   .filter(key=>logic[key]?.Conditions?.length).map(key=>test(logic[key],state).yes);
  return tests.includes(false)?false:tests.includes(null)?null:true;
 }
 function decision(pair,records,state,earlier){
  const {bad,good}=pair;
  const selected=s=>!s?.answers?'unknown':s.answers[bad]&&s.answers[good]?'both':
   s.answers[bad]?'bad':s.answers[good]?'good':'unseen';
  const same=!!state.gameId&&state.gameId===earlier?.gameId;
  const before=same?selected(earlier):'unknown';
  const now=selected(state);
  const candidate=before==='unseen'&&now==='bad'&&earlier.chapter<=state.chapter
   &&availability(records[good],earlier)===true
   &&availability(records[bad],earlier)===true;
  return {now,before,candidate};
 }
 return {read,compare,extract,test,availability,decision};

})();
if(typeof module!=='undefined')module.exports=StorySave;
