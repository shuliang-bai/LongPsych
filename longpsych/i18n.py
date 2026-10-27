"""Interface and report language (Chinese source text, English catalog).

Source strings stay in Chinese; `tr()` looks them up in locales/<lang>.json and falls back to the original.
The interface language is a user setting. Each analysis run freezes its own language in its config
(`language`), and model code runs inside `using(language)` so reports never mix languages.
"""
from pathlib import Path
import contextlib,contextvars,json,os

LANGUAGES={'zh':'中文','en':'English'}
_LOCALES=Path(__file__).resolve().parent/'locales'
_catalogs={}
_active=contextvars.ContextVar('longpsych_language',default=None)
_interface=None

def _settings_path():
    from .runtime import user_home
    return user_home()/'settings.json'

def interface_language():
    """Language chosen in the app (LONGPSYCH_LANG overrides); Chinese by default."""
    global _interface
    if _interface is None:
        lang=os.environ.get('LONGPSYCH_LANG')
        if not lang:
            try:lang=json.loads(_settings_path().read_text(encoding='utf-8')).get('language')
            except (OSError,ValueError,AttributeError):lang=None
        _interface=lang if lang in LANGUAGES else 'zh'
    return _interface

def user_settings():
    try:
        settings=json.loads(_settings_path().read_text(encoding='utf-8'))
        return settings if isinstance(settings,dict) else {}
    except (OSError,ValueError):return {}

def save_user_setting(key,value):
    settings=user_settings();settings[key]=value;path=_settings_path()
    try:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding='utf-8')
    except OSError:pass

def set_interface_language(lang):
    global _interface
    if lang not in LANGUAGES:raise ValueError(lang)
    _interface=lang;save_user_setting('language',lang)

def current():
    return _active.get() or interface_language()

@contextlib.contextmanager
def using(lang):
    """Run a block (in this thread) in a given language, e.g. a run's frozen language."""
    token=_active.set(lang if lang in LANGUAGES else 'zh')
    try:yield
    finally:_active.reset(token)

def run_language(config):
    """Language frozen in a run config; runs made before languages existed are Chinese."""
    lang=(config or {}).get('language','zh')
    return lang if lang in LANGUAGES else 'zh'

def language_of(folder):
    """Language of an existing analysis folder (reads its frozen config)."""
    folder=Path(folder)
    for name in ('analysis_spec.json','batch_config.json','settings.json','request_config.json'):
        try:return run_language(json.loads((folder/name).read_text(encoding='utf-8')))
        except (OSError,ValueError):continue
    return 'zh'

def _catalog(lang):
    if lang not in _catalogs:
        try:_catalogs[lang]=json.loads((_LOCALES/(lang+'.json')).read_text(encoding='utf-8'))
        except (OSError,ValueError):_catalogs[lang]={}
    return _catalogs[lang]

def tr(text):
    lang=current()
    if lang=='zh' or not isinstance(text,str):return text
    return _catalog(lang).get(text,text)

def trf(template,*args):
    """Translate a template written with {0},{1}… placeholders, then fill it."""
    return tr(template).format(*args)

def _translate(value):
    if isinstance(value,str):return tr(value)
    if isinstance(value,tuple):return tuple(_translate(v) for v in value)
    return value

class Texts(dict):
    """Lookup table of Chinese source texts, translated each time a value is read (for module-level constants)."""
    def __getitem__(self,key):return _translate(super().__getitem__(key))
    def get(self,key,default=None):return self[key] if key in self else default
    def values(self):return [self[k] for k in self]
    def items(self):return [(k,self[k]) for k in self]

def localize_example(config):
    """Show the bundled demo settings (project name, labels) in the interface language."""
    for key in ('project','time_unit'):
        if isinstance(config.get(key),str):config[key]=tr(config[key])
    for item in config.get('demographics',[])+[config.get(k) for k in ('x','y') if isinstance(config.get(k),dict)]:
        if isinstance(item.get('label'),str):item['label']=tr(item['label'])
        if isinstance(item.get('labels'),dict):item['labels']={k:tr(v) for k,v in item['labels'].items()}
    return config
