from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

API_VERSION='1'
@dataclass(frozen=True)
class ModelInfo:
    id: str
    version: str
    api_version: str=API_VERSION
    name: str=''
    capabilities: tuple=('legacy_bundle',)

@dataclass
class EligibilityResult:
    status: str
    issues: list=field(default_factory=list)

@dataclass
class Bundle:
    directory: Path
    summary: dict

@dataclass
class AnalysisResult:
    parameters: list
    diagnostics: dict
    raw_output_hash: str
    source: str='external_unverified'

class ModelPlugin(Protocol):
    def get_model_info(self) -> ModelInfo: ...
    def check_eligibility(self, config: dict) -> EligibilityResult: ...
    def check_data(self, config: dict, base: Path) -> dict: ...
    def get_required_inputs(self) -> dict: ...
    def get_default_settings(self) -> dict: ...
    def prepare_data(self, config: dict, base: Path, out: Path) -> Bundle: ...
    def generate_syntax(self, bundle: Bundle) -> Path: ...
    def parse_output(self, path: Path) -> AnalysisResult: ...
    def generate_tables(self, bundle: Bundle) -> list: ...
    def generate_figures(self, bundle: Bundle) -> list: ...
    def generate_methods(self, bundle: Bundle) -> Path: ...
    def generate_results(self, config: dict, bundle: Bundle) -> Path: ...
    def run_reporting_check(self, bundle: Bundle) -> dict: ...
