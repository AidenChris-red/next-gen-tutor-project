const el=id=>document.getElementById(id);
let data='',urls=[];
function clearResults(){
  urls.forEach(u=>URL.revokeObjectURL(u));
  urls=[];
  el('result').replaceChildren();
}
async function run(inspect){
  clearResults();
  el('controls').disabled=true;
  el('status').textContent='처리 중 / Processing…';
  el('bar').value=inspect?1:2;
  try{
    const file=el('file').files[0];
    if(!file || file.size>10485760)throw Error('파일 선택 / Choose file ≤ 10 MiB');
    if(inspect){
      const reader=new FileReader();
      data=await new Promise((resolve,reject)=>{
        reader.onload=()=>resolve(reader.result.split(',')[1]);
        reader.onerror=()=>reject(Error('Read failed'));
        reader.readAsDataURL(file);
      });
    }
    const args={name:file.name,data};
    for(const id of ['mode','level','pages','count','focus','lang','format'])args[id]=el(id).value;
    if(inspect)args.mode='inspect';
    const res=await fetch('/study',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(args)});
    const obj=await res.json();
    if(!res.ok)throw Error(obj.error);
    el('bar').value=inspect?2:3;
    el('status').textContent=inspect?obj.pages.length+' 쪽 / pages':'완료 / Ready';
    if(inspect){
      el('go').disabled=false;
      const pre=document.createElement('pre');
      pre.textContent=obj.pages.map((p,i)=>(i+1)+'　'+p).join('\n\n');
      el('result').append(pre);
    }else for(const [role,item] of Object.entries(obj.docs)){
      const a=document.createElement('a'),block=document.createElement('details'),title=document.createElement('summary'),pre=document.createElement('pre');
      a.download=role+'.'+args.format;
      a.textContent='↓ '+a.download;
      a.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(item.bytes),c=>c.charCodeAt(0))]));
      urls.push(a.href);
      title.textContent=role;
      pre.textContent=item.preview;
      block.open=role!=='teacher';
      block.append(title,pre);
      el('result').append(block,a);
    }
  }catch(e){el('bar').value=0;el('status').textContent=e.message}
  finally{el('controls').disabled=false}
}
el('file').onchange=()=>{el('go').disabled=true;el('pages').value='all';run(true)};
el('go').onclick=()=>run(false);
