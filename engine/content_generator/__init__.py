"""Inject a provider(prompt, context) returning one Lesson object or JSON text."""
from copy import deepcopy
import json
import os
from secrets import token_hex
from threading import Lock
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

from engine.curriculum_loader import CurriculumLoader
from engine.schema_validator import decode, validate_lesson
from engine.schema_validator.contracts import check, require


class ContentGenerator:
    def __init__(self, provider, data_dir=None):
        if not callable(provider):
            raise TypeError('provider must be callable(prompt, context)')
        self.pending = {}
        self.lock = Lock()
        self.provider = provider
        self.loader = CurriculumLoader(data_dir)

    def generate(self, prompt, context=None):
        check(prompt, 'S', 'prompt')
        context = {} if context is None else context
        check(context, 'Map', 'context')
        curriculum, _ = self.loader.curriculum()
        sources = curriculum['v3']['daily-work.json']['sources']
        draft = self.provider(prompt, deepcopy(context))
        if isinstance(draft, str):
            draft = decode(draft.encode(), 'draft')
        draft = deepcopy(draft)
        validate_lesson(draft, sources)
        return {'status': 'PENDING_REVIEW', 'draft': draft}

    def preview(self, topic):
        check(topic, 'S', 'topic')
        require(len(topic) <= 500, 'topic', 'Limit the topic to 500 characters')
        curriculum, _ = self.loader.curriculum()
        work = curriculum['v3']['daily-work.json']
        example = next(iter(work['units'].values()))[0]
        context = {'example': {k:v for k,v in example.items() if k != 'sections'},
                   'sources': {k:v['title'] for k,v in work['sources'].items()}}
        result = self.generate(topic, context)
        key = token_hex(16)
        with self.lock:
            if len(self.pending) >= 20:
                self.pending.pop(next(iter(self.pending)))
            self.pending[key] = deepcopy(dict(result, topic=topic))
        return dict(result, id=key)

    def save(self, id, confirmed):
        require(confirmed is True, 'confirmed', 'Confirm that you want to save this draft')
        check(id, 'S', 'id')
        with self.lock:
            require(id in self.pending, 'id', 'This preview has expired or was already saved')
            entry = self.pending[id]
            curriculum, _ = self.loader.curriculum()
            validate_lesson(entry['draft'], curriculum['v3']['daily-work.json']['sources'])
            folder = self.loader.resolve('curriculum/drafts')
            folder.mkdir(exist_ok=True)
            raw = json.dumps(entry, ensure_ascii=False, indent=2, allow_nan=False)
            # Publish complete JSON without replacing an existing draft.
            with TemporaryDirectory(dir=self.loader.root) as tmp:
                staged = Path(tmp)/'draft'
                staged.write_text(raw, encoding='utf-8')
                os.link(staged, folder/(id+'.json'))
            del self.pending[id]
        return {'id': id, 'status': entry['status'], 'saved': True}


def chat_provider(prompt, context):
    """Use an explicitly configured Chat Completions compatible endpoint."""
    return _chat('Create a lesson in English on the requested topic. Return only a JSON object matching all fields, types and fixed status values in example. Cite only IDs from sources and leave references empty.', dict(context, topic=prompt))


def review_provider(instruction, evidence):
    return _chat(instruction, evidence)


def _chat(instruction, payload):
    url = os.getenv('LEARNING_AI_URL', '')
    model = os.getenv('LEARNING_AI_MODEL')
    if not url or not model:
        raise RuntimeError('Set LEARNING_AI_URL and LEARNING_AI_MODEL before starting the service')
    parts = urlsplit(url)
    require(parts.scheme == 'https' or (parts.scheme == 'http' and parts.hostname in
            ('localhost','127.0.0.1','::1')), 'URL', 'Remote AI services require HTTPS')
    body = {'model': model, 'messages': [
        {'role':'system','content':instruction},
        {'role':'user','content':json.dumps(payload, ensure_ascii=False)}]}
    headers = {'Content-Type':'application/json'}
    if os.getenv('LEARNING_AI_KEY'):
        headers['Authorization'] = 'Bearer '+os.environ['LEARNING_AI_KEY']
    request = Request(url, json.dumps(body).encode(), headers)
    try:
        with urlopen(request, timeout=90) as response:
            return json.load(response)['choices'][0]['message']['content']
    except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
        raise RuntimeError('AI request failed. Check the model, URL and credentials') from exc
