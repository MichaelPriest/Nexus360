import React, {useEffect,useState} from 'react';
import {invoke} from '@tauri-apps/api/core';
import {StoreArtwork} from './store_artwork';

type CommunityItem={item_id:string;title:string;kind:string;state:string};
type Source='omni360'|'godsend-local'|'godstix';
type RemoteSource=Exclude<Source,'omni360'>;
type RemotePage={items:CommunityItem[];total:number;offset:number;next_offset:number|null};
export function parseCommunityCatalog(raw:string,provider:'omni360'|'godsend-local'):CommunityItem[]{
  if(new TextEncoder().encode(raw).length>2*1024*1024)throw Error('Catálogo excede limite');
  const doc=JSON.parse(raw);
  if(doc?.version!==1||doc.provider_id!==provider||!Array.isArray(doc.items)||doc.items.length>4096)throw Error('Fonte inválida');
  const ids=new Set<string>();
  return doc.items.map((row:CommunityItem)=>{
    if(!row||Object.keys(row).sort().join(',')!=='item_id,kind,state,title'||
      typeof row.item_id!=='string'||!/^[A-Za-z0-9_-]{1,64}$/.test(row.item_id)||ids.has(row.item_id)||
      typeof row.title!=='string'||!row.title.trim()||Array.from(row.title).length>200||/[\x00-\x1f\x7f]/.test(row.title)||
      !['port','homebrew','emulator','plugin','xbox360'].includes(row.kind)||
      !['unverified','requires_assets','requires_pc','no_release'].includes(row.state)||
      (provider==='godsend-local'&&(row.kind!=='xbox360'||row.state!=='requires_pc')))throw Error('Registro inválido');
    ids.add(row.item_id);
    return {item_id:row.item_id,title:row.title,kind:row.kind,state:row.state};
  });
}
const labels:Record<string,string>={port:'Port',homebrew:'Homebrew',emulator:'Emulador',plugin:'Plugin',xbox360:'Xbox 360',xbox:'Xbox original',xbla:'Arcade',xblig:'Indie',dlc:'DLC',tu:'Atualização',requires_assets:'Requer arquivos originais',unverified:'Aguardando verificação',requires_pc:'Biblioteca local',no_release:'Sem versão disponível'};
async function fetchRemote(provider:RemoteSource,offset:number):Promise<RemotePage>{
  // The Rust IPC validates and authorizes this fixed discovery route. Never
  // accepts a download URL or an alternate endpoint from the catalog.
  const page=await invoke<RemotePage>('read_store_discovery',{query:{offset,query:'',kind:null,provider}});
  if(!Array.isArray(page.items)||page.items.some(row=>{const x=row as CommunityItem&{provider_id?:string;installable?:boolean};return x.provider_id!==provider||x.installable!==false;}))throw Error('Fonte divergente');
  return page;
}
export function CommunityCatalog({sessionKey,artworkEnabled=false}:{sessionKey?:string;artworkEnabled?:boolean}){
  const [omni,setOmni]=useState<CommunityItem[]>([]);
  const [godsend,setGodsend]=useState<CommunityItem[]>([]);
  const [source,setSource]=useState<Source>('omni360');
  const [query,setQuery]=useState('');
  const [page,setPage]=useState(0);
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(false);
  const [advanced,setAdvanced]=useState(false);
  const [remote,setRemote]=useState<Partial<Record<RemoteSource,RemotePage>>>({});
  const [failed,setFailed]=useState<Partial<Record<RemoteSource,boolean>>>({});
  const [refresh,setRefresh]=useState(0);
  const [offsets,setOffsets]=useState<Record<RemoteSource,number>>({'godsend-local':0,godstix:0});
  useEffect(()=>{
    let live=true;
    invoke<string>('community_omni_manifest').then(raw=>{if(live)setOmni(parseCommunityCatalog(raw,'omni360'));})
      .catch(()=>{if(live)setError('Catálogo Omni360 indisponível.');});
    return ()=>{live=false;};
  },[]);
  useEffect(()=>{
    let live=true;
    setRemote({});setFailed({});
    if(sessionKey)for(const provider of ['godsend-local','godstix'] as const){
      fetchRemote(provider,offsets[provider]).then(result=>{if(live)setRemote(old=>({...old,[provider]:result}));})
        .catch(()=>{if(live)setFailed(old=>({...old,[provider]:true}));});
    }
    return ()=>{live=false;};
  },[sessionKey,refresh,offsets]);
  function chooseSource(value:Source){setSource(value);setPage(0);setQuery('');setError('');setAdvanced(false);}
  const current=source==='omni360'?undefined:remote[source];
  const useRemote=!!current&&current.total>0;
  const results=(source==='omni360'?omni:useRemote&&current?current.items:source==='godsend-local'?godsend:[])
    .filter(row=>row.title.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()));
  const godsendCount=(remote['godsend-local']?.total||godsend.length)||remote['godsend-local']?.total;
  async function importFile(file:File|undefined){
    if(!file||loading)return;
    setLoading(true);setError('');
    try{
      if(file.size>2*1024*1024)throw Error('Arquivo excede limite');
      setGodsend(parseCommunityCatalog(await file.text(),'godsend-local'));setPage(0);setQuery('');
    }catch{setError('Manifesto GODSend inválido.');}finally{setLoading(false);}
  }
  return <section className="panel community-catalog">
    <div className="panel-head"><h2>Catálogos da comunidade</h2><span className="count">{useRemote?current?.total:results.length}</span></div>
    <div className="source-tabs" aria-label="Fonte do catálogo">
      <button aria-pressed={source==='omni360'} onClick={()=>chooseSource('omni360')}>Omni360 <span>{omni.length}</span></button>
      <button aria-pressed={source==='godsend-local'} onClick={()=>chooseSource('godsend-local')}>GODSend <span>{godsendCount??'—'}</span></button>
      <button aria-pressed={source==='godstix'} onClick={()=>chooseSource('godstix')}>GODStix <span>{remote.godstix?.total??'—'}</span></button>
    </div>
    <p>{source==='omni360'?'Ports e homebrew • catálogo embarcado • somente consulta':source==='godsend-local'?'Biblioteca GODSend anunciada pela sessão.':'GODStix • catálogo de metadados anunciado pela sessão; API direta não verificada.'}</p>
    {source!=='omni360'&&<>
      {!sessionKey&&<p>Disponível quando um serviço autenticado anunciar esta fonte.</p>}
      {sessionKey&&!current&&!failed[source]&&<p>Consultando fonte…</p>}
      {failed[source]&&<p>Fonte indisponível.</p>}
      {current?.total===0&&<p>Nenhum catálogo anunciado para esta fonte.</p>}
      {sessionKey&&<button onClick={()=>{setOffsets(old=>({...old,[source]:0}));setRefresh(n=>n+1);setPage(0);}}>Atualizar fonte</button>}
    </>}
    {source==='godsend-local'&&<>
      <button onClick={()=>setAdvanced(!advanced)}>{advanced?'Ocultar opções locais':'Opções locais'}</button>
      {advanced&&<label className="source-import">Importar manifesto GODSend<input type="file" accept=".json,application/json" disabled={loading} onChange={e=>{const file=e.currentTarget.files?.[0];e.currentTarget.value='';void importFile(file);}}/></label>}
    </>}
    <label>{useRemote?'Buscar nesta página':'Buscar no catálogo'}<input value={query} maxLength={200} onChange={e=>{setQuery(e.target.value);setPage(0);}}/></label>
    {error&&<p role="alert">{error}</p>}
    <p>{useRemote?current?.total:results.length} resultado(s){useRemote?' na fonte':''}</p>
    <div className="store-cover-grid">{results.slice(page*6,page*6+6).map(item=><article className="store-cover-card" key={source+'/'+item.item_id}>
      <StoreArtwork provider={source} id={item.item_id} title={item.title} remoteEnabled={artworkEnabled}/>
      <div className="store-card-details"><strong>{item.title}</strong><small>{labels[item.kind]}</small><small>{labels[item.state]}</small></div>
    </article>)}</div>
    {results.length===0&&<p>Nenhum item neste catálogo.</p>}
    {results.length>6&&<div className="actions store-pagination"><button disabled={page===0} onClick={()=>setPage(page-1)}>Anterior</button><button disabled={(page+1)*6>=results.length} onClick={()=>setPage(page+1)}>Próxima</button></div>}
    {source!=='omni360'&&current&&current.total>50&&<div className="actions store-pagination">
      <button disabled={current.offset===0} onClick={()=>{setPage(0);setOffsets(old=>({...old,[source]:Math.max(0,current.offset-50)}));}}>Página da fonte anterior</button>
      <button disabled={current.next_offset===null} onClick={()=>{setPage(0);setOffsets(old=>({...old,[source]:current.next_offset??0}));}}>Próxima página da fonte</button>
    </div>}
  </section>;
}
