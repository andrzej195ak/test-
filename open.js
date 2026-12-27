chrome.action.onClicked.addListener(tab=>{
 const u=new URL(chrome.runtime.getURL('index.html'))
 if(tab.url && new URL(tab.url).hostname==='www.youtube.com'){
  const id=new URL(tab.url).searchParams.get('v')
  if(id && /^[\w-]{11}$/.test(id))u.searchParams.set('v',id)
 }
 chrome.tabs.create({url:u.href})
})
