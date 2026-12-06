from anthroforge.core.construction import Control
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.points import Point
from anthroforge.desktop.browser_tree import owners


def test_shared_source_children_and_unbound_objects():
    root = SCP("Pelvis")
    child = SCP("Ilium", parent=root.id)
    shared = Point(owners=(root.id, child.id))
    handle = Point(parent=shared.id)
    loose = Point()
    hook = Control("Driver", follow=child.id)
    document = Document(entities=(root, child), objects=(shared, handle, loose), controls=(hook,))
    assert owners(document, shared.id) == sorted((root.id, child.id))
    assert owners(document, handle.id) == owners(document, shared.id)
    assert owners(document, hook.id) == [child.id]
    assert owners(document, loose.id) == []
