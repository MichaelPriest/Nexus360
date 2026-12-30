import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { invoke, Channel } from '@tauri-apps/api/core';
import './style.css';
import { CommunityCatalog } from './community_catalog';
import { TitleUpdateReview } from './title_update_review';
import { StoreArtwork } from './store_artwork';

type Device = {
  host: string; port: number; name: string; mode: string; pairing_available: boolean;
};
type Section = 'library'|'files'|'dashboards'|'plugins'|'downloads';
type Screen = 'connection' | 'about' | 'store' | 'companion' | 'activity' | 'player' | Section;
type DirectItem={id:string;title:string;version:string;filename:string;size_bytes:number;sha256:string;requires_assets:boolean};
type StoreFilters = {query:string; kind:string; provider:string};
type StoreItem = {provider_id:string;item_id:string;title:string;kind:string;state:string;installable:false};
type StorePage = {items:StoreItem[];total:number;offset:number;next_offset:number|null};
const emptyFilters:StoreFilters={query:'',kind:'',provider:''};
const storeKinds:Record<string,string>={xbox360:'Xbox 360',xbox:'Xbox original',xbla:'Arcade',xblig:'Indie',dlc:'DLC',tu:'Atualizações',homebrew:'Homebrew',emulator:'Emuladores',plugin:'Plugins',port:'Ports'};
const storeStates:Record<string,string>={unverified:'Aguardando verificação',requires_pc:'Requer computador',requires_assets:'Requer arquivos originais',no_release:'Sem versão disponível'};
type InventoryItem = {id:string|null; name:string; kind:string|null; size_bytes:number|null; sha256:string|null};
type Inventory = {section:Section; source:string; truncated:boolean; items:InventoryItem[]};
type TransferProgress={received:number;total:number};
type Receipt={name:string;sha256:string;size_bytes:number;local_path:string};
const sections: {id:Section; label:string; icon:string; desc:string}[] = [
  {id:'library', label:'Biblioteca', icon:'▦',desc:'Jogos informados pelo proprietário'},
  {id:'files',label:'Arquivos',icon:'▤',desc:'Metadados da pasta autorizada'},
  {id:'dashboards',label:'Dashboards',icon:'▣',desc:'Inventário de dashboards informado'},
  {id:'plugins',label:'Plugins',icon:'◇',desc:'Inventário de plugins informado'},
  {id:'downloads',label:'Downloads',icon:'↓',desc:'Ofertas de arquivos para consulta'}
];
const byteLabel = (bytes:number|null) => bytes===null?'—':bytes<1024?bytes+' B':bytes<1048576?(bytes/1024).toFixed(1)+' KiB':(bytes/1048576).toFixed(1)+' MiB';
const sourceLabel = (source:string) => ({owner_manifest:'Manifesto do proprietário',local_share:'Pasta autorizada do PC',local_offers:'Ofertas do PC',simulator:'Dados fictícios do simulador'}[source]??'Origem indisponível');
type Status = { mode:string; endpoint:string; dashboard:string|null; title:string|null; cpu_c:number|null; gpu_c:number|null; storage_bytes:number|null; capabilities:Section[];store_discovery:boolean; store_artwork?:boolean; companion_controls_simulated:boolean; activity_simulated:boolean; player_simulated:boolean };
type MediaCommand = 'play'|'pause'|'stop'|'forward'|'rewind';
type CompanionSnapshot = {mode:'simulator';keyboard_open:boolean;media:{
  state:'playing'|'paused'|'stopped';position_seconds:number;duration_seconds:number;
}};
const activityLabels={input_received:'Comando de controle recebido',media_changed:'Comando de mídia recebido',
  keyboard_submitted:'Texto de teste recebido',download_changed:'Fila simulada atualizada'};
type PlayerSnapshot={mode:'simulator';player:{name:string;gamerscore:number};recent_games:{id:string;name:string;earned_score:number;total_score:number;unlocked:number;total:number}[]};
type ActivityEvent={sequence:number;kind:keyof typeof activityLabels};
type ActivityPage={mode:'simulator';items:ActivityEvent[];next_cursor:number;gap:boolean};
const mediaLabels={playing:'Reproduzindo',paused:'Pausado',stopped:'Parado'};
const mediaActions:{command:MediaCommand;label:string;icon:string}[]=[
  {command:'rewind',label:'Voltar 15 s',icon:'⏮'},
  {command:'play',label:'Reproduzir',icon:'▶'},
  {command:'pause',label:'Pausar',icon:'Ⅱ'},
  {command:'stop',label:'Parar',icon:'■'},
  {command:'forward',label:'Avançar 15 s',icon:'⏭'},
];
const byteCount=(text:string)=>new TextEncoder().encode(text).length;
const validText=(text:string)=>byteCount(text)>0&&byteCount(text)<=256&&
  !Array.from(text).some(c=>{const n=c.codePointAt(0)!;return n<32||(n>=127&&n<=159)||(n>=0xd800&&n<=0xdfff);});
