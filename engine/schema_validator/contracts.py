"""Closed object contracts for SCHEMA.md. A tuple denotes a nonempty list."""
import math
import re
from datetime import date, datetime
from pathlib import PureWindowsPath
from urllib.parse import urlsplit


def require(condition, path, reason):
    if not condition:
        raise ValueError(f'{path}: {reason}')


def fields(signature):
    return dict(item.split(':') for item in signature.split())


unit = fields('id:S title:S phase:S depends_on:S[] google_source_rows:P[]')
module = unit | fields('''proposed_outcome:S proposed_interface_contract:S acceptance_targets:S[]
    blockers:S[] reading_catalog:Path evidence_namespace:Path planning_status:S
    reference_status:S old_v2_equivalence:B technology_identity?:S''') | {
    'estimated_hours': fields('primary:Range engineering_support:Range total:Range'),
    'blog': fields('language:S title:S relative_to_learning_repo:Path'),
    'execution': fields('status:S acceptance_command:S|null command_rule:S tests_required:B'),
}
proposal = fields('''design_confirmed_at:D implementation_status:S old_baseline_sha256:H
    phases:S[+] required_english_blogs:I teaching_revision:S''') | {
    'schema': '=sea-module-curriculum-proposal/v1', 'version': '=3.0-draft.2',
    'status': '=PROPOSED_NOT_ACTIVE', 'active_runtime_version': '=2.0',
    'modules': (module,), 'activities': [unit | fields('estimated_total_hours:Range output:S')],
    'source_sheet': fields('''url:URL sheet:S range:S inspected_at:D sheet_modified:B
        snapshot_path:Path snapshot_sha256:H'''),
    'budget': fields('''planned_primary_hours:N planned_support_hours:N max_buffer_hours:N
        planned_days:P primary_hours_per_day:N support_hours_per_day:N buffer_days:I
        rest_days:I legacy_absolute_ceiling_hours:N source_week_labels_are_deadlines:B'''),
    'capstone': fields('status:S hours:N|null'),
    'external_open_source': fields('status:S external_publication_authorized:false'),
    'career_features': fields('status:S precondition:S'),
    'activation': fields('authorized:false new_state_ids_active:false auto_pass_old_d1:false requires:S[+]'),
    'planning_validation': fields('''reference_date:D runtime_labs_executed:B
        structural_report:Path module_specs_are_detailed:B'''),
}
blocks = {
    'paragraph': fields('text:S'), 'commands': fields('text:S'),
    'reference': fields('label:S url:URL'), 'list': fields('items:S[+]'),
    'table': {'headers': 'S[+]', 'rows': ('S[+]',)},
}
mentor = fields('''purpose:S prerequisites:S contract:S steps:S[+] debug_hint:S
    teach_back:S[+] execution_boundary:S source_rows:P[]''') | {
    'schema': '=sea-mentor-lesson/v1', 'status': '=TEACHING_GUIDE_AUTHORED_NOT_EXECUTION_READY',
    'topics': (fields('id:S title:S explanation:S learning_check:S reading_scope:S source_ids:SourceID[]'),),
    'readings': [fields('source_id:SourceID scope:S instruction:S')],
    'lab': fields('workspace:S files:S[] commands:S[] instructions:S result_boundary:S'),
    'checks': (fields('input:S expected:S knowledge:S'),),
    'evidence_guidance': fields('reading:S practice:S verification:S review:S'),
}
lesson = fields('reading_assignment:S task:S verification:S references:Empty') | {
    'mentor': mentor, 'sections?': ({'title': 'S', 'blocks': ('Block',)},),
}
source = fields('title:S url:URL version:S access_date:D boundary:S')
daily = {
    'schema': '=sea-v3-daily-work/v1', 'status': '=PROPOSED_NOT_ACTIVE',
    'revision': 'S', 'units': 'Map', 'sources': 'Map',
    'integration_contracts': {
        'G09': fields('rows_max:P width_max:P dtype:=float32 eps:N[+]'),
        'G10': fields('model:S hidden_size:P rms_norm_eps:N rows_max:P dtype:=float32 source_id:SourceID'),
    },
}
event = fields('''seq:P previous:H|null at:Time task_id:Task from:S to:S actor:=learner
    note:S hours:N hash:H''')
