import React,{useEffect,useState} from 'react';
import {invoke} from '@tauri-apps/api/core';

const prefix='nexus360.store-cover.v1:';
const inputLimit=4*1024*1024;
const storedLimit=180*1024;
const totalLimit=3*1024*1024;
const maxCovers=48;
export function coverKey(provider:string,id:string):string{
  if(!/^[A-Za-z0-9_-]{1,64}$/.test(provider)||!/^[A-Za-z0-9_.-]{1,96}$/.test(id))throw Error('Identidade inválida');
  return prefix+provider+'/'+id;
}
function readCover(key:string):string|null{
  try{
    const raw=localStorage.getItem(key);
    return raw&&raw.length<=storedLimit&&/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(raw)?raw:null;
  }catch{return null;}
}
function persist(key:string,data:string){
  let count=0,used=0;
  for(let i=0;i<localStorage.length;i++){
    const k=localStorage.key(i);
    if(k?.startsWith(prefix)&&k!==key){count++;used+=(localStorage.getItem(k)||'').length;}
  }
  if(data.length>storedLimit||count>=maxCovers||used+data.length>totalLimit)throw Error('Limite de armazenamento');
  localStorage.setItem(key,data);
}
function safeDimensions(w:number,h:number):boolean{
  return w>0&&h>0&&w<=4096&&h<=4096&&w*h<=12000000;
}
export function dimensions(bytes:Uint8Array):[number,number]{
  if(bytes.length<24||bytes.length>inputLimit)throw Error('Imagem inválida');
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if([137,80,78,71,13,10,26,10].every((v,i)=>bytes[i]===v)&&view.getUint32(8)===13&&String.fromCharCode(...bytes.slice(12,16))==='IHDR'){
    const w=view.getUint32(16),h=view.getUint32(20);
    if(!safeDimensions(w,h))throw Error('Dimensões inválidas');
    return [w,h];
  }
  if(bytes[0]!==255||bytes[1]!==216||bytes[2]!==255)throw Error('Use PNG ou JPEG');
  let at=2;
  const sof=new Set([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf]);
  while(at+4<bytes.length){
    if(bytes[at++]!==255)throw Error('JPEG inválido');
    while(at<bytes.length&&bytes[at]===255)at++;
    const marker=bytes[at++];
    if(marker===0xda||marker===0xd9||at+2>bytes.length)break;
    const size=view.getUint16(at);
    if(size<2||at+size>bytes.length)throw Error('JPEG inválido');
    if(sof.has(marker)){
      if(size<8)throw Error('JPEG inválido');
      const h=view.getUint16(at+3),w=view.getUint16(at+5);
      if(!safeDimensions(w,h))throw Error('Dimensões inválidas');
      return [w,h];
    }
    at+=size;
  }
  throw Error('Dimensões não encontradas');
}
async function normalize(file:File):Promise<string>{
  if(file.size>inputLimit)throw Error('Limite de 4 MiB');
  const bytes=new Uint8Array(await file.arrayBuffer());
  dimensions(bytes);
  const bitmap=await createImageBitmap(new Blob([bytes],{type:bytes[0]===137?'image/png':'image/jpeg'}));
  try{
    if(!safeDimensions(bitmap.width,bitmap.height))throw Error('Dimensões inválidas');
    const scale=Math.min(1,320/bitmap.width,440/bitmap.height);
    const canvas=document.createElement('canvas');
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));
    const ctx=canvas.getContext('2d');if(!ctx)throw Error('Canvas indisponível');
    ctx.fillStyle='#0b1713';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
    return canvas.toDataURL('image/jpeg',0.8);
  }finally{bitmap.close();}
}
export function StoreArtwork({provider,id,title,remoteEnabled=false}:{provider:string;id:string;title:string;remoteEnabled?:boolean}){
  const key=coverKey(provider,id);
  const [art,setArt]=useState<string|null>(()=>readCover(key));
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [remote,setRemote]=useState<string|null>(null);
  useEffect(()=>{
    let live=true;
    const local=readCover(key);
    setArt(local);setRemote(null);setError('');
    if(remoteEnabled&&!local){
      void invoke<number[]>('read_store_artwork',{provider,item:id}).then(values=>{
        if(!live||!Array.isArray(values)||values.length>96*1024||values.some(v=>!Number.isInteger(v)||v<0||v>255))return;
        const bytes=new Uint8Array(values);
        const [w,h]=dimensions(bytes);
        if(bytes[0]!==137||w>320||h>440)return;
        let binary='';
        for(const b of bytes)binary+=String.fromCharCode(b);
        if(live)setRemote('data:image/png;base64,'+btoa(binary));
      }).catch(()=>{/* absent or invalid session artwork */});
    }
    return ()=>{live=false;};
  },[key,provider,id,remoteEnabled]);
  async function choose(file:File|undefined){
    if(!file||busy)return;
    setBusy(true);setError('');
    try{const data=await normalize(file);persist(key,data);setArt(data);}
    catch{setError('Capa inválida ou armazenamento cheio.');}
    finally{setBusy(false);}
  }
  function remove(){try{localStorage.removeItem(key);setArt(null);setError('');}catch{setError('Falha ao remover capa.');}}
  return <div className="store-art">
    <div className="store-art-image">
      {art||remote?<img src={art??remote??undefined} alt={'Capa de '+title} onError={()=>{if(art)setArt(null);else setRemote(null);}}/>:<div className="store-art-placeholder"><span aria-hidden="true">◇</span><small>Sem capa</small></div>}
    </div>
    <div className="store-art-actions">
      <label className="store-art-picker">Escolher capa<input type="file" accept="image/png,image/jpeg,.png,.jpg,.jpeg" aria-label={'Escolher capa de '+title} disabled={busy} onChange={e=>{const file=e.currentTarget.files?.[0];e.currentTarget.value='';void choose(file);}}/></label>
      {art&&<button disabled={busy} onClick={remove} aria-label={'Remover capa de '+title}>Remover</button>}
    </div>
    {!art&&remote&&<small>Capa da sessão</small>}
    {error&&<small role="alert">{error}</small>}
  </div>;
}
