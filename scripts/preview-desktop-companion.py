"""Exercise built React UI using a mocked Tauri bridge; no console or credentials."""
from pathlib import Path
import subprocess
import json
import struct
import zlib
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps" / "desktop"
OUTPUT = ROOT / "build" / "desktop-previews"
URL = "http://127.0.0.1:1421/"
MOCK = """
(capability, store=false) => {
  const state = {mode:'simulator', keyboard_open:true,
    media:{state:'stopped', position_seconds:0, duration_seconds:900}};
  window.__TAURI_INTERNALS__ = {invoke: async (command, args={}) => {
    switch(command){
      case 'community_omni_manifest': return OMNI_LITERAL;
      case 'public_store_items': return [{id:'fixture',title:'Port de demonstração',version:'1.0',filename:'demo.zip',size_bytes:1024,sha256:'a'.repeat(64),requires_assets:true}];
      case 'validate_endpoint': return '127.0.0.1:47360';
      case 'pair_console': return {mode:'simulator',endpoint:'127.0.0.1:47360',
        dashboard:'Simulador',title:null,cpu_c:null,gpu_c:null,storage_bytes:null,
        capabilities:[],store_discovery:store,store_artwork:store,companion_controls_simulated:capability,activity_simulated:capability,player_simulated:capability};
      case 'read_store_artwork': if(!store)throw Error('unannounced'); return COVER_LITERAL;
      case 'read_store_discovery': {
        if(!store)throw Error('unannounced');
        const provider=args.query.provider;
        const rows=['godsend-local','godstix'].map(p=>({provider_id:p,item_id:p+'-demo',title:p==='godstix'?'GODStix metadado de teste':'GODSend metadado de teste',kind:'homebrew',state:'unverified',installable:false})).filter(row=>!provider||row.provider_id===provider);
        return {items:rows,total:rows.length,offset:0,next_offset:null};
      }
      case 'read_player':
        if(!capability)throw Error('unannounced');
        return {mode:'simulator',player:{name:'Jogador de laboratório',gamerscore:150},recent_games:[
          {id:'demo-explore',name:'Exploração experimental',earned_score:100,total_score:200,unlocked:2,total:4},
          {id:'demo-race',name:'Corrida de laboratório',earned_score:50,total_score:100,unlocked:1,total:3}]};
      case 'read_activity': {
        if(!capability)throw Error('unannounced');
        const items=['input_received','media_changed','keyboard_submitted','download_changed']
          .map((kind,i)=>({sequence:i+1,kind})).filter(e=>e.sequence>args.after);
        return {mode:'simulator',items,next_cursor:items.length?items[items.length-1].sequence:args.after,gap:false};
      }
      case 'read_companion': if(!capability) throw Error('unannounced'); return structuredClone(state);
      case 'companion_media':
        if(!capability) throw Error('unannounced');
        if(args.command==='play')state.media.state='playing';
        else if(args.command==='pause')state.media.state='paused';
        else if(args.command==='stop'){state.media.state='stopped';state.media.position_seconds=0;}
        else if(args.command==='forward')state.media.position_seconds+=15;
        else if(args.command==='rewind')state.media.position_seconds=Math.max(0,state.media.position_seconds-15);
        else throw Error('unexpected command');
        return structuredClone(state);
      case 'companion_text':
        if(!capability || args.text!=='Olá')throw Error('unexpected text');
        return null;
      default: throw Error('unexpected command');
    }
  }};
}
"""

MOCK = MOCK.replace("OMNI_LITERAL", json.dumps((ROOT/"release"/"omni360-discovery.json").read_text()))

def sample_cover():
    # Original abstract test image, not artwork of any existing game.
    width,height=64,96
    pixels=b"".join(b"\0"+b"".join(bytes((22+x*2,64+y,42+x)) for x in range(width)) for y in range(height))
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(pixels))+chunk(b"IEND",b"")

MOCK = MOCK.replace("COVER_LITERAL", json.dumps(list(sample_cover())))

def connect(page, capability, store=False):
    page.add_init_script(f"({MOCK})({str(capability).lower()},{str(store).lower()})")
    page.goto(URL)
    page.get_by_label("IP do dispositivo").fill("127.0.0.1")
    page.get_by_role("button", name="Validar endereço").click()
    page.get_by_label("Impressão digital SHA-256").fill("a" * 64)
    page.get_by_label("Código local de pareamento").fill("b" * 32)
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Parear e consultar status").click()
    expect(page.get_by_text("Sessão de laboratório", exact=True)).to_be_visible()

