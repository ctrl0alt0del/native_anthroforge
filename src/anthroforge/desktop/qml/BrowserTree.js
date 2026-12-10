.pragma library

function node(key, item, role) {
    return {key: key, id: item.id || "", name: item.name, kind: item.kind || "", role: role,
            readonly: !!item.readonly, status: item.status || "", children: [], parentKey: "",
            graph: !!(item.primitive && item.primitive.kind === "GRAPH")}
}

function attach(parent, child) {
    child.parentKey = parent.key
    parent.children.push(child)
}

function folder(key, name) {
    return node("folder:" + key, {name: name}, "folder")
}

function attachOwner(item, nodes, roots) {
    const row = nodes[item.id], parent = nodes[item.parent]
    attach(row, folder(item.id, "Bound Objects"))
    if (parent) attach(parent, row)
    else roots.push(row)
}

function addReference(item, nodes, loose) {
    const owners = item.owners || []
    const folders = owners.filter(key => nodes[key]).map(key => nodes[key].children[0])
    if (!owners.length) folders.push(loose)
    for (const group of folders)
        attach(group, node(group.key + "/" + item.id, item, "object"))
}

function tree(anatomy, objects) {
    const roots = [], nodes = {}, loose = folder("loose", "Unbound objects")
    for (const item of anatomy) nodes[item.id] = node(item.id, item, "owner")
    for (const item of anatomy) attachOwner(item, nodes, roots)
    for (const item of objects) addReference(item, nodes, loose)
    if (loose.children.length) roots.push(loose)
    return roots
}

function expanded(row, overrides) {
    if (row.key in overrides) return overrides[row.key]
    return row.role === "owner" && !row.parentKey && row.children.length > 1
}

function matches(row, query) {
    const text = row.role === "object" ? row.name + " " + row.kind : row.name
    return text.toLowerCase().includes(query) || row.children.some(c => matches(c, query))
}

function flatten(rows, state, query, depth, result) {
    for (const row of rows) {
        if (query && !matches(row, query)) continue
        const opened = query ? !!row.children.length : expanded(row, state)
        result.push({node: row, depth: depth, open: opened})
        if (opened) flatten(row.children, state, query, depth + 1, result)
    }
    return result
}

function find(rows, value, field = "id") {
    for (const row of rows) {
        if (row[field] === value) return row
        const child = find(row.children, value, field)
        if (child) return child
    }
    return null
}

function reveal(roots, row, state) {
    const next = Object.assign({}, state)
    while (row && row.parentKey) {
        next[row.parentKey] = true
        row = find(roots, row.parentKey, "key")
    }
    return next
}
