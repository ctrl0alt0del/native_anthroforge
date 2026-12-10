import QtQuick
import QtQuick3D

// Draw the 3D graph above the bone, with widths and marker radii in logical pixels.
Canvas {
    id: overlay
    required property Camera camera
    required property real pixelsAtUnitDepth
    property bool orthographic: false
    property var lines: ({})
    property var points: ({})
    onLinesChanged: requestPaint()
    onPointsChanged: requestPaint()
    onCameraChanged: requestPaint()
    onPixelsAtUnitDepthChanged: requestPaint()
    onOrthographicChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    Connections {
        target: overlay.camera
        function onSceneTransformChanged() { overlay.requestPaint(); }
        function onClipNearChanged() { overlay.requestPaint(); }
        function onClipFarChanged() { overlay.requestPaint(); }
    }

    function cameraPoint(row) {
        return camera.mapPositionFromScene(Qt.vector3d(row[0], row[2], -row[1]));
    }
    function projected(p) {
        const scale = orthographic ? pixelsAtUnitDepth : pixelsAtUnitDepth / -p.z;
        return Qt.point(width / 2 + p.x * scale, height / 2 - p.y * scale);
    }
    function segment(ctx, a, b) {
        const near = camera.clipNear, far = camera.clipFar;
        if ((-a.z < near && -b.z < near) || (-a.z > far && -b.z > far)) return;
        const start = projected(clipped(a, b, near, far));
        const end = projected(clipped(b, a, near, far));
        ctx.moveTo(start.x, start.y);
        ctx.lineTo(end.x, end.y);
    }
    function clipped(p, other, near, far) {
        const depth = Math.max(near, Math.min(far, -p.z));
        if (depth === -p.z) return p;
        return p.plus(other.minus(p).times((depth + p.z) / (p.z - other.z)));
    }
    function strokes(ctx, pairs, width, color) {
        if (!pairs || !pairs.length) return;
        ctx.beginPath();
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.lineCap = "round";
        for (let i = 0; i + 1 < pairs.length; i += 2)
            segment(ctx, cameraPoint(pairs[i]), cameraPoint(pairs[i + 1]));
        ctx.stroke();
    }
    function markers(ctx, rows, radius, color) {
        if (!rows || !rows.length) return;
        ctx.beginPath();
        ctx.fillStyle = color;
        for (const row of rows) {
            const p = cameraPoint(row);
            if (-p.z < camera.clipNear || -p.z > camera.clipFar) continue;
            const center = projected(p);
            ctx.moveTo(center.x + radius, center.y);
            ctx.arc(center.x, center.y, radius, 0, Math.PI * 2);
        }
        ctx.fill();
    }
    onPaint: {
        const ctx = getContext("2d");
        ctx.clearRect(0, 0, width, height);
        strokes(ctx, lines.pruned, 1, "#7d8a99");
        strokes(ctx, lines.branches, 2, Theme.controlColor);
        strokes(ctx, lines.selected, 3, Theme.accent);
        markers(ctx, points.handles, 3.5, Theme.handleColor);
        markers(ctx, points.ends, 3.5, Theme.controlColor);
        markers(ctx, points.junctions, 5, Theme.curvePointColor);
        markers(ctx, points.root, 7, Theme.snapColor);
        markers(ctx, points.selected, 6, Theme.accent);
    }
}
