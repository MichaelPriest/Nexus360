//! Read-only synthetic player snapshot. No account identifiers or mutations.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashSet;

pub const CAPABILITY: &str = "player_simulated";
pub(crate) fn available(mode: &str, caps: &[String]) -> bool {
    mode == "simulator" && caps.iter().any(|c| c == CAPABILITY)
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Player { pub name: String, pub gamerscore: u32 }
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct RecentGame {
    pub id: String, pub name: String, pub earned_score: u32, pub total_score: u32,
    pub unlocked: u32, pub total: u32,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct PlayerSnapshot {
    pub mode: String, pub player: Player, pub recent_games: Vec<RecentGame>,
}
fn label(s: &str) -> bool {
    !s.trim().is_empty() && s.encode_utf16().count() <= 80 && !s.chars().any(char::is_control)
}
pub(crate) fn parse(value: Value) -> Result<PlayerSnapshot, String> {
    let data: PlayerSnapshot = serde_json::from_value(value).map_err(|_| "Perfil inválido.".to_string())?;
    if data.mode != "simulator" || !label(&data.player.name) || data.player.gamerscore > 100_000_000 ||
        data.recent_games.len() > 20 {
        return Err("Perfil inválido.".into());
    }
    let mut ids = HashSet::new();
    let mut sum = 0u32;
    for game in &data.recent_games {
        if !(1..=64).contains(&game.id.len()) ||
            !game.id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') ||
            !ids.insert(game.id.as_str()) || !label(&game.name) ||
            game.total_score > 100_000 || game.earned_score > game.total_score ||
            game.total > 1000 || game.unlocked > game.total {
            return Err("Jogo recente inválido.".into());
        }
        sum += game.earned_score; // at most 20 * 100000
    }
    if sum > data.player.gamerscore { return Err("Gamerscore inconsistente.".into()); }
    Ok(data)
}
#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    fn fixture()->Value {
        json!({"mode":"simulator","player":{"name":"Demo","gamerscore":100},
            "recent_games":[{"id":"demo","name":"Jogo demo","earned_score":100,"total_score":200,"unlocked":2,"total":4}]})
    }
    #[test]
    fn strict_profile() {
        assert_eq!(parse(fixture()).unwrap().player.gamerscore,100);
        for (field,value) in [("earned_score",json!(201)),("unlocked",json!(5)),
            ("total",json!(-1)),("id",json!("../x")),("name",json!("\n")),("total_score",json!(true)),
            ("extra",json!("secret"))] {
            let mut invalid=fixture();invalid["recent_games"][0][field]=value;
            assert!(parse(invalid).is_err());
        }
        let mut data=fixture();data["recent_games"]=Value::Array(vec![data["recent_games"][0].clone();2]);
        assert!(parse(data).is_err());
        let mut data=fixture();data["recent_games"]=Value::Array(vec![data["recent_games"][0].clone();21]);
        assert!(parse(data).is_err());
        let mut data=fixture();data["player"]["gamerscore"]=json!(99);assert!(parse(data).is_err());
        let mut data=fixture();data["mode"]=json!("native");assert!(parse(data).is_err());
    }
    #[test]
    fn requires_simulator() {
        assert!(available("simulator",&[CAPABILITY.into()]));
        assert!(!available("native",&[CAPABILITY.into()]));
        assert!(!available("simulator",&[]));
    }
}
