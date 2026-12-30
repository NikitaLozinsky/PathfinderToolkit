// Standalone HTML has no local server. Store only the UI language in this browser.
const uiLanguageKey='pfkit.ui.language';
try { if(localStorage.getItem(uiLanguageKey)==='en')document.documentElement.lang='en' } catch {}
const ui=(ru,en)=>document.documentElement.lang==='en'?en:ru;
const localeBox=document.querySelector('.ui-language');
const englishNames={
 Ekun:'Ekundayo',NokNok:'Nok-Nok',MaegarVarn:'Maegar Varn',CephalLorentus:'Cephal Lorentus',
 WillasGunderson:'Willas Gunderson',Camelia:'Camellia',SosielVaenic:'Sosiel',AzataDragonUnit:'Aivu',
 Vellexia:'Vellexia',FulsomeQueen:'Fulsome Queen',Glowworm:'Mad Glowworm'
};
function heroName(token){return englishNames[token]||token}
for(const card of document.querySelectorAll('.grid [data-token]')){
 const token=card.dataset.token;
 card.querySelector('b').dataset.en=heroName(token);
 const badge=card.querySelector('em');
 if(badge)badge.dataset.en=token==='Sentry'?'Test mod':card.dataset.kind==='side'?'Encounter':'Romance';
}
const staticLabels=[];
for(const item of document.querySelectorAll('[data-en],[data-en-label],[data-en-placeholder]')){
 if(item.hasAttribute('data-en'))staticLabels.push([item.firstChild,'nodeValue',item.firstChild.nodeValue,item.dataset.en]);
 if(item.hasAttribute('data-en-label'))staticLabels.push([item,'ariaLabel',item.ariaLabel,item.dataset.enLabel]);
 if(item.hasAttribute('data-en-placeholder'))staticLabels.push([item,'placeholder',item.placeholder,item.dataset.enPlaceholder]);
}
function drawLanguage(){
 for(const [node,key,ru,en] of staticLabels)node[key]=ui(ru,en);
 localeBox.setAttribute('aria-label',ui('Язык интерфейса','Interface language'));
 for(const button of localeBox.querySelectorAll('button')){
  button.setAttribute('aria-pressed',button.lang===document.documentElement.lang);
 }
}
localeBox.addEventListener('click',event=>{
 const button=event.target.closest('button');
 if(!button||button.lang===document.documentElement.lang)return;
 document.documentElement.lang=button.lang;
 try{localStorage.setItem(uiLanguageKey,button.lang)}catch{}
 drawLanguage();
 drawSave();
 translatePage();
});
drawLanguage();
// Translate only diagnostics from the save reader, never save names or player input.
const saveLabels={
 "Повреждённое сохранение или неизвестный формат.": "Damaged save or unknown format.",
 "Сохранение другой игры. Откройте соответствующее досье.": "This save is from another game. Open the corresponding dossier.",
 "Неподдерживаемая версия сохранения.": "Unsupported save version.",
 "Не найден главный герой.": "Main character not found.",
 "У копий разные игры, кампании или версии.": "The saves refer to different games, campaigns or versions.",
 "Ожидается файл .zks до 256 МБ.": "Select a .zks file up to 256 MB.",
 "Хеш копии не совпадает с именем.": "The copy’s hash does not match its name.",
 "Повреждённый архив или неподдерживаемая структура сохранения.": "Damaged archive or unsupported save structure.",
 "Нужна основная кампания": "Main campaign required",
 "Нужна копия кампании Варна": "A Varnhold campaign save is required",
 "Нужна исходная кампания": "Original campaign required",
 "Это дополнительный вариант, откат не требуется": "This is another option. There is no need to reload",
 "Связь ответа с завершающей репликой не подтверждена": "The answer could not be linked to the final cue",
 "Уже отмечен финал": "The ending is already recorded",
 "Роман ещё активен": "The romance is still active",
 "Нет второй копии": "No second save",
 "Другая игра или кампания": "Different game or campaign",
 "Другое прохождение": "Different playthrough",
 "Не совпадают версии": "Game versions differ",
 "Нет игрового времени": "Missing game time",
 "Одинаковое игровое время": "Identical game time",
 "Более поздняя копия": "Later save",
 "Неполная история": "Incomplete history",
 "В текущей копии нет однозначного отказа": "There is no clear rejection in the current save",
 "Выбор уже записан": "Choice already recorded",
 "Неполная история выбора": "Incomplete decision history",
 "Нет подтверждения списка выбора": "Answer list unconfirmed",
 "Список или реплика уже показывались": "The list or cue already appeared",
 "Неизвестно состояние счётчика": "Counter state unknown",
 "Счётчик заблокирован": "Counter locked",
 "Пол героя не подтверждён или не подходит": "The hero’s gender is unknown or does not match",
 "Нет истории этюдов": "No etude history",
 "Ветка уже закрыта": "Route already closed",
 "Условия списка не подтверждены": "Answer list conditions unconfirmed",
 "Условие не выполнено": "Condition not met",
 "Условие не проверено": "Condition unverified",
 "Область отличается от контрольной копии.": "The area differs from the reference save.",
 "Разговор уже был, но ни один ответ не записан. Проверьте возможность повторить разговор.": "The conversation occurred but no answer was recorded. Check whether you can talk again.",
 "Раньше по игровому времени, список ещё не отмечен, проверены условия ответов в архиве": "Earlier game time. The list was not yet recorded. Answer conditions checked in the save."
};
function saveText(text) {
 if(!text||document.documentElement.lang==='ru')return text;
 if(Object.hasOwn(saveLabels,text))return saveLabels[text];
 return text.replace(/^Финал DLC · /,'DLC ending · ').replace(' · симпатия ',' · affection ').replace(' д. ',' d. ');
}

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
 message.textContent=s ? [s.game,ui('глава ',"chapter ")+s.chapter,{Female:ui('героиня',"heroine"),Male:ui('герой',"hero")}[s.gender],s.label||s.hash.slice(0,8),
  previous?ui('сравнение с ',"compared with ")+(previous.label||previous.hash.slice(0,8)):''].filter(Boolean).join(' · ') : ui('Один .zks или две копии для сравнения. Вторая считается текущей. Данные остаются в этой вкладке.',"Choose a .zks save or two to compare. The second save is the current one. Data stays in this tab.");
 clearSave.hidden=!s;panel.querySelector('#reverse').hidden=!previous;
}
function commitSave(a,b){
 current=a;previous=b;
 drawSave();
 try{
  sessionStorage.removeItem(saveKey);
  if(a)sessionStorage.setItem(saveKey,JSON.stringify([a,b]));

 }catch{message.textContent+=ui(' · Браузер не сохраняет выбор при переходе на другую страницу.'," · This browser cannot keep your selection between pages.")}
 refreshProgress();
}
panel.querySelector('#reverse').onclick=()=>{requestId++;pick.disabled=false;commitSave(previous,current)};
clearSave.onclick=()=>{requestId++;pick.disabled=false;commitSave(null,null)};
pick.onchange=async()=>{
 const files=[...pick.files];pick.value='';
 if(!files.length)return;
 const id=++requestId;
 pick.disabled=true;message.textContent=ui('Читаю копию…',"Reading save…");
 try{
  if(files.length>2)throw new Error(ui('Выберите один или два файла.',"Select one or two files."));
  const states=[];
  for(const file of files)states.push(await StorySave.read(file,typeof data==='undefined'?null:data.game));
  if(states.length===2)StorySave.compare(...states);
  if(id===requestId)commitSave(states.at(-1),states.length===2?states[0]:null);
 }catch(e){
  if(id===requestId){
   commitSave(null,null);
   message.textContent=ui('Не удалось прочитать сохранение. ',"Failed to read save. ")+saveText(e.message);
  }
 }finally{if(id===requestId)pick.disabled=false}
};
window.addEventListener('pageshow',e=>{if(e.persisted){restoreSave();drawSave();refreshProgress()}});
restoreSave();drawSave();
function romanceStatus(meta,s){
 if(!s||!meta)return '';
 const campaign=StorySave.campaignStatus(meta,s);
 if(campaign)return saveText(campaign);
 const {counter,active,start,final,gender,pre}=meta;
 if(counter && s.flags[counter]<0)return ui('Роман заблокирован',"Romance blocked");
 if(final?.some(id=>['Playing','Started','Completed'].includes(s.etudes[id])))return ui('Есть отметка финала',"Ending marker present");
 const stage=s.etudes[active];
 if(stage==='Playing')return ui('Роман активен',"Romance active");
 if(stage==='Started'||stage==='PreStarted')return ui('Ветка начата',"Route started");
 if(stage==='CompletionInProgress')return ui('Ветка завершается',"Route ending");

 if(gender && ['Male','Female'].includes(s.gender) && s.gender!==gender)return ui('Не подходит пол героя',"Hero’s gender does not match");
 if(stage==='PreCompleted'||s.etudes[start]==='PreCompleted')return ui('Закрыто до начала',"Closed before starting");
 if(stage==='Completed'||s.etudes[start]==='Completed')return ui('Ветка завершена',"Route completed");
 if(counter && counter in s.flags)return ui('Симпатия · ',"Affection · ")+s.flags[counter];
 if(['Started','Playing'].includes(s.etudes[pre]))return ui('Предварительный этап',"Preliminary stage");
 return ui('Начало не подтверждено',"Start unconfirmed");
}
