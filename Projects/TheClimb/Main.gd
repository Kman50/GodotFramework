extends Node2D

const InputRegistery = preload("res://inputRegistery.gd")


# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	InputRegistery.register_inputs()


# Called every frame. 'delta' is the elapsed time since the previous frame.
func _process(_delta: float) -> void:
	pass