def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(["npm", "exec", "--", "vite", "preview", "--host",
                               "127.0.0.1", "--port", "1421", "--strictPort"], cwd=APP)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL,timeout=1).close()
                break
            except OSError:
                if server.poll() is not None:
                    raise RuntimeError("Vite stopped")
                time.sleep(0.25)
        else:
            raise RuntimeError("Vite preview did not start")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width":1440,"height":900})
            page.add_init_script(f"({MOCK})(false)")
            page.goto(URL)
            page.get_by_role("button",name="Nexus Store").click()
            expect(page.get_by_role("heading",name="Downloads neste PC")).to_be_visible()
            expect(page.get_by_role("button",name="Baixar neste PC")).to_be_enabled()
            expect(page.get_by_text("Port de demonstração")).to_be_visible()
            expect(page.get_by_text("Sem sessão",exact=True)).to_be_visible()
            expect(page.get_by_role("heading",name="Catálogos da comunidade")).to_be_visible()
            expect(page.get_by_role("button",name="Omni360 46")).to_be_visible()
            expect(page.get_by_text("Sem capa",exact=True).first).to_be_visible()
            page.get_by_label("Escolher capa de Port de demonstração").set_input_files({
                "name":"sample.png","mimeType":"image/png","buffer":sample_cover()
            })
            expect(page.get_by_role("img",name="Capa de Port de demonstração")).to_be_visible()
            page.reload()
            page.get_by_role("button",name="Nexus Store").click()
            expect(page.get_by_role("img",name="Capa de Port de demonstração")).to_be_visible()
            page.screenshot(path=OUTPUT/"windows-store-public.png",animations="disabled",full_page=True)
            page.get_by_role("button",name="GODSend —").click()
            expect(page.get_by_text("Nenhum item neste catálogo.")).to_be_visible()
            expect(page.get_by_role("button",name="GODStix —")).to_be_visible()
            page.get_by_role("button",name="Opções locais").click()
            page.locator('.community-catalog .source-import input[type=file]').set_input_files({
               "name":"godsend-local.json","mimeType":"application/json",
               "buffer":json.dumps({"version":1,"provider_id":"godsend-local","items":[
                 {"item_id":"godsend-00000001","title":"Título de demonstração","kind":"xbox360","state":"requires_pc"}
               ]}).encode()
            })
            expect(page.get_by_text("Título de demonstração",exact=True)).to_be_visible()
            page.screenshot(path=OUTPUT/"windows-store-godsend.png",animations="disabled",full_page=True)
            tu_report={"format":"nexus-tu-review-v1","source":"xboxunity-user-supplied-metadata",
                       "source_authenticated":False,"install_allowed":False,
                       "request_context":{"title_id":"1234ABCD","base_version":"00010002","media_id":"ABCDEF12"},
                       "items":[{"update_id":1,"version":3,"size_bytes":1048576,"compatibility":"unverified"},
                                {"update_id":2,"version":2,"size_bytes":524288,"compatibility":"unverified"}]}
            tu_panel=page.locator(".tu-review")
            tu_input=tu_panel.locator("input[type=file]")
            tu_input.set_input_files({"name":"tu-review.json","mimeType":"application/json","buffer":json.dumps(tu_report).encode()})
            expect(tu_panel.get_by_text("Compatibilidade não verificada")).to_be_visible()
            expect(tu_panel.get_by_text("TU • versão 3")).to_be_visible()
            expect(tu_panel.get_by_role("button",name="Baixar")).to_have_count(0)
            tu_panel.screenshot(path=OUTPUT/"windows-title-updates.png",animations="disabled")
            tu_input.set_input_files({"name":"forged.json","mimeType":"application/json",
                                      "buffer":json.dumps({**tu_report,"install_allowed":True}).encode()})
            expect(tu_panel.get_by_role("alert")).to_be_visible()
            tu_panel.get_by_role("button",name="Limpar relatório").click()
            expect(tu_panel.get_by_text("TU • versão 3")).to_have_count(0)

            page.close()
            page = browser.new_page(viewport={"width":1440,"height":900})
            connect(page,False,True)
            page.get_by_role("button",name="Nexus Store").click()
            community=page.locator(".community-catalog")
            expect(community.get_by_role("button",name="GODSend 1")).to_be_visible()
            expect(community.get_by_role("button",name="GODStix 1")).to_be_visible()
            community.get_by_role("button",name="GODStix 1").click()
            expect(community.get_by_text("GODStix metadado de teste")).to_be_visible()
            expect(community.get_by_role("img",name="Capa de GODStix metadado de teste")).to_be_visible()
            expect(community.get_by_text("Capa da sessão")).to_be_visible()
            community.screenshot(path=OUTPUT/"windows-store-sources.png",animations="disabled")
            page.close()
            page = browser.new_page(viewport={"width":1440,"height":900})
            connect(page,False)
            expect(page.get_by_role("button",name="Segunda tela")).to_be_disabled()
            expect(page.get_by_role("button",name="Atividades")).to_be_disabled()
            expect(page.get_by_role("button",name="Jogador")).to_be_disabled()
            page.close()
            page = browser.new_page(viewport={"width":1440,"height":900},device_scale_factor=1)
            connect(page,True)
            nav=page.get_by_role("button",name="Segunda tela")
            expect(nav).to_be_enabled()
            nav.click()
            expect(page.get_by_role("heading",name="Teclado remoto")).to_be_visible()
            expect(page.get_by_role("button",name="Enviar texto")).to_be_disabled()
            page.get_by_role("button",name="Reproduzir",exact=True).click()
            expect(page.get_by_text("Reproduzindo",exact=True)).to_be_visible()
            page.get_by_role("button",name="Avançar 15 s").click()
            expect(page.get_by_text("15 s / 900 s",exact=True)).to_be_visible()
            page.get_by_role("button",name="Pausar",exact=True).click()
            expect(page.get_by_text("Pausado",exact=True)).to_be_visible()
            field=page.get_by_label("Texto de teste")
            field.fill("é"*129)
            expect(page.get_by_role("button",name="Enviar texto")).to_be_disabled()
            field.fill("Olá")
            page.get_by_role("button",name="Enviar texto").click()
            expect(field).to_have_value("")
            expect(page.get_by_text("Texto recebido pelo simulador.")).to_be_visible()
            page.screenshot(path=OUTPUT/"windows-companion.png",animations="disabled")
            page.set_viewport_size({"width":900,"height":1000})
            expect(page.get_by_role("heading",name="Teclado remoto")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=OUTPUT/"windows-companion-compact.png",animations="disabled",full_page=True)
            page.set_viewport_size({"width":1440,"height":900})
            page.get_by_role("button",name="Atividades").click()
            expect(page.get_by_text("4 não lidas",exact=True)).to_be_visible()
            expect(page.get_by_text("Fila simulada atualizada",exact=True)).to_be_visible()
            page.screenshot(path=OUTPUT/"windows-activity.png",animations="disabled")
            page.get_by_role("button",name="Marcar como lidas").click()
            expect(page.get_by_text("0 não lidas",exact=True)).to_be_visible()
            page.get_by_role("button",name="Atualizar",exact=True).click()
            expect(page.get_by_text("0 não lidas",exact=True)).to_be_visible()
            expect(page.get_by_text("Fila simulada atualizada",exact=True)).to_have_count(1)
            page.get_by_role("button",name="Jogador").click()
            expect(page.get_by_text("150 G",exact=True)).to_be_visible()
            expect(page.get_by_text("2 de 4 conquistas · 100/200 G",exact=True)).to_be_visible()
            expect(page.get_by_text("Não conectado ao Xbox Live. Nenhuma conquista é alterada.")).to_be_visible()
            page.screenshot(path=OUTPUT/"windows-player.png",animations="disabled")
            page.get_by_role("button",name="Atualizar",exact=True).click()
            expect(page.get_by_text("150 G",exact=True)).to_be_visible()
            expect(page.get_by_text("Exploração experimental",exact=True)).to_have_count(1)
            page.set_viewport_size({"width":900,"height":1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=OUTPUT/"windows-player-compact.png",animations="disabled",full_page=True)
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()

if __name__ == "__main__":
    main()
