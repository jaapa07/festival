class_name PlayerState
extends RefCounted
## Estado de um participante durante uma partida.

var index: int = 0
var character_id: String = "pipa"
var is_ai: bool = true
var ai_level: int = 1          # 0 facil, 1 normal, 2 dificil
var device: int = -1           # dispositivo de entrada (InputRouter)
var team: int = -1             # modo duplas: 0 ou 1

var coins: int = 10
var crystals: int = 0
var items: Array[String] = []
var space_id: String = ""
var prev_space_id: String = ""
var shielded: bool = false
var key_active: bool = false
var use_personal_dice: bool = false
var last_space_type: String = ""
var animo: int = 10            # Festa Agitada: 0..10
var dice_penalty: int = 0      # Festa Agitada: desconto no proximo dado (Tambor)

# estatisticas para os bonus finais
var stats := {
	"minigame_coins": 0,
	"spaces_moved": 0,
	"event_spaces": 0,
	"items_used": 0,
	"max_turn_coins": 0,
	"minigame_wins": 0,
	"turn_coins": 0,
}


func display_name() -> String:
	return Data.char_name(character_id)


func color() -> Color:
	return Data.char_color(character_id)


func to_dict() -> Dictionary:
	return {
		"index": index, "character_id": character_id, "is_ai": is_ai, "ai_level": ai_level,
		"device": device, "team": team, "coins": coins, "crystals": crystals,
		"items": Array(items), "space_id": space_id, "prev_space_id": prev_space_id,
		"shielded": shielded, "stats": stats.duplicate(),
		"animo": animo, "dice_penalty": dice_penalty,
	}


static func from_dict(d: Dictionary) -> PlayerState:
	var p := PlayerState.new()
	p.index = int(d.get("index", 0))
	p.character_id = str(d.get("character_id", "pipa"))
	p.is_ai = bool(d.get("is_ai", true))
	p.ai_level = int(d.get("ai_level", 1))
	p.device = int(d.get("device", -1))
	p.team = int(d.get("team", -1))
	p.coins = int(d.get("coins", 10))
	p.crystals = int(d.get("crystals", 0))
	p.items.clear()
	for it in d.get("items", []):
		p.items.append(str(it))
	p.space_id = str(d.get("space_id", ""))
	p.prev_space_id = str(d.get("prev_space_id", ""))
	p.shielded = bool(d.get("shielded", false))
	p.animo = clampi(int(d.get("animo", 10)), 0, 10)
	p.dice_penalty = maxi(0, int(d.get("dice_penalty", 0)))
	var st: Dictionary = d.get("stats", {})
	for k in st:
		p.stats[k] = int(st[k])
	return p
