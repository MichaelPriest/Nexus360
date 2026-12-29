import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { invoke } from '@tauri-apps/api/core';
import './style.css';

type Device = {
  host: string; port: number; name: string; mode: string; pairing_available: boolean;
};
type Section = 'library'|'files'|'dashboards'|'plugins'|'downloads';
type Screen = 'connection' | 'about' | Section;
type InventoryItem = {id:string|null; name:string; kind:string|null; size_bytes:number|null; sha256:string|null};
type Inventory = {section:Section; source:string; truncated:boolean; items:InventoryItem[]};
const sections: {id:Section; label:string; icon:string; desc:string}[] = [
  {id:'library', label:'Biblioteca', icon:'▦',desc:'Jogos informados pelo proprietário'},
  {id:'files',label:'Arquivos',icon:'▤',desc:'Metadados da pasta autorizada'},
  {id:'dashboards',label:'Dashboards',icon:'▣',desc:'Inventário de dashboards informado'},
  {id:'plugins',label:'Plugins',icon:'◇',desc:'Inventário de plugins informado'},
  {id:'downloads',label:'Downloads',icon:'↓',desc:'Ofertas de arquivos para consulta'}
];
const byteLabel = (bytes:number|null) => bytes===null?'—':bytes<1024?bytes+' B':bytes<1048576?(bytes/1024).toFixed(1)+' KiB':(bytes/1048576).toFixed(1)+' MiB';
const sourceLabel = (source:string) => ({owner_manifest:'Manifesto do proprietário',local_share:'Pasta autorizada do PC',local_offers:'Ofertas do PC',simulator:'Dados fictícios do simulador'}[source]??'Origem indisponível');
type Status = { mode:string; endpoint:string; dashboard:string|null; title:string|null; cpu_c:number|null; gpu_c:number|null; storage_bytes:number|null; capabilities:Section[] };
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
  async function openInventory(section:Section) {
    if (!status?.capabilities.includes(section) || operation || inventoryBusy) return;
    setScreen(section); setInventory(null); setInventoryError(''); setQuery(''); setInventoryBusy(true);
    try { setInventory(await invoke<Inventory>('read_inventory', {section})); }
    catch(err) { setInventoryError(typeof err==='string'?err:'Falha na consulta do inventário.'); }
    finally { setInventoryBusy(false); }
  }
  function goTo(screen:Screen) { setScreen(screen); setInventory(null); setInventoryError(''); }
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
    catch (err) { setStatus(null); setInventory(null); setError((typeof err === 'string' ? err : 'Falha de consulta.')+' Sessão local encerrada.'); }
    finally { setOperation(false); }
  }
  async function disconnect() {
    setOperation(true); setError('');
    try { await invoke('disconnect_console'); }
    catch (err) { setError(typeof err === 'string' ? err : 'Não foi possível confirmar a revogação remota.'); }
    finally { setStatus(null); setInventory(null); resetIdentity(); setOperation(false); }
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
          <button className={screen === 'connection' ? 'active' : ''} disabled={inventoryBusy||operation} onClick={()=>goTo('connection')} aria-current={screen==='connection'?'page':undefined}><span aria-hidden="true">◉</span> Conexão</button>
          {sections.map(s=><button key={s.id} disabled={!status?.capabilities.includes(s.id)||operation||inventoryBusy} className={screen===s.id?'active':''} onClick={()=>void openInventory(s.id)} aria-current={screen===s.id?'page':undefined}><span aria-hidden="true">{s.icon}</span> {s.label}</button>)}
          <button className={screen === 'about' ? 'active' : ''} disabled={inventoryBusy||operation} onClick={()=>goTo('about')} aria-current={screen==='about'?'page':undefined}><span aria-hidden="true">ⓘ</span> Sobre o projeto</button>
        </nav>
        <div className="aside-bottom">Nexus360 · Rede local<br/>Desktop 0.1.2 experimental</div>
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
          {status && <section className="panel"><h2>Recursos anunciados</h2><p>{status.capabilities.length ? 'Consultas disponíveis nesta sessão: selecione no menu.' : 'O serviço não anunciou inventários adicionais.'}</p><div className="caps">{sections.map(s=><span key={s.id} className={status.capabilities.includes(s.id)?'enabled':''}>{s.label}</span>)}</div></section>}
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
        </div> : selectedSection ? <div className="content">
          <div className="heading"><div><h1>{selectedSection.label}</h1><p>{selectedSection.desc}</p></div><button className="primary" disabled={inventoryBusy||!status?.capabilities.includes(selectedSection.id)} onClick={()=>void openInventory(selectedSection.id)}>{inventoryBusy?'Consultando…':'Atualizar'}</button></div>
          <div className="notice"><strong>Somente leitura · hardware não homologado</strong><p>Consultas autenticadas, sem execução de jogos, instalação, alteração, abertura ou transferência de arquivos.</p></div>
          {inventoryError && <div className="error" role="alert">{inventoryError}</div>}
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
            </div>)}
            </div>
          </section>}
        </div> : <div className="content">
          <h1>Sobre o Nexus360</h1><p>Companion independente para Xbox 360 modificado.</p>
          <section className="panel about"><h2>Componentes</h2><dl><dt>Desktop</dt><dd>Rust · Tauri · React · descoberta LAN</dd><dt>Mobile</dt><dd>Flutter · Android e iOS como alvos</dd><dt>NexusConnect.xex</dt><dd>C/C++ · plugin residente ainda não validado</dd></dl><h2>Privacidade</h2><p>Sem conta, servidor remoto ou telemetria nesta prévia. Código temporário e sessão não são persistidos; o cliente não oferece controle remoto nesta etapa.</p></section>
        </div>}
      </main>
    </div>
  );
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
