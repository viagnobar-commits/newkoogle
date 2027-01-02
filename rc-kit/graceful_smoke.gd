extends SceneTree

func _initialize() -> void:
	call_deferred("_exercise")

func _exercise() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("One scene path required")
		quit(2)
		return
	var err := change_scene_to_file(args[0])
	if err != OK:
		push_error("Scene load failed: " + str(err))
		quit(3)
		return
	await process_frame
	await process_frame
	if current_scene == null:
		push_error("Scene did not initialize")
		quit(4)
		return
	for i in range(120):
		await process_frame
	print("NEULBOM_SCENE_OK ", args[0])
	var sound := root.get_node_or_null("SoundManager")
	if sound == null:
		push_error("Shutdown manager missing")
		quit(5)
		return
	sound.shutdown_game()
