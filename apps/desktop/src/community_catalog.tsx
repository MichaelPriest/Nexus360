import React, {useEffect,useState} from 'react';
import {invoke} from '@tauri-apps/api/core';
import {StoreArtwork} from './store_artwork';

type CommunityItem={item_id:string;title:string;kind:string;state:string};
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
const labels:Record<string,string>={port:'Port',homebrew:'Homebrew',emulator:'Emulador',plugin:'Plugin',xbox360:'Xbox 360',requires_assets:'Requer arquivos originais',unverified:'Aguardando verificação',requires_pc:'Biblioteca local',no_release:'Sem versão disponível'};
export function CommunityCatalog(){
  const [omni,setOmni]=useState<CommunityItem[]>([]);
  const [godsend,setGodsend]=useState<CommunityItem[]>([]);
  const [source,setSource]=useState<'omni360'|'godsend-local'>('omni360');
  const [query,setQuery]=useState('');
  const [page,setPage]=useState(0);
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(false);
  useEffect(()=>{
    let live=true;
    invoke<string>('community_omni_manifest').then(raw=>{if(live)setOmni(parseCommunityCatalog(raw,'omni360'));})
      .catch(()=>{if(live)setError('Catálogo Omni360 indisponível.');});
    return ()=>{live=false;};
  },[]);
  const results=(source==='omni360'?omni:godsend).filter(row=>row.title.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()));
  async function importFile(file:File|undefined){
    if(!file||loading)return;
    setLoading(true);setError('');
    try{
      if(file.size>2*1024*1024)throw Error('Arquivo excede limite');
      setGodsend(parseCommunityCatalog(await file.text(),'godsend-local'));setPage(0);setQuery('');
    }catch{setError('Manifesto GODSend inválido.');}finally{setLoading(false);}
  }
  return <section className="panel community-catalog">
    <div className="panel-head"><h2>Catálogos da comunidade</h2><span className="count">{results.length}</span></div>
    <div className="source-tabs" aria-label="Fonte do catálogo">
      <button aria-pressed={source==='omni360'} onClick={()=>{setSource('omni360');setPage(0);setQuery('');setError('');}}>Omni360 <span>{omni.length}</span></button>
      <button aria-pressed={source==='godsend-local'} onClick={()=>{setSource('godsend-local');setPage(0);setQuery('');setError('');}}>GODSend <span>{godsend.length}</span></button>
    </div>
    <p>{source==='omni360'?'Ports e homebrew • catálogo revisado • somente consulta':'Biblioteca do Aurora importada localmente • sem ofertas de download'}</p>
    {source==='godsend-local'&&<label className="source-import">Importar manifesto GODSend<input type="file" accept=".json,application/json" disabled={loading} onChange={e=>{const file=e.currentTarget.files?.[0];e.currentTarget.value='';void importFile(file);}}/><small>Converta o content.db usando o utilitário do Nexus360.</small></label>}
    <label>Buscar no catálogo<input value={query} maxLength={200} onChange={e=>{setQuery(e.target.value);setPage(0);}}/></label>
    {error&&<p role="alert">{error}</p>}
    <p>{results.length} resultado(s)</p>
    <div className="store-cover-grid">{results.slice(page*6,page*6+6).map(item=><article className="store-cover-card" key={source+'/'+item.item_id}>
      <StoreArtwork provider={source} id={item.item_id} title={item.title}/>
      <div className="store-card-details"><strong>{item.title}</strong><small>{labels[item.kind]}</small><small>{labels[item.state]}</small></div>
    </article>)}</div>
    {results.length===0&&<p>Nenhum item neste catálogo.</p>}
    {results.length>6&&<div className="actions store-pagination"><button disabled={page===0} onClick={()=>setPage(page-1)}>Anterior</button><button disabled={(page+1)*6>=results.length} onClick={()=>setPage(page+1)}>Próxima</button></div>}
  </section>;
}
