from .models.mlm.plugin import MLMPlugin
from .core.registry import ModelRegistry
from .models.dsem.plugin import DSEMPlugin
from .models.clpm.plugin import CLPMPlugin
from .models.riclpm.plugin import RICLPMPlugin
from .models.lgcm.plugin import LGCMPlugin
DEFAULT_MODEL='dsem.bivariate.var1'
def registry():
    result=ModelRegistry();result.register(DSEMPlugin());result.register(CLPMPlugin());result.register(RICLPMPlugin());result.register(LGCMPlugin());result.register(MLMPlugin());return result
