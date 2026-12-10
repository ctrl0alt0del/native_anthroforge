import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick3D

// Graphs of the bones whose tree-row toggle is on, drawn over the scene as in the graph
// editor's Shape stage so every control stays pickable. Picks and drags go to App.graphDisplay.
View3D {
    id: view
    objectName: "graphDisplayView"
    required property var sourceCamera
    required property bool orthographic
    required property real distance
    readonly property var graphs: App.graphDisplay.scene
    visible: App.graphDisplay.shownIds.length > 0
    camera: rig.camera
    environment: SceneEnvironment {
        backgroundMode: SceneEnvironment.Transparent
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
    }
    PresentationCamera { id: rig; sourceCamera: view.sourceCamera; orthographic: view.orthographic }
    Node {
        eulerRotation.x: -90
        GraphEditorStroke { points: view.graphs.lines || []; stroke: view.distance * 0.0016; color: Theme.controlColor }
        GraphEditorPoints { points: view.graphs.handles || []; radius: view.distance * 0.0045; color: Theme.handleColor }
        GraphEditorPoints { points: view.graphs.ends || []; radius: view.distance * 0.0045; color: Theme.controlColor }
        GraphEditorPoints { points: view.graphs.junctions || []; radius: view.distance * 0.0065; color: Theme.curvePointColor }
        GraphEditorPoints { objectName: "graphDisplaySelected"; points: view.graphs.selected || []; radius: view.distance * 0.0085; color: Theme.accent }
    }
}
