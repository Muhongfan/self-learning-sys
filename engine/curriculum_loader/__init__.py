"""Read-only, validated learning material. Source files are inert text."""
from pathlib import Path

from engine.schema_validator import PLAN, WORK, REGISTRY, ROOT, V2, V3, courses, decode, scan
from engine.schema_validator.contracts import check, check_ticket, require


class CurriculumLoader:
    def __init__(self, data_dir=None):
        self.root = Path(data_dir) if data_dir else ROOT / 'data'

    def resolve(self, relative_path):
        name = str(relative_path)
        check(name, 'Path', 'asset')
        for old, new in [('docs/learning-plan-v3/', V3), ('accelerator/', V2)]:
            if name.startswith(old):
                name = new + name[len(old):]
        parts = Path(name).parts
        require(parts and parts[0] in ('curriculum', 'labs', 'projects'), name, 'outside assets')
        target = self.root
        for part in parts:
            target /= part
            require(not target.is_symlink(), name, 'symlink')
        return target

    def curriculum(self):
        assets = {}
        docs, hashes = scan(self.root, paths=['curriculum'], assets=assets)
        for key in (PLAN, WORK, REGISTRY, V2+'curriculum-v2.0.json'):
            require(key in docs, key, 'missing curriculum file')
        summary = courses(docs, hashes)
        outline = docs[V2+'curriculum-v2.0.json']
        check(outline.get('version'), '=2.0', 'v2.version')
        check(outline.get('weeks'), ('Map',), 'v2.weeks')
        ids = set()
        for task in docs[REGISTRY]:
            check(task, 'Map', REGISTRY)
            check(task.get('id'), 'Task', REGISTRY+'.id')
            require(task['id'] not in ids, REGISTRY, 'duplicate task')
            ids.add(task['id'])
        result = {version: {k.removeprefix(prefix): v for k,v in assets.items()
                            if k.startswith(prefix)}
                  for version, prefix in [('v2', V2), ('v3', V3)]}
        plan = docs[PLAN]
        result['units'] = {unit['id']: dict(unit, lessons=docs[WORK]['units'][unit['id']])
                           for unit in plan['modules'] + plan['activities']}
        return result, summary

    def load(self):
        curriculum, summary = self.curriculum()
        result = dict(curriculum=curriculum, summary=summary)
        for category in ('labs', 'projects'):
            assets = {}
            scan(self.root, paths=[category], assets=assets)
            require(assets, category, 'empty collection')
            result[category] = {k.removeprefix(category+'/'): v for k,v in assets.items()}
        return result

    def ticket(self, task):
        """Read only the registered V2 ticket. Missing and invalid are distinct."""
        name = task.get('ticket')
        check(name, 'Path', 'ticket')
        require(name.startswith('accelerator/') and name.endswith('.json'), 'ticket', 'invalid V2 path')
        path = self.resolve(name)
        if not path.exists():
            return None
        require(path.is_file(), name, 'expected a file')
        ticket = decode(path.read_bytes(), name)
        check_ticket(ticket, task)
        return ticket

    def day(self, task_id, *, require_detailed=False):
        check(task_id, 'Task', 'task_id')
        docs, _ = scan(self.root, paths=[REGISTRY])
        task = next((t for t in docs[REGISTRY] if t['id'] == task_id), None)
        require(task, task_id, 'unknown task')
        try:
            ticket = self.ticket(task) or {}
        except ValueError as exc:
            return {**task, 'lesson': {}, 'materials': [], 'ticket_error': str(exc)}
        if require_detailed:
            require(ticket.get('planning_status') == 'DETAILED', task_id, 'Lesson changed. Refresh the page.')
        prefix = f"w{task['week']:02}/day{task['day']:02}/"
        assets = {}
        directory = self.resolve('labs/'+prefix)
        if directory.is_dir():
            scan(self.root, paths=['labs/'+prefix], assets=assets)
        materials = [k.removeprefix('labs/') for k in assets if k.startswith('labs/'+prefix)]
        fields = ('learning_goals', 'reading', 'reading_questions', 'implementation',
                  'verification', 'deliverables', 'test_command')
        return {**task, 'lesson': {k: ticket[k] for k in fields if k in ticket},
                'materials': materials}

    def material(self, task_id, name):
        require(name in self.day(task_id)['materials'], 'material', 'This material does not belong to the current task')
        return {'name': name, 'text': self.resolve('labs/'+name).read_text(encoding='utf-8')}
