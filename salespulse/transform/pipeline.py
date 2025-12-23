"""
Transformation pipeline orchestrator.
"""

import logging
from typing import List, Iterator, Optional
from salespulse.models import Order
from salespulse.transform.base import Transformer
from salespulse.transform.normalizers import (
    TimestampNormalizer,
    CurrencyNormalizer,
    ProductNameNormalizer,
    ChannelLabelNormalizer,
)
from salespulse.transform.deduplicator import Deduplicator

logger = logging.getLogger(__name__)


class TransformationPipeline:
    """Orchestrates multiple transformers in a pipeline."""
    
    def __init__(self, transformers: List[Transformer] = None):
        """
        Initialize transformation pipeline.
        
        Args:
            transformers: List of transformers to apply in order
        """
        self.transformers = transformers or []
        self.pipeline_stats = {
            "total_input": 0,
            "total_output": 0,
            "total_filtered": 0
        }
    
    def add_transformer(self, transformer: Transformer):
        """Add a transformer to the pipeline."""
        self.transformers.append(transformer)
    
    def transform(self, orders: Iterator[Order]) -> Iterator[Order]:
        """
        Transform a stream of orders through the pipeline.
        
        Args:
            orders: Iterator of Order objects
            
        Yields:
            Transformed Order objects
        """
        self.pipeline_stats["total_input"] = 0
        self.pipeline_stats["total_output"] = 0
        self.pipeline_stats["total_filtered"] = 0
        
        for order in orders:
            self.pipeline_stats["total_input"] += 1
            transformed_order = order
            
            # Apply each transformer in sequence
            for transformer in self.transformers:
                if transformed_order is None:
                    break  # Order was filtered out
                
                transformed_order = transformer.transform(transformed_order)
            
            # Yield if order survived all transformations
            if transformed_order is not None:
                self.pipeline_stats["total_output"] += 1
                yield transformed_order
            else:
                self.pipeline_stats["total_filtered"] += 1
    
    def transform_batch(self, orders: List[Order]) -> List[Order]:
        """
        Transform a list of orders through the pipeline.
        
        Args:
            orders: List of Order objects
            
        Returns:
            List of transformed Order objects
        """
        return list(self.transform(iter(orders)))
    
    def get_pipeline_stats(self) -> dict:
        """Get overall pipeline statistics."""
        transformer_stats = [t.get_stats() for t in self.transformers]
        
        return {
            **self.pipeline_stats,
            "transformers": transformer_stats,
            "pipeline_efficiency": (
                self.pipeline_stats["total_output"] / self.pipeline_stats["total_input"]
                if self.pipeline_stats["total_input"] > 0
                else 0.0
            )
        }
    
    def get_quality_report(self) -> dict:
        """Get comprehensive data quality report from all transformers."""
        all_issues = []
        for transformer in self.transformers:
            all_issues.extend(transformer.quality_issues)
        
        issues_by_type = {}
        issues_by_severity = {"error": 0, "warning": 0, "info": 0}
        issues_by_transformer = {}
        
        for issue in all_issues:
            issues_by_type[issue.issue_type] = issues_by_type.get(issue.issue_type, 0) + 1
            issues_by_severity[issue.severity] += 1
            
            # Track by transformer (if we can identify it)
            transformer_name = "unknown"
            for t in self.transformers:
                if issue in t.quality_issues:
                    transformer_name = t.name
                    break
            issues_by_transformer[transformer_name] = issues_by_transformer.get(transformer_name, 0) + 1
        
        return {
            "total_issues": len(all_issues),
            "by_type": issues_by_type,
            "by_severity": issues_by_severity,
            "by_transformer": issues_by_transformer,
            "all_issues": all_issues
        }
    
    @classmethod
    def create_default_pipeline(
        cls,
        dedupe: bool = True,
        dedupe_key: str = "order_id",
        product_mapping: dict = None,
        channel_mapping: dict = None
    ) -> "TransformationPipeline":
        """
        Create a default transformation pipeline with common transformers.
        
        Args:
            dedupe: Whether to include deduplication
            dedupe_key: Key to use for deduplication
            product_mapping: Product ID mapping dictionary
            channel_mapping: Channel ID mapping dictionary
            
        Returns:
            Configured TransformationPipeline
        """
        transformers = [
            TimestampNormalizer(),
            CurrencyNormalizer(),
            ProductNameNormalizer(product_mapping=product_mapping),
            ChannelLabelNormalizer(channel_mapping=channel_mapping),
        ]
        
        if dedupe:
            transformers.append(Deduplicator(dedupe_key=dedupe_key))
        
        return cls(transformers=transformers)


