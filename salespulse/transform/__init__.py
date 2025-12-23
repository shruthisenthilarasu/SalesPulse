"""
Data transformation module for SalesPulse.
Handles data cleaning, normalization, and transformation.
"""

from salespulse.transform.base import Transformer, DataQualityIssue, TransformationError
from salespulse.transform.normalizers import (
    TimestampNormalizer,
    CurrencyNormalizer,
    ProductNameNormalizer,
    ChannelLabelNormalizer,
)
from salespulse.transform.deduplicator import Deduplicator
from salespulse.transform.pipeline import TransformationPipeline

__all__ = [
    "Transformer",
    "DataQualityIssue",
    "TransformationError",
    "TimestampNormalizer",
    "CurrencyNormalizer",
    "ProductNameNormalizer",
    "ChannelLabelNormalizer",
    "Deduplicator",
    "TransformationPipeline",
]
