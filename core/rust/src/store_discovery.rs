//! Read-only Store metadata: an independent boundary from installable offers.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashSet;

pub const PAGE_SIZE: u32 = 50;
const MAX_RECORDS: u32 = 4096;
const KINDS: &[&str] = &["xbox360","xbox","xbla","xblig","dlc","tu","homebrew","emulator","plugin","port"];
const STATES: &[&str] = &["unverified","requires_pc","requires_assets","no_release"];

fn valid_id(s: &str) -> bool {
    (1..=64).contains(&s.len()) && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
}
fn valid_text(s: &str) -> bool {
    !s.trim().is_empty() && s.chars().count() <= 200 && !s.chars().any(char::is_control)
}

#[derive(Debug, Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct DiscoveryQuery {
    pub offset: u32,
    pub query: String,
    pub kind: Option<String>,
    pub provider: Option<String>,
}

impl DiscoveryQuery {
    pub(crate) fn parameters(&self) -> Result<Vec<(&'static str, String)>, String> {
        if self.offset > MAX_RECORDS || self.offset % PAGE_SIZE != 0 ||
            self.query.chars().count() > 200 || self.query.chars().any(char::is_control) ||
            self.kind.as_deref().is_some_and(|k| !KINDS.contains(&k)) ||
            self.provider.as_deref().is_some_and(|p| !valid_id(p)) {
            return Err("Filtros da loja inválidos.".into());
        }
        let mut params = vec![("offset", self.offset.to_string()), ("limit", PAGE_SIZE.to_string())];
        if !self.query.trim().is_empty() { params.push(("q", self.query.trim().into())); }
        if let Some(kind) = &self.kind { params.push(("kind", kind.clone())); }
        if let Some(provider) = &self.provider { params.push(("provider", provider.clone())); }
        Ok(params)
    }
}

#[derive(Debug, Deserialize, Serialize)]
pub struct DiscoveryItem {
    pub provider_id: String,
    pub item_id: String,
    pub title: String,
    pub kind: String,
    pub state: String,
    pub installable: bool,
}

#[derive(Debug, Serialize)]
pub struct DiscoveryPage {
    pub items: Vec<DiscoveryItem>,
    pub total: u32,
    pub offset: u32,
    pub next_offset: Option<u32>,
}

pub(crate) fn parse(raw: Value, query: &DiscoveryQuery) -> Result<DiscoveryPage, String> {
    query.parameters()?;
    let total = raw.get("total").and_then(Value::as_u64)
        .filter(|n| *n <= MAX_RECORDS as u64).ok_or("Total da loja inválido.")? as u32;
    let rows = raw.get("items").and_then(Value::as_array).ok_or("Lista da loja inválida.")?;
    let count = total.saturating_sub(query.offset).min(PAGE_SIZE);
    if rows.len() != count as usize { return Err("Paginação da loja inconsistente.".into()); }
    let next = if query.offset + count < total { Some(query.offset + count) } else { None };
    match (raw.get("next_offset"), next) {
        (Some(v), None) if v.is_null() => (),
        (Some(v), Some(n)) if v.as_u64() == Some(n as u64) => (),
        _ => return Err("Próxima página inválida.".into()),
    }
    let mut seen = HashSet::new();
    let mut items = Vec::with_capacity(rows.len());
    for value in rows {
        let item: DiscoveryItem = serde_json::from_value(value.clone())
            .map_err(|_| "Metadados de loja inválidos.".to_string())?;
        if item.installable || !valid_id(&item.provider_id) || !valid_id(&item.item_id) ||
            !valid_text(&item.title) || !KINDS.contains(&item.kind.as_str()) ||
            !STATES.contains(&item.state.as_str()) ||
            query.kind.as_ref().is_some_and(|k| k != &item.kind) ||
            query.provider.as_ref().is_some_and(|p| p != &item.provider_id) ||
            !seen.insert((item.provider_id.clone(), item.item_id.clone())) {
            return Err("Item de descoberta inválido ou duplicado.".into());
        }
        items.push(item);
    }
    // The typed projection drops all unrecognized fields, including URLs and paths.
    Ok(DiscoveryPage { items, total, offset: query.offset, next_offset: next })
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    fn item(id: &str) -> Value {
        json!({"provider_id":"omni360","item_id":id,"title":"Port de exemplo","kind":"port",
            "state":"requires_assets","installable":false,"url":"https://example.invalid/file"})
    }
    #[test]
    fn metadata_projection_and_pagination() {
        let query = DiscoveryQuery { kind: Some("port".into()), ..Default::default() };
        let page = parse(json!({"total":51,"next_offset":50,"items":
            (0..50).map(|i| item(&i.to_string())).collect::<Vec<_>>()}), &query).unwrap();
        assert_eq!(page.items.len(),50);
        assert_eq!(page.next_offset,Some(50));
        assert!(serde_json::to_value(&page).unwrap()["items"][0].get("url").is_none());
        let last = DiscoveryQuery { offset:50, ..query };
        assert_eq!(parse(json!({"total":51,"next_offset":null,"items":[item("last")]}), &last).unwrap().next_offset,None);
    }
    #[test]
    fn refuses_forged_installability_bad_pagination_and_duplicates() {
        let query = DiscoveryQuery::default();
        let mut forged = item("a"); forged["installable"] = json!(true);
        for raw in [
            json!({"total":1,"next_offset":null,"items":[forged]}),
            json!({"total":2,"next_offset":null,"items":[item("a"),item("a")]}),
            json!({"total":1,"next_offset":50,"items":[item("a")]}),
            json!({"total":1,"items":[item("a")]}),
            json!({"total":5000,"next_offset":null,"items":[]}),
        ] { assert!(parse(raw,&query).is_err()); }
        let filtered = DiscoveryQuery { kind:Some("homebrew".into()), ..Default::default() };
        assert!(parse(json!({"total":1,"next_offset":null,"items":[item("a")]}),&filtered).is_err());
    }
    #[test]
    fn validates_filters() {
        let good = DiscoveryQuery { query:"A & B?".into(), provider:Some("omni360".into()), ..Default::default() };
        assert!(good.parameters().unwrap().contains(&("q","A & B?".into())));
        for query in [
            DiscoveryQuery { offset:1,..Default::default() },
            DiscoveryQuery { provider:Some("../bad".into()),..Default::default() },
            DiscoveryQuery { kind:Some("unknown".into()),..Default::default() },
            DiscoveryQuery { query:"a\nb".into(),..Default::default() },
        ] { assert!(query.parameters().is_err()); }
    }
}
