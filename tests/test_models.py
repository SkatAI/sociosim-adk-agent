"""Unit tests for model configuration helpers."""

from __future__ import annotations

import pytest

from app.config.models import (
    DEFAULT_MODEL_NAME,
    ModelConfig,
    get_default_model_config,
    model_generation_kwargs,
)

try:
    from google.genai import types as genai_types
except ImportError:  # pragma: no cover
    genai_types = None


class TestModelConfig:
    """Tests for ModelConfig dataclass."""

    def test_default_model_config(self):
        """Test that ModelConfig has expected defaults."""
        config = ModelConfig()

        assert config.model_name == DEFAULT_MODEL_NAME
        assert config.temperature == 0.2
        assert config.top_p == 0.9
        assert config.top_k is None

    def test_custom_model_config(self):
        """Test creating ModelConfig with custom values."""
        config = ModelConfig(
            model_name="gemini-2.0-pro",
            temperature=0.5,
            top_p=0.95,
            top_k=40,
        )

        assert config.model_name == "gemini-2.0-pro"
        assert config.temperature == 0.5
        assert config.top_p == 0.95
        assert config.top_k == 40

    def test_model_config_is_frozen(self):
        """Test that ModelConfig is immutable (frozen)."""
        config = ModelConfig()

        with pytest.raises(AttributeError):
            config.temperature = 0.8


class TestGetDefaultModelConfig:
    """Tests for get_default_model_config function."""

    def test_returns_model_config(self):
        """Test that function returns a ModelConfig instance."""
        config = get_default_model_config()
        assert isinstance(config, ModelConfig)

    def test_returns_defaults(self):
        """Test that returned config has expected default values."""
        config = get_default_model_config()

        assert config.model_name == DEFAULT_MODEL_NAME
        assert config.temperature == 0.2
        assert config.top_p == 0.9
        assert config.top_k is None


class TestModelGenerationKwargs:
    """Tests for model_generation_kwargs function."""

    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        config = get_default_model_config()
        kwargs = model_generation_kwargs(config)

        assert isinstance(kwargs, dict)

    def test_generates_generate_content_config(self):
        """Test that function produces GenerateContentConfig when google-genai available."""
        if genai_types is None:  # pragma: no cover
            pytest.skip("google-genai not available")

        config = ModelConfig(temperature=0.5, top_p=0.85, top_k=25)
        kwargs = model_generation_kwargs(config)

        assert "generate_content_config" in kwargs
        generate_config = kwargs["generate_content_config"]

        assert isinstance(generate_config, genai_types.GenerateContentConfig)
        assert generate_config.temperature == 0.5
        assert generate_config.top_p == 0.85
        assert generate_config.top_k == 25

    def test_preserves_none_values(self):
        """Test that None values are preserved in GenerateContentConfig."""
        if genai_types is None:  # pragma: no cover
            pytest.skip("google-genai not available")

        config = ModelConfig(top_k=None)
        kwargs = model_generation_kwargs(config)

        generate_config = kwargs["generate_content_config"]
        assert generate_config.top_k is None

    def test_with_default_config(self):
        """Test model_generation_kwargs with default ModelConfig."""
        if genai_types is None:  # pragma: no cover
            pytest.skip("google-genai not available")

        config = get_default_model_config()
        kwargs = model_generation_kwargs(config)

        assert "generate_content_config" in kwargs
        generate_config = kwargs["generate_content_config"]

        assert generate_config.temperature == 0.2
        assert generate_config.top_p == 0.9
        assert generate_config.top_k is None
