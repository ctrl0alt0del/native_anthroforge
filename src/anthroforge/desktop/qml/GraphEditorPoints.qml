import QtQuick
import QtQuick3D
import AnthroForge.Native 1.0

// Graph controls as small unlit markers.
Model {
    id: model
    property var points: []
    property real radius: 0.005
    property color color: "white"
    visible: points.length > 0
    geometry: ControlGeometry { points: model.points; radius: model.radius }
    materials: DefaultMaterial { diffuseColor: model.color; lighting: DefaultMaterial.NoLighting; cullMode: Material.NoCulling }
}
