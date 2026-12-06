from pathlib import Path
import sys

path = Path(sys.argv[1]) / "main" / "main.cpp"
source = path.read_text(encoding="utf-8")

old = """\
\t\t\t\tRef<PackedScene> scenedata = ResourceLoader::load(local_game_path);
\t\t\t\tif (scenedata.is_valid()) {
\t\t\t\t\tscene = scenedata->instantiate();
\t\t\t\t}"""

new = """\
                if (local_game_path.ends_with(".gd")) {
                    Ref<Script> entry_script =
                            ResourceLoader::load(local_game_path);

                    ERR_FAIL_COND_V_MSG(
                            entry_script.is_null() ||
                            !entry_script->can_instantiate(),
                            EXIT_FAILURE,
                            "Invalid startup script."
                    );

                    StringName base =
                            entry_script->get_instance_base_type();

                    ERR_FAIL_COND_V_MSG(
                            !ClassDB::is_parent_class(base, "Node"),
                            EXIT_FAILURE,
                            "Startup script must inherit Node."
                    );

                    scene = Object::cast_to<Node>(
                            ClassDB::instantiate(base)
                    );

                    ERR_FAIL_NULL_V(scene, EXIT_FAILURE);
                    scene->set_script(entry_script);
                } else {
                    Ref<PackedScene> scenedata =
                            ResourceLoader::load(local_game_path);

                    if (scenedata.is_valid()) {
                        scene = scenedata->instantiate();
                    }
                }"""

if source.count(old) != 1:
    raise SystemExit(
        "Startup code differs from Godot 4.6-stable "
        "or the patch has already been applied."
    )

source = source.replace(old, new, 1)

# Avoid opening the GDScript as a PackedScene
# if compiling a headless editor-capable tool.
source = source.replace(
    "if (!game_path.is_empty() && !project_manager) {",
    'if (!game_path.is_empty() && !project_manager && '
    '!(editor && game_path.ends_with(".gd"))) {',
    1
)

path.write_text(source, encoding="utf-8")
print("Script-only startup support installed.")