//! Bounded, read-only simulation events; no keyboard content or arbitrary payloads.
use serde::{Deserialize, Serialize};
use serde_json::Value;

pub const CAPABILITY: &str = "activity_simulated";
pub const MAX_CURSOR: u64 = 9_007_199_254_740_991;
pub(crate) fn available(mode: &str, caps: &[String]) -> bool {
    mode == "simulator" && caps.iter().any(|c| c == CAPABILITY)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum EventKind { InputReceived, MediaChanged, KeyboardSubmitted, DownloadChanged }

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct ActivityEvent { pub sequence: u64, pub kind: EventKind }

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct ActivityPage {
    pub mode: String,
    pub items: Vec<ActivityEvent>,
    pub next_cursor: u64,
    pub gap: bool,
}
pub(crate) fn parse(value: Value, after: u64) -> Result<ActivityPage, String> {
    let page: ActivityPage = serde_json::from_value(value)
        .map_err(|_| "Página de atividades inválida.".to_string())?;
    if after > MAX_CURSOR || page.mode != "simulator" || page.items.len() > 50 ||
        page.next_cursor > MAX_CURSOR || page.next_cursor < after {
        return Err("Página de atividades inválida.".into());
    }
    let mut last = after;
    for (i, event) in page.items.iter().enumerate() {
        if event.sequence > MAX_CURSOR || event.sequence <= last ||
            (event.sequence != last + 1 && !(i == 0 && page.gap)) {
            return Err("Sequência inválida.".into());
        }
        last = event.sequence;
    }
    if page.next_cursor != last || (page.gap && page.items.first().is_none_or(|event| event.sequence == after + 1)) {
        return Err("Cursor inválido.".into());
    }
    Ok(page)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    fn page(seq:u64,gap:bool,kind:&str)->Value {
        json!({"mode":"simulator","items":[{"sequence":seq,"kind":kind}],"next_cursor":seq,"gap":gap})
    }
    #[test]
    fn validates_cursor_and_gap(){
        assert_eq!(parse(page(2,false,"media_changed"),1).unwrap().next_cursor,2);
        assert!(parse(page(5,true,"keyboard_submitted"),1).is_ok());
        assert!(parse(page(5,false,"media_changed"),1).is_err());
        assert!(parse(page(2,true,"media_changed"),1).is_err());
        assert!(parse(page(2,false,"secret"),1).is_err());
        assert!(parse(page(MAX_CURSOR+1,true,"input_received"),0).is_err());
        let mut payload=page(1,false,"keyboard_submitted");
        payload["items"][0]["text"]=json!("private");
        assert!(parse(payload,0).is_err());
    }
    #[test]
    fn strict_capability(){
        assert!(available("simulator",&[CAPABILITY.into()]));
        assert!(!available("native",&[CAPABILITY.into()]));
        assert!(!available("simulator",&[]));
    }
}
