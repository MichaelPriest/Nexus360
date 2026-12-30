import React,{useState} from 'react';

type Candidate={update_id:number;version:number;size_bytes:number;compatibility:'unverified'};
type Review={format:'nexus-tu-review-v1';source:'xboxunity-user-supplied-metadata';request_context:{title_id:string;base_version:string;media_id:string|null};source_authenticated:false;install_allowed:false;items:Candidate[]};
const limit=512*1024;
function keys(value:unknown,expected:string):boolean{
  return value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).sort().join(',')===expected;
}
function hex(value:unknown,nonzero=false):boolean{
  return typeof value==='string'&&/^[0-9A-F]{8}$/.test(value)&&(!nonzero||value!=='00000000');
}
function uint(value:unknown,min:number):boolean{
  return typeof value==='number'&&Number.isInteger(value)&&value>=min&&value<=0xffffffff;
}
export function parseTuReview(raw:string):Review{
  if(new TextEncoder().encode(raw).length>limit)throw Error('Relatório excede limite');
  const doc=JSON.parse(raw);
  if(!keys(doc,'format,install_allowed,items,request_context,source,source_authenticated')||
    doc.format!=='nexus-tu-review-v1'||doc.source!=='xboxunity-user-supplied-metadata'||
    doc.source_authenticated!==false||doc.install_allowed!==false||!Array.isArray(doc.items)||doc.items.length>256)throw Error('Relatório inválido');
  const c=doc.request_context;
  if(!keys(c,'base_version,media_id,title_id')||!hex(c.title_id,true)||!hex(c.base_version)||(c.media_id!==null&&!hex(c.media_id,true)))throw Error('Identidade inválida');
  const ids=new Set<number>();
  for(const row of doc.items){
    if(!keys(row,'compatibility,size_bytes,update_id,version')||!uint(row.update_id,1)||!uint(row.version,0)||
      !uint(row.size_bytes,1)||row.compatibility!=='unverified'||ids.has(row.update_id))throw Error('TU inválida');
    ids.add(row.update_id);
  }
  return doc as Review;
}

export function TitleUpdateReview(){
  const [report,setReport]=useState<Review|null>(null);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState('');
  const [page,setPage]=useState(0);
  async function choose(file:File|undefined){
    if(!file||loading)return;
    setLoading(true);setError('');
    try{
      if(file.size>limit)throw Error('Limite excedido');
      setReport(parseTuReview(await file.text()));setPage(0);
    }catch{setError('Relatório TU inválido. Confira o formato nexus-tu-review-v1.');}
    finally{setLoading(false);}
  }
  return <section className="panel tu-review">
    <div className="panel-head"><h2>XboxUnity • Title Updates</h2>{report&&<span className="count">{report.items.length}</span>}</div>
    <p>Consulta offline. Importe um relatório de metadados; nenhum download ou instalação é permitido.</p>
    <label className="source-import">Importar relatório TU<input type="file" accept=".json,application/json" disabled={loading} onChange={e=>{const f=e.currentTarget.files?.[0];e.currentTarget.value='';void choose(f);}}/></label>
    {error&&<p role="alert">{error}</p>}
    {report&&<>
      <div className="tu-context">
        <div><small>Title ID</small><strong>{report.request_context.title_id}</strong></div>
        <div><small>BaseVersion</small><strong>{report.request_context.base_version}</strong></div>
        <div><small>Media ID</small><strong>{report.request_context.media_id??'Não informado'}</strong></div>
      </div>
      <p role="status">Compatibilidade não verificada</p>
      <p>{report.items.length} candidato(s)</p>
      {report.items.slice(page*6,page*6+6).map(item=><div className="inventory-row" key={item.update_id}>
        <div className="device-text"><strong>TU • versão {item.version}</strong><small>ID {item.update_id} · {(item.size_bytes/1048576).toFixed(2)} MiB</small></div>
        <small>Somente consulta</small>
      </div>)}
      <div className="actions store-pagination">
        {report.items.length>6&&<><button disabled={page===0} onClick={()=>setPage(page-1)}>Anterior</button><button disabled={(page+1)*6>=report.items.length} onClick={()=>setPage(page+1)}>Próxima</button></>}
        <button disabled={loading} onClick={()=>{setReport(null);setPage(0);setError('');}}>Limpar relatório</button>
      </div>
    </>}
  </section>;
}
