import QtQuick
import QtQuick3D

Node {
    id: scene
    required property var state
    Repeater3D {
        model: scene.state.tiles || []
        Model {
            required property var modelData
            readonly property var q: modelData.rotation
            readonly property var p: modelData.point
            source: "#Rectangle"
            position: Qt.vector3d(p[0], p[1], p[2])
            rotation: Qt.quaternion(q[0], q[1], q[2], q[3])
            scale: Qt.vector3d((modelData.length + modelData.width * .12) / 100, modelData.width / 100, 1)
            materials: DefaultMaterial {
                lighting: DefaultMaterial.NoLighting
                cullMode: Material.NoCulling
                diffuseColor: Theme[modelData.color]
                diffuseMap: Texture { source: modelData.head ? "MembraneHead.svg" : "MembraneShaft.svg" }
            }
        }
    }
    Repeater3D {
        model: scene.state.handles || []
        Model {
            required property var modelData
            readonly property var p: modelData.point
            readonly property real radius: (scene.state.size || 0) * .025
            source: modelData.root ? "#Cube" : "#Sphere"
            position: Qt.vector3d(p[0], p[1], p[2])
            scale: Qt.vector3d(radius, radius, radius)
            materials: DefaultMaterial {
                lighting: DefaultMaterial.NoLighting
                diffuseColor: Theme[modelData.color]
            }
        }
    }
}
