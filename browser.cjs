const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium'})
 try{
 for(const width of [1366,390]){
 const page=await browser.newPage({viewport:{width,height:850}})
 await page.goto('http://127.0.0.1:8080/')
 await page.getByText('Parcel',{exact:true}).click()
 await page.locator('#check').click()
 await page.getByText('High risk',{exact:true}).waitFor({timeout:15000})
 assert(await page.locator('article').count()>=2)
 await page.locator('#clear').click()
 assert(await page.locator('#empty').isVisible())
 await page.getByText('Routine',{exact:true}).click()
 await page.locator('#check').click()
 await page.getByText('Few indicators',{exact:true}).waitFor({timeout:15000})
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await page.close()
 }
 }finally{await browser.close()}
})()
