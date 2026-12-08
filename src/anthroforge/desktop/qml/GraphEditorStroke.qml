import QtQuick
import QtQuick3D
import AnthroForge.Native 1.0

// Graph segments as thin unlit tubes; points holds segment end pairs.
Model {
    id: model
    property var points: []
    property real stroke: 0.001
    property color color: "white"
    visible: points.length > 1
    geometry: ControlGeometry { points: model.points; segments: true; stroke: model.stroke }
    materials: DefaultMaterial { diffuseColor: model.color; lighting: DefaultMaterial.NoLighting }
}
