extends SceneTree
## Bakes the terrain mesh to res://baked/terrain.res so the game loads it instead of building it.
## Run again after changing World.terrain_h:
##   Godot_console.exe --headless --path godot -s res://tools/bake_world.gd
func _init() -> void:
	var w: Node3D = load("res://scripts/world.gd").new()
	DirAccess.make_dir_recursive_absolute("res://baked")
	var err := ResourceSaver.save(w._terrain_mesh(), "res://baked/terrain.res")
	print("BAKED terrain err ", err)
	w.free()
	quit()
