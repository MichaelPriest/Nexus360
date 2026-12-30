//! Explicit local offer download; verified bytes only, never a remote path.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{fs, io::{Read, Write}, path::Path, sync::atomic::{AtomicBool, Ordering}};

pub const CHUNK: u64 = 32768;
const MAX_BYTES: u64 = 32 * 1024 * 1024;
const MAX_FOLDER_BYTES: u64 = 512 * 1024 * 1024;
const MAX_ENTRIES: usize = 128;

#[derive(Clone, Debug, Deserialize)]
pub struct OfferSelection {
    pub id: u8,
    pub name: String,
    pub size_bytes: u64,
    pub sha256: String,
}
impl OfferSelection {
    pub(crate) fn validate(&self) -> Result<(), String> {
        if !(1..=8).contains(&self.id) || self.name.trim().is_empty() || self.name.len()>128
            || self.name.chars().any(char::is_control) || self.name.starts_with('.')
            || self.name.contains('/') || self.name.contains('\\') || self.size_bytes > MAX_BYTES
            || self.sha256.len()!=64 || !self.sha256.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) {
            return Err("Oferta inválida.".into());
        }
        Ok(())
    }
}
#[derive(Clone, Debug, Serialize)]
pub struct Progress { pub received: u64, pub total: u64 }
#[derive(Debug, Serialize)]
pub struct Receipt {
    pub name: String,
    pub sha256: String,
    pub size_bytes: u64,
    pub local_path: String,
}

fn ensure_plain(meta: &fs::Metadata, directory: bool) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if meta.file_attributes() & 0x400 != 0 { return false; }
    }
    !meta.file_type().is_symlink() && if directory { meta.is_dir() } else { meta.is_file() }
}
fn ensure_folder(folder: &Path, required: u64) -> Result<(), String> {
    fs::create_dir_all(folder).map_err(|_| "Não foi possível criar a pasta privada.")?;
    let meta=fs::symlink_metadata(folder).map_err(|_| "Pasta privada indisponível.")?;
    if !ensure_plain(&meta,true) { return Err("Pasta privada inválida.".into()); }
    let mut used=0u64;
    for (i, entry) in fs::read_dir(folder).map_err(|_| "Pasta privada indisponível.")?.enumerate() {
        if i>=MAX_ENTRIES-1 { return Err("Limite de arquivos locais atingido.".into()); }
        let entry=entry.map_err(|_| "Pasta privada indisponível.")?;
        let m=fs::symlink_metadata(entry.path()).map_err(|_| "Entrada local indisponível.")?;
        if !ensure_plain(&m,false) { return Err("Entrada inesperada na pasta privada.".into()); }
        used=used.checked_add(m.len()).ok_or("Limite de armazenamento excedido.")?;
    }
    if used.checked_add(required).is_none_or(|n|n>MAX_FOLDER_BYTES) {
        return Err("Limite de armazenamento local (512 MiB) atingido.".into());
    }
    Ok(())
}

