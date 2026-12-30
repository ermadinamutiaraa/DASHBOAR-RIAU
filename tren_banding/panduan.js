(()=>{
 if(window.riauHelp)return;
 const style=document.createElement('style');
 style.textContent=`
 button.ri-open,button.ri-close{display:inline-flex!important;align-items:center;justify-content:center;cursor:pointer;font:italic 700 16px/1 Georgia,serif!important;background:#edf5ff!important;border:1px solid #cadff4!important;color:#1555a5!important;border-radius:50%!important;padding:0!important;width:27px!important;height:27px!important;flex:none!important;min-width:27px!important;min-height:27px!important;transition:opacity .13s,color .13s,background .13s;z-index:6}
 button.ri-open:hover,button.ri-open:focus-visible,button.ri-close:hover{color:white!important;background:#1b62cd!important;border-color:#1b62cd!important}
 button.ri-open:focus-visible,button.ri-close:focus-visible,.ri-sheet a:focus-visible{outline:3px solid #44b5e7!important;outline-offset:2px}
 @media(hover:hover) and (pointer:fine) and (min-width:761px){
 button.ri-open{opacity:0}
 .ri-zone:is(:hover,:focus-within) button.ri-open,button.ri-open:is(:hover,:focus-visible),[data-testid=stVerticalBlock]:is(:hover,:focus-within)>.stElementContainer .ri-zone:not(article)>.ri-open{opacity:1}
 }
 @media(hover:none),(max-width:760px){button.ri-open{width:31px!important;height:31px!important}}
 .ri-zone{position:relative}
 .ri-zone.ri-anchor{padding-right:36px!important}
 .ri-anchor>.ri-open,article.concept-metric>.ri-open{position:absolute;right:1px;top:0}
 article.concept-metric>.ri-open{right:5px;top:5px}
 .concept-metric:has(.ri-open){position:relative!important}
 @media(hover:none),(max-width:760px){article.concept-metric>.ri-open{top:3px;right:3px;transform:scale(.84)}.concept-metric .kpi-heading{padding-right:22px}}
 .ri-sheet{--ink-r:#102748;--sub-r:#425971;--look-r:#eef6ff;--ref-r:#165ab9;--edge-r:#d8e3ef;color:var(--ink-r);background:#fff;position:fixed;inset:0;max-width:calc(100vw - 20px);width:470px;height:fit-content;max-height:calc(100dvh - 22px);margin:auto;border:1px solid var(--edge-r);border-radius:17px;box-shadow:0 25px 80px #04173144;box-sizing:border-box;overflow:auto;overscroll-behavior:contain;padding:0;text-align:left;font:400 14px/1.48 var(--ui,'Plex Riau'),Plex,system-ui,sans-serif;letter-spacing:0;color-scheme:light}
 .ri-sheet.ri-dark{--ink-r:#f4f9ff;--sub-r:#c8d7eb;--ref-r:#97cdff;--look-r:#183753;--edge-r:#354c65;background:#10253a;color-scheme:dark}
 .ri-sheet::backdrop{background:rgba(7,25,48,.42);backdrop-filter:blur(2px)}
 .ri-sheet .ri-header{display:flex;gap:14px;align-items:flex-start;justify-content:space-between;padding:18px 22px 12px;position:sticky;top:0;background:inherit;border-top:4px solid #099f9b;z-index:1}
 .ri-label{font-size:10px;color:var(--ref-r);font-weight:700;letter-spacing:.14em;text-transform:uppercase}
 .ri-title{font-size:21px;font-weight:700;line-height:1.2;margin:5px 0 0;letter-spacing:-.025em}
 .ri-sheet .ri-close{font:400 23px/1 system-ui!important}
 .ri-content{padding:0 22px 20px}
 .ri-summary{border-radius:10px;background:var(--look-r);padding:13px 15px;font-size:15px;font-weight:600}
 .ri-block{margin-top:13px;color:var(--sub-r)}
 .ri-h{font-size:13px;font-weight:700;color:var(--ink-r);margin-bottom:3px}
 .ri-meaning .ri-desc{color:var(--ink-r);line-height:1.5}.ri-meaning .ri-h{color:var(--ref-r)}
 .ri-refs{margin-top:15px;padding-top:11px;border-top:1px solid var(--edge-r);font-size:12.5px}
 .ri-refs a{display:block;padding:4px 0;color:var(--ref-r)!important;text-decoration:none!important;overflow-wrap:anywhere;font-weight:600}
 .ri-refs a:hover{text-decoration:underline!important}
 @media(max-height:520px),(max-width:500px){.ri-sheet .ri-header{padding:10px 15px}.ri-content{padding:0 15px 13px}.ri-title{font-size:17px}.ri-summary{font-size:14px;padding:9px 12px}.ri-block{margin-top:10px;font-size:13px}}
 `;
 document.head.appendChild(style);
 function make(tag,cls,value){const x=document.createElement(tag);x.className=cls;if(value!=null)x.textContent=value;return x}
 function open(d,trigger){
  const dialog=make('dialog','ri-sheet'+(d.dark?' ri-dark':''));
  dialog.setAttribute('aria-labelledby','ri-title');
  const h=make('div','ri-header'),titles=make('div',''),title=make('div','ri-title',d.title);
  title.id='ri-title';title.setAttribute('role','heading');title.setAttribute('aria-level','2');
  titles.append(make('div','ri-label','Panduan grafik'),title);
  const close=make('button','ri-close','×');close.type='button';close.setAttribute('aria-label','Tutup panduan');close.onclick=()=>dialog.close();h.append(titles,close);
  const content=make('div','ri-content');
  content.append(make('div','ri-summary',d.summary));
  for(const [label,txt] of [['Apa artinya?',d.meaning],['Cara membaca',d.read],['Bisa digunakan untuk',d.use],['Perlu diingat',d.note],['Sumber data',d.source||d.links?.length]]){
   if(!txt)continue;
   const ref=label==='Sumber data',part=make('div','ri-block'+(ref?' ri-refs':label==='Apa artinya?'?' ri-meaning':''));
   part.append(make('div','ri-h',label));
   if(typeof txt==='string')part.append(make('div','ri-desc',txt));
   if(ref)for(const [n,url] of d.links||[]){if(!url.startsWith('https://'))continue;const a=make('a','',n+' ↗');a.href=url;a.target='_blank';a.rel='noopener noreferrer';part.append(a)}
   content.append(part);
  }
  dialog.append(h,content);document.body.append(dialog);
  dialog.addEventListener('click',ev=>{if(ev.target===dialog){const r=dialog.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)dialog.close()}});
  dialog.onclose=()=>{dialog.remove();if(trigger?.isConnected)trigger.focus({preventScroll:true})};
  dialog.showModal();dialog.scrollTop=0;
  if(window.frameElement)window.frameElement.scrollIntoView({block:"nearest",inline:"nearest"});
 }
 function button(name,fn){
  const b=make('button','ri-open','i');b.type='button';b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-label','Panduan grafik '+name);b.title='Interpretasi, kegunaan, dan sumber';
  b.onclick=e=>{e.stopPropagation();open(fn(),b)};return b
 }
 document.addEventListener('click',ev=>{
  const b=ev.target.closest?.('button[data-baca]');if(!b)return;
  const data=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(b.dataset.baca),c=>c.charCodeAt(0))));
  open(data,b)
 });
 const kategori=v=>v>=80?"sangat tinggi":v>=70?"tinggi":v>=60?"sedang":"rendah";
 window.riauHelp={button,open,kategori};
})();
