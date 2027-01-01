const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const dir = path.join(__dirname,'../common/scripts')
const viewers = JSON.parse(fs.readFileSync(path.join(dir,'viewers.json')))
const messages = [{id:1,role:'viewer',name:'阿澤',text:'編曲有意思',color:viewers['阿澤'].color,stamp:'19:00:00'}]
;(async()=>{
 const browser=await chromium.launch({headless:true})
 try {
  const page=await browser.newPage({viewport:{width:360,height:640}})
  const errors=[]
  page.on('pageerror',err=>errors.push(err))
  let sent
  const stats={topic:'',pace:'auto',model:'test',calls:5,frames:2,delay:3}
  await page.route('http://127.0.0.1/**',async route=>{
    const req=route.request()
    if(req.url().endsWith('/test'))return route.fulfill({path:path.join(dir,'chat.html'),contentType:'text/html'})
    if(req.method()==='POST'){
      const key=req.url().split('/').pop()
      if(key==='closing') return route.fulfill({status:204})
      assert.equal(key,'message')
      sent=req.postDataJSON()
      messages.push({id:messages.length+1,role:'user',name:'你',text:sent.text,quote:sent.reply?messages[0]:null,stamp:'19:00:01'})
    }
    return route.fulfill({json:{messages,stats,status:'測試'}})
  })
  await page.goto('http://127.0.0.1/test')
  assert.equal(await page.locator('#topic,#mention,#pace').count(),0)
  for(const text of ['這邊很嚴肅 安靜一點','嗨起來！','他剛剛叫大家安靜，笑死']){
    await page.fill('textarea',text)
    await page.press('textarea','Enter')
    await page.waitForFunction(()=>!document.querySelector('textarea').value)
    assert.equal(sent.text,text)
  }
  messages[1].applied={pace:'quiet'}
  stats.paused=60
  await page.waitForSelector('.applied',{timeout:3000})
  assert.match(await page.textContent('.applied'),/安靜/)
  assert.match(await page.textContent('#stats summary'),/暫停中/)
  assert.equal(await page.textContent('#model-badge'),'test')
  assert.equal(await page.locator('time,#people').count(),0)
  await page.locator('.reply').first().click()
  await page.keyboard.press('Escape')
  assert.equal(await page.isVisible('#preview'),false)
  await page.locator('.reply').first().click()
  await page.fill('textarea','這是動畫曲嗎？')
  await page.keyboard.press('Enter')
  await page.waitForSelector('.mine .quote',{timeout:3000})
  assert.deepEqual(sent,{text:'這是動畫曲嗎？',reply:1})
  assert.match(await page.textContent('.mine .quote'),/阿澤：編曲有意思/)
  assert.equal(await page.isVisible('#preview'),false)
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),360)
  await page.evaluate(()=>{
    for(let i=0;i<40;i++) appendMessage({id:i+3,name:'小夏',role:'viewer',text:'一段新的訊息'.repeat(5)})
  })
  await page.waitForTimeout(150)
  await page.setViewportSize({width:320,height:550})
  await page.waitForFunction(()=>atBottom(),null,{timeout:2000})
  await page.evaluate(()=>chat.scrollTop=0)
  await page.waitForTimeout(100)
  await page.evaluate(()=>appendMessage({id:43,name:'阿澤',role:'viewer',text:'最新留言'}))
  assert.match(await page.textContent('#latest'),/1 則新留言/)
  await page.click('#latest')
  assert.equal(await page.evaluate(()=>atBottom()),true)
  assert.deepEqual(errors,[])
  console.log('UI PASS')
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