pub(crate) fn decode_chunk(raw: Value, id:u8, offset:u64, expected:u64) -> Result<Vec<u8>,String> {
    if expected==0 || expected>CHUNK || raw.get("id").and_then(Value::as_u64)!=Some(u64::from(id))
        || raw.get("offset").and_then(Value::as_u64)!=Some(offset) {
        return Err("Bloco de download incompatível.".into());
    }
    let hex=raw.get("data_hex").and_then(Value::as_str).ok_or("Bloco ausente.")?;
    if hex.len()!=expected as usize*2 || !hex.bytes().all(|b|b.is_ascii_digit()||(b'a'..=b'f').contains(&b)) {
        return Err("Tamanho ou codificação do bloco inválidos.".into());
    }
    let mut out=Vec::with_capacity(expected as usize);
    for i in (0..hex.len()).step_by(2) {
        out.push(u8::from_str_radix(&hex[i..i+2],16).map_err(|_| "Bloco inválido.")?);
    }
    Ok(out)
}
fn cancelled(flag:&AtomicBool) -> Result<(),String> {
    if flag.load(Ordering::Acquire) { Err("Transferência cancelada; nenhum arquivo publicado.".into()) } else { Ok(()) }
}
pub(crate) fn receive(
    offer:&OfferSelection, folder:&Path, cancel:&AtomicBool,
    read:impl FnMut(u64,u64)->Result<Vec<u8>,String>,
    progress:impl FnMut(Progress)->Result<(),String>,
) -> Result<Receipt,String> {
    receive_as(offer,folder,cancel,read,progress,"bin")
}
pub(crate) fn receive_zip(
    offer:&OfferSelection, folder:&Path, cancel:&AtomicBool,
    read:impl FnMut(u64,u64)->Result<Vec<u8>,String>,
    progress:impl FnMut(Progress)->Result<(),String>,
) -> Result<Receipt,String> {
    receive_as(offer,folder,cancel,read,progress,"zip")
}
fn receive_as(
    offer:&OfferSelection, folder:&Path, cancel:&AtomicBool,
    mut read:impl FnMut(u64,u64)->Result<Vec<u8>,String>,
    mut progress:impl FnMut(Progress)->Result<(),String>, extension:&str,
) -> Result<Receipt,String> {
    offer.validate()?;
    cancelled(cancel)?;
    ensure_folder(folder,offer.size_bytes)?;
    // The remote name never enters the destination path; only validated digest.
    let dest=folder.join(format!("{}.{}",offer.sha256,extension));
    match fs::symlink_metadata(&dest) {
        Ok(_) => return Err("Já existe um arquivo com este identificador. Nenhum arquivo foi substituído.".into()),
        Err(e) if e.kind()==std::io::ErrorKind::NotFound => (),
        Err(_) => return Err("Não foi possível verificar o destino.".into()),
    }
    let mut temp=tempfile::Builder::new().prefix(".nexus-").suffix(".part")
        .tempfile_in(folder).map_err(|_| "Não foi possível criar o arquivo temporário.")?;
    let mut hash=Sha256::new();
    let mut received=0;
    progress(Progress{received,total:offer.size_bytes})?;
    while received<offer.size_bytes {
        cancelled(cancel)?;
        let expected=(offer.size_bytes-received).min(CHUNK);
        let bytes=read(received,expected)?;
        cancelled(cancel)?;
        if bytes.len()!=expected as usize { return Err("Tamanho do bloco divergente.".into()); }
        temp.write_all(&bytes).map_err(|_| "Falha ao gravar o bloco.")?;
        hash.update(&bytes);
        received+=expected;
        if received% (CHUNK*8)==0 || received==offer.size_bytes {
            progress(Progress{received,total:offer.size_bytes})?;
        }
    }
    cancelled(cancel)?;
    let actual=format!("{:x}",hash.finalize());
    if actual!=offer.sha256 { return Err("SHA-256 divergente; arquivo não publicado.".into()); }
    temp.as_file().sync_all().map_err(|_| "Falha ao sincronizar arquivo.")?;
    // Re-read written bytes before publishing, not only the network buffers.
    let mut file=temp.reopen().map_err(|_| "Falha ao conferir arquivo temporário.")?;
    let mut check=Sha256::new();
    let mut buf=[0u8;32768];
    let mut count=0u64;
    loop {
        cancelled(cancel)?;
        let n=file.read(&mut buf).map_err(|_| "Falha ao conferir arquivo temporário.")?;
        if n==0 { break; }
        count+=n as u64;
        if count>offer.size_bytes { return Err("Tamanho gravado divergente.".into()); }
        check.update(&buf[..n]);
    }
    if count!=offer.size_bytes || format!("{:x}",check.finalize())!=offer.sha256 {
        return Err("Integridade do arquivo local divergente.".into());
    }
    drop(file);
    cancelled(cancel)?;
    temp.persist_noclobber(&dest).map_err(|_| "Não foi possível publicar sem substituir arquivos.")?;
    Ok(Receipt{name:offer.name.clone(),sha256:offer.sha256.clone(),size_bytes:offer.size_bytes,local_path:dest.to_string_lossy().into_owned()})
}
#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    fn offer(bytes:&[u8])->OfferSelection { OfferSelection{id:1,name:"documento.txt".into(),size_bytes:bytes.len() as u64,sha256:format!("{:x}",Sha256::digest(bytes))} }
    #[test] fn strict_block_identity_and_encoding() {
        assert_eq!(decode_chunk(json!({"id":1,"offset":0,"data_hex":"616263"}),1,0,3).unwrap(),b"abc");
        for raw in [json!({"id":2,"offset":0,"data_hex":"616263"}),json!({"id":1,"offset":1,"data_hex":"616263"}),json!({"id":1,"offset":0,"data_hex":"6162"}),json!({"id":1,"offset":0,"data_hex":"6162zz"})] {
            assert!(decode_chunk(raw,1,0,3).is_err());
        }
    }
    #[test] fn publishes_only_verified_bytes_and_never_overwrites() {
        let d=tempfile::tempdir().unwrap(); let flag=AtomicBool::new(false); let data=vec![7;CHUNK as usize+3]; let o=offer(&data);
        let r=receive(&o,d.path(),&flag,|offset,n|Ok(data[offset as usize..(offset+n) as usize].to_vec()),|_|Ok(())).unwrap();
        assert_eq!(fs::read(&r.local_path).unwrap(),data);
        assert!(receive(&o,d.path(),&flag,|_,_|panic!("must not fetch"),|_|Ok(())).is_err());
        assert_eq!(fs::read(&r.local_path).unwrap(),data);
    }
    #[test] fn rejects_corrupt_or_cancelled_and_cleans_temp() {
        let d=tempfile::tempdir().unwrap(); let flag=AtomicBool::new(false); let o=offer(b"abc");
        assert!(receive(&o,d.path(),&flag,|_,_|Ok(b"xyz".to_vec()),|_|Ok(())).is_err());
        assert_eq!(fs::read_dir(d.path()).unwrap().count(),0);
        assert!(receive(&o,d.path(),&flag,|_,_|{flag.store(true,Ordering::Release);Ok(b"abc".to_vec())},|_|Ok(())).is_err());
        assert_eq!(fs::read_dir(d.path()).unwrap().count(),0);
    }
    #[test] fn zip_uses_verified_publication() {
        let d=tempfile::tempdir().unwrap();
        let flag=AtomicBool::new(false);
        let o=offer(b"abc");
        let receipt=receive_zip(&o,d.path(),&flag,|_,_|Ok(b"abc".to_vec()),|_|Ok(())).unwrap();
        assert!(receipt.local_path.ends_with(".zip"));
        assert_eq!(fs::read(&receipt.local_path).unwrap(),b"abc");
        assert!(receive_zip(&o,d.path(),&flag,|_,_|panic!("must not overwrite"),|_|Ok(())).is_err());
    }
    #[test] fn remote_name_is_not_path_and_quota_applies() {
        let d=tempfile::tempdir().unwrap(); let flag=AtomicBool::new(false); let mut o=offer(b"abc");
        o.name="../file".into();
        assert!(receive(&o,d.path(),&flag,|_,_|panic!("must not fetch"),|_|Ok(())).is_err());
        let f=fs::File::create(d.path().join("quota")).unwrap();f.set_len(MAX_FOLDER_BYTES).unwrap();
        assert!(receive(&offer(b"abc"),d.path(),&flag,|_,_|panic!("must not fetch"),|_|Ok(())).is_err());
    }
}
