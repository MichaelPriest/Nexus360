//! Strict, opt-in companion contract for synthetic media and keyboard.
use serde::{Deserialize, Serialize};
use serde_json::Value;

pub const CAPABILITY: &str = "companion_controls_simulated";

pub(crate) fn available(mode: &str, capabilities: &[String]) -> bool {
    mode == "simulator" && capabilities.iter().any(|c| c == CAPABILITY)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum MediaCommand { Play, Pause, Stop, Forward, Rewind }

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Playback { Playing, Paused, Stopped }

#[derive(Debug, Deserialize, Serialize)]
pub struct Media {
    pub state: Playback,
    pub position_seconds: u32,
    pub duration_seconds: u32,
}

#[derive(Debug, Deserialize, Serialize)]
pub struct Snapshot {
    pub mode: String,
    pub keyboard_open: bool,
    pub media: Media,
}

pub(crate) fn parse(value: Value) -> Result<Snapshot, String> {
    let snapshot: Snapshot = serde_json::from_value(value)
        .map_err(|_| "Resposta de segunda tela inválida.".to_string())?;
    if snapshot.mode != "simulator" || snapshot.media.duration_seconds == 0 ||
        snapshot.media.position_seconds > snapshot.media.duration_seconds {
        return Err("Estado de segunda tela inválido.".into());
    }
    Ok(snapshot)
}

pub(crate) fn validate_text(text: &str) -> Result<(), String> {
    if text.is_empty() || text.len() > 256 || text.chars().any(char::is_control) {
        return Err("Digite de 1 a 256 bytes UTF-8, sem caracteres de controle.".into());
    }
    Ok(())
}

pub(crate) fn parse_ack(value: Value, expected: usize) -> Result<(), String> {
    if value.get("mode").and_then(Value::as_str) != Some("simulator") ||
        value.get("accepted_bytes").and_then(Value::as_u64) != Some(expected as u64) {
        return Err("Recebimento de texto não confirmado.".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn capability_is_simulator_only() {
        assert!(available("simulator", &[CAPABILITY.into()]));
        assert!(!available("cpp-host", &[CAPABILITY.into()]));
        assert!(!available("simulator", &[]));
    }
    #[test]
    fn keyboard_utf8_and_ack() {
        assert!(validate_text(&"é".repeat(128)).is_ok());
        for text in ["".into(), "é".repeat(129), "a\n".into(), "a\u{0085}".into()] {
            assert!(validate_text(&text).is_err());
        }
        assert!(parse_ack(json!({"mode":"simulator","accepted_bytes":4}), 4).is_ok());
        assert!(parse_ack(json!({"mode":"cpp-host","accepted_bytes":4}), 4).is_err());
        assert!(parse_ack(json!({"mode":"simulator","accepted_bytes":5}), 4).is_err());
    }
    #[test]
    fn validates_state_and_command() {
        let snapshot = |mode, position, duration, state| json!({"mode":mode,"keyboard_open":true,
            "media":{"state":state,"position_seconds":position,"duration_seconds":duration}});
        assert_eq!(parse(snapshot("simulator",15,900,"paused")).unwrap().media.state, Playback::Paused);
        for bad in [snapshot("cpp-host",15,900,"paused"), snapshot("simulator",901,900,"playing"),
            snapshot("simulator",0,0,"stopped"),snapshot("simulator",1,900,"unknown")] {
            assert!(parse(bad).is_err());
        }
        assert!(serde_json::from_value::<MediaCommand>(json!("launch")).is_err());
        assert_eq!(serde_json::to_value(MediaCommand::Forward).unwrap(), json!("forward"));
    }
}
