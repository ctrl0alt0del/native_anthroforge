import json
import subprocess
import sys

import pytest

from tests.graph_fixtures import graph_path


def test_headless_core_does_not_import_qt_or_blender():
    code = "from anthroforge.cli import main; import sys; main(['new']); "
    code += "assert not any(n.startswith(('PySide6', 'bpy', 'bmesh')) for n in sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["entity_count"] == 0


@pytest.mark.routed
def test_piqp_preferences_and_evaluation_do_not_import_qt():
    code = (
        "import sys; from anthroforge.application.session import Session; "
        "s=Session(); s.command('preferences.set',routing_backend='PIQP'); "
        "key=s.command('curve.create',engine='ROUTED'); s.wait(); "
        "p=s.resources.paths[s.document.object(key).result.asset]; "
        "assert p.diagnostics.backend=='PIQP'; s.close(); "
        "assert not any(n.startswith(('PySide6','shiboken6','bpy')) for n in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_cli_has_native_runtime():
    command = [sys.executable, "-m", "anthroforge", "doctor", "--require-native"]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["native"]["abi"] == 1


def test_cli_rejects_invalid_document():
    command = [sys.executable, "-m", "anthroforge", "new", "--name", " "]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 1
    assert "error" in json.loads(result.stdout)


def test_issue_workflow_does_not_import_qt_or_blender():
    code = (
        "import sys; from anthroforge.application.session import Session; "
        f"s=Session(); e=s.command('import',path={str(graph_path())!r},units=1)['entity_id']; "
        "s.wait(); s.command('update_mode',mode='MANUAL'); "
        "k=s.document.entity(e).construction.keys[0].text(); "
        "s.command('graph.controls.set',entity=e,controls={k:(0,0,0.08,0,0,0,1,1,1)}); "
        "s.wait(); row=s.command('issues.list')['records'][0]; "
        "s.command('issues.fix',identity=row['id'],name='evaluate'); s.wait(); "
        "assert s.command('issues.repairs')[-1]['state']=='DONE'; s.close(); "
        "assert not any(n.startswith(('PySide6','shiboken6','bpy','bmesh')) for n in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_skin_fitting_and_preview_do_not_import_qt_or_blender():
    code = (
        "import sys; from anthroforge.application.session import Session; "
        "from tests.test_skin_fit_jobs import fit,setup; "
        "s=Session(); item=fit(s,setup(s)); "
        "s.command('skin.fit.preview',identity=item.id,value=0.1); s.wait(); "
        "assert s.command('skin.fit.preview.status')['visible']; s.close(); "
        "assert not any(n.startswith(('PySide6','shiboken6','bpy','bmesh')) for n in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
