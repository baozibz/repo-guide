{
 const viewer=$('picture'), image=viewer.querySelector('img')
 for(const button of all('.shot button')){
  button.onclick=()=>{
   const source=button.querySelector('img')
   image.src=source.src
   image.alt=source.alt
   image.classList.remove('original')
   viewer.showModal()
   image.parentElement.scrollTo(0,0)
  }
 }
 image.onclick=()=>image.classList.toggle('original')
 viewer.onclick=event=>{if(event.target===viewer)viewer.close()}
}