patterns = {
    'H': r'[0-9a-f]{64}', 'Task': r'ENG-W[0-9]{2}-D[0-9]{2}',
    'SourceID': r'SRC-[0-9a-f]{12}', 'D': r'\d{4}-\d\d-\d\d',
    'Time': r'\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)',
}


def scalar(v, kind):
    if kind == 'Map':
        return isinstance(v, dict)
    if kind == 'Empty':
        return v == []
    if kind in ('B', 'false', 'true'):
        return type(v) is bool and kind in ('B', str(v).lower())
    if kind in ('P', 'I', '2'):
        return type(v) is int and (v == 2 if kind == '2' else v >= (kind == 'P'))
    if kind == 'N':
        return type(v) in (int, float) and v >= 0 and (type(v) is int or math.isfinite(v))
    if not isinstance(v, str) or not v.strip():
        return False
    if kind.startswith('='):
        return v == kind[1:]
    if kind == 'Path':
        return not PureWindowsPath(v).anchor and '..' not in PureWindowsPath(v).parts and '\0' not in v
    if kind == 'URL':
        u = urlsplit(v)
        return u.scheme == 'https' and bool(u.hostname) and not re.search(r'\s', v)
    if kind in patterns:
        if not re.fullmatch(patterns[kind], v, re.ASCII):
            return False
        if kind == 'D':
            date.fromisoformat(v)
        if kind == 'Time':
            datetime.fromisoformat(v.upper().replace('Z', '+00:00'))
        return True
    return kind == 'S'


def check(v, spec, path):
    if isinstance(spec, dict):
        require(isinstance(v, dict), path, 'expected object')
        extra = v.keys() - {k.rstrip('?') for k in spec}
        require(not extra, path, f'unknown fields {extra}')
        for key, child in spec.items():
            name = key.rstrip('?')
            if name not in v:
                require(key.endswith('?'), path+'.'+name, 'missing')
            else:
                check(v[name], child, path+'.'+name)
    elif isinstance(spec, (tuple, list)):
        require(isinstance(v, list) and (v or isinstance(spec, list)), path, 'invalid array or length')
        for i, item in enumerate(v):
            check(item, spec[0], f'{path}[{i}]')
    elif spec.endswith('|null'):
        if v is not None:
            check(v, spec[:-5], path)
    elif spec.endswith('[+]'):
        check(v, (spec[:-3],), path)
    elif spec.endswith('[]'):
        check(v, [spec[:-2]], path)
    elif spec == 'Range':
        check(v, 'N[]', path)
        require(len(v) == 2 and v[0] <= v[1], path, 'invalid interval')
    elif spec == 'Block':
        tag = v.get('type') if isinstance(v, dict) else None
        require(isinstance(tag, str) and tag in blocks, path+'.type', 'invalid block')
        check(v, blocks[tag] | {'type': 'S'}, path)
        if tag == 'table':
            require(all(len(r) == len(v['headers']) for r in v['rows']), path+'.rows', 'wrong width')
    else:
        try:
            valid = scalar(v, spec)
        except ValueError as exc:
            raise ValueError(f'{path}: {exc}') from exc
        require(valid, path, f'expected {spec}')


def check_ticket(ticket, task):
    """Validate the V2 fields needed to start work. Drafts may be incomplete."""
    path = task['ticket']
    check(ticket, 'Map', path)
    require(ticket.get('id') == task['id'], path+'.id', 'task mismatch')
    status = ticket.get('planning_status')
    require(status in ('DETAILED', 'DRAFT'), path+'.planning_status', 'invalid ticket status')
    if status == 'DRAFT':
        return
    if 'senior_quality' in ticket:
        require(ticket['senior_quality'] in ('NOT_MET', 'PARTIAL', 'MET', 'NOT_ASSESSED', 'NOT_APPLICABLE'),
                path+'.senior_quality', 'invalid Senior course quality status')
    for name in ('implementation', 'verification'):
        check(ticket.get(name), 'S[+]', path+'.'+name)
    files = ticket.get('deliverables')
    check(files, 'Path[+]', path+'.deliverables')
    require(len(files) == len(set(files)), path+'.deliverables', 'duplicate file')
    if 'prerequisites' in ticket:
        require(ticket['prerequisites'] == task.get('prerequisites'), path+'.prerequisites', 'registry mismatch')
