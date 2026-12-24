'use strict'
const $=id=>document.getElementById(id)
const all=(selector,root=document)=>Array.from(root.querySelectorAll(selector))
const chapters=all('.chapter'), toc=all('#side a'), dialog=$('search'), input=dialog.querySelector('input')
let active, marks=[], currentIndex=-1
const dark=on=>{
 document.documentElement.classList.toggle('dark',on)
 $('mode').setAttribute('aria-pressed',String(on))
}
try{dark((localStorage.getItem('repo-guide-theme')??(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'))==='dark')}catch{}
$('mode').onclick=()=>{
 const on=!document.documentElement.classList.contains('dark')
 dark(on)
 try{localStorage.setItem('repo-guide-theme',on?'dark':'light')}catch{}
}
function toggleMenu(open){
 $('layout').classList.toggle('open',open)
 $('menu').setAttribute('aria-expanded',String(open))
}
$('menu').onclick=()=>toggleMenu(!$('layout').classList.contains('open'))
document.addEventListener('click',e=>{
 if(!e.target.closest('#menu')&&(!e.target.closest('#side')||e.target.closest('a')))toggleMenu(false)
})
function update(){
 const max=document.documentElement.scrollHeight-innerHeight
 $('progress').style.width=(max>0?scrollY/max*100:0)+'%'
 $('back').hidden=scrollY<480
 if(!active)return
 const current=marks.filter(a=>$(a.hash.slice(1)).getBoundingClientRect().top<125).pop()||marks[0]
 for(const a of marks)a.classList.toggle('on',a===current)
}
function route(){
 const id=location.hash.slice(1)||'home'
 const target=$(id)||$('home')
 active=target.closest('.chapter')
 $('home').hidden=!!active
 $('layout').hidden=!active
 for(const c of chapters)c.hidden=c!==active
 marks=active?all('.toc a',active).filter(a=>a.hash!=='#contents'):[]
 for(const a of toc){
  const on=!!active&&a.hash==='#'+active.id
  a.classList.toggle('on',on)
  if(on){
   a.setAttribute('aria-current','page')
   const el=$('side')
   if(a.offsetTop<el.scrollTop||a.offsetTop>el.scrollTop+el.clientHeight-50)el.scrollTop=a.offsetTop-el.clientHeight/3
  }else a.removeAttribute('aria-current')
 }
 for(const a of all('.toplinks a'))a.classList.toggle('on',a.hash===(active?'#contents':'#'+id))
 toggleMenu(false)
 if(target.matches('details'))target.open=true
 if(target===active||target===$('home'))window.scrollTo(0,0)
 else target.scrollIntoView({block:'start'})
 update()
}
window.addEventListener('hashchange',route)
document.addEventListener('click',e=>{
 const a=e.target.closest('a[href^="#"]')
 if(a&&a.getAttribute('href')===location.hash){e.preventDefault();route()}
})
window.addEventListener('scroll',update,{passive:true})
$('back').onclick=()=>window.scrollTo(0,0)
for(const b of all('.copy')){
 b.onclick=async()=>{
  const code=b.closest('.sample').querySelector('code')
  const text=code.children.length?Array.from(code.children,s=>s.textContent).join('\n'):code.textContent
  try{await navigator.clipboard.writeText(text);b.innerText='已复制'}
  catch{let r=document.createRange();r.selectNodeContents(code);getSelection().removeAllRanges();getSelection().addRange(r);b.innerText='请手动复制'}
  setTimeout(()=>b.innerText='复制',1800)
 }
}
for(const p of all('.panel')){
 const menus=all('select',p)
 const answer=all('.answers',p)
 const choose=()=>{let k=0;for(const menu of menus)k=k*menu.options.length+menu.selectedIndex
 answer.forEach((row,i)=>{row.hidden=i!==k;row.querySelector('.when').hidden=true})}
 menus.forEach(menu=>menu.onchange=choose)
 choose()
}
const idx=[]
for(const page of chapters){
 let anchor=page.id
 const title=page.querySelector('h2').textContent
 for(const el of page.querySelector('article').children){
  if(el.matches('h3'))anchor=el.id
  if(el.matches('.pager,.eyebrow'))continue
  const text=el.textContent.replace(/\s+/g,' ').trim()
  idx.push({anchor:el.id||anchor,title,text,key:text.toLowerCase()})
 }
}
function selectResult(n){
 const entries=all('#matches a')
 currentIndex=n
 entries.forEach((el,i)=>el.classList.toggle('selected',n===i))
 if(entries[n])entries[n].scrollIntoView({block:'nearest'})
}
function search(){
 const term=input.value.toLowerCase().trim(), seen=new Set()
 $('matches').replaceChildren()
 for(const row of idx){
  const index=row.key.indexOf(term)
  if(index<0||seen.has(row.anchor)||(!term&&!row.anchor.startsWith('c-')&&row.anchor!=='preface'))continue
  seen.add(row.anchor)
  const link=document.createElement('a')
  link.href='#'+row.anchor
  link.textContent=row.title
  const preview=document.createElement('span')
  if(term){preview.textContent=(index>22?'…':'')+row.text.slice(Math.max(0,index-22),index+68);link.append(preview)}
  link.onclick=()=>dialog.close()
  $('matches').append(link)
  if(seen.size===60)break
 }
 if(!seen.size)$('matches').textContent='未找到相关内容，请换个关键词。'
 selectResult(0)
}
$('find').onclick=()=>{toggleMenu(false);dialog.showModal();input.value='';search();input.focus()}
input.oninput=search
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')toggleMenu(false)
 if(!dialog.open&&(e.key==='/'||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'))){
  e.preventDefault();$('find').click();return
 }
 if(e.target!==input)return
 const results=all('#matches a')
 if(e.key==='Enter'){e.preventDefault();results[currentIndex]?.click()}
 if(results.length&&['ArrowUp','ArrowDown'].includes(e.key)){
  e.preventDefault()
  selectResult((currentIndex+(e.key==='ArrowUp'?-1:1)+results.length)%results.length)
 }
})
route()
