// Offline, generated HTML only. No saves or game process required.
// node checks/DossierUiTests.cjs [dossier-directory] [screenshot-directory]
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const {pathToFileURL}=require('node:url')

const root=path.resolve(process.argv[2]||path.join(__dirname,'../artifacts/companions'))
const output=process.argv[3]
for(const file of ['index.html','WOTR/Arueshalae.html','WOTR/Sentry.html'])
  assert.ok(fs.existsSync(path.join(root,file)),'Missing '+file)
if(output)fs.mkdirSync(output,{recursive:true})

async function exercise(page,viewport){
  const errors=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.setDefaultTimeout(12000)
  const find=selector=>page.locator(selector)
  const search=find('input[type=search]')
  async function language(lang,labels){
    await find('.ui-language button[lang='+lang+']').click()
    await page.waitForFunction(value=>document.documentElement.lang===value,lang)
    for(const selector of ['#savePanel label','#savePanel output',...labels]){
      const text=(await find(selector).textContent()).trim()
      assert.match(text,lang==='ru'?/[а-яё]/i:/[a-z]/i,selector+' missing '+lang+' text')
      if(lang==='en')assert.doesNotMatch(text,/[а-яё]/i,selector+' still in Russian')
    }
  }
  async function check(name){
    assert.deepEqual(errors,[],name+' script errors')
    const layout=await page.evaluate(()=>{
      const doc=document.documentElement
      const light=[]
      for(const node of document.querySelectorAll('body,aside,main,article')){
        if(!node.getClientRects().length)continue
        // Check the effective background, including transparent panels over dark parents.
        let dark=false
        for(let p=node;p;p=p.parentElement){
          const [r,g,b,a=1]=getComputedStyle(p).backgroundColor.match(/[\d.]+/g).map(Number)
          if(!a)continue
          dark=.2126*r+.7152*g+.0722*b<128
          break
        }
        if(!dark)light.push(node.tagName)
      }
      return {light,overflow:doc.scrollWidth>doc.clientWidth}
    })
    const id=viewport.width+'-'+name
    if(output)await page.screenshot({path:path.join(output,id+'.png')})
    assert.deepEqual(layout,{light:[],overflow:false},id)
  }
  const catalog=['h1','[data-filter=all]','[data-filter=romance]']
  const card=token=>find('a[data-game=WOTR][data-token='+token+']')
  await page.goto(pathToFileURL(path.join(root,'index.html')).href)
  await language('ru',catalog)
  await check('catalog-ru')
  const romance=find('[data-filter=romance]')
  await romance.click()
  await search.fill('Arueshalae')
  await language('en',catalog)
  assert.equal(await search.inputValue(),'Arueshalae')
  assert.equal(await romance.getAttribute('aria-pressed'),'true')
  assert.ok(await card('Arueshalae').isVisible())
  assert.ok(!await card('Sentry').isVisible())
  await check('catalog-en')
  await find('[data-filter=all]').click()
  await card('Arueshalae').click()

  await find('nav button[data-key=romance]').click()
  await find('.ui-language button[lang=en]').click()
  const steps=await find('#list .stepLink').allInnerTexts()
  assert.ok(steps.length)
  assert.doesNotMatch(steps.join(' '),/[а-яё]/i)
  await find('nav button[data-key=speech]').click()
  const sample=await page.evaluate(()=>S.speech.find(id=>say(id).length>20&&R[id].texts?.some(t=>data.english?.[t[2]]&&data.english[t[2]]!==t[1])))
  assert.ok(sample,'Missing indexed English dialogue')
  await search.fill(sample)
  const line=find('#list button[data-id="'+sample+'"] .clip')
  await find('.ui-language button[lang=en]').click()
  const english=await line.innerText()
  assert.doesNotMatch(english,/[а-яё]/i)
  await find('.ui-language button[lang=ru]').click()
  assert.match(await line.innerText(),/[а-яё]/i)
  assert.equal(await search.inputValue(),sample)
  const section=find('nav button[data-key=dialogue]')
  await section.click()
  const dossier=['#catalog','#heading','#back','nav button[data-key=quests]']
  await language('en',dossier)
  const rows=find('#list button[data-id]')
  const first=await rows.first().getAttribute('data-id')
  const second=await rows.nth(1).getAttribute('data-id')
  const selected=()=>find('#list button.chosen').getAttribute('data-id')
  await search.fill(first)
  await language('ru',dossier)
  assert.equal(await search.inputValue(),first)
  assert.equal(await section.getAttribute('aria-pressed'),'true')
  assert.equal(await selected(),first)
  await check('dossier-ru')
  await search.fill('')
  await rows.nth(1).click()
  assert.equal(await selected(),second)
  await language('en',dossier)
  assert.equal(await selected(),second)
  await check('dossier-en')
  await find('#back').click()
  assert.equal(await selected(),first)
  await find('#forward').click()
  assert.equal(await selected(),second)
  if(await find('#mobile').isVisible())await find('#mobile').click()
  await find('#catalog').click()
  await search.fill('Sentry')
  await card('Sentry').click()
  for(const lang of ['ru','en']){
    await language(lang,['a[href*="index.html"]','#stage'])
    await check('sentry-'+lang)
  }
  await find('a[href*="index.html"]').click()
  await search.waitFor()
  assert.deepEqual(errors,[])
}

async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const viewport of [{width:1366,height:820},{width:390,height:844}]){
      const page=await browser.newPage({viewport,colorScheme:'light'})
      await exercise(page,viewport)
      await page.close()
    }
    console.log('PASS dark dossiers, RU/EN, search, navigation, history and responsive layouts')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
