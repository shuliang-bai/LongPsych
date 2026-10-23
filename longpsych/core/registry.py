from ..i18n import tr,trf
from .contracts import API_VERSION
REQUIRED=('get_model_info','check_eligibility','check_data','get_required_inputs','get_default_settings',
 'prepare_data','generate_syntax','parse_output','generate_tables','generate_figures','generate_methods','generate_results','run_reporting_check')
class ModelRegistry:
    def __init__(self): self._plugins={}
    def register(self,plugin):
        missing=[name for name in REQUIRED if not callable(getattr(plugin,name,None))]
        if missing: raise TypeError(tr('插件接口缺失: ')+', '.join(missing))
        info=plugin.get_model_info()
        if info.api_version!=API_VERSION: raise ValueError(tr('插件API版本不兼容'))
        if info.id in self._plugins: raise ValueError(tr('模型已注册: ')+info.id)
        self._plugins[info.id]=plugin
    def get(self,model_id):
        if model_id not in self._plugins: raise ValueError(tr('不支持的模型: ')+model_id)
        return self._plugins[model_id]
    def list(self): return [p.get_model_info() for p in self._plugins.values()]
