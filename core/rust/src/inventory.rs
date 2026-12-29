//! Fixed, read-only inventory routes and bounded typed responses.
//! Names and identifiers are display metadata, never paths or execution targets.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashSet;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Section { Library, Files, Dashboards, Plugins, Downloads }
impl Section {
    pub const ALL: [Self; 5] = [Self::Library, Self::Files, Self::Dashboards, Self::Plugins, Self::Downloads];
    pub fn capability(self) -> &'static str {
        match self {
            Self::Library => "library", Self::Files => "files", Self::Dashboards => "dashboards",
            Self::Plugins => "plugins", Self::Downloads => "downloads",
        }
    }
    pub(crate) fn path(self) -> &'static str {
        match self {
            Self::Library => "/v1/library", Self::Files => "/v1/files",
            Self::Dashboards => "/v1/dashboards", Self::Plugins => "/v1/plugins",
            Self::Downloads => "/v1/downloads",
        }
    }
    fn source(self) -> &'static str {
        match self { Self::Files => "local_share", Self::Downloads => "local_offers", _ => "owner_manifest" }
    }
}
#[derive(Debug, Serialize)]
pub struct InventoryItem {
    pub id: Option<String>,
    pub name: String,
    pub kind: Option<String>,
    pub size_bytes: Option<u64>,
    pub sha256: Option<String>,
}
#[derive(Debug, Serialize)]
pub struct Inventory {
    pub section: Section,
    pub source: String,
    pub truncated: bool,
    pub items: Vec<InventoryItem>,
}

fn text(value: Option<&Value>, max: usize) -> Result<String, String> {
    let s = value.and_then(Value::as_str).ok_or("Texto ausente no inventário.")?;
    if s.trim().is_empty() || s.len() > max || s.chars().any(char::is_control) {
        return Err("Texto inválido no inventário.".into());
    }
    Ok(s.into())
}
fn visible_name(value: Option<&Value>) -> Result<String, String> {
    let name = text(value, 128)?;
    if name.starts_with('.') || name.contains('/') || name.contains('\\') {
        return Err("Nome de arquivo inválido.".into());
    }
    Ok(name)
}
fn size(value: Option<&Value>, limit: u64) -> Result<u64, String> {
    value.and_then(Value::as_u64).filter(|n| *n <= limit)
        .ok_or_else(|| "Tamanho inválido no inventário.".into())
}
pub(crate) fn parse(section: Section, mode: &str, raw: Value) -> Result<Inventory, String> {
    let obj = raw.as_object().ok_or("Inventário inválido.")?;
    let simulated = mode == "simulator";
    let source = match obj.get("source") {
        Some(v) if v.as_str() == Some(section.source()) && !simulated => section.source(),
        Some(v) if v.as_str() == Some("simulator") && simulated => "simulator",
        None if simulated => "simulator",
        _ => return Err("Origem de inventário desconhecida.".into()),
    };
    let arr = obj.get("items").and_then(Value::as_array).ok_or("Lista de inventário inválida.")?;
    if arr.len() > if section == Section::Downloads { 8 } else { 128 } {
        return Err("Inventário excede limite de itens.".into());
    }
    let truncated = match obj.get("truncated") {
        Some(v) => v.as_bool().ok_or("Indicador de lista inválido.")?,
        None => false,
    };
    let mut items = Vec::with_capacity(arr.len());
    let mut keys = HashSet::new();
    for v in arr {
        let row = v.as_object().ok_or("Item inválido.")?;
        let item = match section {
            Section::Files => {
                let name = visible_name(row.get("name"))?;
                let kind = text(row.get("kind"), 16)?;
                let size_bytes = match kind.as_str() {
                    "directory" if row.get("size_bytes").is_none_or(Value::is_null) => None,
                    "file" => Some(size(row.get("size_bytes"), (1u64 << 53) - 1)?),
                    _ => return Err("Tipo de arquivo inválido.".into()),
                };
                InventoryItem { id: None, name, kind: Some(kind), size_bytes, sha256: None }
            }
            Section::Downloads => {
                let id = row.get("id").and_then(Value::as_u64).filter(|n| (1..=8).contains(n)).ok_or("ID de oferta inválido.")?;
                let name = visible_name(row.get("name"))?;
                let bytes = size(row.get("size_bytes"), 32 * 1024 * 1024)?;
                let digest = text(row.get("sha256"), 64)?;
                if digest.len() != 64 || !digest.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) {
                    return Err("SHA-256 de oferta inválido.".into());
                }
                InventoryItem { id: Some(id.to_string()), name, kind: None, size_bytes: Some(bytes), sha256: Some(digest) }
            }
            _ => {
                let id = text(row.get("id"), 32)?;
                let valid = if section == Section::Library && !simulated {
                    id.len() == 8 && id.bytes().all(|b| b.is_ascii_digit() || (b'A'..=b'F').contains(&b))
                } else { id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') };
                if !valid { return Err("ID de inventário inválido.".into()); }
                InventoryItem { id: Some(id), name: text(row.get("name"), 128)?, kind: None, size_bytes: None, sha256: None }
            }
        };
        let key = item.id.as_ref().unwrap_or(&item.name).clone();
        if !keys.insert(key) { return Err("Item duplicado no inventário.".into()); }
        items.push(item);
    }
    Ok(Inventory { section, source: source.into(), truncated, items })
}
#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test] fn accepts_owner_manifest_and_fixtures() {
        let result = parse(Section::Library,"cpp-host",json!({"source":"owner_manifest","items":[{"id":"AABB1234","name":"Projeto próprio"}]})).unwrap();
        assert_eq!(result.items[0].id.as_deref(),Some("AABB1234"));
        assert!(parse(Section::Library,"simulator",json!({"items":[{"id":"demo","name":"Exemplo"}]})).is_ok());
    }
    #[test] fn rejects_unknown_source_and_duplicates() {
        assert!(parse(Section::Library,"cpp-host",json!({"items":[]})).is_err());
        let item=json!({"id":"AABB1234","name":"Projeto"});
        assert!(parse(Section::Library,"cpp-host",json!({"source":"owner_manifest","items":[item.clone(),item]})).is_err());
    }
    #[test] fn rejects_path_and_invalid_sizes() {
        for item in [json!({"name":"../secret","kind":"file","size_bytes":4}),json!({"name":"ok","kind":"file","size_bytes":-1}),json!({"name":"ok","kind":"directory","size_bytes":12})] {
            assert!(parse(Section::Files,"cpp-host",json!({"source":"local_share","items":[item]})).is_err());
        }
    }
    #[test] fn checks_offers_hash_and_count() {
        let good=json!({"id":1,"name":"manual.txt","size_bytes":12,"sha256":"ab".repeat(32)});
        assert!(parse(Section::Downloads,"cpp-host",json!({"source":"local_offers","items":[good.clone()]})).is_ok());
        assert!(parse(Section::Downloads,"cpp-host",json!({"source":"local_offers","items":vec![good; 9]})).is_err());
        assert!(parse(Section::Downloads,"cpp-host",json!({"source":"local_offers","items":[{"id":1,"name":"manual.txt","size_bytes":12,"sha256":"no"}]})).is_err());
    }
}
