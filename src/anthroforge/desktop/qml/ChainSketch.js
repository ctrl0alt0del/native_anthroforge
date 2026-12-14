.pragma library

function bounds(rows, bones, w, h) {
    const points = []
    for (const row of rows) {
        for (const k of row.members) points.push(...bones[k].outline)
        points.push(...row.axis)
    }
    const xs = points.map(p => p[0]), ys = points.map(p => p[1])
    const x = Math.min(...xs), y = Math.min(...ys)
    const dx = Math.max(...xs) - x, dy = Math.max(...ys) - y
    const scale = Math.min((w-60)/Math.max(dx,1e-12), (h-80)/Math.max(dy,1e-12))
    return p => [(p[0]-x-dx/2)*scale+w/2, (p[1]-y-dy/2)*scale+h/2+8, p[2]]
}

function path(row, project) {
    const points = row.axis.map(project)
    const depth = row.depth ?? points[1][2]
    const j = Math.max(1, points.findIndex(p => p[2] >= depth))
    const a = points[j-1], b = points[j]
    const t = (depth-a[2]) / (b[2]-a[2])
    const cut = [a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])]
    return {points, cut, prefix:points.slice(0,j).concat([cut]), tip:points[points.length-1]}
}

function nearest(points,x,y) {
    let best = Infinity, value = 0
    for (let j=1; j<points.length; ++j) {
        const a = points[j-1], b = points[j], dx = b[0]-a[0], dy = b[1]-a[1]
        const t = Math.min(1,Math.max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy || 1)))
        const delta = Math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)
        if (delta < best) {
            best = delta
            value = a[2] + t*(b[2]-a[2])
        }
    }
    return Math.max(.001, Math.round(value*1000)/1000)
}

function polygon(ctx,points,color) {
    ctx.beginPath()
    for (const p of points) ctx.lineTo(p[0],p[1])
    ctx.closePath()
    ctx.fillStyle = color
    ctx.fill()
}

function drawBones(ctx, rows, bones, paths, project, colors, pick) {
    for (let i=0; i<rows.length; ++i) {
        const row = rows[i]
        if (row.connect && paths[i+1]) {
            const strip = paths[i].prefix.concat(paths[i+1].prefix.slice().reverse())
            ctx.globalAlpha = .38
            polygon(ctx,strip,colors.fill)
            ctx.globalAlpha = 1
        }
    }
    rows.forEach((row,i) => {
        for (const k of row.members)
            polygon(ctx,bones[k].outline.map(project),i === pick ? colors.selected : colors.bone)
    })
}

function landmarks(ctx, paths, rows, colors, pick) {
    ctx.strokeStyle = colors.fill
    ctx.lineWidth = 2.5
    for (let i=0; i<paths.length; ++i) {
        if (!rows[i].connect || !paths[i+1]) continue
        const p = paths[i].cut, q = paths[i+1].cut
        ctx.beginPath()
        ctx.moveTo(p[0],p[1])
        ctx.lineTo(q[0],q[1])
        ctx.stroke()
    }
    paths.forEach((p,i) => mark(ctx,p,i,i === pick ? colors.selected : colors.fill,colors))
}

function mark(ctx,p,i,color,colors) {
    ctx.strokeStyle = colors.base
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(p.cut[0],p.cut[1],6,0,2*Math.PI)
    ctx.fill()
    ctx.stroke()
    ctx.fillStyle = colors.label
    ctx.font = "bold 13px sans-serif"
    ctx.textAlign = "center"
    ctx.fillText(String(i+1),p.tip[0],p.tip[1]-13)
}
