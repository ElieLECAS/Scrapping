import yaml
import os
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class LocationConfig(BaseModel):
    regions: List[str]
    departments: List[str]

class SearchConfig(BaseModel):
    keywords: List[str]
    location: LocationConfig

class SiteConfig(BaseModel):
    url: str
    name: str
    search_url: str

class ValidationConfig(BaseModel):
    use_ollama: bool
    model: str
    prompt: str

class AppConfig(BaseModel):
    sites: List[SiteConfig]
    search: SearchConfig
    validation: ValidationConfig

def load_config(config_path: str = "config/sites_config.yaml") -> AppConfig:
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = yaml.safe_load(f)
    
    return AppConfig(**config_data)