const value = (x: string|number|null) => x === null ? 'Não disponível' : String(x);
const temperature = (x: number|null) => x === null ? 'Não disponível' : x + ' °C';
function App() {
  const [screen, setScreen] = useState<Screen>('connection');
  const [devices, setDevices] = useState<Device[]>([]);
  const [busy, setBusy] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState('');
  const [host, setHost] = useState('');
  const [port, setPort] = useState('47360');
  const [validated, setValidated] = useState('');
  const [validating, setValidating] = useState(false);
  const [fingerprint, setFingerprint] = useState('');
  const [code, setCode] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [status, setStatus] = useState<Status|null>(null);
  const [operation, setOperation] = useState(false);
  const [inventory, setInventory] = useState<Inventory|null>(null);
  const [query, setQuery] = useState('');
  const [sort, setSort] = useState<'asc'|'desc'>('asc');
  const [inventoryBusy, setInventoryBusy] = useState(false);
  const [inventoryError, setInventoryError] = useState('');
  const [storePage,setStorePage]=useState<StorePage|null>(null);
  const [publicItems,setPublicItems]=useState<DirectItem[]>([]);
  const [publicError,setPublicError]=useState('');
  const [publicReceipt,setPublicReceipt]=useState<Receipt|null>(null);
  const [storeFilters,setStoreFilters]=useState<StoreFilters>(emptyFilters);
  const [appliedFilters,setAppliedFilters]=useState<StoreFilters>(emptyFilters);
  const [companion,setCompanion]=useState<CompanionSnapshot|null>(null);
  const [keyboardText,setKeyboardText]=useState('');
  const [companionNotice,setCompanionNotice]=useState('');
  const companionEnabled=status?.mode==='simulator'&&status.companion_controls_simulated;
  function clearCompanion(){setCompanion(null);setKeyboardText('');setCompanionNotice('');}
  async function runCompanion(command?:MediaCommand,sendText=false){
    if(!companionEnabled||operation||inventoryBusy||transfer!==null)return;
    if(sendText&&(!companion?.keyboard_open||!validText(keyboardText)))return;
    setScreen('companion');setInventory(null);setStorePage(null);setOffer(null);
    setInventoryError('');setCompanionNotice('');setInventoryBusy(true);
    try{
      if(sendText){
        await invoke('companion_text',{text:keyboardText});
        setKeyboardText('');setCompanionNotice('Texto recebido pelo simulador.');
      }
      const next=command?await invoke<CompanionSnapshot>('companion_media',{command}):
        await invoke<CompanionSnapshot>('read_companion');
      setCompanion(next);
    }catch{
      setCompanion(null);setKeyboardText('');
      setInventoryError('Não foi possível confirmar a operação de laboratório. Atualize a segunda tela.');
    }finally{setInventoryBusy(false);}
  }
  async function loadStore(offset:number, filters:StoreFilters) {
    if(!status?.store_discovery || operation || inventoryBusy || transfer!==null)return;
    clearCompanion();setScreen('store');setOffer(null);setInventory(null);setInventoryError('');setStorePage(null);setInventoryBusy(true);
    setAppliedFilters(filters);
    try{
      const page=await invoke<StorePage>('read_store_discovery',{query:{
        offset,query:filters.query.trim(),kind:filters.kind||null,provider:filters.provider.trim()||null,
      }});
      setStorePage(page);
    }catch(err){setInventoryError(typeof err==='string'?err:'Falha ao consultar a loja.');}
    finally{setInventoryBusy(false);}
  }
  function openStore(){
    clearCompanion();setScreen('store');setOffer(null);setInventory(null);setInventoryError('');
    setPublicError('');setStoreFilters(emptyFilters);setStorePage(null);
    void invoke<DirectItem[]>('public_store_items').then(setPublicItems).catch(()=>setPublicError('Catálogo público indisponível.'));
    if(status?.store_discovery)void loadStore(0,emptyFilters);
  }
  async function downloadPublic(item:DirectItem){
    if(transfer!==null||inventoryBusy||operation)return;
    setPublicError('');setPublicReceipt(null);setTransferError('');setCancelling(false);
    setTransfer({received:0,total:item.size_bytes});
    const channel=new Channel<TransferProgress>();
    channel.onmessage=p=>setTransfer(p);
    try{
      const receipt=await invoke<Receipt>('download_public_item',{id:item.id,progress:channel});
      setPublicReceipt(receipt);
    }catch(err){setPublicError(typeof err==='string'?err:'Falha no download público.');}
    finally{channel.onmessage=()=>{};setTransfer(null);setCancelling(false);}
  }
  const [offer, setOffer] = useState<InventoryItem|null>(null);
  const [transfer, setTransfer] = useState<TransferProgress|null>(null);
  const [cancelling,setCancelling]=useState(false);
  const [receipts,setReceipts]=useState<Receipt[]>([]);
  const [transferError,setTransferError]=useState('');
  const [player,setPlayer]=useState<PlayerSnapshot|null>(null);
  const [playerFailed,setPlayerFailed]=useState(false);
  const playerEnabled=status?.mode==='simulator'&&status.player_simulated;
  async function loadPlayer(){
    if(!playerEnabled||operation||inventoryBusy||transfer!==null)return;
    clearCompanion();setScreen('player');setInventory(null);setStorePage(null);setOffer(null);
    setPlayer(null);setPlayerFailed(false);setInventoryBusy(true);
    try{setPlayer(await invoke<PlayerSnapshot>('read_player'));}
    catch{setPlayerFailed(true);}
    finally{setInventoryBusy(false);}
  }
  useEffect(()=>{
    if(screen!=='player'||!playerEnabled){setPlayer(null);setPlayerFailed(false);}
  },[screen,playerEnabled]);
  const [activityEvents,setActivityEvents]=useState<ActivityEvent[]>([]);
  const [activityCursor,setActivityCursor]=useState(0);
  const [readThrough,setReadThrough]=useState(0);
  const [activityGap,setActivityGap]=useState(false);
  const [activityFailed,setActivityFailed]=useState(false);
  const activityEnabled=status?.mode==='simulator'&&status.activity_simulated;
  const unread=activityEvents.filter(event=>event.sequence>readThrough).length;
  async function loadActivity(reset=false) {
    if(!activityEnabled||operation||inventoryBusy||transfer!==null)return;
    const after=reset?0:activityCursor;
    clearCompanion();setScreen('activity');setInventory(null);setStorePage(null);setOffer(null);
    setInventoryError('');setActivityFailed(false);setInventoryBusy(true);
    if(reset){setActivityEvents([]);setActivityCursor(0);setReadThrough(0);setActivityGap(false);}
    try{
      const page=await invoke<ActivityPage>('read_activity',{after});
      setActivityEvents(old=>[...(reset?[]:old),...page.items].slice(-128));
      setActivityCursor(page.next_cursor);setActivityGap(old=>(!reset&&old)||page.gap);
    }catch{setActivityFailed(true);}
    finally{setInventoryBusy(false);}
  }
  useEffect(()=>{
    if(screen!=='activity'){
      setActivityEvents([]);setActivityCursor(0);setReadThrough(0);setActivityGap(false);setActivityFailed(false);
    }
  },[screen]);
  useEffect(()=>{
    if(screen!=='activity'||!activityEnabled||inventoryBusy||operation||transfer!==null||activityFailed)return;
    const timer=window.setInterval(()=>{if(document.visibilityState==='visible')void loadActivity();},8000);
    return ()=>window.clearInterval(timer);
  },[screen,activityEnabled,inventoryBusy,operation,transfer,activityFailed,activityCursor]);
  async function startDownload() {
    if(!offer?.id || !offer.sha256 || offer.size_bytes===null || transfer!==null ||
       inventory?.source!=='local_offers' || !status?.capabilities.includes('downloads')) return;
    const selected=offer; const total=offer.size_bytes;
    setOffer(null);setTransferError('');setCancelling(false);
    setTransfer({received:0,total});
    const channel=new Channel<TransferProgress>();
    channel.onmessage=p=>setTransfer(p);
    try {
      const receipt=await invoke<Receipt>('download_offer',{offer:{id:Number(selected.id),name:selected.name,size_bytes:selected.size_bytes,sha256:selected.sha256},progress:channel});
      setReceipts(old=>[receipt,...old].slice(0,32));
    } catch(err) {setTransferError(typeof err==='string'?err:'Falha na transferência.');}
    finally {channel.onmessage=()=>{};setTransfer(null);setCancelling(false);}
  }
  async function cancelDownload() {
    setCancelling(true);
    try {await invoke('cancel_transfer');} catch(err) {setTransferError(typeof err==='string'?err:'Falha ao solicitar cancelamento.');setCancelling(false);}
  }
  async function openInventory(section:Section) {
    if (!status?.capabilities.includes(section) || operation || inventoryBusy || transfer!==null) return;
    clearCompanion();setScreen(section);setStorePage(null);setOffer(null); setInventory(null); setInventoryError(''); setQuery(''); setInventoryBusy(true);
    try { setInventory(await invoke<Inventory>('read_inventory', {section})); }
    catch(err) { setInventoryError(typeof err==='string'?err:'Falha na consulta do inventário.'); }
    finally { setInventoryBusy(false); }
  }
  function goTo(screen:Screen) { clearCompanion();setStorePage(null);setOffer(null);setScreen(screen); setInventory(null); setInventoryError(''); }
  const selectedSection=sections.find(s=>s.id===screen);
  const filtered=inventory?.items.filter(x=>[x.name,x.id??'',x.kind??''].some(v=>v.toLocaleLowerCase('pt-BR').includes(query.toLocaleLowerCase('pt-BR').trim()))).sort((a,b)=>(sort==='asc'?1:-1)*a.name.localeCompare(b.name,'pt-BR'))??[];
  const locked = busy || validating || operation || status !== null;
  function resetIdentity() { setFingerprint(''); setCode(''); setConfirmed(false); setValidated(''); }
  async function pair(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError('');
    if (!confirmed || !validated || locked) return;
    setOperation(true);
    try {
      setStatus(await invoke<Status>('pair_console', {host, port:Number(port), fingerprint, code}));
    } catch (err) { setError(typeof err === 'string' ? err : 'Falha no pareamento.'); }
    finally { resetIdentity(); setOperation(false); }
  }
  async function refresh() {
    setOperation(true); setError('');
    try { setStatus(await invoke<Status>('refresh_status')); }
    catch (err) { setStatus(null); clearCompanion();setInventory(null); setStorePage(null); setError((typeof err === 'string' ? err : 'Falha de consulta.')+' Sessão local encerrada.'); }
    finally { setOperation(false); }
  }
  async function disconnect() {
    setOperation(true); setError('');
    try { await invoke('disconnect_console'); }
    catch (err) { setError(typeof err === 'string' ? err : 'Não foi possível confirmar a revogação remota.'); }
    finally { setStatus(null); clearCompanion();setInventory(null); setStorePage(null); resetIdentity(); setOperation(false); }
  }

  async function discover() {
    setBusy(true); setError(''); setDevices([]); setSearched(false);
    try {
      setDevices(await invoke<Device[]>('discover_consoles'));
      setSearched(true);
    } catch (err) {
      setError(typeof err === 'string' ? err : 'Não foi possível executar a descoberta nativa.');
    } finally { setBusy(false); }
  }
  async function validate(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setValidated(''); setError('');
    if (!/^\d{1,5}$/.test(port) || Number(port) < 1 || Number(port) > 65535) {
      setError('Informe uma porta entre 1 e 65535.'); return;
    }
    setValidating(true);
    try {
      setValidated(await invoke<string>('validate_endpoint', {host, port: Number(port)}));
    } catch (err) {
      setError(typeof err === 'string' ? err : 'Falha ao validar o endereço.');
    } finally { setValidating(false); }
  }
  return (
    <div className="shell">
      <aside>
        <div className="brand"><span className="mark" aria-hidden="true">N</span><span>NEXUS<span className="accent">360</span><small>DESKTOP</small></span></div>
        <div className="nav-label">Dispositivo</div>
        <nav aria-label="Menu principal">
          <button className={screen === 'connection' ? 'active' : ''} disabled={inventoryBusy||operation||transfer!==null} onClick={()=>goTo('connection')} aria-current={screen==='connection'?'page':undefined}><span aria-hidden="true">◉</span> Conexão</button>
          {sections.map(s=><button key={s.id} disabled={!status?.capabilities.includes(s.id)||operation||inventoryBusy||transfer!==null} className={screen===s.id?'active':''} onClick={()=>void openInventory(s.id)} aria-current={screen===s.id?'page':undefined}><span aria-hidden="true">{s.icon}</span> {s.label}</button>)}
          <button className={screen==='store'?'active':''} disabled={operation||inventoryBusy||transfer!==null}
            onClick={openStore} aria-current={screen==='store'?'page':undefined}><span aria-hidden="true">▧</span> Nexus Store</button>
          <button className={screen==='companion'?'active':''} disabled={!companionEnabled||operation||inventoryBusy||transfer!==null}
            onClick={()=>void runCompanion()} aria-current={screen==='companion'?'page':undefined}><span aria-hidden="true">▣</span> Segunda tela</button>
          <button className={screen==='activity'?'active':''} disabled={!activityEnabled||operation||inventoryBusy||transfer!==null}
            onClick={()=>void loadActivity(screen!=='activity')} aria-current={screen==='activity'?'page':undefined}><span aria-hidden="true">≡</span> Atividades</button>
          <button className={screen==='player'?'active':''} disabled={!playerEnabled||operation||inventoryBusy||transfer!==null}
            onClick={()=>void loadPlayer()} aria-current={screen==='player'?'page':undefined}><span aria-hidden="true">◉</span> Jogador</button>
          <button className={screen === 'about'  ? 'active' : ''} disabled={inventoryBusy||operation||transfer!==null} onClick={()=>goTo('about')} aria-current={screen==='about'?'page':undefined}><span aria-hidden="true">ⓘ</span> Sobre o projeto</button>
        </nav>
        <div className="aside-bottom">Nexus360 · Rede local<br/>Desktop 0.1.3 experimental</div>
      </aside>
      <main>
        <header><span>Central do Xbox 360</span><span className={status ? "status online" : "status"}><i/> {status ? "Sessão de laboratório" : "Sem sessão"}</span></header>
        {screen === 'connection' ? <div className="content">
          <div className="heading"><div><h1>Conexão com o console</h1><p>Encontre dispositivos Nexus na sua rede local.</p></div><button className="primary" disabled={locked} onClick={discover}>{busy?'Buscando…':'Buscar na rede'}</button></div>
          <div className="notice"><strong>Prévia de laboratório LAN</strong><p>Os anúncios não autenticam o dispositivo. Confira o SHA-256 local do serviço antes de parear. O controle do Xbox continua indisponível.</p></div>
          {status && <section className="panel session">
            <div className="panel-head"><h2>Monitoramento autenticado</h2><div className="actions"><button disabled={operation} onClick={refresh}>Atualizar</button><button disabled={operation} onClick={disconnect}>Desconectar</button></div></div>
            <p>{status.endpoint} · {status.mode} · Dados informados pelo serviço; hardware não homologado.</p>
            <div className="metrics">
              <div><small>Dashboard</small><strong>{value(status.dashboard)}</strong></div>
              <div><small>Jogo atual</small><strong>{value(status.title)}</strong></div>
              <div><small>CPU</small><strong>{temperature(status.cpu_c)}</strong></div>
              <div><small>GPU</small><strong>{temperature(status.gpu_c)}</strong></div>
              <div><small>Armazenamento</small><strong>{status.storage_bytes===null?'Não disponível':(status.storage_bytes/1073741824).toFixed(1)+' GiB'}</strong></div>
            </div>
          </section>}
          {status && <section className="panel"><h2>Recursos anunciados</h2><p>{(status.capabilities.length||status.store_discovery||companionEnabled||activityEnabled||playerEnabled) ? 'Consultas disponíveis nesta sessão: selecione no menu.' : 'O serviço não anunciou inventários adicionais.'}</p><div className="caps">{sections.map(s=><span key={s.id} className={status.capabilities.includes(s.id)?'enabled':''}>{s.label}</span>)}<span className={status.store_discovery?'enabled':''}>Nexus Store</span><span className={companionEnabled?'enabled':''}>Segunda tela</span><span className={activityEnabled?'enabled':''}>Atividades</span><span className={playerEnabled?'enabled':''}>Jogador</span></div></section>}
          <section className="panel">
            <div className="panel-head"><h2>Dispositivos encontrados</h2><span className="count">{devices.length}</span></div>
            <div aria-live="polite">
              {busy ? <div className="empty">Buscando anúncios por até 2 segundos…</div> : devices.length === 0 ? <div className="empty"><span className="radar" aria-hidden="true">◎</span><strong>{searched?'Nenhum anúncio recebido':'Nenhum dispositivo selecionado'}</strong><p>{searched?'Verifique a rede local e se o serviço de laboratório está ativo.':'Inicie uma busca ou valide um endereço manualmente.'}</p></div> : devices.map(d=><div className="device" key={d.host+':'+d.port}><div className="device-mark" aria-hidden="true">▣</div><div className="device-text"><strong>{d.name}</strong><small>{d.host}:{d.port} · {d.mode}</small><span className="hint">{d.pairing_available?'Anuncia pareamento · não autenticado':'Diagnóstico ou pareamento indisponível'}</span></div><button disabled={d.port===0||locked} onClick={()=>{setHost(d.host);setPort(String(d.port));resetIdentity();}}>Usar endereço</button></div>)}
            </div>
          </section>
          <section className="panel manual">
            <h2>Endereço manual</h2><p>Valida apenas o formato do endereço, sem realizar conexão.</p>
            <form onSubmit={validate}><label>IP do dispositivo<input required maxLength={64} value={host} placeholder="192.168.1.10" disabled={locked} onChange={e=>{setHost(e.target.value);resetIdentity();}}/></label><label>Porta<input required inputMode="numeric" maxLength={5} value={port} disabled={locked} onChange={e=>{setPort(e.target.value);resetIdentity();}}/></label><button disabled={locked}>{validating?'Validando…':'Validar endereço'}</button></form>
            {validated && <p className="result" role="status">Formato válido: {validated}. Nenhuma conexão foi realizada.</p>}
          </section>
          {validated && !status && <section className="panel pair">
            <h2>Parear com identidade verificada</h2><p>Confirme o SHA-256 e o código no terminal do próprio laboratório. Não use informações recebidas por descoberta.</p>
            <form onSubmit={pair}>
              <label>Impressão digital SHA-256<input required maxLength={95} value={fingerprint} disabled={operation} onChange={e=>{setFingerprint(e.target.value);setConfirmed(false);}} autoComplete="off" spellCheck={false}/></label>
              <label>Código local de pareamento<input required type="password" maxLength={32} value={code} disabled={operation} onChange={e=>setCode(e.target.value)} autoComplete="off"/></label>
              <label className="confirm"><input type="checkbox" checked={confirmed} disabled={operation} onChange={e=>setConfirmed(e.target.checked)}/> Conferi a impressão digital diretamente no dispositivo de laboratório.</label>
              <button className="primary" disabled={!confirmed || !fingerprint || !code || locked}>{operation?'Pareando…':'Parear e consultar status'}</button>
            </form>
          </section>}
          {error && <div className="error" role="alert">{error}</div>}
        </div> : screen==='store' ? <div className="content">
          <div className="heading"><div><h1>Nexus Store</h1><p>Downloads locais e catálogos do console.</p></div><button disabled={inventoryBusy||!status?.store_discovery} onClick={()=>void loadStore(storePage?.offset??0,appliedFilters)}>Atualizar</button></div>
          <section className="panel">
            <div className="panel-head"><h2>Downloads neste PC</h2><span className="count">{publicItems.length}</span></div>
            <p>Disponível sem parear o Xbox. Arquivos ZIP verificados em Downloads/Nexus360, sem execução ou instalação automática.</p>
            {publicItems.map(item=><div className="inventory-row store-direct-row" key={item.id}>
              <StoreArtwork provider="public" id={item.id} title={item.title}/>
              <div className="device-text"><strong>{item.title}</strong><small>{item.version} · {byteLabel(item.size_bytes)} · GitHub do autor</small>
              {item.requires_assets&&<small>Exige arquivos originais do jogo, não incluídos.</small>}</div>
              <button className="primary" disabled={transfer!==null||operation||inventoryBusy} onClick={()=>void downloadPublic(item)}>Baixar neste PC</button>
            </div>)}
            {transfer&&<div role="status"><progress max={transfer.total||1} value={transfer.received}/><p>{byteLabel(transfer.received)} / {byteLabel(transfer.total)}</p>
            <button disabled={cancelling} onClick={()=>void cancelDownload()}>Cancelar download</button></div>}
            {publicError&&<p className="error" role="alert">{publicError}</p>}
            {transferError&&transfer&&<p className="error" role="alert">{transferError}</p>}
            {publicReceipt&&<div role="status"><strong>SHA-256 conferido</strong><p>Arquivo salvo:</p><code className="hash">{publicReceipt.local_path}</code></div>}
          </section>
          <CommunityCatalog key={status?.endpoint??"offline"} sessionKey={status?.store_discovery?status.endpoint:undefined} artworkEnabled={status?.store_artwork===true}/>
          <TitleUpdateReview/>
          {!status?.store_discovery&&<p>Conecte um serviço para consultar catálogos adicionais.</p>}
          {status?.store_discovery&&<>
          <div className="notice"><strong>Consulta de metadados</strong><p>Ports e homebrew de provedores externos. Os registros não são ofertas de download e sua compatibilidade não foi homologada.</p></div>
          <section className="panel">
            <form className="store-filters" onSubmit={e=>{e.preventDefault();void loadStore(0,storeFilters);}}>
              <label>Buscar título<input value={storeFilters.query} maxLength={200} disabled={inventoryBusy}
                onChange={e=>setStoreFilters(old=>({...old,query:e.target.value}))}/></label>
              <label>Categoria<select value={storeFilters.kind} disabled={inventoryBusy}
                onChange={e=>setStoreFilters(old=>({...old,kind:e.target.value}))}>
                <option value="">Todas</option>{Object.entries(storeKinds).map(([key,label])=><option key={key} value={key}>{label}</option>)}
              </select></label>
              <label>Provedor (ID)<input value={storeFilters.provider} maxLength={64} placeholder="Ex.: omni360" disabled={inventoryBusy}
                onChange={e=>setStoreFilters(old=>({...old,provider:e.target.value}))}/></label>
              <button className="primary" disabled={inventoryBusy||!status?.store_discovery}>Buscar</button>
            </form>
          </section>
          {inventoryError&&<div className="error" role="alert">{inventoryError}</div>}
          {inventoryBusy&&<section className="panel" role="status">Consultando serviço autenticado…</section>}
          {storePage&&<section className="panel">
            <div className="panel-head"><h2>Resultados</h2><span className="count">{storePage.total}</span></div>
            <p>{storePage.items.length ? `${storePage.offset+1}–${storePage.offset+storePage.items.length} de ${storePage.total}` : 'Nenhum resultado.'}</p>
            <div className="inventory-list" aria-live="polite">
              <div className="store-cover-grid">{storePage.items.map(item=><article className="store-cover-card" key={item.provider_id+'/'+item.item_id}>
                <StoreArtwork provider={item.provider_id} id={item.item_id} title={item.title}/>
                <div className="store-card-details"><strong>{item.title}</strong><small>{storeKinds[item.kind]??item.kind} · {item.provider_id}</small><small>{storeStates[item.state]??item.state}</small></div>
              </article>)}</div>
            </div>
            {storePage.total>50&&<div className="actions store-pagination">
              <button disabled={inventoryBusy||storePage.offset===0} onClick={()=>void loadStore(storePage.offset-50,appliedFilters)}>Anterior</button>
              <button disabled={inventoryBusy||storePage.next_offset===null} onClick={()=>void loadStore(storePage.next_offset!,appliedFilters)}>Próxima</button>
            </div>}
          </section>}
          </>}
        </div> : screen==='companion' ? <div className="content">
          <div className="heading"><div><h1>Segunda tela</h1><p>Controle de mídia e teclado remoto</p></div>
            <button disabled={!companionEnabled||inventoryBusy} onClick={()=>void runCompanion()}>Atualizar</button></div>
          <div className="notice"><strong>Simulação opt-in</strong><p>Não controla um Xbox real, não reproduz mídia nem envia texto a jogos.</p></div>
          {inventoryError&&<div className="error" role="alert">{inventoryError}</div>}
          {inventoryBusy&&<p role="status">Consultando serviço autenticado…</p>}
          {companionEnabled&&companion&&<div className="companion-grid">
            <section className="panel">
              <div className="panel-head"><h2>Mídia de demonstração</h2><span className="count">{mediaLabels[companion.media.state]}</span></div>
              <div className="companion-media-art" aria-hidden="true">♫</div>
              <progress aria-label="Posição simulada" max={companion.media.duration_seconds} value={companion.media.position_seconds}/>
              <p className="companion-timing">{companion.media.position_seconds} s / {companion.media.duration_seconds} s</p>
              <div className="actions companion-controls">{mediaActions.map(a=><button key={a.command} title={a.label} aria-label={a.label}
                disabled={inventoryBusy} onClick={()=>void runCompanion(a.command)}>{a.icon}</button>)}</div>
            </section>
            <section className="panel">
              <h2>Teclado remoto</h2><p>{companion.keyboard_open?'Campo de teste disponível':'Campo de teste fechado'}</p>
              <form className="companion-keyboard" onSubmit={e=>{e.preventDefault();void runCompanion(undefined,true);}}>
                <label>Texto de teste<input value={keyboardText} maxLength={256} autoComplete="off" spellCheck={false}
                  disabled={inventoryBusy||!companion.keyboard_open} onChange={e=>setKeyboardText(e.target.value)}/></label>
                <p className="companion-timing">{byteCount(keyboardText)} / 256 bytes · Não envie senhas.</p>
                <button className="primary" disabled={inventoryBusy||!companion.keyboard_open||!validText(keyboardText)}>Enviar texto</button>
              </form>
              {companionNotice&&<p className="result" role="status">{companionNotice}</p>}
            </section>
          </div>}
        </div> : screen==='player' ? <div className="content">
          <div className="heading"><div><h1>Jogador</h1><p>Perfil e progresso de laboratório</p></div>
            <button disabled={!playerEnabled||inventoryBusy||operation} onClick={()=>void loadPlayer()}>Atualizar</button></div>
          <div className="notice"><strong>Dados fictícios, somente leitura</strong><p>Não conectado ao Xbox Live. Nenhuma conquista é alterada.</p></div>
          {inventoryBusy&&<p role="status">Consultando serviço autenticado…</p>}
          {playerFailed&&<div className="error" role="alert">Perfil indisponível nesta sessão.</div>}
          {playerEnabled&&player&&<>
            <section className="panel player-summary">
              <div className="device-mark" aria-hidden="true">◉</div>
              <div><h2>{player.player.name}</h2><strong className="player-score">{player.player.gamerscore} G</strong><p>Gamerscore simulado</p></div>
            </section>
            <section className="panel"><h2>Jogos recentes</h2>
              {player.recent_games.length===0&&<p>Nenhum jogo recente.</p>}
              <div className="activity-list">{player.recent_games.map(game=><div className="player-game" key={game.id}>
                <strong>{game.name}</strong><p>{game.unlocked} de {game.total} conquistas · {game.earned_score}/{game.total_score} G</p>
                <progress aria-label={'Conquistas de '+game.name} max={game.total||1} value={game.unlocked}/>
              </div>)}</div>
            </section>
          </>}
        </div> : screen==='activity' ? <div className="content">
          <div className="heading"><div><h1>Atividades</h1><p>Histórico temporário do simulador</p></div>
            <button disabled={!activityEnabled||inventoryBusy} onClick={()=>void loadActivity()}>Atualizar</button></div>
          <div className="notice"><strong>Eventos de laboratório</strong><p>Não são notificações reais do Xbox. A consulta automática funciona com a tela aberta e visível.</p></div>
          <section className="panel">
            <div className="panel-head"><h2>{unread} não lidas</h2><button disabled={unread===0||inventoryBusy}
              onClick={()=>setReadThrough(activityCursor)}>Marcar como lidas</button></div>
            {inventoryBusy&&<p role="status">Consultando serviço autenticado…</p>}
            {activityFailed&&<div className="error" role="alert">Não foi possível atualizar. Reconecte ou reinicie a consulta.
              <div className="actions"><button disabled={inventoryBusy} onClick={()=>void loadActivity(true)}>Reiniciar consulta</button></div></div>}
            {activityGap&&<p className="warning">Parte dos eventos anteriores não está mais disponível.</p>}
            {!inventoryBusy&&!activityFailed&&activityEvents.length===0&&<p>Nenhuma atividade recebida.</p>}
            <div className="activity-list">{[...activityEvents].reverse().map(event=><div className="activity-row" key={event.sequence}>
              <span className={event.sequence>readThrough?'activity-dot unread':'activity-dot'} aria-label={event.sequence>readThrough?'Não lida':'Lida'}/>
              <div><strong>{activityLabels[event.kind]}</strong><p>Evento {event.sequence} · Simulação</p></div>
            </div>)}</div>
          </section>
        </div> : selectedSection ? <div className="content">
          <div className="heading"><div><h1>{selectedSection.label}</h1><p>{selectedSection.desc}</p></div><button className="primary" disabled={inventoryBusy||transfer!==null||!status?.capabilities.includes(selectedSection.id)} onClick={()=>void openInventory(selectedSection.id)}>{inventoryBusy?'Consultando…':'Atualizar'}</button></div>
          <div className="notice"><strong>Somente leitura · hardware não homologado</strong><p>{selectedSection.id==="downloads"?"Ofertas autorizadas do laboratório; download para pasta privada com verificação SHA-256. Não instala ou executa arquivos.":"Consultas autenticadas, sem execução de jogos, instalação, alteração ou abertura dos arquivos listados."}</p></div>
          {inventoryError && <div className="error" role="alert">{inventoryError}</div>}
          {selectedSection.id==='downloads' && <>
            {offer && <section className="panel"><h2>Confirmar download local</h2><p>{offer.name} · {byteLabel(offer.size_bytes)}. O arquivo será salvo como dados .bin na pasta privada do Nexus360. Não será executado.</p><code className="hash">{offer.sha256}</code><div className="actions download-actions"><button onClick={()=>setOffer(null)}>Voltar</button><button className="primary" onClick={()=>void startDownload()}>Confirmar download</button></div></section>}
            {transfer && <section className="panel" role="status"><div className="panel-head"><h2>Transferência em andamento</h2><button disabled={cancelling} onClick={()=>void cancelDownload()}>{cancelling?'Cancelamento solicitado…':'Cancelar'}</button></div><progress max={transfer.total||1} value={transfer.received}/><p>{byteLabel(transfer.received)} de {byteLabel(transfer.total)} · {transfer.received===transfer.total?'Verificando integridade e publicação':'Recebendo blocos'}</p></section>}
            {transferError && <div className="error" role="alert">{transferError}</div>}
            {receipts.length>0 && <section className="panel"><h2>Concluídos nesta execução</h2>{receipts.map((r,i)=><div className="inventory-row" key={r.sha256+i}><div className="device-text"><strong>{r.name}</strong><small>{byteLabel(r.size_bytes)} · SHA-256 conferido</small><code className="hash">{r.local_path}</code></div></div>)}</section>}
          </>}
          {inventoryBusy && <section className="panel" role="status">Consultando serviço autenticado…</section>}
          {inventory && <section className="panel">
            <div className="panel-head"><h2>{sourceLabel(inventory.source)}</h2><span className="count">{inventory.items.length}</span></div>
            {inventory.truncated && <p className="warning">A listagem está limitada pelo serviço.</p>}
            <div className="filters"><label>Pesquisar<input value={query} maxLength={128} placeholder="Nome ou ID" onChange={e=>setQuery(e.target.value)}/></label><label>Ordenar<select value={sort} onChange={e=>setSort(e.target.value==='desc'?'desc':'asc')}><option value="asc">Nome A–Z</option><option value="desc">Nome Z–A</option></select></label></div>
            <div className="inventory-list" aria-live="polite">
            {filtered.length===0?<div className="empty">{inventory.items.length===0?'Nenhum item informado pelo serviço.':'Nenhum resultado para a pesquisa.'}</div>:filtered.map(item=><div className="inventory-row" key={item.id??item.name}>
              <div className="device-mark" aria-hidden="true">{item.kind==='directory'?'▣':selectedSection.icon}</div>
              <div className="device-text"><strong>{item.name}</strong><small>{item.id ? 'ID '+item.id : item.kind==='directory'?'Pasta':'Arquivo'}{item.sha256?' · SHA-256 informado':''}</small>{item.sha256 && <code className="hash">{item.sha256}</code>}</div>
              {item.size_bytes!==null&&<span className="size">{byteLabel(item.size_bytes)}</span>}
              {selectedSection.id==='downloads'&&inventory.source==='local_offers'&&<button disabled={transfer!==null||offer!==null} onClick={()=>{setOffer(item);setTransferError('');}}>Baixar</button>}
            </div>)}
            </div>
          </section>}
        </div> : <div className="content">
          <h1>Sobre o Nexus360</h1><p>Companion independente para Xbox 360 modificado.</p>
          <section className="panel about"><h2>Componentes</h2><dl><dt>Desktop</dt><dd>Rust · Tauri · React · descoberta LAN</dd><dt>Mobile</dt><dd>Flutter · Android e iOS como alvos</dd><dt>NexusConnect.xex</dt><dd>C/C++ · plugin residente ainda não validado</dd></dl><h2>Privacidade</h2><p>Sem conta, servidor remoto ou telemetria nesta prévia. Código temporário e sessão não são persistidos; o controle de mídia e teclado funciona somente no simulador opt-in.</p></section>
        </div>}
      </main>
    </div>
  );
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
