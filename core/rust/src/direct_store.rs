//! Public, curated release downloads; never uses a console session or IPC-supplied URLs.
use crate::transfer::{self, OfferSelection, Progress, Receipt};
use serde::{Deserialize, Serialize};
use std::{io::Read, path::Path, sync::atomic::{AtomicBool, Ordering}, time::Duration};
use reqwest::{blocking::Client, redirect::Policy, Url};

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct DirectItem {
    pub id: String, pub title: String, pub version: String, pub filename: String,
    pub size_bytes: u64, pub sha256: String, pub url: String, pub requires_assets: bool,
}
#[derive(Deserialize)]
struct Manifest { version: u32, items: Vec<DirectItem> }

fn allowed_url(url: &Url, first: bool) -> bool {
    url.scheme()=="https" && url.port_or_known_default()==Some(443)
        && url.username().is_empty() && url.password().is_none() && url.fragment().is_none()
        && if first { url.host_str()==Some("github.com") && url.query().is_none()
            && url.path().contains("/releases/download/") }
        else { url.host_str()==Some("release-assets.githubusercontent.com") }
}
pub fn items() -> Result<Vec<DirectItem>,String> {
    let m: Manifest=serde_json::from_str(include_str!("../../../release/direct-store.json"))
        .map_err(|_| "Catálogo público inválido.")?;
    if m.version!=1 || m.items.is_empty() || m.items.len()>32 { return Err("Catálogo público inválido.".into()); }
    let mut ids=std::collections::HashSet::new();
    for item in &m.items {
        let url=Url::parse(&item.url).map_err(|_|"Endereço de distribuição inválido.")?;
        if item.id.is_empty() || !ids.insert(item.id.as_str()) || !allowed_url(&url,true)
            || url.path_segments().and_then(|mut s|s.next_back())!=Some(item.filename.as_str())
            || !item.filename.ends_with(".zip") || item.size_bytes==0 {
            return Err("Item público inválido.".into());
        }
        selection(item).validate()?;
    }
    Ok(m.items)
}
fn selection(item:&DirectItem)->OfferSelection {
    OfferSelection {id:1, name:item.filename.clone(), size_bytes:item.size_bytes, sha256:item.sha256.clone()}
}
fn select(id:&str)->Result<DirectItem,String> {
    items()?.into_iter().find(|i|i.id==id).ok_or_else(||"Oferta pública não revisada.".into())
}
pub fn download(id:&str, folder:&Path, cancel:&AtomicBool,
    progress:impl FnMut(Progress)->Result<(),String>) -> Result<Receipt,String> {
    let item=select(id)?;
    if cancel.load(Ordering::Acquire) {return Err("Transferência cancelada.".into());}
    let client=Client::builder().no_proxy().connect_timeout(Duration::from_secs(15))
        .timeout(Duration::from_secs(300))
        .redirect(Policy::custom(|attempt| {
            if attempt.previous().len()==1 && allowed_url(attempt.url(),false) { attempt.follow() }
            else { attempt.error("Redirecionamento não autorizado") }
        })).build().map_err(|_|"Cliente HTTPS indisponível.")?;
    let mut response=client.get(&item.url).header("Accept-Encoding","identity").send()
        .map_err(|_|"Não foi possível acessar a origem pública.")?;
    if response.status()!=reqwest::StatusCode::OK || response.content_length().is_some_and(|n|n!=item.size_bytes) {
        return Err("Resposta da origem incompatível com o catálogo.".into());
    }
    transfer::receive_zip(&selection(&item), folder, cancel, |offset, expected| {
        let mut bytes=vec![0;expected as usize];
        response.read_exact(&mut bytes).map_err(|_|"Download incompleto.")?;
        if offset+expected==item.size_bytes {
            let mut extra=[0;1];
            if response.read(&mut extra).map_err(|_|"Falha ao confirmar tamanho.")?!=0 {
                return Err("A origem excedeu o tamanho revisado.".into());
            }
        }
        Ok(bytes)
    },progress)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn bundled_manifest_and_redirect_policy() {
        let list=items().unwrap();
        assert!(list[0].requires_assets);
        assert!(select("arbitrary-url").is_err());
        for url in ["http://release-assets.githubusercontent.com/a","https://github.com.evil.invalid/a",
            "https://user@release-assets.githubusercontent.com/a","https://release-assets.githubusercontent.com:444/a",
            "https://127.0.0.1/a"] {
            assert!(!allowed_url(&Url::parse(url).unwrap(),false));
        }
        assert!(allowed_url(&Url::parse("https://release-assets.githubusercontent.com/a?sig=test").unwrap(),false));
        assert!(!allowed_url(&Url::parse("https://github.com/a/b/releases/download/v/file.zip?x=1").unwrap(),true));
    }
}
