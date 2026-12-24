extends Node
## Confere a sintaxe de todos os scripts sem abrir o jogo: godot --headless --path jogo res://testes/sintaxe.tscn

func _ready() -> void:
	var n := 0
	for pasta in ["res://scripts/", "res://testes/"]:
		for f in DirAccess.get_files_at(pasta):
			if f.ends_with(".gd"):
				var s: GDScript = load(pasta + f)
				if s == null or not s.can_instantiate():
					print("sintaxe: FALHA em ", f)
					n += 1
	print("sintaxe: %d com erro" % n)
	get_tree().quit()
