# Graph SCPs (0.5.0 SCP graph editor): Mean Curvature Skeleton extraction and the graph stage.
target_sources(af_native PRIVATE src/skeleton_poles.cpp src/skeleton_flow.cpp src/skeleton_contract.cpp
    src/skeleton_meso.cpp src/skeleton_api.cpp src/bone_graph_prepare.cpp src/bone_graph_prune.cpp
    src/bone_graph_branches.cpp src/bone_graph_slide.cpp src/bone_graph_mirror.cpp src/bone_graph_restore.cpp src/bone_graph_api.cpp src/bone_skin_axes.cpp src/bone_skin_bind.cpp
    src/bone_skin_deform.cpp src/bone_skin_fk.cpp src/bone_skin_api.cpp
    src/bone_skin_surface.cpp src/bone_skin_direction.cpp
    src/bone_mesh_check.cpp src/bone_mesh_repair.cpp src/bone_mesh_surface.cpp src/bone_mesh_api.cpp
    src/bone_mirror.cpp src/bone_mirror_half.cpp src/bone_mirror_api.cpp)
if(BUILD_TESTING)
    add_executable(af_skeleton_tests tests/skeleton_test.cpp)
    target_link_libraries(af_skeleton_tests PRIVATE af_native)
    target_compile_definitions(af_skeleton_tests PRIVATE _USE_MATH_DEFINES)
    add_test(NAME native_skeleton COMMAND af_skeleton_tests)
endif()
