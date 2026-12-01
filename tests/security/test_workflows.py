import json
from pathlib import Path


def test_workflow_graph_and_no_agent_tools():
    for path in Path('n8n').glob('*.json'):
        workflow = json.loads(path.read_text(encoding='utf-8'))
        names = {n['name'] for n in workflow['nodes']}
        assert workflow['active'] is False
        assert workflow.get('pinData') == {}
        for source, groups in workflow['connections'].items():
            assert source in names
            for outputs in groups.values():
                for output in outputs:
                    assert all(edge['node'] in names for edge in output)
        assert all('agent' not in n['type'].lower() and 'mistral' not in n['type'].lower()
                   and 'memory' not in n['type'].lower() for n in workflow['nodes'])
    workflow = json.loads(Path('n8n/n8n.json').read_text(encoding='utf-8'))
    webhook = workflow['nodes'][0]
    assert webhook['parameters']['authentication'] == 'headerAuth'
    assert webhook['credentials']['httpHeaderAuth']['id'] == 'secure-gateway-header'
