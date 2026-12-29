"""Explicitly synthetic read-only player data, never imported from Xbox Live."""
CAPABILITY = "player_simulated"


def snapshot():
    return {
        "mode": "simulator",
        "player": {"name": "Jogador de laboratório", "gamerscore": 150},
        "recent_games": [
            {"id": "demo-explore", "name": "Exploração experimental",
             "earned_score": 100, "total_score": 200, "unlocked": 2, "total": 4},
            {"id": "demo-race", "name": "Corrida de laboratório",
             "earned_score": 50, "total_score": 100, "unlocked": 1, "total": 3},
        ],
    }
