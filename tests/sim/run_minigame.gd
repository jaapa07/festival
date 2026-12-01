## Executa minigames do inicio ao fim com 4 CPUs (sem janela) e valida o resultado.
## Uso: godot --headless --path . res://tests/sim/run_minigame.tscn -- <id|all> [vezes] [nivel_ia]
extends Node

func _ready() -> void:
	_run.call_deferred()


func _run() -> void:
	await get_tree().process_frame
	var a := OS.get_cmdline_user_args()
	var ids: Array = []
	if a.is_empty() or a[0] == "all":
		ids = Data.minigame_order.filter(func(i: String) -> bool: return ResourceLoader.exists(str(Data.minigames[i]["scene"])))
	else:
		ids = Array(a[0].split(","))
	var reps := int(a[1]) if a.size() > 1 else 1
	var lvl := int(a[2]) if a.size() > 2 else 1
	var fails := 0
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 60
	for id in ids:
		var info: Dictionary = Data.minigames[id]
		for r in reps:
			Rng.reseed(77 + r)
			Game.default_players(0)
			for p in Game.players:
				p.ai_level = (lvl + p.index) % 3 if lvl < 0 else lvl
			var kind := str(info["type"])
			var teams: Array = [0, 1] if kind == "duel" else ([0, 0, 1, 1] if kind == "2v2" else ([0, 1, 1, 1] if kind == "1v3" else [0, 1, 2, 3]))
			var ps := load(str(info["scene"])) as PackedScene
			var inst: Node = ps.instantiate() if ps else null
			if not (inst is MinigameBase):
				fails += 1
				print("MG %s FALHOU: cena/script nao carrega" % id)
				if inst:
					inst.free()
				continue
			var mg: MinigameBase = inst
			mg.configure(id, kind, teams, "board")
			var t0 := Time.get_ticks_msec()
			add_child(mg)
			var box := {"res": {}, "done": false}
			mg.finished.connect(func(r2: Dictionary) -> void:
				box["res"] = r2
				box["done"] = true)
			while not box["done"] and Time.get_ticks_msec() - t0 < 120000:
				await get_tree().process_frame
			var ok: bool = box["done"]
			var res: Dictionary = box["res"]
			var pl: Array = res.get("placements", [])
			if ok:
				if pl.size() != 4:
					ok = false
				for i in (4 if pl.size() == 4 else 0):
					var inside: bool = (i in mg.participants)
					if inside and (int(pl[i]) < 1 or int(pl[i]) > 4):
						ok = false
					if not inside and int(pl[i]) != 0:
						ok = false
			if not ok:
				fails += 1
			print("MG %s rep=%d %s placements=%s scores=%s game_time=%.1fs" % [id, r, "OK" if ok else "FALHOU", pl, res.get("scores", []), (Time.get_ticks_msec() - t0) / 1000.0 * Engine.time_scale])
			mg.queue_free()
			await get_tree().process_frame
	print("MG RESUMO falhas=%d" % fails)
	get_tree().quit(1 if fails > 0 else 0)
