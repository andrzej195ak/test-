// Runs only in the YouTube tab opened for this request.
async function collectVideo(id,lang){
 const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
 let info
 for(let n=0;n<40;n++){
  const player=document.querySelector('#movie_player')
  info=player?.getPlayerResponse?.()||window.ytInitialPlayerResponse
  if(info?.videoDetails?.videoId===id){player?.pauseVideo?.();break}
  await pause(250)
 }
 if(info?.videoDetails?.videoId!==id)return null
 const tracks=info.captions?.playerCaptionsTracklistRenderer?.captionTracks||[]
 const track=tracks.find(t=>t.languageCode===lang)||tracks[0]
 if(track){
  try{
   const u=new URL(track.baseUrl)
   if(u.origin!=='https://www.youtube.com')throw Error()
   u.searchParams.set('fmt','json3')
   const res=await fetch(u,{signal:AbortSignal.timeout(6000)})
   const {events}=await res.json()
   const rows=events.filter(e=>e.segs).map(e=>[Math.floor(e.tStartMs/1000),e.segs.map(s=>s.utf8).join('').trim()]).filter(r=>r[1])
   if(rows.length)return {source:'captions',rows}
  }catch{}
  // Read YouTube's transcript panel if timed text is unavailable.
  for(let i=0;i<20;i++){
   if(i===0)document.querySelector('#description-inline-expander #expand')?.click()
   const button=document.querySelector('ytd-video-description-transcript-section-renderer button')
   if(button){button.click();break}
   await pause(200)
  }
  for(let i=0;i<24;i++){
   const rows=Array.from(document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model'),el=>{
    const m=el.innerText.trim().match(/^(\d+(?::\d+){1,2})\s+([\s\S]+)/)
    return m?[m[1].split(':').reduce((a,b)=>a*60+Number(b),0),m[2]]:null
   }).filter(Boolean)
   if(rows.length)return {source:'captions',rows}
   await pause(250)
  }
 }
 const lines=(info.videoDetails.shortDescription||'').split('\n').filter(l=>!l.includes('http')&&l.trim().split(/\s+/).length>=4)
 if(lines.join(' ').split(/\s+/).length<20)return null
 return {source:'description',rows:lines.map(l=>[null,l])}
}

async function fromBrowser(id,lang){
 const tab=await chrome.tabs.create({url:'https://www.youtube.com/watch?v='+id,active:false})
 try{
  for(let i=0;i<60;i++){
   await new Promise(resolve=>setTimeout(resolve,250))
   const state=await chrome.tabs.get(tab.id)
   if(state.status==='complete')break
  }
  const [data]=await chrome.scripting.executeScript({target:{tabId:tab.id},world:'MAIN',func:collectVideo,args:[id,lang]})
  if(!data.result)throw Error()
  return data.result
 }finally{
  const state=await chrome.tabs.get(tab.id).catch(()=>null)
  if(state&&!state.active&&state.url?.startsWith('https://www.youtube.com/watch?v='+id))await chrome.tabs.remove(tab.id)
 }
}
